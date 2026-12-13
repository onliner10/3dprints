"""Headless 3D CAD turnaround, overhang map, FEA stress heatmap, and stability plot rendering."""

from __future__ import annotations

import math
import os
from pathlib import Path
from typing import Sequence

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pyvista as pv
import trimesh

from cadlab.fea import FEAResult
from cadlab.stability import StabilityReport

_XVFB_STARTED = False


def _ensure_offscreen() -> None:
    global _XVFB_STARTED
    pv.OFF_SCREEN = True
    if not os.environ.get("DISPLAY") and not _XVFB_STARTED:
        pv.start_xvfb()
        _XVFB_STARTED = True


def render_multiview(
    stl_paths: str | Path | Sequence[str | Path],
    out_png: str | Path,
    title: str = "CAD Multi-View Inspection",
    colors: Sequence[str] = ("#4A90D9", "#E07A5F", "#81B29A", "#F2CC8F"),
    opacities: Sequence[float] | None = None,
    window_size: tuple[int, int] = (1400, 1000),
) -> Path:
    """Render a 2x2 headless engineering turnaround (Iso, Front, Side, Top) to PNG."""
    _ensure_offscreen()
    paths = [Path(stl_paths)] if isinstance(stl_paths, (str, Path)) else [Path(p) for p in stl_paths]
    meshes = [pv.read(str(p)) for p in paths]

    out = Path(out_png)
    out.parent.mkdir(parents=True, exist_ok=True)

    plotter = pv.Plotter(off_screen=True, shape=(2, 2), window_size=window_size)
    plotter.set_background("white")

    views = [
        ((0, 0), f"{title} — Isometric", "iso"),
        ((0, 1), "Front (XZ)", "xz"),
        ((1, 0), "Side (YZ)", "yz"),
        ((1, 1), "Top (XY)", "xy"),
    ]

    for (r, c), label, view_mode in views:
        plotter.subplot(r, c)
        for idx, m in enumerate(meshes):
            col = colors[idx % len(colors)]
            opa = opacities[idx] if opacities and idx < len(opacities) else 1.0
            plotter.add_mesh(
                m,
                color=col,
                opacity=opa,
                smooth_shading=True,
                split_sharp_edges=True,
                specular=0.2,
                show_edges=False,
            )
        plotter.add_axes()
        plotter.add_text(label, font_size=11, color="black")
        if view_mode == "iso":
            plotter.camera_position = "iso"
        elif view_mode == "xz":
            plotter.view_xz()
        elif view_mode == "yz":
            plotter.view_yz()
        elif view_mode == "xy":
            plotter.view_xy()
        plotter.reset_camera()

    plotter.screenshot(str(out))
    plotter.close()
    return out


def render_overhangs(
    stl_path: str | Path,
    out_png: str | Path,
    max_overhang_deg: float = 45.0,
    bed_z_tol_mm: float = 0.25,
    window_size: tuple[int, int] = (1200, 600),
) -> Path:
    """Highlight printable vs overhang faces (>max_overhang_deg) from two angles."""
    _ensure_offscreen()
    tmesh = trimesh.load_mesh(stl_path)
    if isinstance(tmesh, trimesh.Scene):
        tmesh = tmesh.to_geometry()

    z0 = float(tmesh.bounds[0][2])
    normals = tmesh.face_normals
    centroids = tmesh.triangles_center
    thresh_45 = -math.sin(math.radians(max_overhang_deg))
    thresh_60 = -math.sin(math.radians(60.0))

    above_bed = centroids[:, 2] > z0 + bed_z_tol_mm
    severity = np.zeros(len(tmesh.faces), dtype=np.float32)
    severity[above_bed & (normals[:, 2] < thresh_45)] = 1.0  # Moderate overhang
    severity[above_bed & (normals[:, 2] < thresh_60)] = 2.0  # Severe overhang

    pv_mesh = pv.wrap(tmesh)
    pv_mesh.cell_data["overhang_level"] = severity

    out = Path(out_png)
    out.parent.mkdir(parents=True, exist_ok=True)

    plotter = pv.Plotter(off_screen=True, shape=(1, 2), window_size=window_size)
    plotter.set_background("white")
    cmap = ["#B8C5D6", "#F4A261", "#E63946"]

    for col_idx, (label, cam) in enumerate([("Isometric (Top-Down)", "iso"), ("Underside Inspection", "under")]):
        plotter.subplot(0, col_idx)
        plotter.add_mesh(
            pv_mesh,
            scalars="overhang_level",
            clim=[0, 2],
            cmap=cmap,
            ambient=0.35,
            show_scalar_bar=False,
        )
        plotter.add_axes()
        plotter.add_text(
            f"{label}\nGrey: OK, Orange: >{max_overhang_deg:.0f} deg, Red: >60 deg",
            font_size=10,
            color="black",
        )
        if cam == "iso":
            plotter.camera_position = "iso"
        else:
            bounds = pv_mesh.bounds
            cx = 0.5 * (bounds[0] + bounds[1])
            cy = 0.5 * (bounds[2] + bounds[3])
            cz = 0.5 * (bounds[4] + bounds[5])
            span = max(bounds[1] - bounds[0], bounds[3] - bounds[2], bounds[5] - bounds[4], 10.0)
            plotter.camera_position = [(cx + span * 1.4, cy - span * 1.4, cz - span * 0.9), (cx, cy, cz), (0, 0, 1)]
        plotter.reset_camera()

    plotter.screenshot(str(out))
    plotter.close()
    return out


