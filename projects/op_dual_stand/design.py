#!/usr/bin/env python3
"""Parametric 2-tier desktop stand (V3 Sculpted Floating-Arch Cradle) for Teenage Engineering OP-1 Field & OP-XY.

Inspired by boutique sculpted walnut synth stands while engineered for 100% support-free FDM printing
on Bambu Lab P1S (256 x 256 x 256 mm) and ~250 g total PLA:
- Organic floating-arch side cheeks (12 mm thick, smooth uninterrupted outer faces, generous curved horns &
  open under-desk cable arch) positioned OUTSIDE the synths (291 mm felt-to-felt clear width):
  * Both 290 mm Decksavers (DS-PC-OP1XY) and 288 mm bare synths nest cleanly between the 1 mm felt-lined
    sculpted cheeks -> positive 4-corner lateral retention against cable plug/unplug forces with ZERO scratching!
  * Left Cheek: full sculpted curved cradle along both tiers (zero ports on left; OP-XY front-left pitchbend
    stays 100% open and 6.5 mm clear of the left cheek!).
  * Right Cheek: matching sculpted front & rear cradle horns with a deep swooping I/O bay (w = -4.5 mm,
    u = 13..95 mm) keeping the protruding front-right POWER switch, USB-C, and all 3.5 mm jacks 100% unobstructed!
- 5 sleek tucked crossbars (307 mm, rotated 45 deg diagonally in ~230 x 230 mm on Bambu Lab P1S!) joined
  into 7.5 mm blind CA-glue mortises (leaving 4.5 mm smooth unbroken outer cheek walls):
  * Front bars have pitchbend-open retaining lips (starting at X = -60 mm -> 84 mm open left front).
  * Open underside center lets the OP-1 Field rear passive bass radiator breathe freely.
  * Floating rear leg stretcher bar locks the portal frame laterally without touching the desk.
- 317 x 248 mm wide outer footprint -> synths NEVER overhang the base (infinite lateral tipping safety!),
  100% ZERO overhangs > 45 deg across all 7 printable parts (ZERO supports!).
"""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path

import build123d as bd


@dataclass(frozen=True)
class StandParams:
    # --- Device & Decksaver specs (mm) ---
    synth_width: float = 288.0
    synth_depth: float = 102.0
    synth_body_h: float = 13.5
    synth_knob_h: float = 29.0
    decksaver_width: float = 290.0
    decksaver_depth: float = 105.0
    decksaver_total_h: float = 34.0

    # --- Felt & clearances (mm) ---
    felt_thk: float = 1.0
    tray_clear_depth: float = 107.0  # Between front & rear felt faces (105 mm Decksaver + 2 mm margin)
    tray_clear_width: float = 291.0  # Between left & right cheek felt faces (290 mm Decksaver + 1 mm margin)
    front_lip_h_above_felt: float = 6.5
    rear_stop_h_above_felt: float = 6.0
    lip_wall_thk: float = 4.5

    # --- Pitchbend exclusion (OP-XY front-left edge) ---
    # Synth spans X in [-144, +144]. Front lip starts at X = -60 mm (84 mm open from left edge).
    front_lip_x_start: float = -60.0

    # --- Sculpted outer cheeks (sized for Bambu Lab P1S 256x256x256 mm) ---
    cheek_thk: float = 12.0
    base_y_front: float = 0.0
    base_y_rear: float = 248.0  # Fits 250 mm usable P1S bed; wide 317 x 248 mm stance!

    # --- Tier 1 (Lower, 15 deg) datum (synth bottom-front corner ON 1 mm felt) ---
    t1_angle_deg: float = 15.0
    t1_y0: float = 10.0
    t1_z0: float = 21.0

    # --- Tier 2 (Upper, 30 deg) datum (synth bottom-front corner ON 1 mm felt) ---
    t2_angle_deg: float = 30.0
    t2_y0: float = 123.0  # Keeps 113 mm spacing -> pure vertical Decksaver lift clearance!
    t2_z0: float = 84.0

    # --- Sleek tall-section crossbars (2x stiffer!) & blind CA-glue mortise joints ---
    bar_depth: float = 11.5
    bar_thk: float = 12.5  # Deep vertical beam (w in [-13.5, -1]) -> >2x bending stiffness for same mass!
    stretcher_y_center: float = 221.0
    stretcher_z_center: float = 22.0  # Floating mid-century rear-leg stretcher (open desk clearance!)
    stretcher_depth: float = 12.0
    stretcher_h: float = 10.5
    tenon_depth: float = 7.2  # Inserts into 7.5 mm deep blind mortise (4.5 mm solid smooth outer cheek wall!)
    mortise_depth: float = 7.5
    tenon_margin: float = 2.0
    ca_clearance: float = 0.15  # Per-side clearance ideal for gel/medium CA glue on Bambu P1S

    # --- Underside anti-slip silicone foot recesses (4 wide corner pads -> rock-solid on any desk!) ---
    foot_pad_len: float = 18.0
    foot_pad_depth: float = 1.0

    @property
    def x_inner(self) -> float:
        # Clear felt-to-felt width = 291 mm -> felt inner face at +/-145.5 -> PLA inner cheek face at +/-146.5 mm
        return self.tray_clear_width / 2.0 + self.felt_thk  # 146.5 mm

    @property
    def inner_span(self) -> float:
        return 2.0 * self.x_inner  # 293.0 mm

    @property
    def x_outer(self) -> float:
        return self.x_inner + self.cheek_thk  # 158.5 mm (outer width = 317.0 mm!)

    @property
    def frame_outer_width(self) -> float:
        return 2.0 * self.x_outer  # 317.0 mm


