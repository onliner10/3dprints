"""Rigid-body static stability, tipping margins, button-press load balance, and MuJoCo contact checks."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Sequence

import numpy as np
import shapely
import trimesh

G_ACCEL = 9.80665  # m/s^2


@dataclass(frozen=True)
class Payload:
    """Rigid device/object resting on the 3D-printed stand."""

    name: str
    mass_kg: float
    com_mm: tuple[float, float, float]


@dataclass(frozen=True)
class AppliedLoad:
    """External force (e.g., pressing keys/encoders) applied at a 3D point."""

    name: str
    point_mm: tuple[float, float, float]
    force_n: tuple[float, float, float]


@dataclass
class StabilityReport:
    """Exact 3D static equilibrium, tipping margin, and sliding check results."""

    z_base_mm: float
    support_polygon: shapely.Polygon
    stand_mass_kg: float
    stand_com_mm: tuple[float, float, float]
    payloads: tuple[Payload, ...]
    loads: tuple[AppliedLoad, ...]
    total_mass_kg: float
    system_com_mm: tuple[float, float, float]
    static_is_stable: bool
    static_margin_mm: float
    static_tipping_angle_deg: float
    directional_margins_mm: dict[str, float]  # '+X', '-X', '+Y', '-Y'
    cop_mm: tuple[float, float] | None
    loaded_is_stable: bool
    loaded_margin_mm: float
    normal_force_n: float
    lateral_force_n: float
    friction_mu: float
    sliding_safety_factor: float
    warnings: list[str] = field(default_factory=list)

    def summary(self) -> str:
        cx, cy, cz = self.system_com_mm
        lines = [
            f"Static Stability (total mass = {self.total_mass_kg * 1000:.0f} g, CoM = ({cx:.1f}, {cy:.1f}, {cz:.1f}) mm):",
            f"  Unloaded (gravity only): stable={self.static_is_stable}, "
            f"min margin={self.static_margin_mm:.1f} mm, min tip angle={self.static_tipping_angle_deg:.1f} deg",
            "  Margins from CoM to support edge: "
            + ", ".join(f"{k}={v:.1f} mm" for k, v in self.directional_margins_mm.items()),
        ]
        if self.loads:
            cop_s = f"({self.cop_mm[0]:.1f}, {self.cop_mm[1]:.1f}) mm" if self.cop_mm else "LIFT-OFF"
            sf_s = "inf" if math.isinf(self.sliding_safety_factor) else f"{self.sliding_safety_factor:.2f}x"
            lines.append(
                f"  With external loads ({len(self.loads)}): stable={self.loaded_is_stable}, "
                f"CoP={cop_s}, margin={self.loaded_margin_mm:.1f} mm, "
                f"N={self.normal_force_n:.1f} N, F_lat={self.lateral_force_n:.1f} N, "
                f"slide SF (mu={self.friction_mu:.2f})={sf_s}"
            )
        if self.warnings:
            lines.append("  Warnings:")
            for w in self.warnings:
                lines.append(f"    - {w}")
        return "\n".join(lines)


@dataclass
class MuJoCoStabilityResult:
    """Result of a headless MuJoCo rigid-body settle / push simulation."""

    duration_s: float
    max_tilt_deg: float
    final_tilt_deg: float
    max_lateral_slip_mm: float
    final_z_shift_mm: float
    tipped_over: bool


def _load_mesh(mesh_or_path: str | Path | trimesh.Trimesh) -> trimesh.Trimesh:
    if isinstance(mesh_or_path, trimesh.Trimesh):
        return mesh_or_path
    loaded = trimesh.load_mesh(mesh_or_path)
    if isinstance(loaded, trimesh.Scene):
        loaded = loaded.to_geometry()
    return loaded


def _ccw_edges(poly: shapely.Polygon) -> list[tuple[np.ndarray, np.ndarray]]:
    poly_ccw = shapely.geometry.polygon.orient(poly, sign=1.0)
    coords = np.asarray(poly_ccw.exterior.coords, dtype=float)
    edges = []
    for i in range(len(coords) - 1):
        a, b = coords[i], coords[i + 1]
        if np.linalg.norm(b - a) > 1e-9:
            edges.append((a, b))
    return edges


def _signed_margin_mm(poly: shapely.Polygon, pt_xy: tuple[float, float]) -> float:
    pt = shapely.Point(pt_xy)
    d = float(poly.exterior.distance(pt))
    return d if poly.covers(pt) else -d


def _ray_margin_mm(poly: shapely.Polygon, origin_xy: tuple[float, float], direction_xy: tuple[float, float]) -> float:
    """Distance along unit ray from origin to polygon boundary (negative if outside)."""
    ox, oy = origin_xy
    dx, dy = direction_xy
    if not poly.covers(shapely.Point(ox, oy)):
        return -float(poly.exterior.distance(shapely.Point(ox, oy)))
    far = 1e6
    ray = shapely.LineString([(ox, oy), (ox + dx * far, oy + dy * far)])
    inter = ray.intersection(poly.exterior)
    if inter.is_empty:
        return 0.0
    # Compute minimum positive projection onto direction
    pts: list[tuple[float, float]] = []
    if inter.geom_type == "Point":
        pts.append((inter.x, inter.y))
    elif inter.geom_type == "MultiPoint":
        pts.extend((p.x, p.y) for p in inter.geoms)
    elif inter.geom_type in ("LineString", "MultiLineString"):
        for c in np.asarray(shapely.get_coordinates(inter)):
            pts.append((float(c[0]), float(c[1])))
    elif inter.geom_type == "GeometryCollection":
        for g in inter.geoms:
            for c in np.asarray(shapely.get_coordinates(g)):
                pts.append((float(c[0]), float(c[1])))
    dists = [(px - ox) * dx + (py - oy) * dy for px, py in pts]
    pos = [d for d in dists if d >= -1e-6]
    return max(0.0, min(pos)) if pos else 0.0


def max_force_before_tip_n(
    support_polygon: shapely.Polygon,
    z_base_mm: float,
    total_mass_kg: float,
    system_com_mm: tuple[float, float, float],
    point_mm: tuple[float, float, float],
    direction: tuple[float, float, float],
) -> float:
    """Exact maximum force [N] along `direction` at `point_mm` before tipping or lift-off.

    Returns math.inf if the force only stabilizes the structure (e.g. pressing straight down
    inside the support polygon).
    """
    d = np.asarray(direction, dtype=float)
    norm = float(np.linalg.norm(d))
    if norm < 1e-12:
        raise ValueError("Force direction vector must be non-zero.")
    dx, dy, dz = d / norm

    xc, yc, zc = system_com_mm
    xp, yp, zp = point_mm
    zp_rel = zp - z_base_mm
    weight_n = total_mass_kg * G_ACCEL

    f_max = math.inf
    # Lift-off constraint: N(F) = weight_n - F * dz >= 0
    if dz > 1e-12:
        f_max = min(f_max, weight_n / dz)

    for a, b in _ccw_edges(support_polygon):
        edge = b - a
        elen = float(np.linalg.norm(edge))
        # Inward normal for CCW polygon
        nx, ny = -edge[1] / elen, edge[0] / elen
        c0 = weight_n * (nx * (xc - a[0]) + ny * (yc - a[1]))
        if c0 < -1e-9:
            return 0.0  # Already unstable under gravity alone
        c1 = nx * (zp_rel * dx - (xp - a[0]) * dz) + ny * (zp_rel * dy - (yp - a[1]) * dz)
        if c1 < -1e-12:
            f_edge = max(0.0, -c0 / c1)
            f_max = min(f_max, f_edge)

    return float(f_max)


def analyze_stability(
    mesh_or_path: str | Path | trimesh.Trimesh,
    stand_mass_kg: float,
    payloads: Sequence[Payload] = (),
    loads: Sequence[AppliedLoad] = (),
    friction_mu: float = 0.5,
    z_tol_mm: float = 0.3,
) -> StabilityReport:
    """Compute exact 3D static tipping margins, tipping angle, loaded CoP, and sliding SF."""
    mesh = _load_mesh(mesh_or_path)
    z_base = float(mesh.bounds[0][2])
    bottom_pts = mesh.vertices[mesh.vertices[:, 2] <= z_base + z_tol_mm][:, :2]
    if len(bottom_pts) < 3:
        raise ValueError("Insufficient bottom contact vertices to construct a 2D support polygon.")
    support_poly = shapely.MultiPoint(bottom_pts).convex_hull
    if not isinstance(support_poly, shapely.Polygon) or support_poly.area <= 0:
        raise ValueError("Degenerate support polygon (zero contact area).")

    stand_com = np.asarray(mesh.center_mass, dtype=float)
    total_mass = float(stand_mass_kg)
    weighted_com = stand_mass_kg * stand_com
    for p in payloads:
        total_mass += p.mass_kg
        weighted_com = weighted_com + p.mass_kg * np.asarray(p.com_mm, dtype=float)
    sys_com = weighted_com / total_mass

    static_margin = _signed_margin_mm(support_poly, (float(sys_com[0]), float(sys_com[1])))
    static_stable = static_margin >= 0.0
    com_h = max(1e-6, float(sys_com[2]) - z_base)
    tip_angle_deg = math.degrees(math.atan2(static_margin, com_h))

    dir_margins = {
        "+X": _ray_margin_mm(support_poly, (float(sys_com[0]), float(sys_com[1])), (1.0, 0.0)),
        "-X": _ray_margin_mm(support_poly, (float(sys_com[0]), float(sys_com[1])), (-1.0, 0.0)),
        "+Y": _ray_margin_mm(support_poly, (float(sys_com[0]), float(sys_com[1])), (0.0, 1.0)),
        "-Y": _ray_margin_mm(support_poly, (float(sys_com[0]), float(sys_com[1])), (0.0, -1.0)),
    }

    # Exact 3D equilibrium with external applied loads about (0, 0, z_base)
    weight_n = total_mass * G_ACCEL
    fx_tot = 0.0
    fy_tot = 0.0
    fz_tot = -weight_n
    # Moment from gravity: r_c x (0, 0, -W) = (-y_c * W, +x_c * W, 0)
    mx = -float(sys_com[1]) * weight_n
    my = +float(sys_com[0]) * weight_n

    for ld in loads:
        px, py, pz = ld.point_mm
        fx, fy, fz = ld.force_n
        pz_rel = pz - z_base
        fx_tot += fx
        fy_tot += fy
        fz_tot += fz
        mx += py * fz - pz_rel * fy
        my += pz_rel * fx - px * fz

    normal_n = -fz_tot  # Desk upward reaction required for vertical equilibrium
    lateral_n = math.hypot(fx_tot, fy_tot)
    if normal_n > 1e-6:
        cop_x = my / normal_n
        cop_y = -mx / normal_n
        cop_mm: tuple[float, float] | None = (float(cop_x), float(cop_y))
        loaded_margin = _signed_margin_mm(support_poly, cop_mm)
        loaded_stable = loaded_margin >= 0.0
        slide_sf = (friction_mu * normal_n / lateral_n) if lateral_n > 1e-9 else math.inf
    else:
        cop_mm = None
        loaded_margin = -math.inf
        loaded_stable = False
        slide_sf = 0.0

    warnings: list[str] = []
    if not static_stable:
        warnings.append("UNSTABLE under gravity alone! System CoM falls outside support polygon.")
    elif tip_angle_deg < 15.0:
        warnings.append(f"Low static tipping angle ({tip_angle_deg:.1f} deg < 15 deg); widen base footprint.")
    if loads and not loaded_stable:
        warnings.append("TIPS OVER under applied loads! Center of pressure leaves support polygon.")
    elif loads and loaded_margin < 10.0:
        warnings.append(f"Tight loaded tipping margin ({loaded_margin:.1f} mm < 10 mm).")
    if loads and slide_sf < 1.5:
        warnings.append(
            f"Low sliding safety factor ({slide_sf:.2f}x at mu={friction_mu:.2f}); add silicone/TPU feet."
        )

    return StabilityReport(
        z_base_mm=z_base,
        support_polygon=support_poly,
        stand_mass_kg=float(stand_mass_kg),
        stand_com_mm=tuple(float(v) for v in stand_com),
        payloads=tuple(payloads),
        loads=tuple(loads),
        total_mass_kg=total_mass,
        system_com_mm=tuple(float(v) for v in sys_com),
        static_is_stable=static_stable,
        static_margin_mm=static_margin,
        static_tipping_angle_deg=tip_angle_deg,
        directional_margins_mm=dir_margins,
        cop_mm=cop_mm,
        loaded_is_stable=loaded_stable,
        loaded_margin_mm=loaded_margin,
        normal_force_n=normal_n,
        lateral_force_n=lateral_n,
        friction_mu=friction_mu,
        sliding_safety_factor=slide_sf,
        warnings=warnings,
    )


def simulate_mujoco_stability(
    stand_stl_path: str | Path,
    stand_mass_kg: float,
    payloads: Sequence[Payload] = (),
    push_force_n: tuple[float, float, float] = (0.0, 0.0, 0.0),
    push_point_mm: tuple[float, float, float] | None = None,
    push_window_s: tuple[float, float] = (0.3, 0.8),
    friction_mu: float = 0.5,
    duration_s: float = 1.5,
) -> MuJoCoStabilityResult:
    """Run a dynamic headless MuJoCo rigid-body stability & push test on the real STL mesh.

    The stand STL is mounted as a free rigid body on a desk plane (Z=0) with payloads rigidly
    attached at their 3D centers of mass so tipping, rocking, and desk sliding are simulated
    with full 3D contact mechanics.
    """
    import mujoco

    stl = Path(stand_stl_path).resolve()
    mesh = _load_mesh(stl)
    z_min_m = float(mesh.bounds[0][2]) / 1000.0
    stand_com_m = np.asarray(mesh.center_mass, dtype=float) / 1000.0

    # MuJoCo meshes are convexified automatically for collisions; shift body so mesh sits at Z=0
    payload_xml_lines = []
    for i, p in enumerate(payloads):
        px, py, pz = (v / 1000.0 for v in p.com_mm)
        # Small inertial sphere representing each payload's mass at its exact 3D CoM
        payload_xml_lines.append(
            f'<geom name="payload_{i}" type="sphere" pos="{px:.6f} {py:.6f} {pz - z_min_m:.6f}" '
            f'size="0.005" mass="{p.mass_kg:.6f}" contype="0" conaffinity="0"/>'
        )
    payload_block = "\n          ".join(payload_xml_lines)

    xml = f"""
    <mujoco model="stand_stability">
      <compiler angle="degree"/>
      <option gravity="0 0 -{G_ACCEL}" timestep="0.002"/>
      <asset>
        <mesh name="stand_mesh" file="{stl}" scale="0.001 0.001 0.001"/>
      </asset>
      <worldbody>
        <geom name="desk" type="plane" size="2 2 0.1" friction="{friction_mu:.3f} 0.005 0.0001"/>
        <body name="stand_assembly" pos="0 0 0">
          <freejoint name="stand_free"/>
          <geom name="stand_geom" type="mesh" mesh="stand_mesh" pos="0 0 {-z_min_m:.6f}"
                mass="{stand_mass_kg:.6f}" friction="{friction_mu:.3f} 0.005 0.0001"/>
          {payload_block}
        </body>
      </worldbody>
    </mujoco>
    """
    model = mujoco.MjModel.from_xml_string(xml)
    data = mujoco.MjData(model)
    body_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "stand_assembly")

    push_f = np.asarray(push_force_n, dtype=float)
    has_push = float(np.linalg.norm(push_f)) > 1e-9
    if push_point_mm is None:
        push_pt_local_m = stand_com_m - np.array([0.0, 0.0, z_min_m])
    else:
        push_pt_local_m = np.asarray(push_point_mm, dtype=float) / 1000.0 - np.array([0.0, 0.0, z_min_m])

    steps = int(duration_s / model.opt.timestep)
    init_xy = data.qpos[:2].copy()
    init_z = float(data.qpos[2])
    max_tilt = 0.0
    max_slip = 0.0

    for _ in range(steps):
        data.xfrc_applied[body_id, :] = 0.0
        if has_push and push_window_s[0] <= data.time <= push_window_s[1]:
            # Convert world force at point into wrench about body world CoM (xipos)
            rot = data.xmat[body_id].reshape(3, 3)
            world_pt = data.xpos[body_id] + rot @ push_pt_local_m
            r_arm = world_pt - data.xipos[body_id]
            torque = np.cross(r_arm, push_f)
            data.xfrc_applied[body_id, :3] = push_f
            data.xfrc_applied[body_id, 3:] = torque

        mujoco.mj_step(model, data)

        # Tilt angle between body local +Z and world +Z
        rot = data.xmat[body_id].reshape(3, 3)
        cos_tilt = float(np.clip(rot[2, 2], -1.0, 1.0))
        tilt_deg = math.degrees(math.acos(cos_tilt))
        max_tilt = max(max_tilt, tilt_deg)
        slip_mm = float(np.linalg.norm(data.qpos[:2] - init_xy) * 1000.0)
        max_slip = max(max_slip, slip_mm)

    rot_final = data.xmat[body_id].reshape(3, 3)
    final_tilt = math.degrees(math.acos(float(np.clip(rot_final[2, 2], -1.0, 1.0))))
    final_z_shift_mm = float((data.qpos[2] - init_z) * 1000.0)

    return MuJoCoStabilityResult(
        duration_s=duration_s,
        max_tilt_deg=max_tilt,
        final_tilt_deg=final_tilt,
        max_lateral_slip_mm=max_slip,
        final_z_shift_mm=final_z_shift_mm,
        tipped_over=(max_tilt > 15.0 or final_tilt > 5.0),
    )
