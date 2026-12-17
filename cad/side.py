"""Side-by-side dock: the Joro on the left, the Magic Trackpad on its right.

Both devices lie flat in plain pockets with their tops DROP (0.3 mm) below one sloped deck. The Joro stands on its
own rubber feet; the trackpad lies on a solid floor that lifts its glass level with the Joro's aluminium top (it is
much thinner than the Joro, so on a desk it sits ~5 mm lower). The deck slope is the Joro's own top slope on its
feet, so neither device is tilted much.

Both devices have their USB-C port and their switch on the back edge, so small windows in the back wall let a
charging cable plug straight in and a finger nail (or a pen tip) reach each switch. The top face shows nothing but
the two openings.

About 476 mm wide: wider than the bureau's MJF build volume (370 mm), so the dock is printed as TWO parts that slide
together on a printed dovetail rail under the divider (no screws, no glue). The seam runs along the trackpad
opening's left edge, so on top it only shows in the narrow strips in front of and behind the trackpad.

Coordinates: x left -> right, y front -> back, z up; the desk is z = 0.

usage: python side.py          # prints the layout summary
"""
import json, math, os
from functools import lru_cache
from build123d import (Align, Box, Kind, Plane, Polygon, Pos, Rectangle, RectangleRounded, Rot, chamfer, extrude,
                       offset)

HERE = os.path.dirname(os.path.abspath(__file__))
M = json.load(open(os.environ.get("DECK_MEASUREMENTS", os.path.join(HERE, "measurements.json")), encoding="utf-8"))
MEASURED = bool(M.get("confirmed"))
CAB = M["cables"]
_R = lambda d: d / (math.sqrt(2) - 1)         # corner radius from the corner-to-arc distance along the diagonal

# ====================================================================================== tunable
RIM = 3.0                   # rim beside / in front of the openings (the right rim grows if a switch window needs it)
BACK = 3.0                  # back wall behind the deeper opening
DIVIDER = 10.0              # deck strip between the two openings
KB_GAP = 0.8                # gap round the Joro's top outline
TP_CLR = 0.5                # gap round the trackpad's glass
DROP = 0.3                  # both device tops below the deck top
TP_RAISE = 0.0              # extra height of the trackpad glass over the Joro's top (+ = higher)
FLOOR = 1.6                 # solid under the Joro's feet
CORNER_R = 6.0              # outer corners (plan)
E_TOP, E_BOT, PC = 1.0, 0.8, 0.4      # chamfers: outer top edge, outer bottom edge, opening edges
PUSH_HOLE = (20.0, 50.0)    # finger slots through the bottom, one under each device
PLUG_CLR = 1.0              # beside a charging plug in its window (left / right)
PLUG_CLR_Z = 0.5            # above / below it (keeps the deck over the window thick enough)
SW_MARGIN = 2.5             # beyond a switch's travel, each side, in its window
SW_WIN_H = 8.0              # height of a switch-only window
DT_ROOT_H, DT_ANGLE, DT_DEPTH = 2.8, 40.0, 3.5   # half-dovetail rail: height at its root, flare of its top face
                            #   (deg), reach into the left part; its bottom is flat
DT_SKIN = 1.4               # solid under the groove
DT_FIT = 0.2                # clearance round the rail, per side
DT_STOP = 3.0               # the groove stops this far behind the front face (the right part slides in from behind)
SEAM = 0.1                  # half the gap between the two parts
BUILD, BUILD_MARGIN = (370.0, 276.0, 360.0), 5.0   # JLC3DP MJF PA12 build volume
for _k, _v in json.loads(os.environ.get("SIDE_PARAMS", "{}")).items():
    if _k not in globals() or not _k.isupper():
        raise KeyError(f"SIDE_PARAMS: unknown parameter {_k}")
    globals()[_k] = _v

# ====================================================================================== devices
KB_W, KB_D = M["K1_joro_width"], M["K2_joro_depth_bottom"]
KB_HB, KB_HF = M["K3_joro_back_height"], M["K4_joro_front_height"]
KB_R = _R(M["K5_joro_corner_d"])
KF = (M["K6_keys_inset_esc_side"], M["K7_keys_inset_other_side"], M["K8_keys_inset_front"], M["K9_keys_inset_back"])
KB_FEET = M["K14_joro_feet"]
KB_KNOB = M["K13_joro_back_protrusion"]
KB_PORT = (M["K16_joro_port_from_esc_side"], M["K17_joro_port_height"])
KB_SW = (M["K18_joro_switch_from_esc_side"], M["K19_joro_switch_width"] or 6.0)
KB_TOTAL_H = M.get("K21_joro_total_height")
TP_W, TP_D = M["T1_tp_width"], M["T2_tp_depth_bottom"]
TP_HF, TP_HB = M["T3_tp_front_height"], M["T4_tp_back_height"]
TP_R = _R(M["T5_tp_corner_d"])
TP_BACK = M["T6_tp_back_protrusion"]
TP_PORT = (M["T9_tp_port_from_left"], M["T10_tp_port_height"])
TP_SW = (M.get("T12_tp_switch_from_left"), M.get("T13_tp_switch_height") or TP_PORT[1],
         M.get("T14_tp_switch_width") or 6.0)