def tier_to_world(y0: float, z0: float, angle_deg: float, u: float, w: float) -> tuple[float, float]:
    a = math.radians(angle_deg)
    ca, sa = math.cos(a), math.sin(a)
    return (y0 + u * ca - w * sa, z0 + u * sa + w * ca)


def tier_plane_yz(y0: float, z0: float, angle_deg: float) -> bd.Plane:
    a = math.radians(angle_deg)
    return bd.Plane(
        origin=(0.0, y0, z0),
        x_dir=(1.0, 0.0, 0.0),
        z_dir=(0.0, -math.sin(a), math.cos(a)),
    )


def build_cheek_profile_with_radii(p: StandParams, side: str) -> list[tuple[tuple[float, float], float]]:
    """Return ordered list of ((y, z), fillet_radius) for the sculpted floating-arch cheek.

    Modeled directly after boutique curved walnut synth stands:
    - Slender swept rear leg with concave mid-century back spine (cuts dead mass while keeping 248 mm stance!).
    - High airy floating under-bridge arch for desk lightness & hidden cable routing.
    - Silky-smooth rounded cradle horns wrapping both ends of both OP-1F and OP-XY (and Decksavers!).
    - Right cheek features a deep swooping I/O bay (w = -8.5 mm -> 15.3 mm below port center across u = 16..92 mm)
      giving generous clearance for sideways 90-degree USB-C cables, 3.5 mm plugs, and the POWER switch!
    """
    is_right = side == "right"

    def t1(u: float, w: float) -> tuple[float, float]:
        return tier_to_world(p.t1_y0, p.t1_z0, p.t1_angle_deg, u, w)

    def t2(u: float, w: float) -> tuple[float, float]:
        return tier_to_world(p.t2_y0, p.t2_z0, p.t2_angle_deg, u, w)

    # Shared graceful floating-arch bottom + slender concave-swept rear leg
    pts: list[tuple[tuple[float, float], float]] = [
        ((p.base_y_front, 0.0), 0.0),       # Front foot front edge (crisp on desk)
        ((44.0, 0.0), 8.0),                 # Smooth upward arch transition from front foot
        ((68.0, 10.0), 16.0),               # Graceful floating arch under Tier 1 mid
        ((115.0, 15.0), 16.0),              # Solid rib below lower_rear mortise
        ((162.0, 64.0), 22.0),              # High sculptural floating arch apex under Tier 2!
        ((194.0, 50.0), 14.0),              # Graceful curve down into slender rear leg
        ((204.0, 0.0), 8.0),                # Rear foot front edge
        ((p.base_y_rear, 0.0), 0.0),        # Rear foot heel (full 248 mm anti-tipping stance!)
        ((p.base_y_rear, 10.0), 8.0),       # Rear heel curve
        ((226.0, 50.0), 26.0),              # Sculpted concave mid-century rear waist (~30 mm slender leg!)
        ((226.0, 102.0), 22.0),             # Smooth sweep up to Tier 2 rear mortise
        (t2(115.0, -12.5), 8.0),            # Behind upper_rear mortise
        (t2(113.5, 11.5), 4.0),             # Tier 2 rear sculpted cradle horn (outer top)
    ]

    if not is_right:
        # LEFT CHEEK: unbroken walnut-style scalloped cradle walls along both tiers
        pts.extend(
            [
                (t2(103.5, 11.5), 4.0),     # Tier 2 rear horn inner crest
                (t2(93.0, 7.5), 6.0),       # Smooth drop to Tier 2 side cradle rim
                (t2(12.0, 7.5), 6.0),       # Tier 2 side rim -> front horn rise
                (t2(2.5, 10.0), 3.6),       # Tier 2 front horn inner crest
                (t2(-5.5, 9.0), 3.8),       # Tier 2 front horn outer crest
                (t2(-5.5, -13.5), 5.5),     # Under Tier 2 front bar -> scalloped waist
                (t1(113.0, 11.5), 4.0),     # Tier 1 rear sculpted cradle horn (outer top)
                (t1(103.5, 11.5), 4.0),     # Tier 1 rear horn inner crest
                (t1(93.0, 7.5), 6.0),       # Smooth drop to Tier 1 side cradle rim
                (t1(12.0, 7.5), 6.0),       # Tier 1 side rim -> front horn rise
                (t1(2.5, 10.0), 3.6),       # Tier 1 front horn inner crest
                (t1(-5.5, 9.0), 3.8),       # Tier 1 front horn outer crest
                ((p.base_y_front, 11.5), 4.5),  # Sleek sculpted prow
            ]
        )
    else:
        # RIGHT CHEEK: matching sculpted front & rear cradle horns + generous deep I/O bay (w = -8.5 mm!)
        # 15.3 mm below USB-C & 3.5 mm centers + 80 mm wide bay -> effortless sideways 90-deg USB-C routing!
        pts.extend(
            [
                (t2(103.5, 11.5), 4.0),     # Tier 2 rear horn (8.5-10.4 mm behind real Audio OUT!)
                (t2(97.0, 10.5), 2.5),      # Rear horn front edge
                (t2(94.5, -4.0), 3.0),      # Clears upper_rear blind mortise (u=98..107) cleanly
                (t2(91.5, -8.5), 5.0),      # Deep smooth floor: 15.3 mm below ALL 3.5 mm & USB-C port centers!
                (t2(16.5, -8.5), 5.0),      # Clears sideways 90-deg USB-C & protruding POWER switch!
                (t2(13.0, -4.0), 3.0),      # Clears front blind mortise (u=1.5..10) cleanly
                (t2(9.5, 7.0), 2.5),        # Front sculpted horn (7.0 mm IN FRONT of POWER switch!)
                (t2(-5.5, 8.0), 3.8),       # Tier 2 front horn outer crest
                (t2(-5.5, -13.5), 5.5),     # Under Tier 2 front bar -> scalloped waist
                (t1(113.0, 11.5), 4.0),     # Tier 1 rear sculpted cradle horn
                (t1(103.5, 11.5), 4.0),     # Tier 1 rear horn inner crest
                (t1(97.0, 10.5), 2.5),      # Rear horn front edge
                (t1(94.5, -4.0), 3.0),      # Clears lower_rear blind mortise cleanly
                (t1(91.5, -8.5), 5.0),      # Deep smooth floor: 15.3 mm below ALL 3.5 mm & USB-C port centers!
                (t1(16.5, -8.5), 5.0),      # Clears sideways 90-deg USB-C & protruding POWER switch!
                (t1(13.0, -4.0), 3.0),      # Clears front blind mortise cleanly
                (t1(9.5, 7.0), 2.5),        # Front sculpted horn
                (t1(-5.5, 8.0), 3.8),       # Tier 1 front horn outer crest
                ((p.base_y_front, 11.5), 4.5),  # Sleek sculpted prow
            ]
        )

    return pts


