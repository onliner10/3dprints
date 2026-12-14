"""3D Structural Finite Element Analysis (FEA) via Gmsh (STEP -> C3D10) and CalculiX (ccx)."""

from __future__ import annotations

import math
import re
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Sequence

import meshio
import numpy as np

from cadlab.materials import get_material

NodeSelector = Callable[[float, float, float], bool]

# Gmsh 10-node tet (type 11) -> CalculiX C3D10 node permutation (edges 8 and 9 swapped)
_GMSH_TO_CCX_TET10 = [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]


@dataclass(frozen=True)
class ForceRegion:
    """Total 3D force vector [N] distributed across nodes matching `selector(x, y, z)`."""

    name: str
    selector: NodeSelector
    force_n: tuple[float, float, float]


@dataclass
class FEAResult:
    """Results from a CalculiX C3D10 3D linear static structural analysis."""

    material: str
    e_used_mpa: float
    nu: float
    node_count: int
    element_count: int
    total_applied_force_n: float
    max_displacement_mm: float
    max_displacement_xyz_mm: tuple[float, float, float]
    max_displacement_location_mm: tuple[float, float, float]
    max_von_mises_mpa: float
    p99_von_mises_mpa: float
    max_stress_location_mm: tuple[float, float, float]
    safety_factor_xy: float
    safety_factor_z: float
    effective_stiffness_n_per_mm: float
    vtu_path: Path

    def summary(self) -> str:
        dx, dy, dz = self.max_displacement_xyz_mm
        lx, ly, lz = self.max_displacement_location_mm
        return (
            f"3D FEA Static ({self.material}, E_eff={self.e_used_mpa:.0f} MPa, "
            f"{self.node_count} nodes / {self.element_count} C3D10 elems):\n"
            f"  Applied load: {self.total_applied_force_n:.1f} N\n"
            f"  Max deflection: {self.max_displacement_mm:.3f} mm "
            f"(dX={dx:.3f}, dY={dy:.3f}, dZ={dz:.3f}) at ({lx:.1f}, {ly:.1f}, {lz:.1f}) mm\n"
            f"  Effective stiffness: {self.effective_stiffness_n_per_mm:.1f} N/mm\n"
            f"  von Mises stress: max={self.max_von_mises_mpa:.2f} MPa, "
            f"99th-pct={self.p99_von_mises_mpa:.2f} MPa\n"
            f"  Safety factor: XY={self.safety_factor_xy:.1f}x, "
            f"Z-interlayer={self.safety_factor_z:.1f}x\n"
            f"  VTU output: {self.vtu_path}"
        )


@dataclass
class ModalResult:
    """Natural frequencies from a CalculiX *FREQUENCY modal analysis."""

    material: str
    e_used_mpa: float
    density_g_cm3: float
    node_count: int
    element_count: int
    frequencies_hz: list[float]

    def summary(self) -> str:
        freqs = ", ".join(f"f{i+1}={f:.1f} Hz" for i, f in enumerate(self.frequencies_hz))
        return (
            f"3D FEA Modal ({self.material}, E_eff={self.e_used_mpa:.0f} MPa, "
            f"rho_eff={self.density_g_cm3:.2f} g/cm^3): {freqs}"
        )


