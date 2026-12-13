"""Automated engineering tests verifying cadlab CAD, slicing, stability, FEA, and rendering."""

from __future__ import annotations

import math
from pathlib import Path

import build123d as bd
import numpy as np
from PIL import Image

from cadlab import (
    AppliedLoad,
    ForceRegion,
    Payload,
    analyze_stability,
    check_mesh,
    estimate_slice,
    get_material,
    max_force_before_tip_n,
    render_fea,
    render_multiview,
    render_overhangs,
    render_stability,
    run_modal_fea,
    run_static_fea,
    simulate_mujoco_stability,
)
from cadlab.stability import G_ACCEL


def _make_test_bracket(out_dir: Path) -> tuple[Path, Path]:
    """Build a generic parametric cantilever L-bracket with gusset rib (no user project part)."""
    with bd.BuildPart() as bp:
        with bd.Locations((0, 20, 2.5)):
            bd.Box(50, 40, 5)
        with bd.Locations((0, 2.5, 25)):
            bd.Box(50, 5, 50)
        with bd.Locations((0, 17.5, 47.5)):
            bd.Box(50, 35, 5)
        with bd.BuildSketch(bd.Plane.YZ):
            with bd.BuildLine():
                bd.Polyline((5, 5), (25, 5), (5, 45), close=True)
            bd.make_face()
        bd.extrude(amount=5, both=True)
        with bd.Locations((15, 25, 0), (-15, 25, 0)):
            bd.Cylinder(radius=1.7, height=10, mode=bd.Mode.SUBTRACT)

    step = out_dir / "bracket.step"
    stl = out_dir / "bracket.stl"
    bd.export_step(bp.part, str(step))
    bd.export_stl(bp.part, str(stl), tolerance=0.02, angular_tolerance=0.1)
    return step, stl


def test_materials_database() -> None:
    pla = get_material("PLA")
    petg = get_material("petg")
    assert pla.e_xy_mpa > petg.e_xy_mpa
    assert pla.yield_z_mpa < pla.yield_xy_mpa
    assert 0.4 * pla.e_xy_mpa < pla.effective_modulus_mpa(infill_pct=20, perimeters=3) < pla.e_xy_mpa


def test_printability_and_slicer(tmp_path: Path) -> None:
    _, stl = _make_test_bracket(tmp_path)
    rep = check_mesh(stl, build_volume_mm=(256, 256, 256))
    assert rep.watertight
    assert rep.fits_build_volume
    assert rep.bed_contact_area_mm2 > 1500.0
    assert rep.overhang_area_mm2 > 1000.0  # Underside of flat cantilever shelf

    sl = estimate_slice(stl, layer_height_mm=0.2, perimeters=3, infill_pct=20, material="PLA")
    assert sl.gcode_path.exists()
    assert sl.filament_g > 5.0
    assert sl.estimated_time_s > 60


def test_stability_exact_tipping_and_mujoco(tmp_path: Path) -> None:
    # Simple symmetric 100x80x50 mm block resting on Z=[0, 50], X=[-50, 50], Y=[-40, 40]
    with bd.BuildPart() as bp:
        with bd.Locations((0, 0, 25)):
            bd.Box(100, 80, 50)
    stl = tmp_path / "block.stl"
    bd.export_stl(bp.part, str(stl))

    stand_mass = 0.20  # kg
    payload = Payload("instrument", mass_kg=0.80, com_mm=(0.0, 0.0, 60.0))
    total_mass = 1.00  # kg

    # 1. Exact static CoM & tipping margin: symmetric -> 40 mm to +/-Y edge, 50 mm to +/-X edge
    rep = analyze_stability(stl, stand_mass_kg=stand_mass, payloads=[payload])
    assert rep.static_is_stable
    assert math.isclose(rep.static_margin_mm, 40.0, abs_tol=0.5)
    assert math.isclose(rep.directional_margins_mm["+Y"], 40.0, abs_tol=0.5)

    # 2. Textbook horizontal push at height z=100 mm along +Y: F_tip = m*g * 40 / 100
    f_horiz = max_force_before_tip_n(
        rep.support_polygon, rep.z_base_mm, total_mass, rep.system_com_mm, (0.0, 0.0, 100.0), (0.0, 1.0, 0.0)
    )
    expected_horiz = total_mass * G_ACCEL * 40.0 / 100.0
    assert math.isclose(f_horiz, expected_horiz, rel_tol=0.02)

    # 3. Cantilever downward press outside rear edge (y=60 mm -> 20 mm beyond y=40): F_tip = m*g * 40 / 20 = 2*m*g
    f_cantilever = max_force_before_tip_n(
        rep.support_polygon, rep.z_base_mm, total_mass, rep.system_com_mm, (0.0, 60.0, 80.0), (0.0, 0.0, -1.0)
    )
    expected_cant = total_mass * G_ACCEL * 40.0 / 20.0
    assert math.isclose(f_cantilever, expected_cant, rel_tol=0.02)

    # 4. Downward press inside footprint cannot tip -> inf
    f_inside = max_force_before_tip_n(
        rep.support_polygon, rep.z_base_mm, total_mass, rep.system_com_mm, (0.0, 20.0, 80.0), (0.0, 0.0, -1.0)
    )
    assert math.isinf(f_inside)

    # 5. Loaded equilibrium check: sub-threshold push stays stable; super-threshold push tips
    rep_ok = analyze_stability(
        stl,
        stand_mass_kg=stand_mass,
        payloads=[payload],
        loads=[AppliedLoad("gentle_push", (0.0, 0.0, 100.0), (0.0, 2.0, 0.0))],
        friction_mu=0.6,
    )
    assert rep_ok.loaded_is_stable

    rep_tip = analyze_stability(
        stl,
        stand_mass_kg=stand_mass,
        payloads=[payload],
        loads=[AppliedLoad("hard_push", (0.0, 0.0, 100.0), (0.0, 6.0, 0.0))],
        friction_mu=0.9,
    )
    assert not rep_tip.loaded_is_stable

    # 6. MuJoCo dynamic check on same block
    mj_stable = simulate_mujoco_stability(
        stl,
        stand_mass_kg=stand_mass,
        payloads=[payload],
        push_force_n=(0.0, 1.5, 0.0),
        push_point_mm=(0.0, 0.0, 50.0),
        friction_mu=0.8,
        duration_s=0.8,
    )
    assert not mj_stable.tipped_over