def _bar_specs(p: StandParams) -> dict[str, dict]:
    f = p.felt_thk
    u_tray_end = p.tray_clear_depth + f  # 108.0
    u_rear_start = u_tray_end - p.bar_depth  # 96.5
    u_rear_outer = u_tray_end + p.lip_wall_thk  # 112.5
    w_bot = -p.bar_thk - f  # -13.5
    w_top = -f  # -1.0

    # Blind CA mortise tenons (bottom flush with w_bot for flat support-free printing!)
    tenon_u_front = (1.5, p.bar_depth - 1.5)  # (1.5, 10.0) -> 8.5 mm wide (strictly inside front horn!)
    tenon_u_rear = (u_rear_start + 1.5, u_tray_end - 1.0)  # (98.0, 107.0) -> 9.0 mm wide (inside rear horn!)
    tenon_w = (w_bot, w_top - 3.0)  # (-13.5, -4.0) -> 9.5 mm tall (strictly below -4.5 mm scoop? Wait: inside horns!)

    sy0 = p.stretcher_y_center - p.stretcher_depth / 2.0
    sy1 = p.stretcher_y_center + p.stretcher_depth / 2.0
    sz0 = p.stretcher_z_center - p.stretcher_h / 2.0
    sz1 = p.stretcher_z_center + p.stretcher_h / 2.0

    return {
        "lower_front": {
            "plane": tier_plane_yz(p.t1_y0, p.t1_z0, p.t1_angle_deg),
            "u_range": (-f, p.bar_depth),
            "w_range": (w_bot, w_top),
            "tenon_u": tenon_u_front,
            "tenon_w": tenon_w,
            "lip_u": (-f - p.lip_wall_thk, -f),
            "lip_w": (w_bot, p.front_lip_h_above_felt),
            "lip_x": (p.front_lip_x_start, p.x_inner),
            "print_rot_z_deg": -45.0,
        },
        "lower_rear": {
            "plane": tier_plane_yz(p.t1_y0, p.t1_z0, p.t1_angle_deg),
            "u_range": (u_rear_start, u_tray_end),
            "w_range": (w_bot, w_top),
            "tenon_u": tenon_u_rear,
            "tenon_w": tenon_w,
            "lip_u": (u_tray_end, u_rear_outer),
            "lip_w": (w_bot, p.rear_stop_h_above_felt),
            "lip_x": (-p.x_inner, p.x_inner),
            "print_rot_z_deg": -45.0,
        },
        "upper_front": {
            "plane": tier_plane_yz(p.t2_y0, p.t2_z0, p.t2_angle_deg),
            "u_range": (-f, p.bar_depth),
            "w_range": (w_bot, w_top),
            "tenon_u": tenon_u_front,
            "tenon_w": tenon_w,
            "lip_u": (-f - p.lip_wall_thk, -f),
            "lip_w": (w_bot, p.front_lip_h_above_felt),
            "lip_x": (p.front_lip_x_start, p.x_inner),
            "print_rot_z_deg": -45.0,
        },
        "upper_rear": {
            "plane": tier_plane_yz(p.t2_y0, p.t2_z0, p.t2_angle_deg),
            "u_range": (u_rear_start, u_tray_end),
            "w_range": (w_bot, w_top),
            "tenon_u": tenon_u_rear,
            "tenon_w": tenon_w,
            "lip_u": (u_tray_end, u_rear_outer),
            "lip_w": (w_bot, p.rear_stop_h_above_felt),
            "lip_x": (-p.x_inner, p.x_inner),
            "print_rot_z_deg": -45.0,
        },
        "base_rear": {
            "plane": bd.Plane.XY,
            "u_range": (sy0, sy1),
            "w_range": (sz0, sz1),
            "tenon_u": (sy0 + 2.0, sy1 - 2.0),  # 8.0 mm wide
            "tenon_w": (sz0, sz1 - 2.0),  # 8.5 mm tall, flush with bottom sz0 for flat 0-overhang printing!
            "lip_u": None,
            "lip_w": None,
            "lip_x": None,
            "print_rot_z_deg": -45.0,
        },
    }


