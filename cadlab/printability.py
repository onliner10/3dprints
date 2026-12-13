"""Mesh validation, 3D printability checks, overhang analysis, and PrusaSlicer CLI estimation."""

from __future__ import annotations

import math
import re
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import shapely
import trimesh

from cadlab.materials import get_material


@dataclass
class PrintabilityReport:
    """Summary of geometric and FDM-printability checks on an STL/3MF mesh."""

    stl_path: Path
    watertight: bool
    winding_consistent: bool
    euler_number: int
    volume_mm3: float
    surface_area_mm2: float
    bounds_min_mm: tuple[float, float, float]
    bounds_max_mm: tuple[float, float, float]
    size_mm: tuple[float, float, float]
    build_volume_mm: tuple[float, float, float]
    fits_build_volume: bool
    fits_rotated_xy: bool
    bed_contact_area_mm2: float
    bed_hull_area_mm2: float
    max_overhang_deg: float
    overhang_area_mm2: float
    severe_overhang_area_mm2: float  # > 60 deg from vertical
    overhang_face_count: int
    warnings: list[str] = field(default_factory=list)

    def summary(self) -> str:
        sx, sy, sz = self.size_mm
        bx, by, bz = self.build_volume_mm
        lines = [
            f"Mesh: {self.stl_path.name}",
            f"  Watertight: {self.watertight} | Winding OK: {self.winding_consistent} | Euler: {self.euler_number}",
            f"  Size (X x Y x Z): {sx:.1f} x {sy:.1f} x {sz:.1f} mm (plate {bx:.0f}x{by:.0f}x{bz:.0f} -> fits={self.fits_build_volume})",
            f"  Volume: {self.volume_mm3 / 1000.0:.2f} cm^3 | Surface area: {self.surface_area_mm2 / 100.0:.1f} cm^2",
            f"  Bed contact area: {self.bed_contact_area_mm2:.1f} mm^2 (hull: {self.bed_hull_area_mm2:.1f} mm^2)",
            f"  Overhangs > {self.max_overhang_deg:.0f} deg: {self.overhang_area_mm2:.1f} mm^2 "
            f"(severe > 60 deg: {self.severe_overhang_area_mm2:.1f} mm^2)",
        ]
        if self.warnings:
            lines.append("  Warnings:")
            for w in self.warnings:
                lines.append(f"    - {w}")
        return "\n".join(lines)


@dataclass
class SliceEstimate:
    """Headless PrusaSlicer G-code estimation output."""

    gcode_path: Path
    material: str
    layer_height_mm: float
    perimeters: int
    infill_pct: int
    filament_g: float
    filament_mm: float
    filament_cm3: float
    estimated_time_str: str
    estimated_time_s: int

    def summary(self) -> str:
        return (
            f"PrusaSlicer ({self.material}, {self.layer_height_mm} mm layers, "
            f"{self.perimeters} perims, {self.infill_pct}% infill): "
            f"{self.filament_g:.1f} g ({self.filament_cm3:.1f} cm^3), "
            f"time = {self.estimated_time_str}"
        )


def _load_trimesh(mesh_or_path: str | Path | trimesh.Trimesh) -> tuple[trimesh.Trimesh, Path]:
    if isinstance(mesh_or_path, trimesh.Trimesh):
        return mesh_or_path, Path("<in-memory>")
    p = Path(mesh_or_path)
    loaded = trimesh.load_mesh(p)
    if isinstance(loaded, trimesh.Scene):
        loaded = loaded.to_geometry()
    return loaded, p


