---
name: cad-3dprint
description: End-to-end parametric 3D-print CAD design, printability checking, tipping/stability simulation, 3D structural FEA (stiffness & stress), and visual inspection workflow using build123d, PrusaSlicer, Gmsh, CalculiX, MuJoCo, and PyVista via cadlab.
---

# 3D Print CAD, Simulation & Verification Workflow

Use this workflow whenever designing, modifying, or validating a 3D-printed part in this repository.

## Tooling Available
- **Parametric B-Rep CAD**: `build123d` (OCCT 8.0) + `bd-warehouse` (ISO fasteners, heat-set inserts, threads) + `ezdxf`
- **Alternative CSG CAD**: `openscad` CLI
- **Mesh & Slicing**: `trimesh`, `manifold3d`, `shapely`, `prusa-slicer` CLI
- **Stability & Dynamics**: `cadlab.stability` (exact 3D support polygon, CoM, CoP/ZMP, max tipping force, sliding SF) + `mujoco`
- **3D Structural FEA**: `cadlab.fea` (`gmsh` STEP -> `C3D10` quadratic tets -> `calculix-ccx` static deflection, von Mises stress, and modal natural frequencies)
- **Headless Visual Inspection**: `cadlab.render` (`pyvista` + `xvfb` + `matplotlib` + `rsvg-convert`)

All Python tools live in `/home/antigravity/.venv-cad` (on `PATH`).

## Standard Project Structure
Put every new 3D-print design under `projects/<project_name>/`:
- `design.py` — parametric `build123d` script exporting `out/<part>.step`, `out/<part>.stl`, `out/<part>.3mf`
- `simulate.py` — runs `cadlab` checks: printability, PrusaSlicer estimate, tipping/button-press stability, 3D FEA stiffness/stress, and renders inspection PNGs under `out/renders/`
- `README.md` — dimensions, print settings (material, orientation, layer height, perimeters, infill), and simulation summary

## Mandatory Engineering Verification Checklist
Before finalizing ANY 3D-print design, always run and visually verify:

1. **Parametric CAD & Clearances**
   - Model in millimeters (`mm`), resting flat on `Z = 0` in intended print orientation.
   - Apply realistic FDM tolerances (typically `+0.2` to `+0.4 mm` slip clearance for mated parts or devices, `+0.15 mm` for snug press fits; check port/cable/button/knob cutouts with device mockups!).
   - Export both `.step` (exact B-Rep for FEA & CAD interoperability) and `.stl`/`.3mf` (watertight mesh for printing).

2. **Printability & Slicing (`cadlab.printability`)**
   - Verify `check_mesh(...)`: `watertight=True`, fits target build plate (confirm printer plate size if unknown; common default 256×256×256 mm, or split with dovetail/pin/M3 bolt joints if wider!).
   - Minimize overhangs > 45° via chamfers, gussets, or print orientation; inspect `render_overhangs(...)`.
   - Run `estimate_slice(...)` via `prusa-slicer` to get real filament weight (g) and print time.

3. **Tipping, Button-Press & Sliding Stability (`cadlab.stability`)**
   - Include actual printed stand weight (from `estimate_slice`) + exact 3D CoMs of all supported devices/payloads.
   - Test both **gravity-only** stability (target tipping angle >= 15–20° in all directions) and **realistic user interaction loads** (e.g., 10–20 N press on top/rear keys or encoders, horizontal cable tug) using `analyze_stability(...)` and `max_force_before_tip_n(...)`.
   - Check desk sliding safety factor (`friction_mu`: ~0.25 bare PLA on smooth desk, ~0.6–0.8 with TPU/silicone feet).
   - For multi-tier or tall stands, run `simulate_mujoco_stability(...)` as a dynamic cross-check.

4. **Structural Stiffness & Strength FEA (`cadlab.fea`)**
   - Mesh `.step` via `run_static_fea(...)` using realistic printed material properties (`PLA`, `PETG`, `ABS`, etc. with effective infill/perimeter modulus knockdown!).
   - Check **deflection** under working + peak press loads (target `< 0.5–1.0 mm` so the part feels rock-solid when tapping keys/buttons).
   - Check **safety factor against Z-interlayer adhesion** (`safety_factor_z >= 2.5x`) and XY yield (`safety_factor_xy >= 2.0x`), paying attention to print layer orientation!
   - Optionally run `run_modal_fea(...)` to confirm first natural frequency is high (no spongy wobble).

5. **Visual Inspection (`cadlab.render` + `view_file`)**
   - NEVER deliver a 3D print blindly. Render and inspect with `view_file`:
     - Multi-view turnaround (`render_multiview`, including translucent device mockups if it's a stand/holder!)
     - Overhang map (`render_overhangs`)
     - 3D FEA stress/deflection heatmap (`render_fea`)
     - 2D support polygon & CoM/CoP diagram (`render_stability`)
