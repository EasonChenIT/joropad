"""Deck geometry on a real B-rep kernel (build123d / OpenCascade).

top_case()  : service (one-piece): the whole dock - solid, two plain pockets, support rails, push-out holes,
              hidden charging-cable channels and one back window for both cables
              lid / fdm: panel + walls + palm isogrid + trackpad pocket + ribs + bosses
              (fdm: + socket cradles, screw holes; lid: + trackpad rails, pin holes, hook grooves, finger notch -
               the whole top case lifts off)
cover()     : None for the one-piece dock
              fdm: inset bottom plate with countersunk screws and socket keepers
              lid: full-footprint solid tray with keyboard rails, alignment pins, back hooks, snap clips
keyboard(), keycaps(), trackpad() : simplified device envelopes for interference checks and renders
cables()    : plug housings + cables (envelopes) in their notch, channels and window
All solids are in assembly coordinates (see params.py).
"""
import math
from functools import lru_cache
from build123d import (Align, Axis, Box, Circle, Cone, Cylinder, Kind, Plane, Polygon, Pos, Rectangle,
                       RectangleRounded, Rot, Sketch, Solid, Vector, chamfer, extrude, offset)
import params as P

MIN = (Align.MIN, Align.MIN, Align.MIN)


# ------------------------------------------------------------------ helpers
def rrect(x0, y0, x1, y1, r):
    r = min(r, (x1 - x0) / 2 - 1e-3, (y1 - y0) / 2 - 1e-3)
    if r <= 0.01:
        return Pos((x0 + x1) / 2, (y0 + y1) / 2) * Rectangle(x1 - x0, y1 - y0)
    return Pos((x0 + x1) / 2, (y0 + y1) / 2) * RectangleRounded(x1 - x0, y1 - y0, r)


def rect(x0, y0, x1, y1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2) * Rectangle(x1 - x0, y1 - y0)


def prism(sk, z0, z1):
    return Pos(0, 0, z0) * extrude(sk, z1 - z0)


def box(x0, x1, y0, y1, z0, z1):
    return Pos(x0, y0, z0) * Box(x1 - x0, y1 - y0, z1 - z0, align=MIN)


def fuse(base, parts):
    parts = [p for p in parts if p is not None]
    return base.fuse(*parts).clean() if parts else base


def cut(base, parts):
    parts = [p for p in parts if p is not None]
    return base.cut(*parts).clean() if parts else base


def under(c=0.0, zmin=-50.0):
    """Everything at or below the plane parallel to the deck top, offset c (vertical; c < 0 is below the top)."""
    y0, y1 = -60.0, P.D + 60.0
    prof = Polygon((y0, zmin), (y1, zmin), (y1, P.top_z(y1) + c), (y0, P.top_z(y0) + c), align=None)
    return Pos(-60, 0, 0) * extrude(Plane.YZ * prof, P.W + 120)


def above(c=0.0, zmax=80.0):
    """Everything at or above the plane parallel to the deck top, offset c."""
    y0, y1 = -60.0, P.D + 60.0
    prof = Polygon((y0, P.top_z(y0) + c), (y1, P.top_z(y1) + c), (y1, zmax), (y0, zmax), align=None)
    return Pos(-60, 0, 0) * extrude(Plane.YZ * prof, P.W + 120)


def below_plane(z_at, y0=-60.0, y1=None, zmin=-50.0):
    """Everything under the plane z = z_at(y) (z_at linear in y)."""
    y1 = P.D + 60.0 if y1 is None else y1
    prof = Polygon((y0, zmin), (y1, zmin), (y1, z_at(y1)), (y0, z_at(y0)), align=None)
    return Pos(-60, 0, 0) * extrude(Plane.YZ * prof, P.W + 120)


def capped(sk, z0, c):
    """Prism of sketch sk from z0 up to the plane offset c from the deck top."""
    return prism(sk, z0, P.H + c + 1.0) & under(c)


def top_face(body):
    """The deck's top face: the highest large planar face facing up (a pocket floor can be larger)."""
    ups = [f for f in body.faces() if f.geom_type.name == "PLANE" and f.normal_at().Z > 0.99 and f.area > 2000.0]
    return max(ups, key=lambda f: f.center().Z)