def check_mesh(
    mesh_or_path: str | Path | trimesh.Trimesh,
    build_volume_mm: tuple[float, float, float] = (256.0, 256.0, 256.0),
    max_overhang_deg: float = 45.0,
    bed_z_tol_mm: float = 0.25,
) -> PrintabilityReport:
    """Run watertightness, build-plate fit, bed-adhesion, and overhang checks."""
    mesh, path = _load_trimesh(mesh_or_path)
    bmin = tuple(float(v) for v in mesh.bounds[0])
    bmax = tuple(float(v) for v in mesh.bounds[1])
    size = tuple(float(v) for v in mesh.extents)
    sx, sy, sz = size
    bx, by, bz = build_volume_mm

    fits_direct = (sx <= bx + 1e-6) and (sy <= by + 1e-6) and (sz <= bz + 1e-6)
    fits_rot = (sy <= bx + 1e-6) and (sx <= by + 1e-6) and (sz <= bz + 1e-6)
    fits = fits_direct or fits_rot

    z0 = bmin[2]
    normals = mesh.face_normals
    centroids = mesh.triangles_center
    areas = mesh.area_faces

    # Bed contact: downward-facing triangles near Z = z0
    bed_face_mask = (centroids[:, 2] <= z0 + bed_z_tol_mm) & (normals[:, 2] < -0.95)
    bed_contact_area = float(areas[bed_face_mask].sum())

    bottom_verts = mesh.vertices[mesh.vertices[:, 2] <= z0 + bed_z_tol_mm][:, :2]
    if len(bottom_verts) >= 3:
        bed_hull_area = float(shapely.MultiPoint(bottom_verts).convex_hull.area)
    else:
        bed_hull_area = 0.0

    # Overhang angle from vertical: vertical wall has nz=0 (0 deg), horizontal underside has nz=-1 (90 deg)
    # sin(angle_from_vertical) = -nz  =>  overhang > alpha iff nz < -sin(alpha)
    thresh_nz = -math.sin(math.radians(max_overhang_deg))
    severe_nz = -math.sin(math.radians(60.0))
    above_bed = centroids[:, 2] > z0 + bed_z_tol_mm

    overhang_mask = above_bed & (normals[:, 2] < thresh_nz)
    severe_mask = above_bed & (normals[:, 2] < severe_nz)
    overhang_area = float(areas[overhang_mask].sum())
    severe_area = float(areas[severe_mask].sum())

    warnings: list[str] = []
    if not mesh.is_watertight:
        warnings.append("Mesh is NOT watertight (non-manifold edges or holes detected).")
    if mesh.volume <= 0:
        warnings.append("Mesh volume is non-positive (check face normal orientation).")
    if abs(z0) > 0.05:
        warnings.append(f"Part bottom Z={z0:.2f} mm is not resting on Z=0.0.")
    if not fits:
        warnings.append(
            f"Part ({sx:.1f}x{sy:.1f}x{sz:.1f} mm) exceeds build plate ({bx:.0f}x{by:.0f}x{bz:.0f} mm); "
            "consider splitting into interlocking pieces."
        )
    elif not fits_direct and fits_rot:
        warnings.append("Part requires 90 deg rotation in XY to fit build volume.")
    if bed_contact_area < 100.0:
        warnings.append(f"Small bed contact area ({bed_contact_area:.1f} mm^2) — consider brim or wider feet.")
    if severe_area > 50.0:
        warnings.append(
            f"Significant severe overhangs (>60 deg): {severe_area:.1f} mm^2 — "
            "add chamfers/ribs, reorient, or plan supports."
        )

    return PrintabilityReport(
        stl_path=path,
        watertight=bool(mesh.is_watertight),
        winding_consistent=bool(mesh.is_winding_consistent),
        euler_number=int(mesh.euler_number),
        volume_mm3=float(mesh.volume),
        surface_area_mm2=float(mesh.area),
        bounds_min_mm=bmin,
        bounds_max_mm=bmax,
        size_mm=size,
        build_volume_mm=build_volume_mm,
        fits_build_volume=fits,
        fits_rotated_xy=(not fits_direct and fits_rot),
        bed_contact_area_mm2=bed_contact_area,
        bed_hull_area_mm2=bed_hull_area,
        max_overhang_deg=max_overhang_deg,
        overhang_area_mm2=overhang_area,
        severe_overhang_area_mm2=severe_area,
        overhang_face_count=int(overhang_mask.sum()),
        warnings=warnings,
    )


def _parse_prusa_duration_s(time_str: str) -> int:
    total = 0
    for val, unit in re.findall(r"(\d+)\s*([dhms])", time_str):
        n = int(val)
        if unit == "d":
            total += n * 86400
        elif unit == "h":
            total += n * 3600
        elif unit == "m":
            total += n * 60
        elif unit == "s":
            total += n
    return total


def estimate_slice(
    stl_path: str | Path,
    layer_height_mm: float = 0.2,
    perimeters: int = 3,
    infill_pct: int = 20,
    material: str = "PLA",
    support_material: bool = False,
    output_gcode: str | Path | None = None,
) -> SliceEstimate:
    """Slice an STL headlessly with PrusaSlicer CLI to get real print time and filament grams."""
    stl = Path(stl_path)
    mat = get_material(material)

    if output_gcode is None:
        tmp_dir = Path(tempfile.mkdtemp(prefix="cadlab_slice_"))
        gcode_path = tmp_dir / f"{stl.stem}.gcode"
    else:
        gcode_path = Path(output_gcode)
        gcode_path.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        "prusa-slicer",
        "--export-gcode",
        "--layer-height",
        f"{layer_height_mm:.3f}",
        "--perimeters",
        str(perimeters),
        "--fill-density",
        f"{infill_pct}%",
        "--fill-pattern",
        "gyroid",
        "--filament-density",
        f"{mat.density_g_cm3:.2f}",
        "--output",
        str(gcode_path),
    ]
    if support_material:
        cmd.append("--support-material")
    cmd.append(str(stl))

    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(
            f"PrusaSlicer failed ({proc.returncode}):\nSTDOUT:\n{proc.stdout[-1500:]}\nSTDERR:\n{proc.stderr[-1500:]}"
        )

    text = gcode_path.read_text(errors="ignore")
    # Footer comments sit at the tail of the G-code file
    tail = text[-12000:]

    m_time = re.search(r"; estimated printing time \(normal mode\)\s*=\s*(.+)", tail)
    if not m_time:
        m_time = re.search(r"; estimated printing time.*?=\s*(.+)", tail)
    time_str = m_time.group(1).strip() if m_time else "unknown"

    def _find_float(pattern: str) -> float:
        m = re.search(pattern, tail)
        return float(m.group(1)) if m else 0.0

    filament_mm = _find_float(r"; filament used \[mm\]\s*=\s*([0-9.]+)")
    filament_cm3 = _find_float(r"; filament used \[cm3\]\s*=\s*([0-9.]+)")
    filament_g = _find_float(r"; (?:total )?filament used \[g\]\s*=\s*([0-9.]+)")
    if filament_g == 0.0 and filament_cm3 > 0.0:
        filament_g = filament_cm3 * mat.density_g_cm3

    return SliceEstimate(
        gcode_path=gcode_path,
        material=mat.name,
        layer_height_mm=layer_height_mm,
        perimeters=perimeters,
        infill_pct=infill_pct,
        filament_g=filament_g,
        filament_mm=filament_mm,
        filament_cm3=filament_cm3,
        estimated_time_str=time_str,
        estimated_time_s=_parse_prusa_duration_s(time_str),
    )