PLUG_W, PLUG_T, PLUG_L = CAB["C1_kb_plug_width"], CAB["C2_kb_plug_thickness"], CAB["C11_kb_plug_length"]

# ---- the Joro on its feet: its bottom tilts back by phi; the deck slope is its top's slope
ka = math.atan((KB_HB - KB_HF) / KB_D)
_fr = [f for f in KB_FEET if f["y0"] < KB_D / 2]
_bk = [f for f in KB_FEET if f["y0"] >= KB_D / 2]
_mean = lambda v: sum(v) / len(v)
_yf, _hf = _mean([(f["y0"] + f["y1"]) / 2 for f in _fr]), _mean([f["h"] for f in _fr])
_yb, _hb = _mean([(f["y0"] + f["y1"]) / 2 for f in _bk]), _mean([f["h"] for f in _bk])
phi = math.atan((_hf - _hb) / (_yb - _yf))
theta = ka - phi
tan_th = math.tan(theta)
ta = math.atan((TP_HB - TP_HF) / TP_D)
pt = ta - theta                                   # the trackpad's remaining tilt (glass parallel to the deck)


def _local(u, v, a):
    """A device's local point (u along its bottom from the front, v up from the bottom) -> (dy, dz) once the device
    is tilted back by a."""
    return u * math.cos(a) + v * math.sin(a), -u * math.sin(a) + v * math.cos(a)


# ---- plan layout (x)
kb_x0 = RIM + KB_GAP
kb_x1 = kb_x0 + KB_W
kb_ox0, kb_ox1 = kb_x0 - KB_GAP, kb_x1 + KB_GAP
tp_ox0 = kb_ox1 + DIVIDER                         # the seam between the two parts runs along this line
tp_gx0 = tp_ox0 + TP_CLR
tp_gx1 = tp_gx0 + TP_W
tp_ox1 = tp_gx1 + TP_CLR
xs = tp_ox0

# ---- plan layout (y): both device fronts on one line
y_dev = RIM + max(KB_GAP, TP_CLR)
kb_y0 = y_dev - _local(0, KB_HF, phi)[0]          # the Joro's front-bottom edge
kb_tb = kb_y0 + _local(KB_D, KB_HB, phi)[0]       # its top-back edge: its rearmost point
tp_y0 = y_dev - _local(0, TP_HF, pt)[0]
tp_gy1 = tp_y0 + _local(TP_D, TP_HB, pt)[0]       # glass back edge
kb_open = (kb_ox0, y_dev - KB_GAP, kb_ox1, kb_tb + KB_GAP)
tp_open = (tp_ox0, y_dev - TP_CLR, tp_ox1, tp_gy1 + max(TP_CLR, TP_BACK + 0.5))
D = max(kb_open[3], tp_open[3]) + BACK

# ---- heights
kb_z0 = FLOOR + max(u * math.sin(phi) + f["h"] * math.cos(phi) for f in KB_FEET for u in (f["y0"], f["y1"]))
H_FRONT = kb_z0 + _local(0, KB_HF, phi)[1] + DROP - y_dev * tan_th


def top_z(y):
    return H_FRONT + y * tan_th


tp_z0 = top_z(y_dev) - DROP + TP_RAISE - _local(0, TP_HF, pt)[1]


def tp_bottom(y):
    """z of the trackpad's bottom (= its floor) at plan y."""
    return tp_z0 - (y - tp_y0) * math.tan(pt)


def kb_point(u, v):
    dy, dz = _local(u, v, phi)
    return kb_y0 + dy, kb_z0 + dz


def tp_point(u, v):
    dy, dz = _local(u, v, pt)
    return tp_y0 + dy, tp_z0 + dz


H_BACK = top_z(D)
H = H_BACK

# key caps: K21 (desk -> highest cap, feet included) is the reliable reading; the cap height follows from it
_u = KB_D - KF[3]
if KB_TOTAL_H:
    KEYCAP_H = (KB_TOTAL_H - (kb_point(_u, KB_HF + _u * math.tan(ka))[1] - FLOOR)) / math.cos(phi)