def lattice_lines(region_bbox, period, width, x_anchor):
    """Three families of parallel strips (60 deg apart) covering region_bbox = (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = region_bbox
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    half = math.hypot(x1 - x0, y1 - y0) / 2 + period
    strips = []
    for k in range(3):
        a = math.radians(60 * k)
        nx, ny = math.cos(a), math.sin(a)
        s_c = (cx - x_anchor) * nx + cy * ny
        n0, n1 = math.floor((s_c - half) / period), math.ceil((s_c + half) / period)
        for n in range(n0, n1 + 1):
            s = n * period
            # point on the line closest to the region centre
            d = s - s_c
            px, py = cx + d * nx, cy + d * ny
            strips.append(Pos(px, py) * Rot(0, 0, 60 * k) * Rectangle(width, 2 * half))
    return strips


def sk_union(faces):
    sk = faces[0]
    if len(faces) > 1:
        sk = sk.fuse(*faces[1:]).clean()
    return Sketch() + sk.faces()


# ------------------------------------------------------------------ devices
def _wedge(w, d, h_front, h_back, r, tilt):
    side = Polygon((0, 0), (d, 0), (d, h_back), (0, h_front), align=None)
    body = extrude(Plane.YZ * side, w)                     # Plane.YZ: local (u, v) = (y, z), extrude +x
    foot = prism(rrect(0, 0, w, d, r), -1, max(h_front, h_back) + 1)
    return Rot(-math.degrees(tilt), 0, 0) * (body & foot)


@lru_cache(None)
def keyboard():
    k = _wedge(P.KB_W, P.KB_D, P.KB_FRONT_H, P.KB_BACK_H, P.KB_R, P.pk)
    if P.KB_FEET:                                         # rubber pads under the body, square to its bottom
        feet = [box(f["x0"], f["x1"], f["y0"], f["y1"], -f["h"], 0.01) for f in P.KB_FEET]
        k = k.fuse(Rot(-math.degrees(P.pk), 0, 0) * feet[0].fuse(*feet[1:])).clean()
    return Pos(P.kb_x0 + P.KB_CLR, P.kb_fy, P.kb_z_fb) * k


@lru_cache(None)
def keycaps():
    """Key field as one block, KEYCAP_H tall, sitting on the top plate."""
    sk = rrect(P.kf_x0 + P.KEY_CLR, P.kf_y0 + P.KEY_CLR, P.kf_x1 - P.KEY_CLR, P.kf_y1 - P.KEY_CLR,
               max(P.KF_R - P.KEY_CLR, 0.3))
    return prism(sk, P.z_kb_top(0) - 1, P.H + P.KEYCAP_H) & above(-P.KB_SKIN) & under(-P.KB_SKIN + P.KEYCAP_H)


@lru_cache(None)
def trackpad():
    t = _wedge(P.TP_W, P.TP_D, P.TP_FRONT_H, P.TP_BACK_H, P.TP_R, P.pt)
    return Pos(P.tp_gx0, P.tp_fy, P.tp_z_fb) * t


# ------------------------------------------------------------------ outlines shared by both parts
def outline():
    return rrect(0, 0, P.W, P.D, P.CORNER_R)


def inner_outline(grow=0.0):
    return rrect(P.WALL - grow, P.WALL - grow, P.W - P.WALL + grow, P.D - P.WALL + grow, P.CORNER_R - P.WALL + grow)


def tp_off(o):
    """Trackpad glass outline offset by o."""
    return rrect(P.tp_gx0 - o, P.tp_gy0 - o, P.tp_gx1 + o, P.tp_gy1 + o, P.TP_R + o)


def kb_open():
    """One-piece: opening over the Joro. Its front edge is the divider wall (the Joro's datum)."""
    x0, y0, x1, y1 = P.kb_open_box
    return rrect(x0, y0, x1, y1, P.KB_R + P.KB_GAP)


def push_hole_sketches():
    w, l = P.PUSH_HOLE
    return [rrect(x - w / 2, y - l / 2, x + w / 2, y + l / 2, w / 2) for x, y in P.push_holes]


def bay():
    return rrect(P.kb_x0, P.kb_y0, P.W - P.WALL, P.kb_end, P.KB_R + min(P.KB_CLR, P.KB_CLR_F, P.KB_CLR_B))


def ring(e=0.0):
    """Trackpad pocket outline: glass outline offset by TP_RING = (left, right, front, back), grown by e."""
    L, R, F, B = P.TP_RING
    return rrect(P.tp_gx0 - L - e, P.tp_gy0 - F - e, P.tp_gx1 + R + e, P.tp_gy1 + B + e, P.TP_R + min(P.TP_RING) + e)


def socket_frame(s):
    """Socket body box (in the cradle) for socket dict s: x0..x1, y0..y1, z0..z1."""
    bw, bh, bl = P.sock_w, P.sock_h, P.SOCK_BODY[2]
    return (P.SOCK_WALL, P.SOCK_WALL + bl, s["y"] - bw / 2, s["y"] + bw / 2, s["z"] - bh / 2, s["z"] + bh / 2)


def socket_bodies():
    out = []
    for s in P.sockets:
        x0, x1, y0, y1, z0, z1 = socket_frame(s)
        sh_w, sh_h = (8.94, 3.26) if P.SOCK_ORIENT == "h" else (3.26, 8.94)
        shell = _stadium_x(s["y"], s["z"], sh_w, sh_h, 0.0, x0 + 0.01)       # receptacle shell (USB-C is a stadium)
        out.append(box(x0, x1, y0, y1, z0, z1).fuse(shell))
    return out


# ------------------------------------------------------------------ top case
CRUSH_R = 0.8


def crush_ribs():
    if P.CRUSH <= 0:
        return []
    z_hi = P.z_in_top(P.tp_gy0) - 0.3
    z_lo = P.z_tp_top(P.tp_gy0) - 0.9 * P.TP_FRONT_H * math.cos(P.pt)
    lead = 1.0
    z_mid = (z_lo + z_hi) / 2
    lean = (P.z_tp_top(P.tp_gy0) - z_mid) * math.tan(P.pt)   # tilted faces are shifted forward by this much
    cx = (P.tp_gx0 + P.tp_gx1) / 2
    pts = []  # (x, y) of rib axis
    for y in (P.tp_gy0 + 25, P.tp_gy1 - 25):
        pts.append((P.tp_gx0 + P.CRUSH - CRUSH_R, y))
        pts.append((P.tp_gx1 - P.CRUSH + CRUSH_R, y))
    for x in (cx - 45, cx + 45):
        pts.append((x, P.tp_gy0 - lean + P.CRUSH - CRUSH_R))
    for x in (cx - 45, P.tp_gx1 - 20):
        pts.append((x, P.tp_gy1 - lean - P.CRUSH + CRUSH_R))
    ribs = []
    for x, y in pts:
        cyl = Pos(x, y, z_lo + lead) * Cylinder(CRUSH_R, z_hi - z_lo - lead, align=(Align.CENTER, Align.CENTER, Align.MIN))
        cone = Pos(x, y, z_lo) * Cone(0.05, CRUSH_R, lead, align=(Align.CENTER, Align.CENTER, Align.MIN))
        ribs.append(cyl.fuse(cone))
    return ribs


def palm_isogrid():
    zone = rect(P.WALL - 0.2, P.WALL - 0.2, P.W - P.WALL + 0.2, P.cf - P.RING_T + 0.2) - ring(P.RING_T - 0.2)
    bb = (P.WALL, P.WALL, P.W - P.WALL, P.cf)
    strips = lattice_lines(bb, P.P_TOP, P.RIB, P.W / 2)
    g = sk_union(strips)
    return g & zone


def structure_sketch():
    """All full-height internal walls as one 2D sketch (extruded from the cover to the panel)."""
    sk = [palm_isogrid()]
    sk.append(ring(P.RING_T))                                                        # pocket wall (solid; cavity cut later)
    sk.append(rect(P.tp_gx0 - P.TP_RING[0] - P.RING_T, P.WALL - 0.2, P.tp_gx1 + P.TP_RING[1] + P.RING_T, P.tp_gy0))   # merge with front wall
    sk.append(rect(P.WALL - 0.2, P.cf - P.RING_T, P.W - P.WALL + 0.2, P.cf))         # channel front wall
    sk.append(rect(P.WALL - 0.2, P.ys - P.SEAM_RIB / 2, P.W - P.WALL + 0.2, P.ys + P.SEAM_RIB / 2))   # seam rib
    if P.BACK_WALL > 0:
        sk.append(rect(P.WALL - 0.2, P.kb_end, P.W - P.WALL + 0.2, P.bw1))           # keyboard back wall
    for bx, by in P.bosses:
        sk.append(Pos(bx, by) * Circle(P.MAG_BOSS_R if (bx, by) in P.MAG_POS else P.BOSS_R))
    s = sk_union(sk)
    if P.PORTS:
        sw = P.PLUG_W / 2 + 4.0                                                        # plug head + room to turn
        slots = [rect(P.tp_port - sw, P.cf - P.RING_T - 0.5, P.tp_port + sw, P.cf + 0.5),      # trackpad plug
                 rect(P.kb_port - sw, P.kb_end - 0.5, P.kb_port + sw, P.bw1 + 0.5)]            # keyboard plug
        for sl in slots:
            s = s - sl
    return s & inner_outline(0.6)


def socket_cradles():
    """Wall slot + wall pocket (cuts) and cheeks + ceiling (adds) for every socket."""
    adds, cuts = [], []
    bl = P.SOCK_BODY[2]
    c = P.SOCK_CLR
    x_stop = P.SOCK_WALL + bl + c + 2.0 + 0.3            # room for the keeper fin that comes with the cover
    for s in P.sockets:
        x0, x1, y0, y1, z0, z1 = socket_frame(s)
        cuts.append(_slot(s))
        cuts.append(box(P.SOCK_WALL, P.WALL + 0.5, y0 - c, y1 + c, z0 - c, z1 + c))
        t = 1.6
        zc = P.z_in_top(y1 + c + t) + 0.05
        adds.append(box(P.WALL - 0.2, x_stop, y0 - c - t, y0 - c, P.COVER_T, zc) & under(-P.SKIN + 0.05))   # cheek
        adds.append(box(P.WALL - 0.2, x_stop, y1 + c, y1 + c + t, P.COVER_T, zc) & under(-P.SKIN + 0.05))   # cheek
        adds.append(box(P.WALL - 0.2, x_stop, y0 - c - t, y1 + c + t, z1 + c, z1 + c + 1.2))         # ceiling
    return adds, cuts


def _stadium_x(yc, zc, w, h, x0, x1):
    """Stadium prism along x: extent w along y and h along z, fully rounded ends."""
    r = min(w, h) / 2
    cyl = lambda dy, dz: Pos(x0, yc + dy, zc + dz) * Rot(0, 90, 0) * Cylinder(
        r, x1 - x0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    if w >= h:
        core = box(x0, x1, yc - (w / 2 - r), yc + (w / 2 - r), zc - r, zc + r)
        return core.fuse(cyl(-(w / 2 - r), 0), cyl(w / 2 - r, 0))
    core = box(x0, x1, yc - r, yc + r, zc - (h / 2 - r), zc + (h / 2 - r))
    return core.fuse(cyl(0, -(h / 2 - r)), cyl(0, h / 2 - r))


def _slot(s):
    """Stadium hole through the left wall."""
    return _stadium_x(s["y"], s["z"], P.slot_w, P.slot_h, -2.0, P.WALL + 1.0)


def open_bottom():
    """One-piece: the region left open underneath - palm rests and the divider, between the ribs."""
    front = rect(P.WALL - 0.2, P.WALL - 0.2, P.W - P.WALL + 0.2, P.kb_y0 - P.SEAM_RIB) & inner_outline()
    return Sketch() + (front - structure_sketch()).faces()


def kb_cable_cuts():
    """ONE window through the back wall for both cables (DEVICES_FLAT: rounded, the Joro's plug in its upper half
    and the trackpad cable's groove in its lower half), plus that groove in the Joro's floor."""
    x0, x1, z0, z1 = P.kb_window
    if not P.DEVICES_FLAT:
        return [box(x0, x1, P.kb_tb - 1.0, P.D + 1.0, z0, z1)]
    y0 = P.bay_back - 1.0 if P.HAS_SPLITTER else P.kb_tb - 1.0
    win = Pos(0, P.D + 1.0, 0) * extrude(Plane.XZ * rrect(x0, z0, x1, z1, 3.0), P.D + 1.0 - y0)   # toward -y
    w, zb, zt = P.groove_w, P.GROOVE_BASE, P.KB_FLOOR + 0.01
    if P.HAS_TP_SOCKET:
        return [win] + socket_cuts()
    if P.TP_STRAIGHT:          # wide turns only: no sharp bend anywhere along the cable
        out = [win, prism(groove_strip(tp_groove_path(), P.GROOVE_TURN_R, w), zb, zt)]
        if P.HAS_SPLITTER:     # the bay behind the Joro, up to the lid's underside
            bx0, bx1, by0, by1 = P.bay_box
            out.append(capped(rect(bx0, by0, bx1, by1), P.GROOVE_BASE, -P.LID_T))
        return out
    lx, ex, yt = P.lane_x, P.tp_exit_x, P.lane_turn_y
    groove = [box(lx - w / 2, lx + w / 2, P.groove[0], yt + w / 2, zb, zt),                   # straight back
              box(min(lx, ex) - w / 2, max(lx, ex) + w / 2, yt - w / 2, yt + w / 2, zb, zt),  # across
              box(ex - w / 2, ex + w / 2, yt - w / 2, P.D + 1.0, zb, zt)]                     # out under the plug
    return [win] + groove


def _corner_cut(x, y, r, sx, sy):
    """The bit outside a quarter circle of radius r in the corner (x, y); sx / sy: +1 if the corner is at the
    max side in x / y."""
    cx, cy = x - sx * r, y - sy * r
    sq = rect(min(x, cx), min(y, cy), max(x, cx), max(y, cy))
    return sq - Pos(cx, cy) * Circle(r)


def tray_sketch():
    """Spare-cable tray under the Joro: a rectangle, its back-left and front-right corners rounded like the
    serpentine's U-turns (the other two corners carry the straight runs from the tunnel and into the socket)."""
    x0, x1, y0, y1 = P.tray
    rc = P.tray_r + P.groove_w / 2
    return rect(x0, y0, x1, y1) - _corner_cut(x0, y1, rc, -1, 1) - _corner_cut(x1, y0, rc, 1, -1)


def socket_cuts():
    """The extension's socket pocket (open toward the Joro pocket, under the back wall at its rear end), the window
    in the lip in front of its face, the spare-cable tray, the slot from the tray to the socket and a bay at the
    tunnel's mouth (the plug end of the cable goes in there and is pushed forward into the trackpad)."""
    w, zb, zt = P.groove_w, P.GROOVE_BASE, P.KB_FLOOR + 0.01
    x0, x1, y0, y1, z0, z1 = P.sock_box
    pocket = box(x0, x1, y0, y1, z0, max(z1, zt))
    wx0, wx1, wz0, wz1 = P.sock_window
    lip_win = Pos(0, P.D + 1.0, 0) * extrude(Plane.XZ * rrect(wx0, wz0, wx1, wz1, 1.5), P.D + 1.0 - (y1 - 0.5))
    tray = prism(tray_sketch(), zb, zt)
    slot = box(P.sock_x - w / 2, P.sock_x + w / 2, P.tray[3] - 1.0, y0 + 0.5, zb, zt)
    tx0, tx1 = P.tp_drop
    mouth = box(tx0, tx1, P.groove[1] - 1.0, P.kb_y0 + P.CAB["C4_tp_plug_depth"] + 8.0, zb, zt)
    return [pocket, lip_win, tray, slot, mouth]


def switch_notches():
    """Finger notches, open on top with rounded back corners: in the divider behind the trackpad's power switch,
    and in the strip behind the Joro at its WIRED / BT switch."""
    out = []
    for n in (P.tp_sw_notch, P.kb_sw_notch):
        if n is not None:
            x0, x1, y0, y1, zb = n
            out.append(prism(rrect(x0, y0 - 3.0, x1, y1, min(3.0, (y1 - y0) / 2)), zb, P.H + 1.0))
    return out


def groove_strip(path, R, w):
    """2D strip of width w along an axis-aligned polyline with 90-degree turns rounded to radius R."""
    pts = [Vector(*q) for q in path]
    faces, starts = [], [pts[0]]
    for i in range(1, len(pts) - 1):
        a, b, c = pts[i - 1], pts[i], pts[i + 1]
        u, v = (b - a).normalized(), (c - b).normalized()
        p0, p1 = b - u * R, b + v * R                     # the turn starts / ends here
        ctr = p0 + v * R
        ring = Pos(ctr.X, ctr.Y) * (Circle(R + w / 2) - Circle(R - w / 2))
        box_ = rect(min(b.X, ctr.X) - w, min(b.Y, ctr.Y) - w, max(b.X, ctr.X) + w, max(b.Y, ctr.Y) + w)
        quad = rect(min(b.X, ctr.X), min(b.Y, ctr.Y), max(b.X, ctr.X), max(b.Y, ctr.Y))
        faces.append(ring & (box_ & _grow_quad(quad, b, ctr, w)))
        faces.append(_seg(starts[-1], p0, w))
        starts.append(p1)
    faces.append(_seg(starts[-1], pts[-1], w))
    return Sketch() + [f for f in faces if f is not None]


def _seg(a, b, w):
    if (b - a).length < 1e-6:
        return None
    return rect(min(a.X, b.X) - (w / 2 if a.X == b.X else 0), min(a.Y, b.Y) - (w / 2 if a.Y == b.Y else 0),
                max(a.X, b.X) + (w / 2 if a.X == b.X else 0), max(a.Y, b.Y) + (w / 2 if a.Y == b.Y else 0))


def _grow_quad(quad, corner, ctr, w):
    """The quarter between the turn's centre and its corner, grown by w on the corner's two outer sides."""
    x0, x1 = sorted((corner.X, ctr.X))
    y0, y1 = sorted((corner.Y, ctr.Y))
    x0, x1 = (x0 - w, x1) if corner.X < ctr.X else (x0, x1 + w)
    y0, y1 = (y0 - w, y1) if corner.Y < ctr.Y else (y0, y1 + w)
    return rect(x0, y0, x1, y1)


def slot_recess():
    """Shallow recess round the trackpad plug slot: the cover plate rests on its ledge, flush with the deck."""
    x0, x1, y0, y1 = P.cover_box
    return prism(rect(x0, y0 - 1.0, x1, y1), -1, P.H + 1) & above(-P.cover_t)


@lru_cache(None)
def slot_cover():
    """The second printed part: a plate that hides the trackpad plug, top face flush with (and sloped like) the
    deck. Two small bumps on its long edges hold it by friction; a nail notch in the dock's recess lifts it."""
    if not P.HAS_SLOT_COVER:
        return None
    return _lid(P.cover_box, P.cover_t)


def tp_groove_path():
    """Centre line of the trackpad cable's groove in the Joro's floor (straight route)."""
    yt = P.lane_turn_y
    y_end = P.kb_tb + 2.0 if P.HAS_SPLITTER else P.D + 1.0      # splitter: the groove ends in the bay
    return [(P.lane_x, P.groove[1] - 2.0), (P.lane_x, yt), (P.tp_exit_x, yt), (P.tp_exit_x, y_end)]


def _lid(box_, t, bumps_on=("x0", "x1")):
    """Flush plate for a recess box (x0, x1, y0, y1): top follows the deck, friction bumps on the given edges."""
    x0, x1, y0, y1 = box_
    g = P.COVER_FIT
    plate = prism(rect(x0 + g, y0 + g, x1 - g, y1 - g), -1, P.H + 1) & above(-t) & under(0.0)
    ym, xm = (y0 + y1) / 2, (x0 + x1) / 2
    bumps = []
    for e in bumps_on:
        if e in ("x0", "x1"):
            x = x0 + g + 0.2 if e == "x0" else x1 - g - 0.2
            bumps.append(Pos(x, ym, P.top_z(ym) - t / 2) * Rot(90, 0, 0) * Cylinder(0.5, 5.0))
        else:
            y = y1 - g - 0.2
            bumps.append(Pos(xm, y, P.top_z(y) - t / 2) * Rot(0, 90, 0) * Cylinder(0.5, 5.0))
    return plate.fuse(*bumps).clean()


@lru_cache(None)
def bay_lid():
    """Third printed part (splitter): the lid over the cable bay behind the Joro, flush with the deck."""
    if not P.HAS_SPLITTER:
        return None
    return _lid(P.lid_box, P.LID_T, ("x0", "x1", "y1"))


def tp_cable_cuts():
    """Trackpad: open-top notch behind the glass for the plug; next to it a channel under the divider skin (closed
    on top, open toward the Joro pocket) where the cable drops to the floor and passes under the Joro's front."""
    x0, x1, y0, y1, zb = P.tp_notch
    notch = box(x0, x1, y0, y1, zb, P.groove_hi if P.HAS_SLOT_ROOF else P.H + 1.0)   # roof: same top as the tunnel
    if P.TP_STRAIGHT:          # plug slot open on top, then a plug-sized tunnel under the divider down to the groove
        tunnel = box(x0, x1, P.groove[0], P.groove[1], P.GROOVE_BASE, P.groove_hi)
        return [notch, tunnel]
    d0, d1 = P.tp_drop
    drop = box(d0, d1, P.groove[0], P.kb_y0 + 0.5, P.GROOVE_BASE if P.DEVICES_FLAT else P.COVER_T, P.groove_hi)
    return [notch, drop]


def tp_floor():
    """DEVICES_FLAT: the trackpad's pocket floor, a plane right under its (slightly tilted) bottom."""
    return prism(tp_off(P.TP_CLR + 0.5), P.COVER_T - 0.2, P.H) & below_plane(lambda y: P.tp_bottom(y) - 0.02)


CABLE_LEN = {}                # centre-line lengths of the modelled cable runs (mm), filled by _cables()


def _plen(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def _rod(pts, r):
    """Round cable through the points (cylinders joined by spheres)."""
    out = []
    for a, b in zip(pts, pts[1:]):
        a, b = Vector(*a), Vector(*b)
        out.append(Solid.make_cylinder(r, (b - a).length, Plane(origin=a, z_dir=b - a)))
    out += [Pos(*q) * Solid.make_sphere(r) for q in pts[1:-1]]
    return out[0].fuse(*out[1:]).clean() if len(out) > 1 else out[0]


@lru_cache(None)
def _cables():
    """Envelopes: Joro plug + cable straight back; trackpad side-angle plug + cable through the hidden channels,
    out of the same back window."""
    if not P.CABLES:
        return ()
    C = P.CAB
    e = 0.05
    # each plug sits square to its device's back face, which leans back by the device's tilt (pk / pt)
    tilt = lambda sh, y, z, a: sh.rotate(Axis((0, y, z), (1, 0, 0)), -math.degrees(a))
    w, t = C["C1_kb_plug_width"], C["C2_kb_plug_thickness"]
    y0, z0 = P.kb_port_y, P.kb_port_z
    L = 18.0
    kb_plug = tilt(box(P.kb_port - w / 2, P.kb_port + w / 2, y0 + e, y0 + L, z0 - t / 2, z0 + t / 2), y0, z0, P.pk)
    ye, ze_ = y0 + (L - 1.0) * math.cos(P.pk), z0 - (L - 1.0) * math.sin(P.pk)
    kb_cab = _rod([(P.kb_port, ye, ze_), (P.kb_port, P.D + 45.0, ze_)], 2.0)
    rc, ro = P.tp_plug_reach
    t2, dep = C["C5_tp_plug_thickness"], C["C4_tp_plug_depth"]
    sg = -1 if P.TP_CABLE_SIDE == "left" else 1
    xa, xb = sorted((P.tp_port + sg * rc, P.tp_port - sg * ro))
    y1, tz = P.tp_port_y, P.tp_port_z
    y1_ = y1
    tp_plug = tilt(box(xa, xb, y1 + e, y1 + dep, tz - t2 / 2, tz + t2 / 2), y1, tz, P.pt)
    r = P.cab_d / 2
    yc = sum(P.groove) / 2
    zf = P.COVER_T + r + 0.1                                  # lying on the floor
    if C["C3_tp_plug_type"] == "elbow":                       # leaves the strain relief sideways
        head = [(P.tp_port + sg * (rc - 1.0), yc, tz)]
    else:                                                     # leaves the end of the housing, bends sideways
        head = [(P.tp_port, y1 + dep - 1.0, tz), (P.tp_port, yc - 2.0, tz), (P.tp_port + sg * 2.0 * P.cab_d, yc, tz)]
    xe = head[-1][0]
    ys = P.kb_y0 + r + 0.6                                    # under the Joro's front edge
    yt = P.lane_turn_y
    if P.TP_STRAIGHT:                                         # straight plug, S-bend down, wide turns
        zg = P.GROOVE_BASE + r + 0.1
        R, Rt = P.CABLE_BEND_R, P.GROOVE_TURN_R
        y_pe = P.tp_plug_end_y - 1.0
        drop = tz - zg
        pts = [(P.tp_port, y_pe, tz)]
        n = 12
        for i in range(1, n + 1):                             # S-bend: two arcs of radius R
            f = i / n
            yy = y_pe + P.tp_s_len * f
            zz = tz - drop * (0.5 - 0.5 * math.cos(math.pi * f))
            pts.append((P.tp_port, yy, zz))
        path = tp_groove_path()[1:]
        (ax, ay), (bx, by_), (cx_, cy_) = [(q[0], q[1]) for q in path[:3]]
        if P.HAS_TP_SOCKET:
            CABLE_LEN["tp_head"] = _plen(pts)                     # soft tail of the plug -> mouth of the tunnel
            pts += _tray_route(pts[-1], zg, C["C16_tp_cable_length"] - _plen(pts))
            CABLE_LEN["tp_route"] = _plen(pts)                    # soft tail of the plug -> front of the socket
            x0, x1, y0, y1, z0, z1 = P.sock_box
            sw, st = C["C13_tp_socket_width"], C["C14_tp_socket_thickness"]
            housing = box(P.sock_x - sw / 2, P.sock_x + sw / 2, y0 + P.SOCK_FIT, y1 - 0.02, z0 + 0.02, z0 + st)
            tp_cab = _rod(pts, r).fuse(housing).clean()
            tp_plug = tilt(box(P.tp_port - (C["C6_tp_plug_reach_cable_side"] + C["C7_tp_plug_reach_other_side"]) / 2,
                               P.tp_port + (C["C6_tp_plug_reach_cable_side"] + C["C7_tp_plug_reach_other_side"]) / 2,
                               y1_ + e, y1_ + C["C4_tp_plug_depth"], tz - t2 / 2, tz + t2 / 2), y1_, tz, P.pt)
            return _outside_splitter(kb_plug, tilt) + (tp_plug, tp_cab)
        pts.append((ax, ay - Rt, zg))
        for k in range(1, 7):                                 # first turn (toward the exit side)
            t = math.pi / 2 * k / 6
            sgn = 1 if bx > ax else -1
            pts.append((ax + sgn * Rt * (1 - math.cos(t)), ay - Rt + Rt * math.sin(t), zg))
        pts.append((bx - sgn * Rt, by_, zg))
        for k in range(1, 7):                                 # second turn (back toward the window)
            t = math.pi / 2 * k / 6
            pts.append((bx - sgn * Rt + sgn * Rt * math.sin(t), by_ + Rt * (1 - math.cos(t)), zg))
        if P.HAS_SPLITTER:     # into the bay, turn left, to the junction's lower input
            jx, jy, jz = P.spl_jc
            jl = P.spl_j[0]
            yin = jy - 3.5
            ys0 = yin - R
            pts.append((cx_, ys0, zg))
            for k in range(1, 7):
                t_ = math.pi / 2 * k / 6
                pts.append((cx_ - R + R * math.cos(t_), ys0 + R * math.sin(t_), zg))
            pts.append((jx + jl / 2 + 2.0, yin, jz - 1.5))
            CABLE_LEN["tp_branch"] = _plen(pts)
        else:
            pts.append((cx_, P.D + 45.0, zg))
        tp_cab = _rod(pts, r)
        tp_plug = tilt(box(P.tp_port - (C["C6_tp_plug_reach_cable_side"] + C["C7_tp_plug_reach_other_side"]) / 2,
                           P.tp_port + (C["C6_tp_plug_reach_cable_side"] + C["C7_tp_plug_reach_other_side"]) / 2,
                           y1 + e, y1 + C["C4_tp_plug_depth"], tz - t2 / 2, tz + t2 / 2), y1, tz, P.pt)
    elif P.DEVICES_FLAT:                                      # in the groove in the Joro's floor
        zg = P.GROOVE_BASE + r + 0.1
        tp_cab = _rod(head + [(P.lane_x, yc, zg), (P.lane_x, yt, zg), (P.tp_exit_x, yt, zg),
                              (P.tp_exit_x, P.D + 45.0, zg)], r)
    else:
        tp_cab = _rod(head + [(xe + sg * 10.0, yc, zf + 1.0), (P.lane_x, ys, zf), (P.lane_x, yt - 4.0, zf),
                              (P.tp_exit_x, yt, zf), (P.tp_exit_x, P.D + 45.0, zf)], r)
    if P.HAS_SPLITTER:         # Joro branch + junction + trunk, all in the bay; the trunk leaves through the window
        R = P.CABLE_BEND_R
        rk, rs = C["C12_kb_cable_d"] / 2, P.SPL["S4_trunk_d"] / 2
        jx, jy, jz = P.spl_jc
        jl, jw, jt = P.spl_j
        y0, z0 = P.kb_port_y, P.kb_port_z
        L = C["C11_kb_plug_length"]
        kb_plug = tilt(box(P.kb_port - w / 2, P.kb_port + w / 2, y0 + e, y0 + L, z0 - t / 2, z0 + t / 2), y0, z0, P.pk)
        yt_ = P.spl_kb_tail - 1.0
        zt_ = z0 - (L - 1.0) * math.sin(P.pk)
        pk_ = [(P.kb_port, yt_, zt_)]
        for k in range(1, 7):                                 # turn left, still at plug height
            a_ = math.pi / 2 * k / 6
            pk_.append((P.kb_port - R + R * math.cos(a_), yt_ + R * math.sin(a_), zt_))
        yrun = yt_ + R
        x_s = P.kb_port - R
        x_e = jx + jl / 2 + 2.0
        yin = jy + 3.5
        n = 10
        for i in range(1, n + 1):                             # sideways, easing toward the junction (and down)
            f = i / n
            sm = 0.5 - 0.5 * math.cos(math.pi * f)
            pk_.append((x_s + (x_e - x_s) * f, yrun + (yin - yrun) * sm, zt_ + (jz + 1.5 - zt_) * sm))
        CABLE_LEN["kb_branch"] = _plen(pk_)
        junction = box(jx - jl / 2, jx + jl / 2, jy - jw / 2, jy + jw / 2, jz - jt / 2, jz + jt / 2)
        xt0 = jx - jl / 2 - 2.0
        tr = [(xt0 + 2.0, jy, jz), (xt0, jy, jz)]
        for k in range(1, 7):                                 # trunk: turn toward the back wall
            a_ = math.pi / 2 * k / 6
            tr.append((xt0 - R + R * math.cos(a_), jy + R * math.sin(a_), jz))
        tr.append((xt0 - R, P.D + 45.0, jz))
        kb_cab = _rod(pk_, rk).fuse(junction, _rod(tr, rs)).clean()
    return (kb_plug, kb_cab, tp_plug, tp_cab)


def _arc(cx, cy, r, a0, a1, z, n=8):
    """Points on a circle arc (angles in degrees, a0 -> a1), first point left out."""
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * k / n)), z) for k in range(1, n + 1)]


