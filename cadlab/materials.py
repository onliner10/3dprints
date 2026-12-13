"""Realistic FDM 3D-printed filament material properties (including Z-layer anisotropy)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MaterialSpec:
    """Mechanical and physical properties of an FDM 3D-printed polymer.

    Values reflect realistic printed-part properties (lower than injection-molded
    datasheets due to raster voids and interlayer bonding).
    """

    name: str
    density_g_cm3: float
    e_xy_mpa: float  # Young's modulus in XY print plane [MPa]
    e_z_mpa: float  # Young's modulus along Z build axis [MPa]
    nu: float  # Poisson's ratio
    yield_xy_mpa: float  # Safe yield / tensile strength in XY [MPa]
    yield_z_mpa: float  # Interlayer adhesion tensile strength in Z [MPa]
    notes: str = ""

    def effective_modulus_mpa(
        self,
        infill_pct: float = 20.0,
        perimeters: int = 3,
        conservative_z: bool = False,
    ) -> float:
        """Estimate effective isotropic modulus for solid-body FEA of a shelled FDM part.

        Shells dominate bending stiffness; typical 3-perimeter / 20% infill parts achieve
        ~55-65% of full-density stiffness. Use infill_pct=100 for solid parts.
        """
        base = self.e_z_mpa if conservative_z else self.e_xy_mpa
        if infill_pct >= 99.0:
            return base
        shell_contrib = min(0.50, 0.14 * max(1, perimeters))
        infill_contrib = (1.0 - shell_contrib) * (max(0.0, min(100.0, infill_pct)) / 100.0) ** 0.85
        factor = min(1.0, shell_contrib + infill_contrib)
        return base * factor

    def effective_density_g_cm3(self, infill_pct: float = 20.0, perimeters: int = 3) -> float:
        """Rough bulk density estimate before slicing (prefer PrusaSlicer grams when available)."""
        if infill_pct >= 99.0:
            return self.density_g_cm3
        shell_frac = min(0.45, 0.08 * max(1, perimeters))
        frac = min(1.0, shell_frac + (1.0 - shell_frac) * (max(0.0, min(100.0, infill_pct)) / 100.0))
        return self.density_g_cm3 * frac


MATERIALS: dict[str, MaterialSpec] = {
    "PLA": MaterialSpec(
        name="PLA",
        density_g_cm3=1.24,
        e_xy_mpa=2800.0,
        e_z_mpa=2200.0,
        nu=0.35,
        yield_xy_mpa=45.0,
        yield_z_mpa=22.0,
        notes="Very stiff, easy to print, brittle under impact; softens above ~55 C.",
    ),
    "PLA_PLUS": MaterialSpec(
        name="PLA+",
        density_g_cm3=1.24,
        e_xy_mpa=2500.0,
        e_z_mpa=2000.0,
        nu=0.35,
        yield_xy_mpa=48.0,
        yield_z_mpa=26.0,
        notes="Tougher than standard PLA with improved layer adhesion.",
    ),
    "PETG": MaterialSpec(
        name="PETG",
        density_g_cm3=1.27,
        e_xy_mpa=1900.0,
        e_z_mpa=1550.0,
        nu=0.38,
        yield_xy_mpa=38.0,
        yield_z_mpa=24.0,
        notes="Ductile, better heat resistance (~75 C), slightly more flexible than PLA.",
    ),
    "ABS": MaterialSpec(
        name="ABS",
        density_g_cm3=1.04,
        e_xy_mpa=1900.0,
        e_z_mpa=1450.0,
        nu=0.37,
        yield_xy_mpa=36.0,
        yield_z_mpa=18.0,
        notes="Good heat resistance (~95 C), lower density; requires enclosure.",
    ),
    "ASA": MaterialSpec(
        name="ASA",
        density_g_cm3=1.07,
        e_xy_mpa=2000.0,
        e_z_mpa=1550.0,
        nu=0.37,
        yield_xy_mpa=38.0,
        yield_z_mpa=20.0,
        notes="UV & weather resistant alternative to ABS.",
    ),
    "PA_CF": MaterialSpec(
        name="PA-CF",
        density_g_cm3=1.20,
        e_xy_mpa=4800.0,
        e_z_mpa=2400.0,
        nu=0.34,
        yield_xy_mpa=65.0,
        yield_z_mpa=25.0,
        notes="Carbon-fiber reinforced nylon; high XY stiffness, strong anisotropy.",
    ),
    "TPU_95A": MaterialSpec(
        name="TPU 95A",
        density_g_cm3=1.21,
        e_xy_mpa=45.0,
        e_z_mpa=40.0,
        nu=0.45,
        yield_xy_mpa=12.0,
        yield_z_mpa=10.0,
        notes="Flexible elastomer — ideal for anti-slip feet and protective pads.",
    ),
}


def get_material(name: str) -> MaterialSpec:
    """Look up a material preset by case-insensitive name (e.g. 'PLA', 'PETG', 'PLA+')."""
    key = name.strip().upper().replace("+", "_PLUS").replace("-", "_").replace(" ", "_")
    if key in MATERIALS:
        return MATERIALS[key]
    raise KeyError(f"Unknown material '{name}'. Available: {', '.join(MATERIALS)}")
