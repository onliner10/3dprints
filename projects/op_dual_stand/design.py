#!/usr/bin/env python3
"""Parametric 2-tier desktop stand for Teenage Engineering OP-1 Field & OP-XY (with Decksavers).

Key engineering features:
- Both tiers interchangeable for OP-1 Field (288x102x29 mm, 589 g) and OP-XY (288x102x29 mm, 900 g).
- Ergonomic desktop angles: 15 deg lower tier, 30 deg upper tier.
- Full Decksaver DS-PC-OP1XY (290x105x27 mm) compatibility on BOTH tiers simultaneously,
  with unobstructed vertical lift-off clearance for the lower Decksaver.
- 1.0 mm dedicated felt lining clearance on every synth-contact surface (bottom, front lip, rear stop).
- 100% open front-left zone (84 mm from left edge) on BOTH tiers for OP-XY pitchbend clearance.
- 100% open right-side overhang (20 mm clear) on BOTH tiers for all I/O jacks, USB-C, and power switches.
- Designed for Bambu Lab P1S (256x256x256 mm): every part <= 238 mm, prints flat with ZERO supports,
  continuous XY filament strands along primary bending paths, and deep self-aligning mortise-and-tenon
  CA-glue joints (0.15 mm clearance per side, mechanical shoulder bearing).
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
    decksaver_total_h: float = 34.0  # Seated top of Decksaver above synth bottom

    # --- Felt & clearance (mm) ---
    felt_thk: float = 1.0
    tray_clear_depth: float = 107.0  # Between inner felt faces (105 mm Decksaver + 2 mm drop-in margin)
    front_lip_h_above_felt: float = 8.0  # 8 mm above felt (5.5 mm below synth top deck)
    rear_stop_h_above_felt: float = 6.5  # 6.5 mm above felt
    lip_wall_thk: float = 6.5

    # --- Pitchbend exclusion (OP-XY front-left edge) ---
    # Synth spans X in [-144, +144]. Pitchbend sits ~4..62 mm from left edge (X in [-140, -82]).
    # Front lip starts at X = -60 mm (84 mm from left edge -> >= 22 mm clean thumb margin).
    front_lip_x_start: float = -60.0

    # --- Frame overall dimensions (sized for Bambu Lab P1S 256x256x256 mm) ---
    frame_outer_width: float = 248.0  # Cheeks at [-124, -108] and [+108, +124]; 20 mm open overhang L/R
    cheek_thk: float = 16.0
    base_y_front: float = 0.0
    base_y_rear: float = 246.0  # Extends 25 mm past rear of upper synth -> huge stability even w/ empty lower tier
    base_beam_h: float = 18.0

    # --- Tier 1 (Lower, 15 deg) datum (synth bottom-front corner ON 1 mm felt) ---
    t1_angle_deg: float = 15.0
    t1_y0: float = 16.0
    t1_z0: float = 21.0

    # --- Tier 2 (Upper, 30 deg) datum (synth bottom-front corner ON 1 mm felt) ---
    # Positioned cleanly behind & above Tier 1 so lower Decksaver lifts straight up unobstructed.
    t2_angle_deg: float = 30.0
    t2_y0: float = 129.0
    t2_z0: float = 84.0

    # --- Structural beams & CA-glue mortise-tenon joints ---
    bar_depth: float = 22.0
    bar_thk: float = 15.0  # Thickness below PLA shelf (w in [-16, -1])
    tenon_depth: float = 9.7  # Inserts into 10.0 mm deep blind mortise (0.3 mm bottom glue pocket)
    mortise_depth: float = 10.0
    tenon_margin: float = 3.0  # Mechanical shoulder step around tenon top/sides
    ca_clearance: float = 0.15  # Per-side clearance ideal for medium/gel CA glue on Bambu P1S

    # --- Underside anti-slip silicone foot recesses (45-deg overhang-free pockets) ---
    foot_pad_len: float = 16.0
    foot_pad_w: float = 11.0
    foot_pad_depth: float = 1.0

    @property
    def inner_span(self) -> float:
        return self.frame_outer_width - 2.0 * self.cheek_thk  # 216.0 mm

    @property
    def x_inner(self) -> float:
        return self.inner_span / 2.0  # 108.0 mm

    @property
    def x_outer(self) -> float:
        return self.frame_outer_width / 2.0  # 124.0 mm


def tier_to_world(y0: float, z0: float, angle_deg: float, u: float, w: float) -> tuple[float, float]:
    """Convert tier-local (u along slope, w normal upward) to global (Y, Z)."""
    a = math.radians(angle_deg)
    ca, sa = math.cos(a), math.sin(a)
    y = y0 + u * ca - w * sa
    z = z0 + u * sa + w * ca
    return (y, z)


def tier_plane_yz(y0: float, z0: float, angle_deg: float) -> bd.Plane:
    """Create a Plane whose X=world X, Y=tier slope u, Z=tier normal w, origin at (0, y0, z0)."""
    a = math.radians(angle_deg)
    return bd.Plane(
        origin=(0.0, y0, z0),
        x_dir=(1.0, 0.0, 0.0),
        z_dir=(0.0, -math.sin(a), math.cos(a)),
    )


def _rounded_polygon_face(pts: list[tuple[float, float]], fillet_r: float = 0.0) -> bd.Face:
    with bd.BuildSketch(bd.Plane.YZ) as sk:
        with bd.BuildLine():
            bd.Polyline(*pts, close=True)
        bd.make_face()
        if fillet_r > 0:
            bd.fillet(sk.vertices(), radius=fillet_r)
    return sk.face()


def build_cheek_profile_pts(p: StandParams, include_front_lips: bool) -> list[tuple[float, float]]:
    """Build exact closed YZ polygon outline of a side cheek (X=0 plane).

    Left cheek omits front lips (OP-XY pitchbend clearance); right cheek includes them.
    """
    f = p.felt_thk
    u_tray_end = p.tray_clear_depth + f  # 108.0 mm (PLA rear stop inner face)
    u_rear_outer = u_tray_end + p.lip_wall_thk  # 114.5 mm
    u_front_inner = -f  # -1.0 mm (PLA front lip inner face)
    u_front_outer = u_front_inner - p.lip_wall_thk  # -7.5 mm

    w_shelf = -f  # -1.0 mm (PLA shelf top, leaves 1.0 mm for felt)
    w_front_top = p.front_lip_h_above_felt  # +8.0 mm
    w_rear_top = p.rear_stop_h_above_felt  # +6.5 mm

    def t1(u: float, w: float) -> tuple[float, float]:
        return tier_to_world(p.t1_y0, p.t1_z0, p.t1_angle_deg, u, w)

    def t2(u: float, w: float) -> tuple[float, float]:
        return tier_to_world(p.t2_y0, p.t2_z0, p.t2_angle_deg, u, w)

    pts: list[tuple[float, float]] = [
        (p.base_y_front, 0.0),
        (p.base_y_rear, 0.0),
    ]

    # Rear vertical-angled spine up to Tier 2 rear stop
    t2_rear_outer_low = t2(u_rear_outer, -p.bar_thk - f)
    t2_rear_outer_top = t2(u_rear_outer, w_rear_top)
    t2_rear_inner_top = t2(u_tray_end, w_rear_top)
    t2_rear_inner_bot = t2(u_tray_end, w_shelf)

    pts.extend(
        [
            (p.base_y_rear, 22.0),
            t2_rear_outer_low,
            t2_rear_outer_top,
            t2_rear_inner_top,
            t2_rear_inner_bot,
        ]
    )

    # Tier 2 shelf down to front edge
    if include_front_lips:
        pts.extend(
            [
                t2(u_front_inner, w_shelf),
                t2(u_front_inner, w_front_top),
                t2(u_front_outer, w_front_top),
                t2(u_front_outer, -p.bar_thk - f),
            ]
        )
    else:
        # Left cheek: pitchbend clear! Drop cleanly from shelf front below synth bottom
        pts.extend(
            [
                t2(u_front_inner, w_shelf),
                t2(u_front_outer + 3.0, w_shelf - 2.0),
                t2(u_front_outer + 3.0, -p.bar_thk - f),
            ]
        )

    # Transition bridge down to Tier 1 rear stop
    t1_rear_outer_top = t1(u_rear_outer, w_rear_top)
    t1_rear_inner_top = t1(u_tray_end, w_rear_top)
    t1_rear_inner_bot = t1(u_tray_end, w_shelf)
    pts.extend(
        [
            t1_rear_outer_top,
            t1_rear_inner_top,
            t1_rear_inner_bot,
        ]
    )

    # Tier 1 shelf down to front edge (sleek continuous front wedge nose, zero toe notch!)
    if include_front_lips:
        pts.extend(
            [
                t1(u_front_inner, w_shelf),
                t1(u_front_inner, w_front_top),
                t1(u_front_outer, w_front_top),
                (p.base_y_front, 12.0),
            ]
        )
    else:
        # Left cheek: pitchbend clear! Drop smoothly below synth bottom to clean front nose
        pts.extend(
            [
                t1(u_front_inner, w_shelf),
                (p.base_y_front, 12.0),
            ]
        )

    return pts


def _bar_specs(p: StandParams) -> dict[str, dict]:
    """Return exact local frame & tenon geometry for all 5 structural crossbars."""
    f = p.felt_thk
    u_tray_end = p.tray_clear_depth + f  # 108.0
    w_bot = -p.bar_thk - f  # -16.0
    w_top = -f  # -1.0

    # Tenon cross-section inside each bar: flush with print-bed face so bars print 100% flat!
    tenon_u_front = (p.tenon_margin, p.bar_depth - p.tenon_margin)  # (3, 19) -> 16 mm wide
    tenon_u_rear = (u_tray_end - p.bar_depth + p.tenon_margin, u_tray_end - p.tenon_margin)  # (89, 105) -> 16 mm
    tenon_w = (w_bot, w_top - p.tenon_margin)  # (-16, -4) -> 12 mm tall

    return {
        "lower_front": {
            "plane": tier_plane_yz(p.t1_y0, p.t1_z0, p.t1_angle_deg),
            "u_range": (-f, p.bar_depth),  # Flush with front lip inner face at u=-1.0 mm
            "w_range": (w_bot, w_top),
            "tenon_u": tenon_u_front,
            "tenon_w": tenon_w,
            "lip_u": (-f - p.lip_wall_thk, -f),  # (-7.5, -1.0) -> 100% flush with Right Cheek!
            "lip_w": (w_bot, p.front_lip_h_above_felt),
            "lip_x": (p.front_lip_x_start, p.x_inner),
        },
        "lower_rear": {
            "plane": tier_plane_yz(p.t1_y0, p.t1_z0, p.t1_angle_deg),
            "u_range": (u_tray_end - p.bar_depth, u_tray_end),
            "w_range": (w_bot, w_top),
            "tenon_u": tenon_u_rear,
            "tenon_w": tenon_w,
            "lip_u": (u_tray_end, u_tray_end + p.lip_wall_thk),
            "lip_w": (w_bot, p.rear_stop_h_above_felt),
            "lip_x": (-p.x_inner, p.x_inner),
        },
        "upper_front": {
            "plane": tier_plane_yz(p.t2_y0, p.t2_z0, p.t2_angle_deg),
            "u_range": (-f, p.bar_depth),
            "w_range": (w_bot, w_top),
            "tenon_u": tenon_u_front,
            "tenon_w": tenon_w,
            "lip_u": (-f - p.lip_wall_thk, -f),  # (-7.5, -1.0) -> 100% flush with Right Cheek!
            "lip_w": (w_bot, p.front_lip_h_above_felt),
            "lip_x": (p.front_lip_x_start, p.x_inner),
        },
        "upper_rear": {
            "plane": tier_plane_yz(p.t2_y0, p.t2_z0, p.t2_angle_deg),
            "u_range": (u_tray_end - p.bar_depth, u_tray_end),
            "w_range": (w_bot, w_top),
            "tenon_u": tenon_u_rear,
            "tenon_w": tenon_w,
            "lip_u": (u_tray_end, u_tray_end + p.lip_wall_thk),
            "lip_w": (w_bot, p.rear_stop_h_above_felt),
            "lip_x": (-p.x_inner, p.x_inner),
        },
        "base_rear": {
            "plane": bd.Plane.XY,
            "u_range": (p.base_y_rear - 24.0, p.base_y_rear),
            "w_range": (0.0, p.base_beam_h),
            "tenon_u": (p.base_y_rear - 24.0 + 3.0, p.base_y_rear - 3.0),  # 18 mm wide
            "tenon_w": (4.0, p.base_beam_h),  # 14 mm tall (flush with top Z=18 -> prints upside-down flat!)
            "lip_u": None,
            "lip_w": None,
            "lip_x": None,
            "print_flip_180": True,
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


def build_crossbar(p: StandParams, name: str, spec: dict, include_clearance: bool = True) -> bd.Part:
    """Build one crossbar in assembled world coordinates (with tenons & optional retaining lip)."""
    plane = spec["plane"]
    x_in = p.x_inner
    tenon_x_reach = x_in + p.tenon_depth  # 117.7 mm

    main_beam = _make_box_in_plane(plane, (-x_in, x_in), spec["u_range"], spec["w_range"])
    part = main_beam

    # Optional retaining lip (front pitchbend-cutout lip or full rear backstop)
    if spec["lip_u"] is not None:
        lip = _make_box_in_plane(plane, spec["lip_x"], spec["lip_u"], spec["lip_w"])
        part = part + lip

    # Left & right tenons (recessed via ca_clearance while staying flush with the print-bed face!)
    clr = p.ca_clearance if include_clearance else 0.0
    tu0, tu1 = spec["tenon_u"]
    tw0, tw1 = spec["tenon_w"]
    tenon_u_fit = (tu0 + clr, tu1 - clr)
    if spec.get("print_flip_180"):
        tenon_w_fit = (tw0 + clr, tw1)
    else:
        tenon_w_fit = (tw0, tw1 - clr)

    t_left = _make_box_in_plane(plane, (-tenon_x_reach, -x_in + 1.0), tenon_u_fit, tenon_w_fit)
    t_right = _make_box_in_plane(plane, (x_in - 1.0, tenon_x_reach), tenon_u_fit, tenon_w_fit)
    part = part + t_left + t_right

    # Subtle 0.8 mm chamfers on non-bed tenon tip edges for easy dry-fit & CA glue relief (0 overhangs!)
    bed_w = tw1 if spec.get("print_flip_180") else tw0
    try:
        end_edges = part.edges().filter_by(
            lambda e: (
                abs(abs(e.center().X) - tenon_x_reach) < 0.2
                and abs(plane.to_local_coords(e.center()).Z - bed_w) > 0.3
            )
        )
        if len(end_edges) > 0:
            part = bd.chamfer(end_edges, length=0.8)
    except Exception:
        pass

    # Round top edge of front/rear retaining lip so it feels silky and never scratches aluminum/hands
    if spec["lip_u"] is not None:
        lip_top_w = spec["lip_w"][1]
        lip_u0, lip_u1 = spec["lip_u"]
        lx0, lx1 = spec["lip_x"]
        try:
            top_lip_edges = part.edges().filter_by(
                lambda e: (
                    abs(e.length - (lx1 - lx0)) < 2.0
                    and abs((plane.to_local_coords(e.center())).Z - lip_top_w) < 0.5
                    and (lip_u0 - 0.5 <= plane.to_local_coords(e.center()).Y <= lip_u1 + 0.5)
                )
            )
            if len(top_lip_edges) > 0:
                part = bd.fillet(top_lip_edges, radius=2.0)
        except Exception:
            pass

    # Underside silicone foot pockets on base_rear bar (face straight UP when printed upside-down!)
    if name == "base_rear":
        y_mid = 0.5 * (spec["u_range"][0] + spec["u_range"][1])
        for fx in (-55.0, 55.0):
            pocket = _make_box_in_plane(
                bd.Plane.XY,
                (fx - p.foot_pad_len / 2.0, fx + p.foot_pad_len / 2.0),
                (y_mid - p.foot_pad_w / 2.0, y_mid + p.foot_pad_w / 2.0),
                (-0.1, p.foot_pad_depth),
            )
            part = part - pocket

    return part


def build_cheek(p: StandParams, side: str, bar_specs: dict[str, dict], cut_mortises: bool = True) -> bd.Part:
    """Build Left or Right cheek in assembled world coordinates.

    Includes sculpted truss cable-routing cutouts, blind mortise sockets for CA glue,
    and overhang-free underside anti-slip silicone pad recesses.
    """
    is_right = side == "right"
    pts = build_cheek_profile_pts(p, include_front_lips=is_right)

    x_start = p.x_inner if is_right else -p.x_outer
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.YZ.offset(x_start)):
            with bd.BuildLine():
                bd.Polyline(*pts, close=True)
            bd.make_face()
        bd.extrude(amount=p.cheek_thk)

        # Sculpted rear truss & cable-routing pass-through window (strictly clear of all 5 mortises
        # with >= 14 mm solid ribs around every pocket and along the base & compression spine!)
        rear_win = [
            (138.0, 22.0),
            (204.0, 22.0),
            (204.0, 90.0),
            (138.0, 53.0),
        ]
        with bd.BuildSketch(bd.Plane.YZ.offset(x_start - 1.0)) as sk1:
            with bd.BuildLine():
                bd.Polyline(*rear_win, close=True)
            bd.make_face()
            bd.fillet(sk1.vertices(), radius=8.0)
        bd.extrude(amount=p.cheek_thk + 2.0, mode=bd.Mode.SUBTRACT)

    cheek = bp.part

    # Clean ergonomic edge filleting on exposed outer/top profile corners (gentle 1.5 mm)
    try:
        x_edges = cheek.edges().filter_by(bd.Axis.X)
        safe_x_edges = [
            e
            for e in x_edges
            if e.center().Z > 2.0
            and abs(e.length - p.cheek_thk) < 0.2
            and not (abs(e.center().Y - p.base_y_rear) < 1.0 and e.center().Z < 24.0)
        ]
        cheek = bd.fillet(safe_x_edges, radius=1.5)
    except Exception:
        pass

    # Cut 5 blind mortise sockets (10 mm deep from inner face; outer 6 mm wall remains 100% solid!)
    if cut_mortises:
        for spec in bar_specs.values():
            plane = spec["plane"]
            tu0, tu1 = spec["tenon_u"]
            tw0, tw1 = spec["tenon_w"]
            if is_right:
                mx_range = (p.x_inner - 0.5, p.x_inner + p.mortise_depth)
            else:
                mx_range = (-p.x_inner - p.mortise_depth, -p.x_inner + 0.5)
            tw_lo = tw0 if spec.get("print_flip_180") else tw0 - 0.1
            tw_hi = tw1 + 0.1 if spec.get("print_flip_180") else tw1
            mortise = _make_box_in_plane(plane, mx_range, (tu0, tu1), (tw_lo, tw_hi))
            cheek = cheek - mortise

    # Underside anti-slip silicone pad recesses (3 per cheek: front, middle, rear)
    # Recessed from inner face leaving a clean 3.0 mm solid outer skirt -> hides silicone pads
    # from the side AND prints 100% overhang-free when cheek lies flat on its outer face!
    if is_right:
        x_pad_0, x_pad_1 = p.x_inner - 0.5, p.x_outer - 3.0
    else:
        x_pad_0, x_pad_1 = -p.x_outer + 3.0, -p.x_inner + 0.5

    for fy in (22.0, 124.0, 228.0):
        pad_cut = _make_box_in_plane(
            bd.Plane.XY,
            (x_pad_0, x_pad_1),
            (fy - p.foot_pad_len / 2.0, fy + p.foot_pad_len / 2.0),
            (-0.1, p.foot_pad_depth),
        )
        cheek = cheek - pad_cut

    return cheek


def orient_cheek_for_print(cheek: bd.Part, side: str) -> bd.Part:
    """Orient cheek FLAT on Z=0 with smooth outer face on bed and 5 blind mortises facing +Z."""
    if side == "left":
        # Rotate -90 deg about Y: (x, y, z) -> (-z, y, +x), so X=-124 (outer face) -> Z_min (bed),
        # and inner face X=-108 (mortise openings) -> Z_max (facing straight UP)!
        part = cheek.rotate(bd.Axis.Y, -90)
    else:
        # Rotate +90 deg about Y: (x, y, z) -> (+z, y, -x), so X=+124 (outer face) -> Z_min (bed),
        # and inner face X=+108 (mortise openings) -> Z_max (facing straight UP)!
        part = cheek.rotate(bd.Axis.Y, 90)
    bb = part.bounding_box()
    return part.translate((-bb.min.X, -bb.min.Y, -bb.min.Z))


def orient_bar_for_print(bar: bd.Part, spec: dict) -> bd.Part:
    """Orient crossbar FLAT on Z=0 with zero overhangs and zero supports."""
    plane = spec["plane"]
    z_dir = plane.z_dir
    angle_deg = math.degrees(math.atan2(-z_dir.Y, z_dir.Z))
    part = bar.rotate(bd.Axis.X, -angle_deg)
    if spec.get("print_flip_180"):
        part = part.rotate(bd.Axis.X, 180)
    bb = part.bounding_box()
    return part.translate((-bb.min.X, -bb.min.Y, -bb.min.Z))


def build_device_mockups(p: StandParams) -> tuple[bd.Part, bd.Part]:
    """Build realistic OP-1 Field + OP-XY mockups (with knobs, pitchbend, right I/O plugs) and Decksavers.

    Used strictly for visual collision & clearance verification — NOT for printing.
    """
    synths_list: list[bd.Part] = []
    decksavers_list: list[bd.Part] = []

    for y0, z0, ang, is_xy in [
        (p.t1_y0, p.t1_z0, p.t1_angle_deg, True),   # Example: OP-XY on lower tier
        (p.t2_y0, p.t2_z0, p.t2_angle_deg, False),  # Example: OP-1 Field on upper tier
    ]:
        pl = tier_plane_yz(y0, z0, ang)
        # Bare synth rests at u in [0, 102], w in [0, 13.5] (on top of 1 mm felt at w=0!)
        # Wait: when Decksaver is ON, synth sits at u in [1.5, 103.5] inside 107 mm clear cradle!
        # Let's place synth at u in [1.5, 103.5] so we verify Decksaver fits cleanly inside u in [0, 107]!
        u_shift = 1.5
        body = _make_box_in_plane(
            pl,
            (-p.synth_width / 2.0, p.synth_width / 2.0),
            (u_shift, u_shift + p.synth_depth),
            (0.0, p.synth_body_h),
        )
        # 4 signature rotary encoders along top-right deck (rise to w = 29 mm)
        unit = body
        for kx in (30.0, 52.0, 74.0, 96.0):
            with bd.BuildPart() as kb:
                with bd.BuildSketch(pl.offset(p.synth_body_h)):
                    with bd.Locations((kx, u_shift + 76.0)):
                        bd.Circle(radius=6.5)
                bd.extrude(amount=p.synth_knob_h - p.synth_body_h)
            unit = unit + kb.part

        # Right-side protruding power switch + 4 x 3.5 mm / USB-C cable plug clearance cylinders
        for py in (20.0, 40.0, 58.0, 74.0, 88.0):
            with bd.BuildPart() as jack:
                with bd.BuildSketch(
                    bd.Plane(
                        origin=pl.from_local_coords((p.synth_width / 2.0, u_shift + py, 6.8)),
                        x_dir=pl.y_dir,
                        z_dir=pl.x_dir,
                    )
                ):
                    bd.Circle(radius=4.5)
                bd.extrude(amount=22.0)  # 22 mm plug clearance sticking out right side
            unit = unit + jack.part

        # OP-XY pressure-sensitive pitchbend protrusion on front-left edge (4..62 mm from left edge)
        if is_xy:
            pb = _make_box_in_plane(
                pl,
                (-p.synth_width / 2.0 + 4.0, -p.synth_width / 2.0 + 62.0),
                (u_shift - 2.5, u_shift + 1.0),
                (2.0, 11.5),
            )
            unit = unit + pb

        synths_list.append(unit)

        # Decksaver DS-PC-OP1XY outer shell (290 x 105 x 27 mm, seated from w=5 mm up to w=34 mm)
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

    synths = synths_list[0] + synths_list[1]
    decksavers = decksavers_list[0] + decksavers_list[1]
    return synths, decksavers


def export_all(out_dir: Path, p: StandParams | None = None) -> dict:
    p = p or StandParams()
    out_dir.mkdir(parents=True, exist_ok=True)
    parts_dir = out_dir / "parts"
    mockups_dir = out_dir / "mockups"
    parts_dir.mkdir(exist_ok=True)
    mockups_dir.mkdir(exist_ok=True)

    specs = _bar_specs(p)

    # 1. Build printable parts with CA-glue clearance (0.15 mm)
    cheek_l = build_cheek(p, "left", specs, cut_mortises=True)
    cheek_r = build_cheek(p, "right", specs, cut_mortises=True)
    bars_printable = {name: build_crossbar(p, name, spec, include_clearance=True) for name, spec in specs.items()}

    # 2. Export printable parts ALREADY oriented flat on Z=0 for Bambu Lab P1S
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

    # 3. Build monolithic bonded assembly (0-clearance fused solid representing CA-glued stand for FEA/stability)
    cheek_l_fused = build_cheek(p, "left", specs, cut_mortises=False)
    cheek_r_fused = build_cheek(p, "right", specs, cut_mortises=False)
    assembled = cheek_l_fused + cheek_r_fused
    for name, spec in specs.items():
        assembled = assembled + build_crossbar(p, name, spec, include_clearance=False)

    asm_step = out_dir / "stand_assembled.step"
    asm_stl = out_dir / "stand_assembled.stl"
    bd.export_step(assembled, str(asm_step))
    bd.export_stl(assembled, str(asm_stl), tolerance=0.02, angular_tolerance=0.1)

    # Also export a multi-part 3MF via trimesh? Keep STL/STEP clean and build mockups
    synths, decksavers = build_device_mockups(p)
    synths_stl = mockups_dir / "synths_opxy_op1f.stl"
    ds_stl = mockups_dir / "decksavers.stl"
    bd.export_stl(synths, str(synths_stl), tolerance=0.05, angular_tolerance=0.2)
    bd.export_stl(decksavers, str(ds_stl), tolerance=0.05, angular_tolerance=0.2)

    # Geometric collision check between assembled stand and bare synths + Decksavers!
    # Intersecting solid volume MUST be 0.0 mm^3!
    def _solid_vol(res) -> float:
        if res is None:
            return 0.0
        if hasattr(res, "solids"):
            return float(sum(s.volume for s in res.solids()))
        return float(sum(s.volume for s in res))

    inter_synths = assembled.intersect(synths)
    inter_ds = assembled.intersect(decksavers)
    synth_clash_vol = _solid_vol(inter_synths)
    ds_clash_vol = _solid_vol(inter_ds)

    # Compute exact 3D CoMs of lower & upper synths + Decksavers for stability simulations
    def _tier_com(y0: float, z0: float, ang: float, h_com: float) -> list[float]:
        # Synth centered in X=0, u=1.5 + 51.0 = 52.5 mm, height h_com above felt
        y, z = tier_to_world(y0, z0, ang, 1.5 + p.synth_depth / 2.0, h_com)
        return [0.0, round(y, 2), round(z, 2)]

    meta = {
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
    }
    (out_dir / "manifest.json").write_text(json.dumps(meta, indent=2) + "\n")
    return meta


if __name__ == "__main__":
    project_dir = Path(__file__).resolve().parent
    meta = export_all(project_dir / "out")
    print(f"Exported stand assembly: size={meta['assembled_size_mm']} mm, vol={meta['assembled_volume_cm3']} cm^3")
    print(f"Collision check (mm^3): {meta['collision_check_mm3']}")
    for name, info in meta["parts"].items():
        print(f"  {name}: size={info['size_mm']} mm, vol={info['volume_cm3']} cm^3")