def _tray_route(start, zg, need):
    """The extension's cable from the tunnel's mouth across the tray to the socket, about `need` mm long: straight
    across with two wide turns when there is little to spare, else a "hat" whose forward run is as long as it
    takes (between the tray's limits); turns of radius tray_r (= CABLE_BEND_R)."""
    lx, sx = P.lane_x, P.sock_x
    ys, ye = start[1], P.sock_box[2] + P.SOCK_FIT
    zc = P.GROOVE_BASE + P.CAB["C14_tp_socket_thickness"] / 2
    if need <= P.tray_len_min + 15.0:                             # straight across
        Rt, yt = P.GROOVE_TURN_R, P.lane_turn_y
        out = [(lx, yt - Rt, zg)] + _arc(lx + Rt, yt - Rt, Rt, 180, 90, zg)
        out += [(sx - Rt, yt, zg)] + _arc(sx - Rt, yt + Rt, Rt, -90, 0, zg)
    else:                                                         # back, across the back, forward, across, in
        r = P.tray_r
        xm = (lx + sx) / 2
        d = (need - (ye - ys) - (sx - lx) + 4 * (2 - math.pi / 2) * r) / 2      # length of the forward run + 2r
        d = min(max(d, 2 * r), P.tray_yb - P.tray_ya)
        ya = P.tray_ya + (P.tray_yb - P.tray_ya - d) / 2
        yb = ya + d
        out = [(lx, yb - r, zg)] + _arc(lx + r, yb - r, r, 180, 90, zg)
        out += [(xm - r, yb, zg)] + _arc(xm - r, yb - r, r, 90, 0, zg)
        out += [(xm, ya + r, zg)] + _arc(xm + r, ya + r, r, 180, 270, zg)
        out += [(sx - r, ya, zg)] + _arc(sx - r, ya + r, r, 270, 360, zg)
    out += [(sx, ye - 3.0, zg), (sx, ye + 1.0, zc)]
    return out