else:
    KEYCAP_H = M["K10_keycap_above_plate"]

# ---- back windows: the plug of a charging cable reaches each port, a finger nail each switch
kb_port_x = kb_x0 + KB_PORT[0]
kb_port_y, kb_port_z = kb_point(KB_D, KB_PORT[1] - _hb)
kb_sw_x = kb_x0 + KB_SW[0]
kb_sw_z = kb_port_z                                  # next to the port, same height (back-face photo)
tp_port_x = tp_gx0 + TP_PORT[0]
tp_port_y, tp_port_z = tp_point(TP_D, TP_PORT[1])
tp_sw_x = tp_gx0 + TP_SW[0] if TP_SW[0] is not None else None
tp_sw_z = tp_point(TP_D, TP_SW[1])[1]
_pw, _ph = PLUG_W / 2 + PLUG_CLR, PLUG_T / 2 + PLUG_CLR_Z
_sw = KB_SW[1] / 2 + SW_MARGIN
win_kb = (min(kb_port_x - _pw, kb_sw_x - _sw), max(kb_port_x + _pw, kb_sw_x + _sw), kb_port_z - _ph, kb_port_z + _ph)
windows = [("Joro port + WIRED/BT switch", win_kb, kb_tb)]
win_tp = (tp_port_x - _pw, tp_port_x + _pw, tp_port_z - _ph, tp_port_z + _ph)
if tp_sw_x is not None:
    _s = TP_SW[2] / 2 + SW_MARGIN
    win_ts = (tp_sw_x - _s, tp_sw_x + _s, tp_sw_z - SW_WIN_H / 2, tp_sw_z + SW_WIN_H / 2)
    if win_ts[0] <= win_tp[1] + 3.0:                 # close together: one window
        win_tp = (min(win_tp[0], win_ts[0]), max(win_tp[1], win_ts[1]), min(win_tp[2], win_ts[2]),
                  max(win_tp[3], win_ts[3]))
        windows.append(("trackpad port + power switch", win_tp, tp_gy1))
    else:
        windows += [("trackpad port", win_tp, tp_gy1), ("trackpad power switch", win_ts, tp_gy1)]
else:
    windows.append(("trackpad port", win_tp, tp_gy1))
W = max(tp_ox1 + RIM, max(w[1] for _, w, _ in windows) + 1.5 + CORNER_R)   # windows stay on the flat back face

# ---- push-out holes and the dovetail
push_holes = [(kb_x0 + 0.27 * KB_W, (kb_open[1] + kb_open[3]) / 2), ((tp_gx0 + tp_gx1) / 2, (tp_open[1] + tp_open[3]) / 2)]
dt_zb = DT_SKIN + DT_FIT                              # rail bottom
DT_TIP_H = DT_ROOT_H + DT_DEPTH * math.tan(math.radians(DT_ANGLE))


def summary():
    rows = [
        ("dock W x D", f"{W:.1f} x {D:.1f}  (two parts: left {xs - SEAM:.1f}, right {W - xs - SEAM:.1f} + rail {DT_DEPTH})"),
        ("deck height front / back", f"{H_FRONT:.2f} / {H_BACK:.2f}  (slope {math.degrees(theta):.2f} deg)"),
        ("Joro tilt on its feet / own wedge", f"{math.degrees(phi):.2f} / {math.degrees(ka):.2f} deg; floor {FLOOR}"),
        ("trackpad tilt / own wedge", f"{math.degrees(pt):.2f} / {math.degrees(ta):.2f} deg; floor under it "
                                      f"{tp_bottom(y_dev):.1f} (front) .. {tp_bottom(tp_gy1):.1f} (back)"),
        ("Joro opening x / y", f"{kb_open[0]:.1f}..{kb_open[2]:.1f} / {kb_open[1]:.1f}..{kb_open[3]:.1f}"),
        ("trackpad opening x / y", f"{tp_open[0]:.1f}..{tp_open[2]:.1f} / {tp_open[1]:.1f}..{tp_open[3]:.1f}"),
        ("divider", f"{DIVIDER}"),
        ("key caps above the deck", f"{KEYCAP_H - DROP:.2f}"),
        ("trackpad glass vs Joro top", f"{TP_RAISE:+.1f}"),
    ]
    rows += [(f"back window: {n}", f"x {w[0]:.1f}..{w[1]:.1f}, z {w[2]:.1f}..{w[3]:.1f}") for n, w, _ in windows]
    rows += [("dovetail rail", f"half dovetail: {DT_ROOT_H} tall at the seam, {DT_TIP_H:.1f} at its tip, reaches "
                               f"{DT_DEPTH}, bottom z {dt_zb:.1f}, top flared {DT_ANGLE:.0f} deg; fit {DT_FIT}, "
                               f"stop {DT_STOP} behind the front"),
             ("data", "measured" if MEASURED else "ESTIMATES (measurements.json not confirmed)")]
    return "\n".join(f"  {k:34s} {v}" for k, v in rows)