def test_fea_cantilever_analytical_validation(tmp_path: Path) -> None:
    """Validate CalculiX C3D10 static deflection AND modal frequency against Euler-Bernoulli theory."""
    # Slender rectangular cantilever beam: L=100 mm (X), b=10 mm (Y), h=10 mm (Z)
    L, b, h = 100.0, 10.0, 10.0
    E = 2800.0  # MPa
    rho_g_cm3 = 1.24
    F_tip = 10.0  # N downward

    with bd.BuildPart() as bp:
        with bd.Locations((L / 2.0, 0.0, 0.0)):
            bd.Box(L, b, h)
    step = tmp_path / "beam.step"
    bd.export_step(bp.part, str(step))

    I_yy = b * (h**3) / 12.0  # mm^4
    # Analytical tip deflection: delta = F * L^3 / (3 * E * I)
    delta_theory = F_tip * (L**3) / (3.0 * E * I_yy)

    res = run_static_fea(
        step_path=step,
        fixed_selector=lambda x, y, z: x <= 0.1,
        force_regions=[ForceRegion("tip", lambda x, y, z: x >= L - 0.1, (0.0, 0.0, -F_tip))],
        material="PLA",
        e_override_mpa=E,
        gravity=False,
        mesh_min_mm=3.0,
        mesh_max_mm=5.0,
        out_vtu_path=tmp_path / "beam.vtu",
    )
    assert math.isclose(res.max_displacement_mm, delta_theory, rel_tol=0.08), (
        f"FEA deflection {res.max_displacement_mm:.4f} mm vs Euler-Bernoulli {delta_theory:.4f} mm"
    )

    # Analytical first bending frequency: f1 = (1.8751^2 / (2*pi*L^2)) * sqrt(E*I / (rho*A))
    rho_tonne_mm3 = rho_g_cm3 * 1e-9
    area = b * h
    f1_theory = (1.875104**2 / (2.0 * math.pi * L**2)) * math.sqrt((E * I_yy) / (rho_tonne_mm3 * area))

    modal = run_modal_fea(
        step_path=step,
        fixed_selector=lambda x, y, z: x <= 0.1,
        num_modes=2,
        material="PLA",
        e_override_mpa=E,
        density_override_g_cm3=rho_g_cm3,
        mesh_min_mm=3.0,
        mesh_max_mm=5.0,
    )
    assert len(modal.frequencies_hz) >= 2
    assert math.isclose(modal.frequencies_hz[0], f1_theory, rel_tol=0.08), (
        f"FEA f1={modal.frequencies_hz[0]:.1f} Hz vs theory {f1_theory:.1f} Hz"
    )


def test_full_bracket_fea_and_rendering(tmp_path: Path) -> None:
    step, stl = _make_test_bracket(tmp_path)

    fea = run_static_fea(
        step_path=step,
        fixed_selector=lambda x, y, z: z <= 0.1,
        force_regions=[ForceRegion("shelf_load", lambda x, y, z: z >= 49.9 and y >= 10.0, (0.0, 0.0, -20.0))],
        material="PLA",
        infill_pct=20,
        perimeters=3,
        out_vtu_path=tmp_path / "bracket_fea.vtu",
    )
    assert 0.01 < fea.max_displacement_mm < 2.0
    assert fea.safety_factor_z > 2.0

    stab = analyze_stability(
        stl,
        stand_mass_kg=0.05,
        payloads=[Payload("unit", 0.50, (0.0, 20.0, 60.0))],
        loads=[AppliedLoad("press", (0.0, 30.0, 55.0), (0.0, 0.0, -10.0))],
    )

    p_multi = render_multiview(stl, tmp_path / "multiview.png", title="Test Bracket")
    p_over = render_overhangs(stl, tmp_path / "overhangs.png")
    p_fea = render_fea(fea, tmp_path / "fea.png")
    p_stab = render_stability(stab, tmp_path / "stability.png")

    for png in (p_multi, p_over, p_fea, p_stab):
        assert png.exists()
        arr = np.asarray(Image.open(png).convert("RGB"))
        assert float(arr.std()) > 10.0, f"Rendered image {png.name} appears blank!"