def _outside_splitter(kb_plug, tilt):
    """The 1-to-2 cable, outside: one plug in the Joro's port (through its window), one in the trackpad's socket
    (through the lip window), their cables join behind the dock, one cable goes on to the charger."""
    C = P.CAB
    w, t, L = C["C1_kb_plug_width"], C["C2_kb_plug_thickness"], C["C11_kb_plug_length"]
    rk = C["C12_kb_cable_d"] / 2
    e = 0.05
    y0, z0 = P.kb_port_y, P.kb_port_z
    kb_plug = tilt(box(P.kb_port - w / 2, P.kb_port + w / 2, y0 + e, y0 + L, z0 - t / 2, z0 + t / 2), y0, z0, P.pk)
    ye_k, ze_k = y0 + (L - 1.0) * math.cos(P.pk), z0 - (L - 1.0) * math.sin(P.pk)
    yf, zs = P.sock_face_y, P.sock_zc
    sk_plug = box(P.sock_x - w / 2, P.sock_x + w / 2, yf + e, yf + L, zs - t / 2, zs + t / 2)
    jy, jx, jz = P.D + 45.0, (P.kb_port + P.sock_x) / 2, (ze_k + zs) / 2
    jl, jw, jt = 14.0, 24.0, 8.0                                   # junction (illustration only)
    junction = box(jx - jw / 2, jx + jw / 2, jy, jy + jl, jz - jt / 2, jz + jt / 2)
    ease = lambda x_a, z_a, y_a: [(x_a, y_a, z_a), (x_a, y_a + 12.0, z_a),
                                  (x_a + (jx - x_a) * 0.6, jy - 4.0, z_a + (jz - z_a) * 0.6), (jx + (x_a - jx) * 0.3, jy + 1.0, jz)]
    cabs = _rod(ease(P.kb_port, ze_k, ye_k), rk).fuse(_rod(ease(P.sock_x, zs, yf + L - 1.0), rk),
                                                     _rod([(jx, jy + jl - 1.0, jz), (jx, jy + 60.0, jz)], 2.2))
    return (kb_plug, cabs.fuse(sk_plug, junction).clean())