def _mesh_step_tet10(
    step_path: Path,
    mesh_min_mm: float,
    mesh_max_mm: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Mesh a B-Rep STEP solid into quadratic 10-node tetrahedra via Gmsh."""
    import gmsh

    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Verbosity", 1)
        gmsh.model.add("fea_part")
        gmsh.model.occ.importShapes(str(step_path))
        gmsh.model.occ.synchronize()
        gmsh.option.setNumber("Mesh.CharacteristicLengthMin", mesh_min_mm)
        gmsh.option.setNumber("Mesh.CharacteristicLengthMax", mesh_max_mm)
        gmsh.option.setNumber("Mesh.ElementOrder", 2)
        gmsh.option.setNumber("Mesh.SecondOrderLinear", 1)
        gmsh.option.setNumber("Mesh.Optimize", 1)
        gmsh.model.mesh.generate(3)

        node_tags, node_coords, _ = gmsh.model.mesh.getNodes()
        coords = np.asarray(node_coords, dtype=float).reshape(-1, 3)

        elem_types, elem_tags_list, elem_node_tags_list = gmsh.model.mesh.getElements(dim=3)
        if 11 not in list(elem_types):
            raise RuntimeError(f"Gmsh did not generate 10-node tetrahedra (types={elem_types}).")
        idx = list(elem_types).index(11)
        tet10_tags = np.asarray(elem_tags_list[idx], dtype=np.int64)
        tet10_nodes = np.asarray(elem_node_tags_list[idx], dtype=np.int64).reshape(-1, 10)
        return np.asarray(node_tags, dtype=np.int64), coords, tet10_tags, tet10_nodes
    finally:
        gmsh.finalize()


def _run_ccx(job_name: str, workdir: Path) -> None:
    proc = subprocess.run(["ccx", job_name], cwd=workdir, capture_output=True, text=True)
    if proc.returncode != 0 or "*ERROR" in proc.stdout or "*ERROR" in proc.stderr:
        raise RuntimeError(
            f"CalculiX (ccx) failed (code={proc.returncode}):\n"
            f"STDOUT:\n{proc.stdout[-2500:]}\nSTDERR:\n{proc.stderr[-1500:]}"
        )


def _parse_static_dat(dat_path: Path) -> tuple[dict[int, np.ndarray], dict[int, float]]:
    disps: dict[int, np.ndarray] = {}
    vm_by_elem: dict[int, float] = {}
    mode: str | None = None
    for line in dat_path.read_text().splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith("displacements"):
            mode = "disp"
            continue
        if s.startswith("stresses"):
            mode = "stress"
            continue
        parts = s.split()
        if mode == "disp" and len(parts) == 4:
            try:
                nid = int(parts[0])
                disps[nid] = np.array([float(parts[1]), float(parts[2]), float(parts[3])])
            except ValueError:
                pass
        elif mode == "stress" and len(parts) >= 8:
            try:
                eid = int(parts[0])
                sxx, syy, szz, sxy, sxz, syz = map(float, parts[2:8])
                vm = math.sqrt(
                    0.5 * ((sxx - syy) ** 2 + (syy - szz) ** 2 + (szz - sxx) ** 2)
                    + 3.0 * (sxy**2 + sxz**2 + syz**2)
                )
                vm_by_elem[eid] = max(vm_by_elem.get(eid, 0.0), vm)
            except ValueError:
                pass
    return disps, vm_by_elem


def _parse_modal_dat(dat_path: Path) -> list[float]:
    freqs: list[float] = []
    in_table = False
    for line in dat_path.read_text().splitlines():
        if "E I G E N V A L U E" in line:
            in_table = True
            continue
        if in_table:
            m = re.match(r"^\s*(\d+)\s+([-+0-9.Ee]+)\s+([-+0-9.Ee]+)\s+([-+0-9.Ee]+)", line)
            if m:
                freqs.append(float(m.group(4)))  # Frequency in cycles/time = Hz
            elif freqs and not line.strip():
                break
    return freqs


def _write_mesh_block(
    lines: list[str],
    node_tags: np.ndarray,
    coords: np.ndarray,
    tet10_tags: np.ndarray,
    tet10_nodes: np.ndarray,
    fixed_nodes: Sequence[int],
) -> None:
    lines.append("*NODE, NSET=NALL")
    for t, c in zip(node_tags, coords):
        lines.append(f"{int(t)}, {c[0]:.6f}, {c[1]:.6f}, {c[2]:.6f}")
    lines.append("*ELEMENT, TYPE=C3D10, ELSET=EALL")
    for etag, enodes in zip(tet10_tags, tet10_nodes):
        reordered = [int(enodes[i]) for i in _GMSH_TO_CCX_TET10]
        lines.append(f"{int(etag)}, " + ", ".join(map(str, reordered)))
    lines.append("*NSET, NSET=NFIXED")
    for i in range(0, len(fixed_nodes), 12):
        lines.append(", ".join(map(str, fixed_nodes[i : i + 12])))


def run_static_fea(
    step_path: str | Path,
    fixed_selector: NodeSelector,
    force_regions: Sequence[ForceRegion],
    material: str = "PLA",
    infill_pct: float = 20.0,
    perimeters: int = 3,
    conservative_z_modulus: bool = False,
    e_override_mpa: float | None = None,
    gravity: bool = True,
    mesh_min_mm: float = 2.0,
    mesh_max_mm: float = 5.0,
    out_vtu_path: str | Path | None = None,
) -> FEAResult:
    """Run 3D linear static structural FEA (deflection & von Mises stress) on a STEP part.

    Units: mm, N, MPa, tonne/mm^3.
    """
    step = Path(step_path)
    mat = get_material(material)
    e_mpa = (
        float(e_override_mpa)
        if e_override_mpa is not None
        else mat.effective_modulus_mpa(
            infill_pct=infill_pct,
            perimeters=perimeters,
            conservative_z=conservative_z_modulus,
        )
    )
    rho_eff_g_cm3 = mat.effective_density_g_cm3(infill_pct=infill_pct, perimeters=perimeters)
    rho_tonne_mm3 = rho_eff_g_cm3 * 1e-9

    node_tags, coords, tet10_tags, tet10_nodes = _mesh_step_tet10(step, mesh_min_mm, mesh_max_mm)
    tag_to_idx = {int(t): i for i, t in enumerate(node_tags)}

    fixed_nodes = [int(t) for t, c in zip(node_tags, coords) if fixed_selector(float(c[0]), float(c[1]), float(c[2]))]
    if len(fixed_nodes) < 3:
        raise ValueError(
            f"fixed_selector matched only {len(fixed_nodes)} nodes (need >= 3 to constrain rigid-body motion)."
        )

    cload_lines: list[str] = []
    total_fx, total_fy, total_fz = 0.0, 0.0, 0.0
    for region in force_regions:
        r_nodes = [
            int(t) for t, c in zip(node_tags, coords) if region.selector(float(c[0]), float(c[1]), float(c[2]))
        ]
        if not r_nodes:
            raise ValueError(f"ForceRegion '{region.name}' selector matched 0 nodes!")
        fx, fy, fz = region.force_n
        total_fx += fx
        total_fy += fy
        total_fz += fz
        n_cnt = len(r_nodes)
        for nid in r_nodes:
            if abs(fx) > 1e-12:
                cload_lines.append(f"{nid}, 1, {fx / n_cnt:.8f}")
            if abs(fy) > 1e-12:
                cload_lines.append(f"{nid}, 2, {fy / n_cnt:.8f}")
            if abs(fz) > 1e-12:
                cload_lines.append(f"{nid}, 3, {fz / n_cnt:.8f}")

    with tempfile.TemporaryDirectory(prefix="cadlab_fea_") as tmp:
        workdir = Path(tmp)
        job = "static_job"
        lines: list[str] = []
        _write_mesh_block(lines, node_tags, coords, tet10_tags, tet10_nodes, fixed_nodes)
        lines.extend(
            [
                f"*MATERIAL, NAME={mat.name.replace(' ', '_')}",
                "*ELASTIC",
                f"{e_mpa:.4f}, {mat.nu:.4f}",
                "*DENSITY",
                f"{rho_tonne_mm3:.6e}",
                f"*SOLID SECTION, ELSET=EALL, MATERIAL={mat.name.replace(' ', '_')}",
                "*STEP",
                "*STATIC",
                "*BOUNDARY",
                "NFIXED, 1, 3, 0.0",
            ]
        )
        if gravity:
            lines.extend(["*DLOAD", "EALL, GRAV, 9806.65, 0.0, 0.0, -1.0"])
        if cload_lines:
            lines.append("*CLOAD")
            lines.extend(cload_lines)
        lines.extend(
            [
                "*NODE PRINT, NSET=NALL",
                "U",
                "*EL PRINT, ELSET=EALL",
                "S",
                "*END STEP",
            ]
        )
        (workdir / f"{job}.inp").write_text("\n".join(lines) + "\n")
        _run_ccx(job, workdir)
        disps, vm_by_elem = _parse_static_dat(workdir / f"{job}.dat")

    if len(disps) != len(node_tags):
        raise RuntimeError(f"Expected {len(node_tags)} nodal displacements, parsed {len(disps)}.")

    disp_arr = np.array([disps[int(t)] for t in node_tags], dtype=float)
    disp_mag = np.linalg.norm(disp_arr, axis=1)
    max_d_idx = int(np.argmax(disp_mag))
    max_disp_mm = float(disp_mag[max_d_idx])
    max_disp_xyz = tuple(float(v) for v in disp_arr[max_d_idx])
    max_disp_loc = tuple(float(v) for v in coords[max_d_idx])

    elem_vm = np.array([vm_by_elem.get(int(et), 0.0) for et in tet10_tags], dtype=float)
    max_e_idx = int(np.argmax(elem_vm))
    max_vm = float(elem_vm[max_e_idx])
    p99_vm = float(np.percentile(elem_vm, 99.0))

    # Element centroid of peak stress element
    tet4_conn = np.array([[tag_to_idx[int(n)] for n in en[:4]] for en in tet10_nodes], dtype=np.int32)
    max_stress_loc = tuple(float(v) for v in coords[tet4_conn[max_e_idx]].mean(axis=0))

    total_applied_n = math.sqrt(total_fx**2 + total_fy**2 + total_fz**2)
    stiffness = (total_applied_n / max_disp_mm) if max_disp_mm > 1e-12 else math.inf
    sf_xy = (mat.yield_xy_mpa / max_vm) if max_vm > 1e-12 else math.inf
    sf_z = (mat.yield_z_mpa / max_vm) if max_vm > 1e-12 else math.inf

    if out_vtu_path is None:
        vtu_path = Path(tempfile.mkdtemp(prefix="cadlab_vtu_")) / f"{step.stem}_fea.vtu"
    else:
        vtu_path = Path(out_vtu_path)
        vtu_path.parent.mkdir(parents=True, exist_ok=True)

    meshio.write(
        vtu_path,
        meshio.Mesh(
            points=coords,
            cells=[("tetra", tet4_conn)],
            point_data={"displacement": disp_arr, "disp_mag_mm": disp_mag},
            cell_data={"von_mises_MPa": [elem_vm]},
        ),
    )

    return FEAResult(
        material=mat.name,
        e_used_mpa=e_mpa,
        nu=mat.nu,
        node_count=len(node_tags),
        element_count=len(tet10_tags),
        total_applied_force_n=total_applied_n,
        max_displacement_mm=max_disp_mm,
        max_displacement_xyz_mm=max_disp_xyz,
        max_displacement_location_mm=max_disp_loc,
        max_von_mises_mpa=max_vm,
        p99_von_mises_mpa=p99_vm,
        max_stress_location_mm=max_stress_loc,
        safety_factor_xy=sf_xy,
        safety_factor_z=sf_z,
        effective_stiffness_n_per_mm=stiffness,
        vtu_path=vtu_path,
    )


def run_modal_fea(
    step_path: str | Path,
    fixed_selector: NodeSelector,
    num_modes: int = 4,
    material: str = "PLA",
    infill_pct: float = 20.0,
    perimeters: int = 3,
    e_override_mpa: float | None = None,
    density_override_g_cm3: float | None = None,
    mesh_min_mm: float = 2.5,
    mesh_max_mm: float = 6.0,
) -> ModalResult:
    """Compute the first `num_modes` natural vibration frequencies [Hz] via CalculiX *FREQUENCY."""
    step = Path(step_path)
    mat = get_material(material)
    e_mpa = (
        float(e_override_mpa)
        if e_override_mpa is not None
        else mat.effective_modulus_mpa(infill_pct=infill_pct, perimeters=perimeters)
    )
    rho_g_cm3 = (
        float(density_override_g_cm3)
        if density_override_g_cm3 is not None
        else mat.effective_density_g_cm3(infill_pct=infill_pct, perimeters=perimeters)
    )
    rho_tonne_mm3 = rho_g_cm3 * 1e-9

    node_tags, coords, tet10_tags, tet10_nodes = _mesh_step_tet10(step, mesh_min_mm, mesh_max_mm)
    fixed_nodes = [int(t) for t, c in zip(node_tags, coords) if fixed_selector(float(c[0]), float(c[1]), float(c[2]))]
    if len(fixed_nodes) < 3:
        raise ValueError(f"fixed_selector matched only {len(fixed_nodes)} nodes.")

    with tempfile.TemporaryDirectory(prefix="cadlab_modal_") as tmp:
        workdir = Path(tmp)
        job = "modal_job"
        lines: list[str] = []
        _write_mesh_block(lines, node_tags, coords, tet10_tags, tet10_nodes, fixed_nodes)
        lines.extend(
            [
                f"*MATERIAL, NAME={mat.name.replace(' ', '_')}",
                "*ELASTIC",
                f"{e_mpa:.4f}, {mat.nu:.4f}",
                "*DENSITY",
                f"{rho_tonne_mm3:.6e}",
                f"*SOLID SECTION, ELSET=EALL, MATERIAL={mat.name.replace(' ', '_')}",
                "*STEP",
                "*FREQUENCY",
                f"{num_modes}",
                "*BOUNDARY",
                "NFIXED, 1, 3, 0.0",
                "*END STEP",
            ]
        )
        (workdir / f"{job}.inp").write_text("\n".join(lines) + "\n")
        _run_ccx(job, workdir)
        freqs = _parse_modal_dat(workdir / f"{job}.dat")

    return ModalResult(
        material=mat.name,
        e_used_mpa=e_mpa,
        density_g_cm3=rho_g_cm3,
        node_count=len(node_tags),
        element_count=len(tet10_tags),
        frequencies_hz=freqs[:num_modes],
    )