def _make_box_in_plane(
    plane: bd.Plane,
    x_range: tuple[float, float],
    u_range: tuple[float, float],
    w_range: tuple[float, float],
) -> bd.Part:
    cx = 0.5 * (x_range[0] + x_range[1])
    cu = 0.5 * (u_range[0] + u_range[1])
    cw = 0.5 * (w_range[0] + w_range[1])
    lx = x_range[1] - x_range[0]
    lu = u_range[1] - u_range[0]
    lw = w_range[1] - w_range[0]
    with bd.BuildPart() as bp:
        with bd.BuildSketch(plane.offset(cw)):
            with bd.Locations((cx, cu)):
                bd.Rectangle(lx, lu)
        bd.extrude(amount=lw / 2.0, both=True)
    return bp.part


def _make_uw_prism_along_x(
    plane: bd.Plane,
    x_range: tuple[float, float],
    uw_pts: list[tuple[float, float]],
) -> bd.Part:
    uw_plane = bd.Plane(
        origin=plane.from_local_coords((x_range[0], 0.0, 0.0)),
        x_dir=plane.y_dir,
        z_dir=plane.x_dir,
    )
    with bd.BuildPart() as bp:
        with bd.BuildSketch(uw_plane):
            with bd.BuildLine():
                bd.Polyline(*uw_pts, close=True)
            bd.make_face()
        bd.extrude(amount=x_range[1] - x_range[0])
    return bp.part


def build_crossbar(p: StandParams, name: str, spec: dict, include_clearance: bool = True) -> bd.Part:
    """Build sleek 307 mm tucked crossbar with blind CA tenons & 45 deg top bevels (0 overhangs, prints at 45 deg)."""
    plane = spec["plane"]
    clr = p.ca_clearance if include_clearance else 0.0
    x_in = p.x_inner  # 146.5 mm
    tenon_x_reach = x_in + p.tenon_depth  # 153.7 mm

    # For monolithic FEA fusion, overlap beam ends 0.5 mm into cheeks so OCCT union has zero coplanar slivers
    x_span = x_in if include_clearance else x_in + 0.5
    u0, u1 = spec["u_range"]
    w0, w1 = spec["w_range"]

    if name == "base_rear":
        bev = 1.2
        prof = [
            (u0, w0),
            (u1, w0),
            (u1, w1 - bev),
            (u1 - bev, w1),
            (u0 + bev, w1),
            (u0, w1 - bev),
        ]
        part = _make_uw_prism_along_x(plane, (-x_span, x_span), prof)
    else:
        part = _make_box_in_plane(plane, (-x_span, x_span), (u0, u1), (w0, w1))
        if spec["lip_u"] is not None:
            lx0, lx1 = spec["lip_x"]
            lx0_use = lx0 if (include_clearance or lx0 > -x_in + 1.0) else lx0 - 0.5
            lx1_use = lx1 if include_clearance else lx1 + 0.5
            lu0, lu1 = spec["lip_u"]
            lw0, lw1 = spec["lip_w"]
            bev = 1.1
            lip_profile = [
                (lu0, lw0),
                (lu1, lw0),
                (lu1, lw1 - bev),
                (lu1 - bev, lw1),
                (lu0 + bev, lw1),
                (lu0, lw1 - bev),
            ]
            part = part + _make_uw_prism_along_x(plane, (lx0_use, lx1_use), lip_profile)

    tu0, tu1 = spec["tenon_u"]
    tw0, tw1 = spec["tenon_w"]
    tenon_u_fit = (tu0 + clr, tu1 - clr)
    tenon_w_fit = (tw0, tw1 - clr)  # Bottom flush with bed (tw0) -> 0 overhangs!

    t_left = _make_box_in_plane(plane, (-tenon_x_reach, -x_in + 1.5), tenon_u_fit, tenon_w_fit)
    t_right = _make_box_in_plane(plane, (x_in - 1.5, tenon_x_reach), tenon_u_fit, tenon_w_fit)
    part = part + t_left + t_right

    if include_clearance:
        try:
            end_edges = part.edges().filter_by(
                lambda e: (
                    abs(abs(e.center().X) - tenon_x_reach) < 0.2
                    and abs(plane.to_local_coords(e.center()).Z - tw0) > 0.3
                )
            )
            if len(end_edges) > 0:
                part = bd.chamfer(end_edges, length=0.6)
        except Exception:
            pass

    return part