def cables():
    return list(_cables())


def one_piece():
    """The open dock: one solid from the desk up to the sloped deck top."""
    body = capped(outline(), 0.0, 0.0)
    body = chamfer(top_face(body).outer_wire().edges(), P.E_TOP)
    body = cut(body, [prism(h, -1, P.COVER_T + 0.01) for h in push_hole_sketches()])
    body = chamfer(body.edges().group_by(Axis.Z)[0], P.E_BOT)                    # outline + push holes
    if P.SOLID_PALM:
        # solid palm rests and divider, flat bottom: only the two device pockets (and the cable paths) are cut
        kb_floor = P.KB_FLOOR - 0.1 if P.DEVICES_FLAT else P.COVER_T      # the Joro's (rubber) feet stand on its floor
        openings = [prism(tp_off(P.TP_CLR), P.COVER_T, P.H + 1), prism(kb_open(), kb_floor, P.H + 1)]
        under_lips = [capped(bay(), P.COVER_T, -P.SKIN), capped(ring(), P.COVER_T, -P.SKIN)] if P.SPRINGS else []
        body = cut(body, under_lips + openings)
        if P.DEVICES_FLAT:
            body = fuse(body, [tp_floor()])
        if P.CABLES:
            body = cut(body, tp_cable_cuts() + kb_cable_cuts())
        if P.kb_sw_window is not None:   # small window in the back face at the Joro's WIRED / BT switch
            x0, x1, z0, z1 = P.kb_sw_window
            body = cut(body, [Pos(0, P.D + 1.0, 0) * extrude(Plane.XZ * rrect(x0, z0, x1, z1, 3.0),
                                                             P.D + 1.0 - (P.kb_tb - 0.5))])
        body = chamfer([e for w in top_face(body).inner_wires() for e in w.edges()], P.PC)
        body = cut(body, [prism(h, -1, P.H + 1) for h in push_hole_sketches()])   # through the raised floors
        body = cut(body, switch_notches())
        if P.HAS_SLOT_COVER:   # recess for the cover plate (after the chamfer: crisp edges, hairline seam)
            x0, x1, y0, y1 = P.cover_box
            nail = prism(rect((x0 + x1) / 2 - 2.5, y1 - 0.5, (x0 + x1) / 2 + 2.5, y1 + 1.2), -1, P.H + 1) \
                & above(-1.0)
            body = cut(body, [slot_recess(), nail])
        if P.HAS_SPLITTER:     # recess for the bay lid, nail notch at its right end
            x0, x1, y0, y1 = P.lid_box
            rec = prism(rect(x0, y0 - 1.0, x1, y1), -1, P.H + 1) & above(-P.LID_T)
            ym = (y0 + y1) / 2
            nail = prism(rect(x1 - 0.5, ym - 2.5, x1 + 1.2, ym + 2.5), -1, P.H + 1) & above(-1.0)
            body = cut(body, [rec, nail])
        return fuse(body, kb_rail_solids() + tp_rail_solids() + holders())
    body = cut(body, [capped(inner_outline(), P.COVER_T, -P.SKIN)])               # hollow between floor and panel
    openings = [prism(tp_off(P.TP_CLR), P.COVER_T, P.H + 1), prism(kb_open(), P.COVER_T, P.H + 1)]
    body = cut(body, openings)
    body = chamfer([e for w in top_face(body).inner_wires() for e in w.edges()], P.PC)
    walls = capped(structure_sketch(), 0.0, -P.SKIN + 0.05)        # ribs run down to the desk
    body = fuse(body, [walls])
    # no floor under the palm rests and the divider: closed cells would trap unsintered powder (MJF), so they
    # open to the bottom like a moulded part. The floor stays under both devices (rails, push holes).
    body = cut(body, [prism(open_bottom(), -1, P.COVER_T + 0.01)])
    # device spaces: pockets under the lips, then the openings again (they trim the walls' 0.05 overlap)
    body = cut(body, [capped(bay(), P.COVER_T, -P.SKIN), capped(ring(), P.COVER_T, -P.SKIN)] + openings
               + [prism(h, -1, P.COVER_T + 0.01) for h in push_hole_sketches()])
    return fuse(body, kb_rail_solids() + tp_rail_solids() + holders())


