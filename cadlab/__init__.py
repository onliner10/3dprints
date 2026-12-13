"""cadlab: Parametric 3D printing validation, stability, FEA, and rendering toolkit."""

from cadlab.fea import FEAResult, ForceRegion, ModalResult, run_modal_fea, run_static_fea
from cadlab.materials import MATERIALS, MaterialSpec, get_material
from cadlab.printability import PrintabilityReport, SliceEstimate, check_mesh, estimate_slice
from cadlab.render import (
    render_fea,
    render_multiview,
    render_overhangs,
    render_stability,
)
from cadlab.stability import (
    AppliedLoad,
    MuJoCoStabilityResult,
    Payload,
    StabilityReport,
    analyze_stability,
    max_force_before_tip_n,
    simulate_mujoco_stability,
)

__all__ = [
    "MATERIALS",
    "MaterialSpec",
    "get_material",
    "PrintabilityReport",
    "SliceEstimate",
    "check_mesh",
    "estimate_slice",
    "Payload",
    "AppliedLoad",
    "StabilityReport",
    "MuJoCoStabilityResult",
    "analyze_stability",
    "max_force_before_tip_n",
    "simulate_mujoco_stability",
    "ForceRegion",
    "FEAResult",
    "ModalResult",
    "run_static_fea",
    "run_modal_fea",
    "render_multiview",
    "render_overhangs",
    "render_fea",
    "render_stability",
]
