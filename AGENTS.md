# 3D Prints Workspace Instructions

This repository is set up for parametric 3D-print CAD modeling, FDM printability checks, tipping/stability simulations, 3D structural FEA, and headless visual verification.

- Python environment: `/home/antigravity/.venv-cad` (automatically on `PATH` after `.agents/environment.json` setup).
- Reusable engineering library: `cadlab` (`cadlab.materials`, `cadlab.printability`, `cadlab.stability`, `cadlab.fea`, `cadlab.render`).
- Primary CAD library: `build123d` (OCCT 8.0) + `bd-warehouse`. Do NOT install `cadquery` into `.venv-cad` (conflicts with OCCT 8.0 `OCP` bindings).
- Workflow skill: activate `cad-3dprint` (`.agents/skills/cad-3dprint/SKILL.md`) before starting any new 3D-print design or simulation task.
- Place each 3D-print project in `projects/<project_name>/`.
- Verify changes to `cadlab` with `pytest`.
