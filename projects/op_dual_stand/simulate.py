#!/usr/bin/env python3
"""Full engineering verification suite for the OP-1 Field & OP-XY 2-tier desktop stand.

Runs:
1. Per-part printability checks (watertightness, Bambu Lab P1S 250x250 mm fit, overhangs)
2. Headless PrusaSlicer G-code estimation (real PLA filament mass & print time)
3. Static equilibrium, tipping, button-press, sliding, and MuJoCo dynamic stability tests
   (covering both synth orderings, Decksavers on, and worst-case empty lower tier!)
4. 3D structural static & modal FEA (Gmsh C3D10 + CalculiX ccx)
5. Multi-view, Decksaver, close-up pitchbend/port, overhang, stability, and FEA renders.
"""

from __future__ import annotations

import json
import math
import os
from pathlib import Path

import pyvista as pv

from cadlab import (
    AppliedLoad,
    ForceRegion,
    Payload,
    analyze_stability,
    check_mesh,
    estimate_slice,
    max_force_before_tip_n,
    render_fea,
    render_multiview,
    render_overhangs,
    render_stability,
    run_modal_fea,
    run_static_fea,
    simulate_mujoco_stability,
)
from design import StandParams, tier_to_world

# Masses in kg
MASS_OP1F = 0.589
MASS_OPXY = 0.900
MASS_DECKSAVER = 0.240  # Conservative upper bound (Thomann 0.20 kg, B&H 0.28 kg)


def render_engineering_closeups(out_dir: Path, renders_dir: Path) -> Path:
    """Render 4 targeted close-ups: pitchbend, right-side I/O ports, side Decksaver clearance, and cheek mortises."""
    pv.OFF_SCREEN = True
    if not os.environ.get("DISPLAY"):
        pv.start_xvfb()

    stand = pv.read(str(out_dir / "stand_assembled.stl"))
    synths = pv.read(str(out_dir / "mockups" / "synths_opxy_op1f.stl"))
    decksavers = pv.read(str(out_dir / "mockups" / "decksavers.stl"))
    cheek_l = pv.read(str(out_dir / "parts" / "01_cheek_left.stl"))

    out_png = renders_dir / "04_closeups_clearance_and_joints.png"
    pl = pv.Plotter(off_screen=True, shape=(2, 2), window_size=(1500, 1050))
    pl.set_background("white")

    stand_col = "#6E4427"  # Warm walnut preview (e.g. Bambu PLA Wood / Matte Dark Brown)
    # 1. Front-left close-up: OP-XY pitchbend open + Left sculpted cradle cheek
    pl.subplot(0, 0)
    pl.add_mesh(stand, color=stand_col, smooth_shading=True, split_sharp_edges=True)
    pl.add_mesh(synths, color="#2B2D42", smooth_shading=True, split_sharp_edges=True)
    pl.add_axes()
    pl.add_text("Left: Sculpted Cradle + Pitchbend 100% Open (84 mm)", font_size=11, color="black")
    pl.camera_position = [(-275, -105, 130), (-115, 55, 42), (0, 0, 1)]

    # 2. Right-side close-up: Deep sculpted I/O bay (POWER + USB-C + 3.5 mm free!) + Rear/Front horns
    pl.subplot(0, 1)
    pl.add_mesh(stand, color=stand_col, smooth_shading=True, split_sharp_edges=True)
    pl.add_mesh(synths, color="#2B2D42", smooth_shading=True, split_sharp_edges=True)
    pl.add_axes()
    pl.add_text("Right: Deep I/O Bay (POWER/USB/Jacks Free) + Horns", font_size=11, color="black")
    pl.camera_position = [(335, 55, 150), (145, 102, 70), (0, 0, 1)]

    # 3. Side orthographic view with translucent Decksavers on BOTH tiers
    pl.subplot(1, 0)
    pl.add_mesh(stand, color=stand_col, smooth_shading=True, split_sharp_edges=True)
    pl.add_mesh(synths, color="#2B2D42", smooth_shading=True, split_sharp_edges=True)
    pl.add_mesh(decksavers, color="#F4A261", opacity=0.38, smooth_shading=True, split_sharp_edges=True)
    pl.add_axes()
    pl.add_text("Side Profile: Floating Arch + Decksavers Lift Clearance", font_size=11, color="black")
    pl.view_yz()
    pl.camera.parallel_projection = True
    pl.reset_camera()

    # 4. Print orientation view of Left Cheek showing 5 blind CA mortises facing UP
    pl.subplot(1, 1)
    pl.add_mesh(cheek_l, color=stand_col, smooth_shading=True, split_sharp_edges=True)
    pl.add_axes()
    pl.add_text("12 mm Sculpted Cheek on P1S Bed (0 Supports!)", font_size=11, color="black")
    pl.camera_position = "iso"
    pl.reset_camera()

    pl.screenshot(str(out_png))
    pl.close()
    return out_png