def render_fea(
    fea_result: FEAResult | str | Path,
    out_png: str | Path,
    scalar: str = "von_mises_MPa",
    warp_factor: float | None = None,
    title: str | None = None,
    window_size: tuple[int, int] = (1100, 760),
) -> Path:
    """Render deformed 3D FEA stress or displacement heatmap with non-overlapping colorbar."""
    _ensure_offscreen()
    if isinstance(fea_result, FEAResult):
        vtu = fea_result.vtu_path
        max_disp = fea_result.max_displacement_mm
        subtitle = (
            f"{fea_result.material}, F={fea_result.total_applied_force_n:.1f} N, "
            f"max disp={fea_result.max_displacement_mm:.3f} mm, "
            f"max VM={fea_result.max_von_mises_mpa:.2f} MPa, "
            f"SF_Z={fea_result.safety_factor_z:.1f}x"
        )
    else:
        vtu = Path(fea_result)
        max_disp = None
        subtitle = ""

    mesh = pv.read(str(vtu))
    if warp_factor is None:
        if max_disp is None and "disp_mag_mm" in mesh.point_data:
            max_disp = float(np.max(mesh.point_data["disp_mag_mm"]))
        span = max(mesh.bounds[1] - mesh.bounds[0], mesh.bounds[3] - mesh.bounds[2], mesh.bounds[5] - mesh.bounds[4])
        # Target ~8% of part size for visually informative deformation exaggeration
        warp_factor = min(200.0, (0.08 * span / max_disp)) if (max_disp and max_disp > 1e-6) else 1.0

    warped = mesh.warp_by_vector("displacement", factor=warp_factor)
    out = Path(out_png)
    out.parent.mkdir(parents=True, exist_ok=True)

    bar_title = "von Mises Stress [MPa]" if scalar == "von_mises_MPa" else "Displacement [mm]"
    header = title or f"3D FEA - {bar_title} ({warp_factor:.1f}x warp)"
    if subtitle:
        header = f"{header}\n{subtitle}"

    plotter = pv.Plotter(off_screen=True, window_size=window_size)
    plotter.set_background("white")
    plotter.add_mesh(
        warped,
        scalars=scalar,
        cmap="turbo",
        show_edges=False,
        scalar_bar_args={
            "title": bar_title,
            "color": "black",
            "vertical": True,
            "position_x": 0.83,
            "position_y": 0.14,
            "height": 0.70,
            "width": 0.045,
            "title_font_size": 14,
            "label_font_size": 12,
        },
    )
    plotter.add_axes()
    plotter.add_text(header, font_size=11, color="black")
    plotter.camera_position = "iso"
    plotter.reset_camera()
    plotter.screenshot(str(out))
    plotter.close()
    return out


def render_stability(
    report: StabilityReport,
    out_png: str | Path,
    title: str = "Support Polygon & Tipping Stability",
) -> Path:
    """Plot 2D top-down support polygon, Stand CoM, System CoM, and loaded CoP."""
    out = Path(out_png)
    out.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(6.5, 5.5), dpi=140)
    x, y = report.support_polygon.exterior.xy
    ax.fill(x, y, alpha=0.22, color="#2A9D8F", label="Support polygon (Z=0)")
    ax.plot(x, y, color="#264653", lw=2.2)

    sx, sy, _ = report.stand_com_mm
    cx, cy, _ = report.system_com_mm
    ax.scatter([sx], [sy], color="#457B9D", marker="^", s=70, zorder=4, label="Stand CoM")
    ax.scatter(
        [cx],
        [cy],
        color="#2A9D8F" if report.static_is_stable else "#E63946",
        marker="o",
        s=95,
        edgecolor="black",
        zorder=5,
        label=f"System CoM (margin={report.static_margin_mm:.1f} mm, tip={report.static_tipping_angle_deg:.1f} deg)",
    )

    for p in report.payloads:
        ax.scatter([p.com_mm[0]], [p.com_mm[1]], color="#6D597A", marker="s", s=45, zorder=4, alpha=0.85)
        ax.annotate(p.name, (p.com_mm[0], p.com_mm[1]), xytext=(4, 4), textcoords="offset points", fontsize=8)

    if report.loads and report.cop_mm is not None:
        px, py = report.cop_mm
        ax.scatter(
            [px],
            [py],
            color="#E76F51" if report.loaded_is_stable else "#D62828",
            marker="X",
            s=120,
            edgecolor="black",
            zorder=6,
            label=f"Loaded CoP (margin={report.loaded_margin_mm:.1f} mm)",
        )
        ax.annotate("", xy=(px, py), xytext=(cx, cy), arrowprops=dict(arrowstyle="->", color="#E76F51", lw=1.6))

    ax.set_aspect("equal", adjustable="datalim")
    ax.set_xlabel("X [mm]")
    ax.set_ylabel("Y [mm]")
    ax.set_title(title)
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=1, fontsize=8.5, frameon=True)
    fig.tight_layout()
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    return out