# ====================================================================================== geometry helpers
MIN = (Align.MIN, Align.MIN, Align.MIN)


def rrect(x0, y0, x1, y1, r):
    r = min(r, (x1 - x0) / 2 - 1e-3, (y1 - y0) / 2 - 1e-3)
    if r <= 0.01:
        return Pos((x0 + x1) / 2, (y0 + y1) / 2) * Rectangle(x1 - x0, y1 - y0)
    return Pos((x0 + x1) / 2, (y0 + y1) / 2) * RectangleRounded(x1 - x0, y1 - y0, r)


def prism(sk, z0, z1):
    return Pos(0, 0, z0) * extrude(sk, z1 - z0)


def box(x0, x1, y0, y1, z0, z1):
    return Pos(x0, y0, z0) * Box(x1 - x0, y1 - y0, z1 - z0, align=MIN)


def plane_cut(z_at, below=True, lo=-50.0, hi=80.0):
    """Half-space under (or over) the plane z = z_at(y), z_at linear in y."""
    y0, y1 = -60.0, D + 60.0
    if below:
        prof = Polygon((y0, lo), (y1, lo), (y1, z_at(y1)), (y0, z_at(y0)), align=None)
    else:
        prof = Polygon((y0, z_at(y0)), (y1, z_at(y1)), (y1, hi), (y0, hi), align=None)
    return Pos(-60, 0, 0) * extrude(Plane.YZ * prof, W + 120)


def back_window(x0, x1, z0, z1, y_to, r=2.0):
    """Rounded window through the back wall, from behind the back face forward to y_to."""
    return Pos(0, D + 1.0, 0) * extrude(Plane.XZ * rrect(x0, z0, x1, z1, r), D + 1.0 - y_to)


def top_face(body):
    ups = [f for f in body.faces() if f.geom_type.name == "PLANE" and f.normal_at().Z > 0.99 and f.area > 500.0]
    return max(ups, key=lambda f: f.center().Z)


def _wedge(w, d, h_front, h_back, r, tilt):
    side = Polygon((0, 0), (d, 0), (d, h_back), (0, h_front), align=None)
    body = extrude(Plane.YZ * side, w)                  # local (u, v) = (y, z), extruded +x
    foot = prism(rrect(0, 0, w, d, r), -5, max(h_front, h_back) + 1)
    return body & foot


def _place(shape, x, y, z, tilt):
    return Pos(x, y, z) * (Rot(-math.degrees(tilt), 0, 0) * shape)


# ====================================================================================== devices
@lru_cache(None)
def keyboard():
    k = _wedge(KB_W, KB_D, KB_HF, KB_HB, KB_R, 0.0)
    feet = [box(f["x0"], f["x1"], f["y0"], f["y1"], -f["h"], 0.01) for f in KB_FEET]
    k = k.fuse(*feet).clean()
    return _place(k, kb_x0, kb_y0, kb_z0, phi)


@lru_cache(None)
def keycaps():
    u0, u1 = KF[2], KB_D - KF[3]
    vt = lambda u: KB_HF + u * math.tan(ka)
    prof = Polygon((u0, vt(u0) - 0.5), (u1, vt(u1) - 0.5), (u1, vt(u1) + KEYCAP_H), (u0, vt(u0) + KEYCAP_H), align=None)
    caps = Pos(KF[0], 0, 0) * extrude(Plane.YZ * prof, KB_W - KF[0] - KF[1])
    return _place(caps, kb_x0, kb_y0, kb_z0, phi)


@lru_cache(None)
def trackpad():
    return _place(_wedge(TP_W, TP_D, TP_HF, TP_HB, TP_R, 0.0), tp_gx0, tp_y0, tp_z0, pt)


@lru_cache(None)
def plugs():
    """Envelopes of the two charging plugs, pushed into the ports through their windows."""
    kp = box(kb_port_x - PLUG_W / 2, kb_port_x + PLUG_W / 2, kb_port_y + 0.1, kb_port_y + PLUG_L,
             kb_port_z - PLUG_T / 2, kb_port_z + PLUG_T / 2)
    tp_ = box(tp_port_x - PLUG_W / 2, tp_port_x + PLUG_W / 2, tp_port_y + 0.1, tp_port_y + PLUG_L,
              tp_port_z - PLUG_T / 2, tp_port_z + PLUG_T / 2)
    return kp, tp_