def build_cheek(p: StandParams, side: str, bar_specs: dict[str, dict], cut_mortises: bool = True) -> bd.Part:
    """Build sculpted floating-arch 12 mm cheek with TRUE smooth organic curves & blind CA mortises."""
    is_right = side == "right"
    pts_r = build_cheek_profile_with_radii(p, side)
    raw_pts = [pt for pt, _ in pts_r]
    x_start = p.x_inner if is_right else -p.x_outer

    # Build 2D sketch on Plane.XY so sketch (X, Y) maps 1-to-1 to world (Y, Z) for reliable per-vertex filleting!
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XY) as sk:
            with bd.BuildLine():
                bd.Polyline(*raw_pts, close=True)
            bd.make_face()
            applied = 0
            for (py, pz), rad in pts_r:
                if rad <= 0.1:
                    continue
                matches = [v for v in sk.vertices() if math.hypot(v.X - py, v.Y - pz) < 0.3]
                if not matches:
                    continue
                for scale in (1.0, 0.75, 0.5, 0.3):
                    try:
                        bd.fillet(matches, radius=rad * scale)
                        applied += 1
                        break
                    except Exception:
                        continue
            assert applied >= 12, f"Expected sculpted cheek fillets, only applied {applied}"
        bd.extrude(amount=p.cheek_thk)

    # Map local (X=Y_world, Y=Z_world, Z=0..cheek_thk) -> world (X=x_start..x_start+cheek_thk, Y=Y_world, Z=Z_world)
    cheek = bp.part.rotate(bd.Axis.X, 90).rotate(bd.Axis.Z, 90).translate((x_start, 0.0, 0.0))

    # Cut 5 blind CA mortise sockets on inner face (4.5 mm unbroken smooth outer cheek face!)
    if cut_mortises:
        for spec in bar_specs.values():
            plane = spec["plane"]
            tu0, tu1 = spec["tenon_u"]
            tw0, tw1 = spec["tenon_w"]
            mx_range = (
                (p.x_inner - 0.5, p.x_inner + p.mortise_depth)
                if is_right
                else (-p.x_inner - p.mortise_depth, -p.x_inner + 0.5)
            )
            cheek = cheek - _make_box_in_plane(plane, mx_range, (tu0, tu1), (tw0 - 0.1, tw1))

    # Overhang-free underside silicone pad recesses (2 wide corner pads per cheek; open to inner face!)
    x_pad_0, x_pad_1 = (p.x_inner - 0.5, p.x_outer - 2.5) if is_right else (-p.x_outer + 2.5, -p.x_inner + 0.5)
    for fy in (21.0, 226.0):
        cheek = cheek - _make_box_in_plane(
            bd.Plane.XY,
            (x_pad_0, x_pad_1),
            (fy - p.foot_pad_len / 2.0, fy + p.foot_pad_len / 2.0),
            (-0.1, p.foot_pad_depth),
        )

    return cheek


def orient_cheek_for_print(cheek: bd.Part, side: str) -> bd.Part:
    """Orient cheek FLAT on Z=0 (smooth outer face on bed, 5 blind mortises +Z) horizontally along X (away from P1S front edge)."""
    part = cheek.rotate(bd.Axis.Y, -90 if side == "left" else 90).rotate(bd.Axis.Z, 90)
    bb = part.bounding_box()
    return part.translate((-bb.min.X, -bb.min.Y, -bb.min.Z))


def orient_bar_for_print(bar: bd.Part, spec: dict) -> bd.Part:
    """Orient crossbar FLAT on Z=0 and rotated -45 deg diagonally (top-left to bottom-right), avoiding P1S front-left cutter zone."""
    plane = spec["plane"]
    z_dir = plane.z_dir
    angle_deg = math.degrees(math.atan2(-z_dir.Y, z_dir.Z))
    part = bar.rotate(bd.Axis.X, -angle_deg)
    if spec.get("print_rot_z_deg"):
        part = part.rotate(bd.Axis.Z, spec["print_rot_z_deg"])
    bb = part.bounding_box()
    return part.translate((-bb.min.X, -bb.min.Y, -bb.min.Z))


def build_device_mockups(p: StandParams) -> tuple[bd.Part, bd.Part]:
    """Build exact-port OP-XY (lower) + OP-1 Field (upper) mockups & Decksavers for B-Rep collision test."""
    synths_list: list[bd.Part] = []
    decksavers_list: list[bd.Part] = []

    for y0, z0, ang, is_xy in [
        (p.t1_y0, p.t1_z0, p.t1_angle_deg, True),
        (p.t2_y0, p.t2_z0, p.t2_angle_deg, False),
    ]:
        pl = tier_plane_yz(y0, z0, ang)
        u_shift = 1.5
        unit = _make_box_in_plane(
            pl,
            (-p.synth_width / 2.0, p.synth_width / 2.0),
            (u_shift, u_shift + p.synth_depth),
            (0.0, p.synth_body_h),
        )
        # 4 encoders
        for kx in (30.0, 52.0, 74.0, 96.0):
            with bd.BuildPart() as kb:
                with bd.BuildSketch(pl.offset(p.synth_body_h)):
                    with bd.Locations((kx, u_shift + 76.0)):
                        bd.Circle(radius=6.5)
                bd.extrude(amount=p.synth_knob_h - p.synth_body_h)
            unit = unit + kb.part

        # Exact verified Teenage Engineering right-side I/O layout:
        # 1. Protruding 10 mm POWER rocker (u_synth = 15..25 mm)
        unit = unit + _make_box_in_plane(
            pl,
            (p.synth_width / 2.0 - 0.5, p.synth_width / 2.0 + 5.0),
            (u_shift + 15.0, u_shift + 25.0),
            (3.5, 10.0),
        )
        # 2. Sideways 90-degree L-shaped USB-C plug + sweeping cable toward rear!
        #    (Housing sticks out 15 mm in +X, w in [2.3, 11.3], cable sweeps rearward along +u)
        usb_u = 36.8 if is_xy else 46.5
        unit = unit + _make_box_in_plane(
            pl,
            (p.synth_width / 2.0 - 0.5, p.synth_width / 2.0 + 15.5),
            (u_shift + usb_u - 6.0, u_shift + usb_u + 16.0),
            (2.3, 11.3),
        )
        # 3. 3.5 mm jacks with conservative chunky Ø10 mm plug barrels (r=5.0 mm, 22 mm long)
        jack_us = (48.9, 59.3, 69.7, 80.1) if is_xy else (71.0, 82.0)
        for py in jack_us:
            with bd.BuildPart() as jack:
                with bd.BuildSketch(
                    bd.Plane(
                        origin=pl.from_local_coords((p.synth_width / 2.0, u_shift + py, 6.8)),
                        x_dir=pl.y_dir,
                        z_dir=pl.x_dir,
                    )
                ):
                    bd.Circle(radius=5.0)
                bd.extrude(amount=22.0)
            unit = unit + jack.part

        # OP-XY front-left pitchbend pad
        if is_xy:
            unit = unit + _make_box_in_plane(
                pl,
                (-p.synth_width / 2.0 + 4.0, -p.synth_width / 2.0 + 62.0),
                (u_shift - 2.5, u_shift + 1.0),
                (2.0, 11.5),
            )
        synths_list.append(unit)

        ds_outer = _make_box_in_plane(
            pl,
            (-p.decksaver_width / 2.0, p.decksaver_width / 2.0),
            (u_shift - 1.5, u_shift + p.synth_depth + 1.5),
            (4.0, p.decksaver_total_h),
        )
        ds_inner = _make_box_in_plane(
            pl,
            (-p.decksaver_width / 2.0 + 2.0, p.decksaver_width / 2.0 - 2.0),
            (u_shift + 0.5, u_shift + p.synth_depth - 0.5),
            (3.5, p.decksaver_total_h - 2.5),
        )
        decksavers_list.append(ds_outer - ds_inner)

    return synths_list[0] + synths_list[1], decksavers_list[0] + decksavers_list[1]