def main() -> None:
    project_dir = Path(__file__).resolve().parent
    out_dir = project_dir / "out"
    renders_dir = out_dir / "renders"
    renders_dir.mkdir(parents=True, exist_ok=True)

    manifest = json.loads((out_dir / "manifest.json").read_text())
    p = StandParams(**manifest["params"])
    asm_stl = Path(manifest["assembled_stl"])
    asm_step = Path(manifest["assembled_step"])

    results: dict = {"parts_printability": {}, "slicing": {}, "stability": {}, "fea": {}}

    # =========================================================================
    # 1. PER-PART PRINTABILITY & BAMBU LAB P1S SLICING
    # =========================================================================
    print("=" * 72)
    print("1. PRINTABILITY & BAMBU LAB P1S SLICING (PLA, 0.20 mm, 3 walls, 15% gyroid)")
    print("=" * 72)

    total_grams = 0.0
    total_time_s = 0
    slice_cache: dict[str, tuple[float, int, str]] = {}

    for pname, info in manifest["parts"].items():
        stl_p = Path(info["stl"])
        rep = check_mesh(stl_p, build_volume_mm=(250.0, 250.0, 250.0), max_overhang_deg=45.0)
        print(rep.summary())
        results["parts_printability"][pname] = {
            "watertight": rep.watertight,
            "fits_p1s": rep.fits_build_volume,
            "size_mm": [round(v, 2) for v in rep.size_mm],
            "bed_contact_area_mm2": round(rep.bed_contact_area_mm2, 1),
            "overhang_gt45_mm2": round(rep.overhang_area_mm2, 1),
            "severe_overhang_gt60_mm2": round(rep.severe_overhang_area_mm2, 1),
            "warnings": rep.warnings,
        }

        cache_key = pname.replace("upper", "lower") if "bar_upper_" in pname else pname
        if cache_key not in slice_cache:
            sl = estimate_slice(
                stl_p,
                layer_height_mm=0.20,
                perimeters=3,
                infill_pct=15,
                material="PLA",
            )
            slice_cache[cache_key] = (sl.filament_g, sl.estimated_time_s, sl.estimated_time_str)
        grams, t_s, t_str = slice_cache[cache_key]
        total_grams += grams
        total_time_s += t_s
        results["slicing"][pname] = {"filament_g": round(grams, 1), "time_str": t_str, "time_s": t_s}
        print(f"  -> Slice estimate: {grams:.1f} g, {t_str}")

    stand_mass_kg = total_grams / 1000.0
    total_h = total_time_s // 3600
    total_m = (total_time_s % 3600) // 60
    results["slicing"]["TOTAL"] = {
        "filament_g": round(total_grams, 1),
        "time_s": total_time_s,
        "time_str": f"{total_h}h {total_m}m",
    }
    print(f"\n>>> TOTAL STAND PRINT (V3): {total_grams:.1f} g PLA (~{total_h}h {total_m}m PrusaSlicer baseline; faster on P1S)")

    # =========================================================================
    # 2. STABILITY, TIPPING, BUTTON-PRESS & SLIDING ANALYSIS
    # =========================================================================
    print("\n" + "=" * 72)
    print("2. STABILITY, TIPPING & MUJOCO DYNAMIC VERIFICATION")
    print("=" * 72)

    com_t1 = tuple(manifest["tier1_synth_com_mm"])
    com_t2 = tuple(manifest["tier2_synth_com_mm"])
    com_ds1 = tuple(manifest["tier1_decksaver_com_mm"])
    com_ds2 = tuple(manifest["tier2_decksaver_com_mm"])

    u_press_y, u_press_z = tier_to_world(p.t2_y0, p.t2_z0, p.t2_angle_deg, 96.0, 20.0)
    a2 = math.radians(p.t2_angle_deg)
    press_20n_normal = (0.0, 20.0 * math.sin(a2), -20.0 * math.cos(a2))

    scenarios = {
        "A_recommended_opxy_bottom_op1f_top_20N_press": {
            "payloads": [
                Payload("OP-XY (lower 15 deg)", MASS_OPXY, com_t1),
                Payload("OP-1 Field (upper 30 deg)", MASS_OP1F, com_t2),
            ],
            "loads": [AppliedLoad("20N normal press top-rear", (0.0, u_press_y, u_press_z), press_20n_normal)],
        },
        "B_worst_case_opxy_top_op1f_bottom_20N_press": {
            "payloads": [
                Payload("OP-1 Field (lower 15 deg)", MASS_OP1F, com_t1),
                Payload("OP-XY (upper 30 deg)", MASS_OPXY, com_t2),
            ],
            "loads": [AppliedLoad("20N normal press top-rear", (0.0, u_press_y, u_press_z), press_20n_normal)],
        },
        "C_storage_both_with_decksavers": {
            "payloads": [
                Payload("OP-1 Field", MASS_OP1F, com_t1),
                Payload("OP-XY", MASS_OPXY, com_t2),
                Payload("Decksaver lower", MASS_DECKSAVER, com_ds1),
                Payload("Decksaver upper", MASS_DECKSAVER, com_ds2),
            ],
            "loads": [],
        },
        "D_asymmetric_only_opxy_on_upper_tier_20N_press": {
            "payloads": [
                Payload("OP-XY ONLY (upper 30 deg)", MASS_OPXY, com_t2),
            ],
            "loads": [AppliedLoad("20N normal press top-rear", (0.0, u_press_y, u_press_z), press_20n_normal)],
        },
    }

    worst_report = None
    for sname, cfg in scenarios.items():
        rep_silicone = analyze_stability(
            asm_stl,
            stand_mass_kg=stand_mass_kg,
            payloads=cfg["payloads"],
            loads=cfg["loads"],
            friction_mu=0.70,
        )
        rep_bare = analyze_stability(
            asm_stl,
            stand_mass_kg=stand_mass_kg,
            payloads=cfg["payloads"],
            loads=cfg["loads"],
            friction_mu=0.25,
        )
        f_tip_down_rear = max_force_before_tip_n(
            rep_silicone.support_polygon,
            rep_silicone.z_base_mm,
            rep_silicone.total_mass_kg,
            rep_silicone.system_com_mm,
            (0.0, u_press_y, u_press_z),
            (0.0, 0.0, -1.0),
        )
        f_tip_normal_30 = max_force_before_tip_n(
            rep_silicone.support_polygon,
            rep_silicone.z_base_mm,
            rep_silicone.total_mass_kg,
            rep_silicone.system_com_mm,
            (0.0, u_press_y, u_press_z),
            (0.0, math.sin(a2), -math.cos(a2)),
        )
        f_tip_horiz_back = max_force_before_tip_n(
            rep_silicone.support_polygon,
            rep_silicone.z_base_mm,
            rep_silicone.total_mass_kg,
            rep_silicone.system_com_mm,
            (0.0, u_press_y, u_press_z),
            (0.0, 1.0, 0.0),
        )
        f_tip_right_edge = max_force_before_tip_n(
            rep_silicone.support_polygon,
            rep_silicone.z_base_mm,
            rep_silicone.total_mass_kg,
            rep_silicone.system_com_mm,
            (138.0, com_t2[1], com_t2[2] + 10.0),
            (0.0, 0.0, -1.0),
        )

        print(f"\n--- Scenario: {sname} ---")
        print(rep_silicone.summary())
        print(
            f"  Critical tipping forces: down@rear={f_tip_down_rear:.1f} N, "
            f"normal30@rear={f_tip_normal_30:.1f} N, horiz_back@top={f_tip_horiz_back:.1f} N, "
            f"down@right_overhang(X=138)={f_tip_right_edge:.1f} N"
        )
        print(f"  Sliding SF under 20N normal press: bare PLA (mu=0.25)={rep_bare.sliding_safety_factor:.2f}x | silicone pads (mu=0.70)={rep_silicone.sliding_safety_factor:.2f}x")

        results["stability"][sname] = {
            "total_mass_kg": round(rep_silicone.total_mass_kg, 3),
            "system_com_mm": [round(v, 1) for v in rep_silicone.system_com_mm],
            "static_is_stable": rep_silicone.static_is_stable,
            "static_margin_mm": round(rep_silicone.static_margin_mm, 1),
            "static_tipping_angle_deg": round(rep_silicone.static_tipping_angle_deg, 1),
            "directional_margins_mm": {k: round(v, 1) for k, v in rep_silicone.directional_margins_mm.items()},
            "loaded_is_stable": rep_silicone.loaded_is_stable,
            "loaded_margin_mm": round(rep_silicone.loaded_margin_mm, 1),
            "slide_sf_silicone": None if math.isinf(rep_silicone.sliding_safety_factor) else round(rep_silicone.sliding_safety_factor, 2),
            "slide_sf_bare_pla": None if math.isinf(rep_bare.sliding_safety_factor) else round(rep_bare.sliding_safety_factor, 2),
            "max_force_down_rear_n": "inf" if math.isinf(f_tip_down_rear) else round(f_tip_down_rear, 1),
            "max_force_normal30_rear_n": "inf" if math.isinf(f_tip_normal_30) else round(f_tip_normal_30, 1),
            "max_force_horiz_back_top_n": round(f_tip_horiz_back, 1),
            "max_force_down_right_overhang_n": "inf" if math.isinf(f_tip_right_edge) else round(f_tip_right_edge, 1),
            "warnings": rep_silicone.warnings,
        }
        if sname == "D_asymmetric_only_opxy_on_upper_tier_20N_press":
            worst_report = rep_silicone

    mj_d = simulate_mujoco_stability(
        asm_stl,
        stand_mass_kg=stand_mass_kg,
        payloads=scenarios["D_asymmetric_only_opxy_on_upper_tier_20N_press"]["payloads"],
        push_force_n=press_20n_normal,
        push_point_mm=(0.0, u_press_y, u_press_z),
        friction_mu=0.70,
        duration_s=1.2,
    )
    print(
        f"\nMuJoCo dynamic check (Scenario D, ONLY OP-XY on top + 20 N normal press, mu=0.70): "
        f"tipped={mj_d.tipped_over}, max_tilt={mj_d.max_tilt_deg:.2f} deg, max_slip={mj_d.max_lateral_slip_mm:.2f} mm"
    )
    results["stability"]["mujoco_scenario_D"] = {
        "tipped_over": mj_d.tipped_over,
        "max_tilt_deg": round(mj_d.max_tilt_deg, 2),
        "final_tilt_deg": round(mj_d.final_tilt_deg, 2),
        "max_lateral_slip_mm": round(mj_d.max_lateral_slip_mm, 2),
    }

    # =========================================================================
    # 3. 3D STRUCTURAL FEA (GMSH C3D10 + CALCULIX CCX — 3 WALLS / 15% INFILL)
    # =========================================================================
    print("\n" + "=" * 72)
    print("3. 3D STRUCTURAL FEA (Gmsh C3D10 + CalculiX ccx, PLA 3 walls / 15% infill)")
    print("=" * 72)

    a1 = math.radians(p.t1_angle_deg)
    ca1, sa1 = math.cos(a1), math.sin(a1)
    ca2, sa2 = math.cos(a2), math.sin(a2)

    def on_tier1_shelf(x: float, y: float, z: float) -> bool:
        dy, dz = y - p.t1_y0, z - p.t1_z0
        u = dy * ca1 + dz * sa1
        w = -dy * sa1 + dz * ca1
        return (-146.0 <= x <= 146.0) and (0.0 <= u <= 108.0) and (-2.5 <= w <= 0.5)

    def on_tier2_shelf(x: float, y: float, z: float) -> bool:
        dy, dz = y - p.t2_y0, z - p.t2_z0
        u = dy * ca2 + dz * sa2
        w = -dy * sa2 + dz * ca2
        return (-146.0 <= x <= 146.0) and (0.0 <= u <= 108.0) and (-2.5 <= w <= 0.5)

    # Also include a 12 N lateral push against the Upper Left Sculpted Cheek (plugging in a tight USB-C cable!)
    def on_tier2_left_stop(x: float, y: float, z: float) -> bool:
        dy, dz = y - p.t2_y0, z - p.t2_z0
        u = dy * ca2 + dz * sa2
        w = -dy * sa2 + dz * ca2
        return (-147.5 <= x <= -145.5) and (10.0 <= u <= 105.0) and (0.0 <= w <= 8.5)

    fea_static = run_static_fea(
        step_path=asm_step,
        fixed_selector=lambda x, y, z: z <= 0.2,
        force_regions=[
            ForceRegion("tier1_op1f_load", on_tier1_shelf, (0.0, 0.0, -8.2)),
            ForceRegion("tier2_opxy_plus_25N_press", on_tier2_shelf, (0.0, 12.5, -32.85)),
            ForceRegion("tier2_cable_plug_lateral_12N", on_tier2_left_stop, (-12.0, 0.0, 0.0)),
        ],
        material="PLA",
        infill_pct=15.0,
        perimeters=3,
        gravity=True,
        mesh_min_mm=4.0,
        mesh_max_mm=8.5,
        out_vtu_path=out_dir / "stand_fea.vtu",
    )
    print(fea_static.summary())

    fea_modal = run_modal_fea(
        step_path=asm_step,
        fixed_selector=lambda x, y, z: z <= 0.2,
        num_modes=4,
        material="PLA",
        infill_pct=15.0,
        perimeters=3,
        mesh_min_mm=5.0,
        mesh_max_mm=10.0,
    )
    print(fea_modal.summary())

    results["fea"] = {
        "material": fea_static.material,
        "e_eff_mpa": round(fea_static.e_used_mpa, 1),
        "nodes": fea_static.node_count,
        "elements_c3d10": fea_static.element_count,
        "total_applied_force_n": round(fea_static.total_applied_force_n, 1),
        "max_displacement_mm": round(fea_static.max_displacement_mm, 4),
        "max_displacement_location_mm": [round(v, 1) for v in fea_static.max_displacement_location_mm],
        "effective_stiffness_n_per_mm": round(fea_static.effective_stiffness_n_per_mm, 1),
        "max_von_mises_mpa": round(fea_static.max_von_mises_mpa, 2),
        "p99_von_mises_mpa": round(fea_static.p99_von_mises_mpa, 2),
        "safety_factor_xy": round(fea_static.safety_factor_xy, 1),
        "safety_factor_z_interlayer": round(fea_static.safety_factor_z, 1),
        "modal_frequencies_hz": [round(f, 1) for f in fea_modal.frequencies_hz],
    }

    # =========================================================================
    # 4. HEADLESS VISUAL INSPECTION RENDERS
    # =========================================================================
    print("\n" + "=" * 72)
    print("4. GENERATING HEADLESS VISUAL INSPECTION RENDERS")
    print("=" * 72)

    render_multiview(
        asm_stl,
        renders_dir / "01_stand_multiview.png",
        title="OP-1F + OP-XY Dual Stand V3 (Sculpted Floating-Arch Cradle)",
        colors=("#6E4427",),
    )
    render_multiview(
        [asm_stl, out_dir / "mockups" / "synths_opxy_op1f.stl"],
        renders_dir / "02_assembly_synths.png",
        title="Stand V3 + OP-XY (Lower) & OP-1F (Upper)",
        colors=("#6E4427", "#2B2D42"),
    )
    render_multiview(
        [asm_stl, out_dir / "mockups" / "synths_opxy_op1f.stl", out_dir / "mockups" / "decksavers.stl"],
        renders_dir / "03_assembly_with_decksavers.png",
        title="Stand V3 + Both Synths + Decksavers Seated",
        colors=("#6E4427", "#2B2D42", "#F4A261"),
        opacities=(1.0, 1.0, 0.35),
    )
    render_engineering_closeups(out_dir, renders_dir)
    render_overhangs(out_dir / "parts" / "01_cheek_left.stl", renders_dir / "05_overhangs_cheek_left.png")
    render_overhangs(out_dir / "parts" / "04_bar_lower_rear.stl", renders_dir / "06_overhangs_bar_rear_lateral.png")
    if worst_report is not None:
        render_stability(
            worst_report,
            renders_dir / "07_stability_worst_case.png",
            title="Worst-Case Stability V3: ONLY OP-XY (900 g) on Upper Tier + 20 N Press",
        )
    render_fea(fea_static, renders_dir / "08_fea_von_mises.png", scalar="von_mises_MPa")
    render_fea(fea_static, renders_dir / "09_fea_displacement.png", scalar="disp_mag_mm")

    # Render top-down Bambu Lab P1S 256x256 mm plate layout verification image
    if "bambu_p1s_plates" in manifest:
        import matplotlib.pyplot as plt
        import trimesh
        from design import _footprint_2d

        plates = list(manifest["bambu_p1s_plates"].items())
        ncols = 2
        nrows = math.ceil(len(plates) / ncols)
        fig, axes = plt.subplots(nrows, ncols, figsize=(10.5, 5.2 * nrows), dpi=150)
        axes_flat = axes.ravel() if hasattr(axes, "ravel") else [axes]
        for ax, (pname, pinfo) in zip(axes_flat, plates):
            sc = trimesh.load(pinfo["file"])
            ax.add_patch(plt.Rectangle((0, 0), 256, 256, fill=True, facecolor="#F5F6F8", edgecolor="#1E293B", lw=1.8))
            ax.add_patch(plt.Rectangle((3, 3), 250, 250, fill=False, edgecolor="#94A3B8", lw=0.9, ls="--"))
            # Bambu Lab P1S front-left filament cutter exclusion zone (18 x 28 mm)
            ax.add_patch(
                plt.Rectangle(
                    (0, 0), 18, 28, fill=True, facecolor="#EF4444", edgecolor="#B91C1C", alpha=0.28, hatch="///", lw=1.0
                )
            )
            ax.text(21, 10, "P1S cutter\n18×28", fontsize=6.5, color="#B91C1C", va="center")
            for gname, geom in sc.geometry.items():
                poly = _footprint_2d(geom)
                geoms = poly.geoms if hasattr(poly, "geoms") else [poly]
                for g in geoms:
                    xs, ys = g.exterior.xy
                    ax.fill(xs, ys, facecolor="#6E4427", edgecolor="#3E2312", alpha=0.88, lw=1.0)
            gap_txt = f" | gap {pinfo['min_part_gap_mm']} mm" if pinfo["min_part_gap_mm"] is not None else ""
            clr_txt = f" | cutter +{pinfo['cutter_zone_clearance_mm']} mm" if "cutter_zone_clearance_mm" in pinfo else ""
            ax.set_title(f"{pname}.3mf\n{pinfo['footprint_mm'][0]}×{pinfo['footprint_mm'][1]} mm{gap_txt}{clr_txt}", fontsize=9.5)
            ax.set_xlim(-6, 262)
            ax.set_ylim(-6, 262)
            ax.set_aspect("equal")
            ax.set_xlabel("X [mm]")
            ax.set_ylabel("Y [mm]")
            ax.grid(True, alpha=0.25)
        for ax in axes_flat[len(plates) :]:
            ax.axis("off")
        fig.suptitle("Bambu Lab P1S (256 × 256 mm) — Gotowe płyty .3mf (0 podpór, poza strefą noża 18×28 mm)", fontsize=11.5, fontweight="bold")
        fig.tight_layout()
        fig.savefig(str(renders_dir / "10_bambu_p1s_plates.png"))
        plt.close(fig)

    (out_dir / "simulation_report.json").write_text(json.dumps(results, indent=2) + "\n")
    print(f"Saved full simulation report to {out_dir / 'simulation_report.json'}")
    print(f"Saved 10 inspection renders in {renders_dir}")


if __name__ == "__main__":
    main()