@lru_cache(None)
def cables():
    """Plugs plus a short run of cable behind the dock (renders only)."""
    from build123d import Cylinder
    out = []
    for p, x, z in zip(plugs(), (kb_port_x, tp_port_x), (kb_port_z, tp_port_z)):
        y = p.bounding_box().max.Y
        out.append(p.fuse(Pos(x, y - 1.0, z) * Rot(-90, 0, 0) * Cylinder(2.0, 60.0, align=(Align.CENTER, Align.CENTER, Align.MIN))).clean())
    return out


# ====================================================================================== the dock
@lru_cache(None)
def dock():
    """The whole dock as one solid (before it is split in two)."""
    body = prism(rrect(0, 0, W, D, CORNER_R), 0, H + 5) & plane_cut(top_z)
    body = chamfer(top_face(body).outer_wire().edges(), E_TOP)
    # pockets: the Joro's straight down to its floor; the trackpad's down to the plane under its (tilted) bottom
    kb_p = prism(rrect(*kb_open, KB_R + KB_GAP), FLOOR - 0.02, H + 5)
    tp_p = prism(rrect(*tp_open, TP_R + TP_CLR), -1, H + 5) & plane_cut(lambda y: tp_bottom(y) - 0.02, below=False)
    body = body.cut(kb_p, tp_p).clean()
    body = chamfer([e for w in top_face(body).inner_wires() for e in w.edges()], PC)
    holes = [prism(rrect(x - PUSH_HOLE[0] / 2, y - PUSH_HOLE[1] / 2, x + PUSH_HOLE[0] / 2, y + PUSH_HOLE[1] / 2,
                         PUSH_HOLE[0] / 2), -1, H) for x, y in push_holes]
    wins = [back_window(*w, y_to=yb - 1.0) for _, w, yb in windows]
    body = body.cut(*holes, *wins).clean()
    bottom = [e for e in body.edges() if abs(e.center().Z) < 1e-6 and abs(e.bounding_box().max.Z) < 1e-6]
    outer = [e for e in bottom if e.center().X < 0.5 or e.center().X > W - 0.5 or e.center().Y < 0.5
             or e.center().Y > D - 0.5 or _on_corner(e)]
    return chamfer(outer, E_BOT)


def _on_corner(e):
    c = e.center()
    for cx, cy in ((CORNER_R, CORNER_R), (W - CORNER_R, CORNER_R), (CORNER_R, D - CORNER_R), (W - CORNER_R, D - CORNER_R)):
        if abs(math.hypot(c.X - cx, c.Y - cy) - CORNER_R) < 0.05 and e.geom_type.name == "CIRCLE":
            return True
    return False


def _dovetail(grow=0.0, y0=0.0, y1=None, root=0.0):
    """Half-dovetail rail in the x-z plane at the seam (flat bottom, top face flaring up toward its tip, which sits
    in the divider), extruded along y from y0 to y1. grow: clearance all round (the groove)."""
    y1 = D if y1 is None else y1
    xr, xt = xs + root, xs - DT_DEPTH
    prof = Polygon((xr, dt_zb + DT_ROOT_H), (xs, dt_zb + DT_ROOT_H), (xt, dt_zb + DT_TIP_H), (xt, dt_zb), (xr, dt_zb),
                   align=None)                       # counter-clockwise in (x, z): extrudes toward -y
    if grow:
        prof = offset(prof, grow, kind=Kind.INTERSECTION)
    return Pos(0, y1, 0) * extrude(Plane.XZ * prof, y1 - y0)


@lru_cache(None)
def left_part():
    """Keyboard part: everything left of the seam, with the groove (open at the back, closed at the front)."""
    part = dock() & box(-1, xs - SEAM, -1, D + 1, -1, H + 5)
    return part.cut(_dovetail(DT_FIT, DT_STOP, D + 1.0, root=1.0)).clean()


@lru_cache(None)
def right_part():
    """Trackpad part: everything right of the seam, with the rail."""
    part = dock() & box(xs + SEAM, W + 1, -1, D + 1, -1, H + 5)
    return part.fuse(_dovetail(0.0, DT_STOP + DT_FIT, D, root=SEAM + 0.6)).clean()


def parts():
    return left_part(), right_part()


if __name__ == "__main__":
    print(summary())