@lru_cache(None)
def top_case():
    if P.ONE_PIECE:
        return one_piece()
    z0 = P.COVER_T if P.LID else 0.0              # the lid sits on the tray; the fdm case wraps the inset cover
    body = capped(outline(), z0, 0.0)                     # flat, or a wedge: the top is the plane P.top_z(y)
    body = chamfer(top_face(body).outer_wire().edges(), P.E_TOP)
    body = chamfer(body.edges().group_by(Axis.Z)[0], P.PART_CH if P.LID else P.E_BOT)
    body = cut(body, [capped(inner_outline(), -1, -P.SKIN)])
    # through openings in the panel, chamfered on top
    body = cut(body, [prism(tp_off(P.TP_CLR), -1, P.H + 1),
                      prism(rrect(P.kf_x0, P.kf_y0, P.kf_x1, P.kf_y1, P.KF_R), -1, P.H + 1)])
    body = chamfer([e for w in top_face(body).inner_wires() for e in w.edges()], P.PC)
    # internal walls
    walls = capped(structure_sketch(), P.COVER_T, -P.SKIN + 0.05)
    adds, cuts = socket_cradles()
    for b in P.bulkheads:                                       # centre-seam bulkheads (straight seams)
        x0, x1 = P.W / 2 - P.BULKHEAD_T / 2, P.W / 2 + P.BULKHEAD_T / 2
        adds.append(box(x0, x1, b["y0"], b["y1"], P.COVER_T, P.H) & under(-P.SKIN + 0.05))
        cuts.append(box(x0 - 1, x1 + 1, b["notch"][0], b["notch"][1], P.COVER_T - 1, P.COVER_T + P.NOTCH_H))
    body = fuse(body, [walls] + adds)
    # keep the device spaces clear
    body = cut(body, [capped(bay(), -1, -P.KB_SKIN), capped(ring(), -1, -P.SKIN),
                      prism(tp_off(P.TP_CLR), -1, P.H + 1)])   # walls overlap the panel by 0.05
    body = fuse(body, crush_ribs() + (tp_rail_solids() + holders() if P.LID else []))
    if P.LID:
        cuts += lid_cuts()
    else:
        cuts += [Pos(bx, by, P.COVER_T - 1) * Cylinder(P.INSERT_R, P.INSERT_D + 1, align=(Align.CENTER, Align.CENTER, Align.MIN))
                 for bx, by in P.bosses]
    body = cut(body, cuts)
    return body


# ------------------------------------------------------------------ lid closure (service)
CYL = (Align.CENTER, Align.CENTER, Align.MIN)


def _mag_pocket_r():
    return (P.MAG_D + P.MAG_POCKET_CLR) / 2


def lid_cuts():
    """Top-case cuts: room for the tray's magnet pads, magnet pockets, pin holes, hook grooves, finger notch."""
    c = []
    z_face = P.COVER_T + P.MAG_PAD_H + 0.1                       # boss face, 0.1 above the tray pad
    for x, y in P.MAG_POS:
        c.append(Pos(x, y, P.COVER_T - 1) * Cylinder(P.MAG_BOSS_R + 0.6, z_face - P.COVER_T + 1, align=CYL))
        c.append(Pos(x, y, z_face - 0.01) * Cylinder(_mag_pocket_r(), P.MAG_H + 0.21, align=CYL))
    for x, y in P.PIN_POS:
        c.append(Pos(x, y, P.COVER_T - 1) * Cylinder(P.PIN_R0 + P.PIN_CLR, P.PIN_H + 1.5, align=CYL))
    yw = P.D - P.WALL                                            # inner face of the back wall
    for x in P.HOOK_X:
        # groove open to the bottom: only its upper lip (0.5 above the tooth) holds the lid down, so the
        # lid can swing up about its back edge without the wall below the groove sweeping into the tooth
        c.append(box(x - P.HOOK_W / 2 - 1, x + P.HOOK_W / 2 + 1, yw - 0.6, yw + P.HOOK_TOOTH + 0.4,
                     P.COVER_T - 1, P.COVER_T + P.HOOK_H - 0.4 + 0.5))
    c.append(box(P.W / 2 - P.PRY_W / 2, P.W / 2 + P.PRY_W / 2, -1, P.WALL + 1.6, P.COVER_T - 1, P.COVER_T + P.PRY_H))
    return c + snap_lid_cuts()


# ------------------------------------------------------------------ printed holders (service): no foam
LEAD = 1.5          # lead-in height on the entry end of every spring / pad


def _place(shape, origin, u, n_in):
    """Map a part built in a canonical frame (x along the wall, y into the cavity, z up) onto a wall."""
    from build123d import Location, Plane as _Pl, mirror
    ux, uy = u
    nx, ny = n_in
    if ux * ny - uy * nx < 0:            # canonical y = +90 deg from x; mirror if the wall normal is the other way
        shape = mirror(shape, about=_Pl.XZ)
    return Location((origin[0], origin[1], 0), (0, 0, math.degrees(math.atan2(uy, ux)))) * shape


def _lead_wedge(reach, z0, z1, length, entry_low):
    """Wedge that bevels the entry end of a finger / pad (canonical frame)."""
    a, b = 0.3, reach + 1.0
    if entry_low:
        poly = Polygon((a, z0 - 1), (b, z0 - 1), (b, z0 + LEAD * (b - a) / max(reach - a, 0.1)), (a, z0), align=None)
    else:
        poly = Polygon((a, z1 + 1), (b, z1 + 1), (b, z1 - LEAD * (b - a) / max(reach - a, 0.1)), (a, z1), align=None)
    return Pos(-3, 0, 0) * extrude(Plane.YZ * poly, length + 6)


def spring(origin, u, n_in, reach, z0, z1, entry_low=True):
    """Printed leaf spring: a 1 mm PA12 finger growing out of a wall at a shallow angle, round tip.
    reach = how far the tip stands off the wall face (gap to the device + preload)."""
    t, L = P.SPRING_T, P.SPRING_L
    th = math.degrees(math.asin(min((reach - t / 2) / L, 0.9)))
    tip = (L * math.cos(math.radians(th)), L * math.sin(math.radians(th)))
    sk = (Rot(0, 0, th) * Pos(L / 2, 0) * Rectangle(L, t)) + (Pos(*tip) * Circle(t / 2)) + rect(-1.0, -0.6, 2.0, 0.35)
    f = prism(Sketch() + sk.faces(), z0, z1) - _lead_wedge(reach, z0, z1, L, entry_low)
    return _place(f, origin, u, n_in)


def datum_pad(origin, u, n_in, thick, z0, z1, entry_low=True, width=8.0):
    """Rigid pad whose face is the datum the springs push the device against."""
    f = box(-width / 2, width / 2, -0.6, thick, z0, z1) - _lead_wedge(thick, z0, z1, width, entry_low)
    return _place(Pos(width / 2, 0, 0) * f, origin, u, n_in)


def _clear_of(xc, half, cut_x, lo, hi):
    """Shift a spring centred at xc (half-length half) out of the x range cut_x, staying within lo..hi."""
    if cut_x is None or xc + half <= cut_x[0] or xc - half >= cut_x[1]:
        return xc
    cands = [c for c in (cut_x[0] - half, cut_x[1] + half) if lo <= c - half and c + half <= hi]
    if not cands:
        raise ValueError(f"no room for a spring next to the cable cut {cut_x}")
    return min(cands, key=lambda c: abs(c - xc))


def holder_specs():
    """(kind, device, origin, u, n_in, reach, z0, z1, entry_low) of every printed spring in the lid.
    Opposing springs centre each device, so the bureau's scale error splits evenly between both sides.
    The Joro's front edge rests on the seam rib (a short span, so a one-sided datum is fine there)."""
    s = []
    if not P.SPRINGS:                                     # one-piece: plain pockets
        return s
    pre = P.SPRING_PRELOAD
    tana_k, tana_t = math.tan(P.pk), math.tan(P.pt)
    L_ = P.SPRING_L
    # --- Joro. lid: pressed in from below with the lid upside down (lead-in at the low end), tops 0.8 under the
    # panel. one-piece: dropped in from the top (lead-in at the high end), tops 0.2 under the pocket lips.
    # Side springs: z limits taken at the spring's front end (the panel rises toward the back, the bottom falls)
    top_load = P.ONE_PIECE
    for yc in (P.kb_fy + 20.0, P.kb_fy + 80.0):
        y_f = yc - L_ / 2
        z1k = P.z_in_top(y_f) - 0.2 if top_load else P.z_kb_top(y_f) - 0.8
        z0k = max(z1k - 5.15, P.kb_bottom(y_f) + 0.5)
        s.append(("spring", "kb", (P.WALL, y_f), (0, 1), (1, 0), P.KB_CLR + pre, z0k, z1k, not top_load))
        s.append(("spring", "kb", (P.W - P.WALL, y_f), (0, 1), (-1, 0), P.KB_CLR + pre, z0k, z1k, not top_load))
    kb_tb = P.kb_tb
    z_tb = P.z_kb_top(kb_tb)                               # Joro top-back edge
    zb1 = P.z_in_top(P.D - P.WALL - P.KB_CLR_B - 2.0) - 0.2 if top_load else z_tb - 1.0
    zb0 = zb1 - 7.45
    gap_b = (P.D - P.WALL) - (kb_tb - (z_tb - zb1) * tana_k)   # back face leans back: closest to the wall at the top
    slot = (P.kb_window[0] - 1.5, P.kb_window[1] + 1.5) if P.CABLES else None
    for xc in (80.0, P.W / 2, P.W - 80.0):
        xc = _clear_of(xc, L_ / 2 + 1.0, slot, P.CORNER_R + 2.0, P.W - P.CORNER_R - 2.0)
        s.append(("spring", "kb", (xc - L_ / 2, P.D - P.WALL), (1, 0), (0, -1), gap_b + pre, zb0, zb1, not top_load))
    # --- trackpad (dropped in from the top: lead-in at the high end); springs as tall as the side allows,
    # their tops 0.2 under the panel at the lowest point of their footprint
    L, R, F, B = P.TP_RING
    cx = (P.tp_gx0 + P.tp_gx1) / 2
    for yc in (P.tp_gy0 + 30.0, P.tp_gy1 - 30.0):
        z0 = P.tp_bottom(yc - L_ / 2) + 0.5                 # bottom of the side face is highest at the front end
        z1t = P.z_in_top(yc - L_ / 2) - 0.2
        s.append(("spring", "tp", (P.tp_gx0 - L, yc - L_ / 2), (0, 1), (1, 0), L + pre, z0, z1t, False))
        s.append(("spring", "tp", (P.tp_gx1 + R, yc - L_ / 2), (0, 1), (-1, 0), R + pre, z0, z1t, False))
    yf = P.tp_gy0 - F
    z1f = P.z_in_top(yf) - 0.2
    z0f = P.tp_bottom(P.tp_fy) + 0.5
    lean_lo = (P.z_tp_top(P.tp_gy0) - z0f) * tana_t        # front face sticks out most at its bottom
    rf = F - lean_lo + pre
    yb = P.tp_gy1 + B
    z1b = P.z_in_top(yb - (B + 3.0)) - 0.2                 # the tip reaches ~B + 1 forward; panel is lower there
    # the thin front edge only leaves room for short front springs; the back springs get the same height so both
    # sides are equally stiff and the glass stays centred in its opening (a taller finger is stiffer)
    z0b = max(P.tp_bottom(P.tp_gy1) + 0.5, z1b - (z1f - z0f))
    lean_hi = (P.z_tp_top(P.tp_gy1) - z1b) * tana_t        # back face sticks out most at its top
    notch = (P.tp_notch[0] - 1.5, P.tp_notch[1] + 1.5) if P.CABLES else None
    straight = (P.tp_gx0 + P.TP_R + 1.0, P.tp_gx1 - P.TP_R - 1.0)     # straight part of the pocket's back wall
    for xc in (cx - 45.0, cx + 45.0):
        s.append(("spring", "tp", (xc - L_ / 2, yf), (1, 0), (0, 1), rf, z0f, z1f, False))
        xb = _clear_of(xc, L_ / 2 + 1.0, notch, *straight)
        s.append(("spring", "tp", (xb - L_ / 2, yb), (1, 0), (0, -1), B + lean_hi + pre, z0b, z1b, False))
    return s