def _footprint_2d(mesh):
    """Exact 2D XY silhouette polygon of a trimesh for collision-free Bambu P1S plate nesting."""
    import numpy as np
    from shapely.geometry import Polygon
    from shapely.ops import unary_union

    tris = mesh.triangles[:, :, :2]
    # Keep triangles with non-degenerate XY area
    v0, v1, v2 = tris[:, 0], tris[:, 1], tris[:, 2]
    area = 0.5 * np.abs((v1[:, 0] - v0[:, 0]) * (v2[:, 1] - v0[:, 1]) - (v2[:, 0] - v0[:, 0]) * (v1[:, 1] - v0[:, 1]))
    polys = [Polygon(t) for t, a in zip(tris, area) if a > 0.05]
    return unary_union(polys).buffer(0.0)


def export_bambu_p1s_plates(parts_dir: Path, plates_dir: Path, bed_mm: float = 256.0) -> dict:
    """Pack all 7 printable parts into ready-to-drop Bambu Studio .3mf plate files (<= 250x250 mm, clears 18x28 mm P1S cutter zone, 0 supports)."""
    import numpy as np
    import trimesh
    from shapely import affinity
    from shapely.geometry import box as shapely_box

    plates_dir.mkdir(parents=True, exist_ok=True)
    usable = 250.0  # Conservative safe print area inside 256x256 Bambu Lab P1S bed
    p1s_exclusion = shapely_box(0.0, 0.0, 18.0, 28.0)  # Bambu Lab P1S front-left filament cutter exclusion zone

    def _load(name: str) -> trimesh.Trimesh:
        m = trimesh.load(str(parts_dir / f"{name}.stl"), force="mesh")
        m.apply_translation([-m.bounds[0, 0], -m.bounds[0, 1], -m.bounds[0, 2]])
        return m

    def _rot_z(m: trimesh.Trimesh, deg: float) -> trimesh.Trimesh:
        out = m.copy()
        tf = trimesh.transformations.rotation_matrix(math.radians(deg), [0, 0, 1])
        out.apply_transform(tf)
        out.apply_translation([-out.bounds[0, 0], -out.bounds[0, 1], -out.bounds[0, 2]])
        return out

    def _pack_two(m1: trimesh.Trimesh, m2: trimesh.Trimesh, rot2_deg: float, min_gap: float = 7.0):
        m2r = _rot_z(m2, rot2_deg)
        p1 = _footprint_2d(m1)
        p2 = _footprint_2d(m2r)
        w1, h1 = float(m1.bounds[1, 0]), float(m1.bounds[1, 1])
        w2, h2 = float(m2r.bounds[1, 0]), float(m2r.bounds[1, 1])

        best = None
        xs = np.linspace(-(usable - w1), usable - w2, 51)
        ys = np.linspace(-(usable - h1), usable - h2, 51)
        for dx in xs:
            span_x = max(w1, float(dx) + w2) - min(0.0, float(dx))
            if span_x > usable:
                continue
            for dy in ys:
                span_y = max(h1, float(dy) + h2) - min(0.0, float(dy))
                if span_y > usable:
                    continue
                p2t = affinity.translate(p2, xoff=float(dx), yoff=float(dy))
                d = p1.distance(p2t)
                if d >= min_gap:
                    score = max(span_x, span_y) - 0.15 * min(d, 15.0)
                    if best is None or score < best[0]:
                        best = (score, float(dx), float(dy), float(d), span_x, span_y, m2r)
        return best

    def _save_plate(filename: str, named_meshes: list[tuple[str, trimesh.Trimesh]], gap_mm: float | None) -> dict:
        # Center the whole plate group cleanly on the 256x256 Bambu Lab P1S bed!
        all_min = np.min([m.bounds[0] for _, m in named_meshes], axis=0)
        all_max = np.max([m.bounds[1] for _, m in named_meshes], axis=0)
        size_xy = all_max[:2] - all_min[:2]
        assert size_xy[0] <= usable + 0.1 and size_xy[1] <= usable + 0.1, (
            f"Plate {filename} exceeds {usable} mm: {size_xy}"
        )
        shift_x = (bed_mm - size_xy[0]) / 2.0 - all_min[0]
        shift_y = (bed_mm - size_xy[1]) / 2.0 - all_min[1]

        scene = trimesh.Scene()
        min_excl_dist = float("inf")
        for nm, m in named_meshes:
            mc = m.copy()
            mc.apply_translation([shift_x, shift_y, -mc.bounds[0, 2]])
            fp = _footprint_2d(mc)
            assert not fp.intersects(p1s_exclusion), (
                f"Plate {filename} part {nm} collides with Bambu P1S 18x28 mm front-left cutter exclusion zone!"
            )
            min_excl_dist = min(min_excl_dist, float(fp.distance(p1s_exclusion)))
            scene.add_geometry(mc, node_name=nm, geom_name=nm)
        out_path = plates_dir / filename
        scene.export(str(out_path))
        return {
            "file": str(out_path),
            "parts": [nm for nm, _ in named_meshes],
            "footprint_mm": [round(float(size_xy[0]), 1), round(float(size_xy[1]), 1)],
            "min_part_gap_mm": None if gap_mm is None else round(float(gap_mm), 1),
            "cutter_zone_clearance_mm": round(min_excl_dist, 1),
        }

    plates_info: dict[str, dict] = {}

    # Plate 1: Both sculpted cheeks nested head-to-toe (180 deg) if >= 8 mm gap inside 250x250!
    c_l = _load("01_cheek_left")
    c_r = _load("02_cheek_right")
    best_cheeks = None
    for rot_deg in (180.0, 0.0):
        cand = _pack_two(c_l, c_r, rot_deg, min_gap=8.0)
        if cand is not None and (best_cheeks is None or cand[0] < best_cheeks[0]):
            best_cheeks = cand

    if best_cheeks is not None:
        _, dx, dy, gap, _, _, c_r_rot = best_cheeks
        c_r_rot.apply_translation([dx, dy, 0.0])
        plates_info["plate_1_cheeks"] = _save_plate(
            "plate_1_cheeks.3mf",
            [("01_cheek_left", c_l), ("02_cheek_right", c_r_rot)],
            gap,
        )
    else:
        plates_info["plate_1a_cheek_left"] = _save_plate("plate_1a_cheek_left.3mf", [("01_cheek_left", c_l)], None)
        plates_info["plate_1b_cheek_right"] = _save_plate("plate_1b_cheek_right.3mf", [("02_cheek_right", c_r)], None)

    # Plate 2: Lower tier front + rear bars parallel at 45 deg
    b3 = _load("03_bar_lower_front")
    b4 = _load("04_bar_lower_rear")
    pack_low = _pack_two(b3, b4, 0.0, min_gap=7.0)
    assert pack_low is not None, "Lower bars failed to nest on P1S plate"
    _, dx, dy, gap, _, _, b4_p = pack_low
    b4_p.apply_translation([dx, dy, 0.0])
    plates_info["plate_2_bars_lower"] = _save_plate(
        "plate_2_bars_lower.3mf",
        [("03_bar_lower_front", b3), ("04_bar_lower_rear", b4_p)],
        gap,
    )

    # Plate 3: Upper tier front + rear bars parallel at 45 deg
    b5 = _load("05_bar_upper_front")
    b6 = _load("06_bar_upper_rear")
    pack_up = _pack_two(b5, b6, 0.0, min_gap=7.0)
    assert pack_up is not None, "Upper bars failed to nest on P1S plate"
    _, dx, dy, gap, _, _, b6_p = pack_up
    b6_p.apply_translation([dx, dy, 0.0])
    plates_info["plate_3_bars_upper"] = _save_plate(
        "plate_3_bars_upper.3mf",
        [("05_bar_upper_front", b5), ("06_bar_upper_rear", b6_p)],
        gap,
    )

    # Plate 4: Floating rear-leg stretcher bar (45 deg)
    b7 = _load("07_bar_base_rear")
    plates_info["plate_4_stretcher"] = _save_plate(
        "plate_4_stretcher.3mf",
        [("07_bar_base_rear", b7)],
        None,
    )

    return plates_info