@lru_cache(None)
def _holders():
    out = []
    for kind, dev, o, u, n, r, z0, z1, low in holder_specs():
        out.append(spring(o, u, n, r, z0, z1, low) if kind == "spring" else datum_pad(o, u, n, r, z0, z1, low))
    return tuple(out)


def holders():
    return list(_holders())


def springs_only():
    return [h for h, spec in zip(_holders(), holder_specs()) if spec[0] == "spring"]


# ------------------------------------------------------------------ snap clips (service): no magnets
def _snap_zt():
    return P.COVER_T + P.snap_l


def snap_teeth():
    """The hook teeth on the tray's snap arms (they deflect when the lid closes)."""
    out = []
    yaf, zt = P.WALL + P.SNAP_GAP, _snap_zt()
    poly = Polygon((yaf + 0.01, zt), (yaf - P.SNAP_TOOTH, zt - 1.6), (yaf - P.SNAP_TOOTH, zt - 2.0), (yaf + 0.01, zt - 3.0), align=None)
    for sx in P.SNAP_X:
        out.append(Pos(sx - P.SNAP_W / 2 + 1, 0, 0) * extrude(Plane.YZ * poly, P.SNAP_W - 2))
    return out


def snap_arms():
    yaf = P.WALL + P.SNAP_GAP
    return [box(sx - P.SNAP_W / 2, sx + P.SNAP_W / 2, yaf, yaf + P.SNAP_T, P.COVER_T - 0.2, _snap_zt()) for sx in P.SNAP_X]


def snap_lid_cuts():
    """Grooves in the lid's front wall for the teeth, and free space behind the arms so they can flex."""
    c = []
    zt = _snap_zt()
    engage = P.SNAP_TOOTH - P.SNAP_GAP                       # how far the tooth reaches into the wall
    for sx in P.SNAP_X:
        c.append(box(sx - P.SNAP_W / 2, sx + P.SNAP_W / 2, P.WALL - engage - 0.3, P.WALL + 0.5, zt - 3.15, zt + 0.0))
        c.append(box(sx - P.SNAP_W / 2 - 1.5, sx + P.SNAP_W / 2 + 1.5, P.WALL, P.WALL + P.SNAP_GAP + P.SNAP_T + 2.0,
                     P.COVER_T - 1, zt + 1.0))
    return c


def tray_features():
    """Tray adds: magnet pads, alignment pins, back hooks (tab + tooth). Returns (adds, cuts)."""
    adds, cuts = [], []
    zb = P.COVER_T - 0.2
    for x, y in P.MAG_POS:
        top = P.COVER_T + P.MAG_PAD_H
        adds.append(Pos(x, y, zb) * Cylinder(P.MAG_BOSS_R, top - zb, align=CYL))
        cuts.append(Pos(x, y, top - P.MAG_H - 0.2) * Cylinder(_mag_pocket_r(), P.MAG_H + 1, align=CYL))
    for x, y in P.PIN_POS:
        adds.append(Pos(x, y, zb) * Cone(P.PIN_R0, P.PIN_R1, P.PIN_H, align=CYL))
    yw = P.D - P.WALL
    for x in P.HOOK_X:
        adds.append(box(x - P.HOOK_W / 2, x + P.HOOK_W / 2, yw - 0.3 - P.HOOK_T, yw - 0.3, zb, P.COVER_T + P.HOOK_H))
        adds.append(box(x - P.HOOK_W / 2 + 1, x + P.HOOK_W / 2 - 1, yw - 0.35, yw - 0.3 + P.HOOK_TOOTH,
                        P.COVER_T + P.HOOK_H - 1.8, P.COVER_T + P.HOOK_H - 0.4))
    adds += snap_arms() + snap_teeth()
    return adds, cuts


# ------------------------------------------------------------------ cover
def cover_outline():
    return inner_outline(-P.COVER_GAP)


def rail(x, y0, y1, ztop, width=2.0, zb=None):
    """Rail along y whose top follows ztop(y) (linear); trimmed where it would be lower than the plate."""
    zb = P.COVER_T - 0.4 if zb is None else zb
    lo = P.COVER_T + 0.3
    if ztop(y0) < lo and ztop(y1) < lo:
        return None
    # trim the end that dips into the plate
    if ztop(y1) < lo:
        y1 = y0 + (y1 - y0) * (ztop(y0) - lo) / (ztop(y0) - ztop(y1))
    if ztop(y0) < lo:
        y0 = y1 - (y1 - y0) * (ztop(y1) - lo) / (ztop(y1) - ztop(y0))
    prof = Polygon((y0, zb), (y1, zb), (y1, ztop(y1)), (y0, ztop(y0)), align=None)
    return Pos(x - width / 2, 0, 0) * extrude(Plane.YZ * prof, width)


def kb_rail_solids():
    if P.DEVICES_FLAT:                                    # the Joro stands on its feet on its own floor
        return []
    if P.kb_posts:                                        # the Joro stands on its feet: one post under each foot
        out = []
        for x0, x1, y0, y1, h in P.kb_posts:
            q = rail((x0 + x1) / 2, y0, y1, lambda y, h=h: P.kb_foot_bottom(y, h) - 0.02, width=x1 - x0,
                     zb=P.COVER_T - 0.2)
            if q is not None:
                out.append(q)
        return out
    r = [rail(x, P.kb_fy + 3, P.kb_end - 3, lambda y: P.kb_bottom(y) - P.KB_PAD) for x in P.kb_rails]
    return [q for q in r if q is not None]


@lru_cache(None)
def _tp_rails():
    if P.DEVICES_FLAT:                                    # the trackpad lies on its own floor (tp_floor)
        return ()
    if P.SVC:   # full-height ribs, from wall to wall of the pocket (lid: bearing on the tray; one-piece: on the floor)
        y0 = P.tp_gy0 - P.TP_RING[2] - 0.3
        y1 = P.tp_gy1 + P.TP_RING[3] + 0.3
        zb = P.COVER_T - (0.2 if P.ONE_PIECE else 0.0)
        r = [rail(x, y0, y1, lambda y: P.tp_bottom(y) - P.TP_PAD, width=3.0, zb=zb) for x in P.tp_rails]
    else:
        r = [rail(x, P.tp_gy0 + 4, P.tp_gy1 - 4, lambda y: P.tp_bottom(y) - P.TP_PAD) for x in P.tp_rails]
    return tuple(q for q in r if q is not None)


def tp_rail_solids():
    return list(_tp_rails())


def rails():
    """Rails carried by the cover/tray."""
    return kb_rail_solids() + ([] if P.LID else tp_rail_solids())


def keepers():
    """Socket keepers on the cover: a pad under each socket body and a forked fin behind it."""
    out = []
    for s in P.sockets:
        x0, x1, y0, y1, z0, z1 = socket_frame(s)
        zb = P.COVER_T - 0.4
        out.append(box(P.WALL + 0.6, x1 - 0.5, y0 + 0.5, y1 - 0.5, zb, z0 - P.SOCK_PAD))
        fx0 = x1 + P.SOCK_CLR
        cg = min(6.0, P.sock_w - 2.0)                      # U-slot for the cable leaving the body
        fin = box(fx0, fx0 + 2.0, y0, y1, zb, z1 - 0.3)
        out.append(fin - box(fx0 - 1, fx0 + 3, s["y"] - cg / 2, s["y"] + cg / 2, s["z"] - 2.5, z1 + 1))
    return out


def seam_lines_cover():
    """(kind, coordinate, from, to) of cover seams, used for keep-out bands."""
    return [("x", P.X_COVER, 0, P.D), ("y", P.Y_COVER_L, 0, P.X_COVER), ("y", P.Y_COVER_R, P.X_COVER, P.W)]


def cover_keep(g=0.0):
    """Solid (unperforated) regions of the cover, each grown by g."""
    k = [inner_outline(-P.COVER_GAP) - inner_outline(-P.COVER_GAP - 6.0 - g)]   # edge band
    k += [Pos(bx, by) * Circle(6.0 + g) for bx, by in P.bosses]
    for x in P.kb_rails:
        k.append(rect(x - 3 - g, P.kb_fy - g, x + 3 + g, P.kb_end + g))
    for x in P.tp_rails:
        k.append(rect(x - 3 - g, P.tp_gy0 - g, x + 3 + g, P.tp_gy1 + g))
    k += [Pos(fx, fy) * Circle(7.5 + g) for fx, fy in P.feet]
    for s in P.sockets:
        x0, x1, y0, y1, z0, z1 = socket_frame(s)
        k.append(rect(0, y0 - 3 - g, x1 + 6 + g, y1 + 3 + g))
    band = P.TAB["depth"] + 3.0 + g
    for kind, c, a, b in seam_lines_cover():
        k.append(rect(c - band, a, c + band, b) if kind == "x" else rect(a, c - band, b, c + band))
    return sk_union(k)


def cover_holes():
    """Isogrid triangles with rounded corners, clipped to the perforable region."""
    region = cover_outline() - cover_keep(P.HOLE_FILLET)
    per = P.P_COV
    side = 2 * per / math.sqrt(3)
    A = (per, per / math.sqrt(3))
    B = (0.0, side)
    shrink = P.WEB / 2 + P.HOLE_FILLET
    r_in = per / 3
    if r_in - shrink < 0.8:
        return []
    s = (r_in - shrink) / r_in
    x_anchor = P.W / 2
    holes = []
    rb = region.bounding_box()
    imax = int(P.W / per) + 3
    jmax = int(P.D / side) + 3
    for i in range(-imax, imax + 1):
        for j in range(-jmax - imax, jmax + imax + 1):
            p0 = (x_anchor + i * A[0] + j * B[0], i * A[1] + j * B[1])
            p1 = (p0[0] + A[0], p0[1] + A[1])
            p2 = (p0[0] + B[0], p0[1] + B[1])
            p3 = (p0[0] + A[0] + B[0], p0[1] + A[1] + B[1])
            for tri in ((p0, p1, p2), (p1, p3, p2)):
                cx = sum(p[0] for p in tri) / 3
                cy = sum(p[1] for p in tri) / 3
                if not (rb.min.X - side < cx < rb.max.X + side and rb.min.Y - side < cy < rb.max.Y + side):
                    continue
                pts = [(cx + (px - cx) * s, cy + (py - cy) * s) for px, py in tri]
                holes.append(Polygon(*pts, align=None))
    tri_all = Sketch() + [f for h in holes for f in h.faces()]
    clipped = tri_all & region
    out = []
    for f in clipped.faces():
        if f.area < 6.0:
            continue
        try:                                   # drop slivers narrower than ~1 mm (before rounding)
            if not offset(f, -0.5, kind=Kind.INTERSECTION).faces():
                continue
        except Exception:
            continue
        g = offset(f, P.HOLE_FILLET, kind=Kind.ARC)
        out.extend(g.faces() if hasattr(g, "faces") else [g])
    return out


@lru_cache(None)
def cover():
    if P.ONE_PIECE:
        return None
    if P.LID:
        return tray()
    plate = prism(cover_outline(), 0, P.COVER_T)
    holes = cover_holes() if P.COVER_HOLES else []
    if holes:
        plate = cut(plate, [prism(Sketch() + holes, -1, P.COVER_T + 1)])
    plate = fuse(plate, rails() + keepers())
    cuts = []
    for bx, by in P.bosses:
        cone_h = (P.CSK_D / 2 - P.SCREW_R)
        cuts.append(Pos(bx, by, -0.001) * Cone(P.CSK_D / 2, P.SCREW_R, cone_h, align=(Align.CENTER, Align.CENTER, Align.MIN)))
        cuts.append(Pos(bx, by, -1) * Cylinder(P.SCREW_R, P.COVER_T + 2, align=(Align.CENTER, Align.CENTER, Align.MIN)))
    for fx, fy in P.feet:
        cuts.append(Pos(fx, fy, -1) * Cylinder(P.FOOT_R, 1 + P.FOOT_DEPTH, align=(Align.CENTER, Align.CENTER, Align.MIN)))
    return cut(plate, cuts)


def tray():
    """Full-footprint solid tray: the lid (top case) sits on it."""
    plate = prism(outline(), 0, P.COVER_T)
    plate = chamfer(plate.edges().group_by(Axis.Z)[0], P.E_BOT)
    plate = chamfer(plate.edges().group_by(Axis.Z)[-1], P.PART_CH)
    adds, cuts = tray_features()
    plate = fuse(plate, rails() + adds)
    cuts += [Pos(fx, fy, -1) * Cylinder(P.FOOT_R, 1 + P.FOOT_DEPTH, align=CYL) for fx, fy in P.feet]
    return cut(plate, cuts)


# ------------------------------------------------------------------ fit-test pieces (print these first)
def fit_keyboard():
    """Panel strip around the key field + a 4 mm rim on the bay outline. Lay it on the Joro (sitting on the
    desk): the keys must stand up through the opening with an even gap and still clear the panel when pressed;
    the rim must slide over the Joro outline. Returned as (left half, right half). fdm profile (flat deck)."""
    assert not P.WEDGE, "fit-test pieces are for the flat fdm deck"
    zk = P.z_kb_top(0.0)
    bay_o = rrect(P.kb_x0 - 3, P.kb_y0 - 3, P.W - P.WALL + 3, P.kb_end + 3, P.KB_R + P.KB_CLR + 3)
    plate = prism(bay_o, zk, P.H)
    plate = chamfer(plate.edges().group_by(Axis.Z)[-1], P.E_TOP)
    plate = cut(plate, [prism(rrect(P.kf_x0, P.kf_y0, P.kf_x1, P.kf_y1, P.KF_R), zk - 1, P.H + 1)])
    top = plate.faces().sort_by(Axis.Z)[-1]
    plate = chamfer([e for w in top.inner_wires() for e in w.edges()], P.PC)
    rim = prism(rrect(P.kb_x0 - 1.6, P.kb_y0 - 1.6, P.W - P.WALL + 1.6, P.kb_end + 1.6, P.KB_R + P.KB_CLR + 1.6) - bay(),
                zk - 4.0, zk + 0.05)
    g = plate.fuse(rim).clean()
    left = g & box(-10, P.W / 2, -10, P.D + 10, -10, 40)
    right = g & box(P.W / 2, P.W + 10, -10, P.D + 10, -10, 40)
    return left, right


def fit_trackpad():
    """Trackpad opening + pocket wall with the crush ribs, 5 mm deep. Push the trackpad in from below:
    it should grip, sit centred with an even gap, and the glass should be 0.3 below the plate top when the
    plate is flat on the desk upside down with a 0.3 mm shim under the glass. fdm profile (flat deck)."""
    assert not P.WEDGE, "fit-test pieces are for the flat fdm deck"
    zi = P.z_in_top(0.0)
    o = max(P.TP_RING) + P.RING_T + 4.0
    plate = prism(tp_off(o), zi, P.H)
    plate = chamfer(plate.edges().group_by(Axis.Z)[-1], P.E_TOP)
    plate = cut(plate, [prism(tp_off(P.TP_CLR), zi - 1, P.H + 1)])
    top = plate.faces().sort_by(Axis.Z)[-1]
    plate = chamfer([e for w in top.inner_wires() for e in w.edges()], P.PC)
    wall = prism(ring(P.RING_T) - ring(), zi - 5.0, zi + 0.05)
    return fuse(plate.fuse(wall), crush_ribs())


def fit_socket():
    """The trackpad socket corner of the real top case (wall slot, wall pocket, cheeks, ceiling)."""
    s = P.sockets[0]
    return top_case() & box(-1, P.SOCK_WALL + P.SOCK_BODY[2] + 8, s["y"] - 10, s["y"] + 10, -1, P.H + 1)