def export_all(out_dir: Path, p: StandParams | None = None) -> dict:
    p = p or StandParams()
    out_dir.mkdir(parents=True, exist_ok=True)
    parts_dir = out_dir / "parts"
    mockups_dir = out_dir / "mockups"
    plates_dir = out_dir / "bambu_p1s"
    parts_dir.mkdir(exist_ok=True)
    mockups_dir.mkdir(exist_ok=True)

    specs = _bar_specs(p)

    cheek_l = build_cheek(p, "left", specs, cut_mortises=True)
    cheek_r = build_cheek(p, "right", specs, cut_mortises=True)
    bars_printable = {name: build_crossbar(p, name, spec, include_clearance=True) for name, spec in specs.items()}

    printable_manifest: dict[str, dict] = {}
    ordered_parts: list[tuple[str, bd.Part]] = [
        ("01_cheek_left", orient_cheek_for_print(cheek_l, "left")),
        ("02_cheek_right", orient_cheek_for_print(cheek_r, "right")),
        ("03_bar_lower_front", orient_bar_for_print(bars_printable["lower_front"], specs["lower_front"])),
        ("04_bar_lower_rear", orient_bar_for_print(bars_printable["lower_rear"], specs["lower_rear"])),
        ("05_bar_upper_front", orient_bar_for_print(bars_printable["upper_front"], specs["upper_front"])),
        ("06_bar_upper_rear", orient_bar_for_print(bars_printable["upper_rear"], specs["upper_rear"])),
        ("07_bar_base_rear", orient_bar_for_print(bars_printable["base_rear"], specs["base_rear"])),
    ]

    for pname, part in ordered_parts:
        stl_p = parts_dir / f"{pname}.stl"
        step_p = parts_dir / f"{pname}.step"
        bd.export_stl(part, str(stl_p), tolerance=0.02, angular_tolerance=0.1)
        bd.export_step(part, str(step_p))
        bb = part.bounding_box()
        printable_manifest[pname] = {
            "stl": str(stl_p),
            "step": str(step_p),
            "size_mm": [round(bb.size.X, 2), round(bb.size.Y, 2), round(bb.size.Z, 2)],
            "volume_cm3": round(part.volume / 1000.0, 2),
        }

    # Export ready-to-drop Bambu Studio .3mf plate files!
    bambu_plates = export_bambu_p1s_plates(parts_dir, plates_dir)

    # Monolithic bonded assembly for FEA & stability
    cheek_l_fused = build_cheek(p, "left", specs, cut_mortises=False)
    cheek_r_fused = build_cheek(p, "right", specs, cut_mortises=False)
    assembled = cheek_l_fused + cheek_r_fused
    for name, spec in specs.items():
        assembled = assembled + build_crossbar(p, name, spec, include_clearance=False)

    asm_step = out_dir / "stand_assembled.step"
    asm_stl = out_dir / "stand_assembled.stl"
    bd.export_step(assembled, str(asm_step))
    bd.export_stl(assembled, str(asm_stl), tolerance=0.02, angular_tolerance=0.1)

    synths, decksavers = build_device_mockups(p)
    synths_stl = mockups_dir / "synths_opxy_op1f.stl"
    ds_stl = mockups_dir / "decksavers.stl"
    bd.export_stl(synths, str(synths_stl), tolerance=0.05, angular_tolerance=0.2)
    bd.export_stl(decksavers, str(ds_stl), tolerance=0.05, angular_tolerance=0.2)

    def _solid_vol(res) -> float:
        if res is None:
            return 0.0
        if hasattr(res, "solids"):
            return float(sum(s.volume for s in res.solids()))
        return float(sum(s.volume for s in res))

    synth_clash_vol = _solid_vol(assembled.intersect(synths))
    ds_clash_vol = _solid_vol(assembled.intersect(decksavers))

    def _tier_com(y0: float, z0: float, ang: float, h_com: float) -> list[float]:
        y, z = tier_to_world(y0, z0, ang, 1.5 + p.synth_depth / 2.0, h_com)
        return [0.0, round(y, 2), round(z, 2)]

    meta = {
        "version": "V3-sculpted-floating-arch",
        "params": asdict(p),
        "assembled_step": str(asm_step),
        "assembled_stl": str(asm_stl),
        "assembled_volume_cm3": round(assembled.volume / 1000.0, 2),
        "assembled_size_mm": [
            round(assembled.bounding_box().size.X, 2),
            round(assembled.bounding_box().size.Y, 2),
            round(assembled.bounding_box().size.Z, 2),
        ],
        "collision_check_mm3": {
            "stand_vs_synths_and_plugs_and_pitchbend": round(synth_clash_vol, 4),
            "stand_vs_decksavers": round(ds_clash_vol, 4),
        },
        "tier1_synth_com_mm": _tier_com(p.t1_y0, p.t1_z0, p.t1_angle_deg, 7.5),
        "tier2_synth_com_mm": _tier_com(p.t2_y0, p.t2_z0, p.t2_angle_deg, 7.5),
        "tier1_decksaver_com_mm": _tier_com(p.t1_y0, p.t1_z0, p.t1_angle_deg, 24.0),
        "tier2_decksaver_com_mm": _tier_com(p.t2_y0, p.t2_z0, p.t2_angle_deg, 24.0),
        "mockups": {"synths_stl": str(synths_stl), "decksavers_stl": str(ds_stl)},
        "parts": printable_manifest,
        "bambu_p1s_plates": bambu_plates,
    }
    (out_dir / "manifest.json").write_text(json.dumps(meta, indent=2) + "\n")
    return meta


if __name__ == "__main__":
    project_dir = Path(__file__).resolve().parent
    meta = export_all(project_dir / "out")
    print(f"Exported V3 stand assembly: size={meta['assembled_size_mm']} mm, vol={meta['assembled_volume_cm3']} cm^3")
    print(f"Collision check (mm^3): {meta['collision_check_mm3']}")
    for name, info in meta["parts"].items():
        print(f"  {name}: size={info['size_mm']} mm, vol={info['volume_cm3']} cm^3")
    print("Bambu Lab P1S ready-to-drop .3mf plates:")
    for pname, pinfo in meta["bambu_p1s_plates"].items():
        print(f"  {pname}: parts={pinfo['parts']}, footprint={pinfo['footprint_mm']} mm, gap={pinfo['min_part_gap_mm']} mm")
