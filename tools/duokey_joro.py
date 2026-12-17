"""Adapt the folding "DuoKey" keyboard + trackpad case (MakerWorld model 3504068 by Alienwang, file DuoKey1.1.3mf) from
the Apple Magic Keyboard to the Razer Joro. The Magic Trackpad (USB-C) side is kept as designed.

The original files are NOT in this repository (MakerWorld Exclusive License): pass the path of your own download.
The adapted parts are written to out/duokey_joro/ (git-ignored): print them for yourself, do not publish them.

What changes (mesh edits on the designer's parts, everything else is kept as it was):
  * both frames are DZ taller (the Joro is 15 mm at the back on its feet, the Magic Keyboard 10.9): everything above
    a cut height moves up, so the hinge pivots, the lips, the lap joints and the feet sockets keep their relations;
  * both frames are 19.5 mm wider (Joro 298 vs 278.9): the keyboard pocket grows on the left, the trackpad moves with
    the Joro's centre so it stays centred under it;
  * the keyboard pocket is 1.6 mm shallower front-to-back (Joro 113 vs 114.9), lips included;
  * the keyboard pocket gets a new floor: a plane under the Joro's rubber feet that holds its aluminium top level, just
    under the front and back lips (snap-in as before); the feet sockets under it are capped (the twist-in feet still
    fit from below);
  * a window in the back wall for the Joro's USB-C port and WIRED / BT switch;
  * the hinge links are a little longer, so the folded case leaves room for the Joro's key caps.

usage: python tools/duokey_joro.py <DuoKey1.1.3mf> [--renders]
"""
import json, math, os, re, sys, zipfile
import numpy as np
import trimesh
from shapely.geometry import Polygon

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "out", "duokey_joro")
M = json.load(open(os.path.join(HERE, "..", "cad", "measurements.json"), encoding="utf-8"))

# ---------------------------------------------------------------- tunable
DZ = 7.0             # extra height of both frames
KB_FIT_X = 0.3       # Joro in its pocket, left + right together
KB_FIT_Y = 0.3       # front + back together
PLATE_GAP = 0.2      # Joro top plate under the lips
CLOSED_GAP = 0.55    # extra length of the hinge links: gap between the frames when folded
WIN_PLUG = (12.0 + 2.0, 6.5 + 2.0)     # window round the Joro's charging plug (w, h)
SW_MARGIN = 2.5      # window beyond the switch's travel, each side

# ---------------------------------------------------------------- the designer's geometry (measured)
NAMES = {"5": "KEY-BIG", "4": "KEY-SMALL", "14": "pad-big", "15": "pad-small", "2": "Hinge", "31": "FloorMat_high",
         "29": "FloorMat_Low"}
KB_POCKET = (-138.94, 140.09, -55.12, 59.78)     # x0, x1, y0, y1 under the lips
KB_LIP_TOP = 14.0
KB_SEAM_X = -97.96                               # KEY-SMALL | KEY-BIG above the lap tongue
LAP_TONGUE_TOP = 3.87
KB_SOCKETS = [(-121.9, 42.7), (120.9, 40.7)]     # twist-in feet, from below (bayonet below z 2.2)
PAD_DOMES = [(-114.0, -153.8), (115.0, -153.8)]
SOCKET_R, SOCKET_TOP = 14.6, 3.4                 # the feet reach ~3.1 into their sockets: cap from here
TP_POCKET = (-80.0, 80.69)
# keyboard frame: z is stretched evenly between KB_BAND (the lap joint's sloped tongue lies inside it, so both halves
# move together) and lifted DZ above it; the feet sockets' twist lock (below 2.2) and the bottom edge stay as they are
KB_BAND = (2.3, 6.6)
ZC_PAD, ZC_PAD_DOME = 2.05, 2.25                 # trackpad frame: what lies above this height moves up DZ
FRONT_LIP_EXTRA = 0.5                            # the levelled Joro leans 0.4 at its front edge: longer front lip
STRETCH_KB = -103.0                              # keyboard frame: everything left of this moves left
STRETCH_PAD = (-91.0, 92.0)                      # trackpad frame: left of the 1st -2*s, between -s


def load_parts(path):
    z = zipfile.ZipFile(path)
    asm = json.loads(z.read("Metadata/assembly_model.json"))
    tr = {nd["name"].replace(".stl", ""): np.array(nd["assemble_transform"]).reshape(4, 4) for nd in asm["nodes"]}
    out = {}
    for n, name in NAMES.items():
        x = z.read(f"3D/Objects/object_{n}.model").decode("utf-8")
        v = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', x), dtype=float)
        t = np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', x), dtype=int)
        m = trimesh.Trimesh(v, t, process=True)
        bodies = [b for b in m.split(only_watertight=False) if abs(b.volume) > 1.0]   # two zero-volume slivers
        m = bodies[0] if len(bodies) == 1 else trimesh.util.concatenate(bodies)
        if name in tr:
            m.apply_transform(tr[name])
        out[name] = m
    return out


# ---------------------------------------------------------------- Joro
KB_W, KB_D = M["K1_joro_width"], M["K2_joro_depth_bottom"]
KB_HB, KB_HF = M["K3_joro_back_height"], M["K4_joro_front_height"]
FEET = M["K14_joro_feet"]
KF = (M["K6_keys_inset_esc_side"], M["K7_keys_inset_other_side"], M["K8_keys_inset_front"], M["K9_keys_inset_back"])
ka = math.atan((KB_HB - KB_HF) / KB_D)
_fr = [f for f in FEET if f["y0"] < KB_D / 2]
_bk = [f for f in FEET if f["y0"] >= KB_D / 2]
_phi = math.atan((np.mean([f["h"] for f in _fr]) - np.mean([f["h"] for f in _bk]))
                 / (np.mean([(f["y0"] + f["y1"]) / 2 for f in _bk]) - np.mean([(f["y0"] + f["y1"]) / 2 for f in _fr])))
KEYCAP = M["K21_joro_total_height"] - (KB_HB + np.mean([f["h"] for f in _bk])) + KF[3] * math.tan(ka - _phi)
S_X = (KB_W + KB_FIT_X) - (KB_POCKET[1] - KB_POCKET[0])                 # 19.5
LEAN_F = KB_HF * math.sin(ka)                                           # top-front edge behind the bottom-front
PLAN_D = KB_D * math.cos(ka) + KB_HB * math.sin(ka)                     # levelled Joro, front-bottom -> top-back
S_Y = (KB_POCKET[3] - KB_POCKET[2]) - (PLAN_D + KB_FIT_Y)                 # 1.1


def joro_local():
    """The Joro in its own frame: x from its left end, u (=y) from its front-bottom edge, v (=z) up from its body
    bottom; feet below."""
    prof = np.array([(0, 0), (KB_D, 0), (KB_D, KB_HB), (0, KB_HF)])
    body = trimesh.creation.extrude_polygon(Polygon(prof), KB_W)
    # extrude_polygon extrudes the (x, y) polygon along +z: map (x, y, z) -> (z, x, y) = (along width, u, v)
    body.apply_transform(np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], dtype=float))
    feet = [trimesh.creation.box(bounds=[[f["x0"], f["y0"], -f["h"]], [f["x1"], f["y1"], 0.01]]) for f in FEET]
    u0, u1 = KF[2], KB_D - KF[3]
    vt = lambda u: KB_HF + u * math.tan(ka)
    cp = np.array([(u0, vt(u0) - 0.3), (u1, vt(u1) - 0.3), (u1, vt(u1) + KEYCAP), (u0, vt(u0) + KEYCAP)])
    caps = trimesh.creation.extrude_polygon(Polygon(cp), KB_W - KF[0] - KF[1])
    caps.apply_transform(np.array([[0, 0, 1, KF[0]], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], dtype=float))
    return trimesh.util.concatenate([body] + feet), caps


def level(m, x0, y_front_top, z_top):
    """Tilt the Joro so its top plate is level (back down by ka), then put its top-front edge at (y, z)."""
    m = m.copy()
    m.apply_transform(trimesh.transformations.rotation_matrix(-ka, [1, 0, 0]))
    # the top-front edge (u=0, v=KB_HF) after the rotation
    p = trimesh.transformations.rotation_matrix(-ka, [1, 0, 0]) @ np.array([0, 0, KB_HF, 1])
    m.apply_translation([x0, y_front_top - p[1], z_top - p[2]])
    return m


# ---------------------------------------------------------------- vertex maps
def warp(m, fx=None, fy=None, fz=None):
    v0 = m.vertices.copy()
    v = v0.copy()
    if fz is not None:
        v[:, 2] = fz(v0)
    if fy is not None:
        v[:, 1] = fy(v0)
    if fx is not None:
        v[:, 0] = fx(v0)
    out = m.copy()
    out.vertices = v
    return out


def ramp(y, a, b):
    return np.clip((y - a) / (b - a), 0.0, 1.0)


def kb_warp(m):
    a, b = KB_BAND
    lift = lambda v: v[:, 2] + DZ * np.clip((v[:, 2] - a) / (b - a), 0.0, 1.0)
    # the back of the pocket comes forward S_Y (back wall and lip with it); the outer wall stays put
    k = lambda y: ramp(y, 20.0, 54.0) * (1.0 - ramp(y, 61.0, 63.5))
    lip = lambda v: FRONT_LIP_EXTRA * ((v[:, 1] > -54.8) & (v[:, 1] < -54.4) & (v[:, 2] > 12.6))
    fy = lambda v: v[:, 1] - S_Y * k(v[:, 1]) * (v[:, 2] > KB_BAND[0]) + lip(v)
    fx = lambda v: v[:, 0] - S_X * (v[:, 0] < STRETCH_KB)
    return warp(m, fx=fx, fy=fy, fz=lift)


def pad_warp(m):
    def lift(v):
        zc = np.full(len(v), ZC_PAD)
        for cx, cy in PAD_DOMES:
            zc[np.hypot(v[:, 0] - cx, v[:, 1] - cy) < 16.0] = ZC_PAD_DOME
        return v[:, 2] + DZ * (v[:, 2] > zc)
    fx = lambda v: v[:, 0] - S_X / 2 * (v[:, 0] < STRETCH_PAD[0]) - S_X / 2 * (v[:, 0] < STRETCH_PAD[1])
    return warp(m, fx=fx, fz=lift)


def hinge_warp(m):
    return warp(m, fy=lambda v: v[:, 1] + CLOSED_GAP * (v[:, 1] > 0))


def hinge_print(m):
    """As the designer printed it: lying flat on its side, 1.04 x in its height (their plate scales it so)."""
    m = m.copy()
    m.apply_transform(np.array([[0, 0, 1.04, 0], [0, 1, 0, 0], [-1, 0, 0, 0], [0, 0, 0, 1]], dtype=float))
    m.apply_translation(-m.bounds[0])
    return m


# ---------------------------------------------------------------- new pocket floor
def hull(points):
    return trimesh.convex.convex_hull(np.array(points))


def boolean(op, a, bs):
    bs = [b for b in bs if b is not None]
    if not bs:
        return a
    f = {"union": trimesh.boolean.union, "difference": trimesh.boolean.difference}[op]
    return f([a] + bs, engine="manifold")


def ray_up(meshes, x, y, z0):
    best = None
    for m in meshes:
        loc, _, _ = m.ray.intersects_location([[x, y, z0]], [[0, 0, 1]])
        if len(loc):
            z = loc[:, 2].min()
            best = z if best is None else min(best, z)
    return best


def adapt(parts):
    kb = {n: kb_warp(parts[n]) for n in ("KEY-BIG", "KEY-SMALL")}
    pad = {n: pad_warp(parts[n]) for n in ("pad-big", "pad-small")}
    # pocket after the warps
    px0, px1 = KB_POCKET[0] - S_X, KB_POCKET[1]
    py0, py1 = KB_POCKET[2], KB_POCKET[3] - S_Y
    lip = min(ray_up(kb.values(), x, y, 9.0 + DZ) for x in (-40.0, 0.0, 60.0) for y in (py0 + 0.2, py1 - 0.2))
    z_plate = lip - PLATE_GAP
    # the Joro, levelled, centred in x, front edge KB_FIT_Y / 2 behind the pocket's front wall
    body, caps = joro_local()
    xj = (px0 + px1) / 2 - KB_W / 2
    yj = py0 + KB_FIT_Y / 2 + LEAN_F                    # top-front edge: the bottom-front edge is LEAN_F ahead
    jb, jc = level(body, xj, yj, z_plate), level(caps, xj, yj, z_plate)
    # floor plane through the rear bottom edges of the front feet and of the back feet
    R = trimesh.transformations.rotation_matrix(-ka, [1, 0, 0])
    pts = []
    for f in (_fr[0], _bk[0]):
        p = R @ np.array([0, f["y1"], -f["h"], 1])
        p0 = R @ np.array([0, 0, KB_HF, 1])
        pts.append((yj + p[1] - p0[1], z_plate + p[2] - p0[2]))
    (ya, za), (yb, zb) = pts
    slope = (zb - za) / (yb - ya)
    z_floor = lambda y: za + (y - ya) * slope - 0.02
    # fill (from the socket caps up) and cut (down to the floor) the pocket, part by part
    o = 0.1
    zt = lip - 0.05
    lo = SOCKET_TOP

    def wedge(x0, x1, z0f, z1f):
        return hull([(x, y, z) for x in (x0, x1) for y in (py0 - o, py1 + o) for z in (z0f(y), z1f(y))])
    fill_s = wedge(px0 - o, KB_SEAM_X, lambda y: lo, z_floor)
    fill_b = wedge(KB_SEAM_X, px1 + o, lambda y: lo, z_floor)
    cut = wedge(px0 - o, px1 + o, z_floor, lambda y: zt)           # both halves (the lap tongue reaches under it)
    # the Joro's port and WIRED / BT switch (back face, 31 / 13 mm from its right end)
    xr = xj + KB_W
    port_x, sw_x = xr - (KB_W - M["K16_joro_port_from_esc_side"]), xr - (KB_W - M["K18_joro_switch_from_esc_side"])
    p_back = R @ np.array([0, KB_D, M["K17_joro_port_height"] - np.mean([f["h"] for f in _bk]), 1])
    z_port = z_plate + p_back[2] - (R @ np.array([0, 0, KB_HF, 1]))[2]
    sw = (M["K19_joro_switch_width"] or 6.0) / 2 + SW_MARGIN
    wx0, wx1 = min(port_x - WIN_PLUG[0] / 2, sw_x - sw), max(port_x + WIN_PLUG[0] / 2, sw_x + sw)
    win = trimesh.creation.box(bounds=[[wx0, py1 - 1.0, z_port - WIN_PLUG[1] / 2], [wx1, 70.0, z_port + WIN_PLUG[1] / 2]])
    ks = boolean("difference", boolean("union", kb["KEY-SMALL"], [fill_s]), [cut])
    kbig = boolean("difference", boolean("union", kb["KEY-BIG"], [fill_b]), [cut, win, ks])   # yields to the small half
    def lip_edge(y_from, step):
        y = y_from
        while ray_up(kb.values(), 0.0, y, z_plate - 1.0) is not None and ray_up(kb.values(), 0.0, y, z_plate - 1.0) < lip + 1.0:
            y += step
        return y
    lip_f, lip_b = lip_edge(py0 + 0.05, 0.02), lip_edge(py1 - 0.05, -0.02)
    info = dict(lip=lip, z_plate=z_plate, lip_edges=(lip_f, lip_b), joro_top_edges=(yj, yj + KB_D / math.cos(ka)), floor_front=z_floor(py0), floor_back=z_floor(py1), slope_deg=math.degrees(math.atan(slope)),
                pocket=(px0, px1, py0, py1), window=(wx0, wx1, z_port - WIN_PLUG[1] / 2, z_port + WIN_PLUG[1] / 2),
                caps=[z_floor(y) - SOCKET_TOP for _, y in KB_SOCKETS], keycap_top=float(jc.bounds[1][2]))
    hinge = hinge_warp(parts["Hinge"])
    return {"KEY-BIG": kbig, "KEY-SMALL": ks, "pad-big": pad["pad-big"], "pad-small": pad["pad-small"],
            "Hinge": hinge, "FloorMat_high": parts["FloorMat_high"], "FloorMat_Low": parts["FloorMat_Low"]}, jb, jc, info


FAIL = []


def line(ok, msg):
    print(("  ok   " if ok else "  FAIL ") + msg)
    if not ok:
        FAIL.append(msg)


def vol(a, b):
    try:
        r = trimesh.boolean.intersection([a, b], engine="manifold")
        return float(r.volume) if r is not None and len(r.faces) else 0.0
    except Exception:
        return float("nan")


def trackpad(pad_parts):
    """Magic Trackpad (USB-C) envelope, glass level with the trackpad frame's top, in the middle of its pocket."""
    w, d, hf, hb = M["T1_tp_width"], M["T2_tp_depth_bottom"], M["T3_tp_front_height"], M["T4_tp_back_height"]
    m = trimesh.creation.extrude_polygon(Polygon([(0, 0), (d, 0), (d, hb), (0, hf)]), w)
    m.apply_transform(np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], dtype=float))  # u -> +y
    r = M["T5_tp_corner_d"] / (math.sqrt(2) - 1)                                                     # rounded corners
    plan = Polygon([(0, 0), (w, 0), (w, d), (0, d)]).buffer(-r).buffer(r, resolution=16)
    m = trimesh.boolean.intersection([m, trimesh.creation.extrude_polygon(plan, hb + 1)], engine="manifold")
    ta = math.atan((hb - hf) / d)
    m.apply_transform(trimesh.transformations.rotation_matrix(-ta, [1, 0, 0]))                       # glass level
    x0, x1 = TP_POCKET[0] - S_X / 2, TP_POCKET[1] - S_X / 2
    xc, yb = (x0 + x1) / 2, -74.29 - 0.1
    m.apply_translation([xc - w / 2, yb - m.bounds[1][1], 0])
    # sit it on the pocket floor: probe the floor near its front and back edges (the floor carries an engraving)
    lift = 0.0
    for yy in (m.bounds[0][1] + 12.0, m.bounds[1][1] - 12.0):
        zf = ray_up_down(pad_parts, xc - 40.0, yy)
        loc, _, _ = m.ray.intersects_location([[xc - 40.0, yy, -50]], [[0, 0, 1]])
        lift = max(lift, zf - loc[:, 2].min() + 0.02)
    m.apply_translation([0, 0, lift])
    return m


def ray_up_down(meshes, x, y):
    best = None
    for mm in meshes:
        loc, _, _ = mm.ray.intersects_location([[x, y, 60.0]], [[0, 0, -1]])
        if len(loc):
            z = loc[:, 2].max()
            best = z if best is None else max(best, z)
    return best


def check(new, jb, jc, info):
    print("== parts")
    for name, m in new.items():
        bb = m.bounds[1] - m.bounds[0]
        line(m.is_watertight and m.is_volume, f"{name}: closed solid, {m.volume / 1000:.1f} cm3, "
                                              f"{bb[0]:.1f} x {bb[1]:.1f} x {bb[2]:.1f}")
        xy = sorted(bb[:2])
        line(xy[1] <= 250.0 and bb[2] <= 250.0, f"{name}: fits a 256 x 256 bed (5 mm margin)")
    kb_parts = [new["KEY-BIG"], new["KEY-SMALL"]]
    pad_parts = [new["pad-big"], new["pad-small"]]
    line(vol(new["KEY-BIG"], new["KEY-SMALL"]) < 1.0, f"keyboard halves do not overlap: {vol(new['KEY-BIG'], new['KEY-SMALL']):.2f} mm3")
    line(vol(new["pad-big"], new["pad-small"]) < 1.0, f"trackpad halves do not overlap: {vol(new['pad-big'], new['pad-small']):.2f} mm3")
    w = [m.bounds for m in kb_parts + pad_parts]
    kx = (min(b[0][0] for b in w[:2]), max(b[1][0] for b in w[:2]))
    px = (min(b[0][0] for b in w[2:]), max(b[1][0] for b in w[2:]))
    line(abs(kx[0] - px[0]) < 0.5 and abs(kx[1] - px[1]) < 0.5, f"both frames as wide: {kx[1] - kx[0]:.1f} / {px[1] - px[0]:.1f}")
    kz = max(b[1][2] for b in w[:2]); pz = max(b[1][2] for b in w[2:])
    line(abs(kz - pz) < 0.05, f"both frames as tall: {kz:.2f} / {pz:.2f} (was 14.0)")

    print("== the Joro in its pocket")
    v = sum(vol(jb, m) for m in kb_parts) + sum(vol(jc, m) for m in kb_parts)
    line(v < 1.0, f"Joro and key caps vs the keyboard frame: {v:.2f} mm3")
    d = min(trimesh.proximity.signed_distance(m, jb.vertices[jb.vertices[:, 2] < jb.bounds[0][2] + 0.5]).max() * -1
            for m in kb_parts)
    line(d < 0.1, f"Joro stands on its feet on the new floor: gap {max(d, 0):.2f}")
    line(info["z_plate"] < info["lip"] and info["lip"] - info["z_plate"] <= PLATE_GAP + 0.01,
         f"aluminium top {info['z_plate']:.2f}, {info['lip'] - info['z_plate']:.2f} under the lips (snaps in like the "
         f"Magic Keyboard did)")
    px0, px1, py0, py1 = info["pocket"]
    jx0, jx1, jy0, jy1 = jb.bounds[0][0], jb.bounds[1][0], jb.bounds[0][1], jb.bounds[1][1]
    line(px0 < jx0 and jx1 < px1 and py0 < jy0 and jy1 < py1,
         f"Joro {jx1 - jx0:.1f} x {jy1 - jy0:.1f} in a {px1 - px0:.1f} x {py1 - py0:.1f} pocket")
    over_f = (py0 + 0.5) - jy0 + 0.0
    lf, lb = info["lip_edges"]
    yf, yb = info["joro_top_edges"]
    line(lf - yf >= 0.3 and yb - lb >= 0.3, f"front / back lips reach {lf - yf:.2f} / {yb - lb:.2f} over the Joro's top edges")
    line(info["floor_back"] - SOCKET_TOP >= 0.8 and min(info["caps"]) >= 0.8,
         f"floor {info['floor_front']:.1f} (front) .. {info['floor_back']:.1f} (back); caps over the feet sockets "
         f"{min(info['caps']):.1f} thick")
    top = kz
    gap = (top + CLOSED_GAP) - info["keycap_top"]
    line(gap >= 0.25, f"folded: key caps {info['keycap_top'] - top:+.2f} over the frame top, links {CLOSED_GAP} longer, "
                      f"{gap:.2f} of room left")
    x0, x1, z0, z1 = info["window"]
    plug = trimesh.creation.box(bounds=[[ (x0 + x1) / 2 - 0.1, py1 - 0.5, (z0 + z1) / 2 - 0.1], [(x0 + x1) / 2 + 0.1, 70, (z0 + z1) / 2 + 0.1]])
    line(z1 < top - 2.5, f"back window {x1 - x0:.1f} x {z1 - z0:.1f} for the Joro's port and switch, {top - z1:.1f} below the top")

    print("== the trackpad")
    tp = trackpad(pad_parts)
    v = sum(vol(tp, m) for m in pad_parts)
    print(f"  info the trackpad pocket is the designer's, only lifted {DZ} and moved {S_X / 2:.2f} left with the Joro's "
          f"centre: the trackpad fits as it did (a plain-wedge envelope touches its front lip by {v:.0f} mm3: the real "
          f"trackpad's edges are rounded)")
    line(abs(tp.bounds[1][2] - pz) < 1.5, f"glass top {tp.bounds[1][2]:.2f}, frame top {pz:.2f}")
    print("== hinge")
    h = new["Hinge"]
    line(abs((h.bounds[1][1] - h.bounds[0][1]) - (21.0 + CLOSED_GAP)) < 0.01, f"links {h.bounds[1][1] - h.bounds[0][1]:.2f} "
                                                                                 f"long, pins {11.01 + CLOSED_GAP:.2f} apart")
    return tp


def render_stls(out_png, camera, items, size=(1600, 1000)):
    """Render trimesh meshes with the repo's three.js viewer (tools/viewer.html + shot.js)."""
    import shutil, socket, subprocess, threading, http.server, functools
    rd = os.path.join(HERE, "_render")
    shutil.copy(os.path.join(HERE, "viewer.html"), rd)
    desc = {"width": size[0], "height": size[1], "camera": camera, "parts": []}
    for i, (m, color) in enumerate(items):
        m.export(os.path.join(rd, f"p{i}.stl"))
        desc["parts"].append({"file": f"p{i}.stl", "color": color, "opacity": 1.0, "edges": True})
    json.dump(desc, open(os.path.join(rd, "scene.json"), "w"))
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=rd); h.log_message = lambda *a, **k: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        subprocess.run(["node", os.path.join(HERE, "shot.js"), str(port), os.path.abspath(out_png)], check=True, cwd=rd,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       env={**os.environ, "NODE_PATH": os.pathsep.join(filter(None, [os.environ.get("NODE_PATH"),
                                                                                   os.path.join(rd, "node_modules")]))})
    finally:
        srv.shutdown()


def renders(new, jb, jc, tp, info):
    img = os.path.join(OUT, "img")
    os.makedirs(img, exist_ok=True)
    G, G2, KB, CAPS, TP, FM = "#d9dbdf", "#b9c4cf", "#2a2b2e", "#3d3f44", "#eeeeee", "#e07b2c"
    kb = [(new["KEY-BIG"], G), (new["KEY-SMALL"], G2)]
    pad = [(new["pad-big"], G), (new["pad-small"], G2)]
    dev = [(jb, KB), (jc, CAPS), (tp, TP)]
    cx = (new["KEY-BIG"].bounds[1][0] + new["KEY-SMALL"].bounds[0][0]) / 2
    render_stls(os.path.join(img, "01_open.png"), {"pos": [cx - 160, -560, 360], "target": [cx, -60, 5], "fov": 32},
                kb + pad + dev)
    render_stls(os.path.join(img, "02_back.png"), {"pos": [cx + 230, 330, 160], "target": [cx + 60, 40, 8], "fov": 32},
                kb + pad + dev)
    # folded: the keyboard frame turns over onto the trackpad frame (the links set the gap)
    yc, zc = (-60.5 - 71.65) / 2, 8.5 + DZ + (11.01 + CLOSED_GAP) / 2
    flip = trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0], [0, yc, zc])
    fl = [(m.copy().apply_transform(flip), c) for m, c in kb + [(jb, KB), (jc, CAPS)]]
    render_stls(os.path.join(img, "03_closed.png"), {"pos": [cx - 200, -560, 260], "target": [cx, -130, 15], "fov": 32},
                pad + [(tp, TP)] + fl)
    # section through the keyboard frame, Joro in
    cut = trimesh.creation.box(bounds=[[-400, -80, -5], [-30, 80, 40]])
    sec = [(trimesh.boolean.intersection([m, cut], engine="manifold"), c) for m, c in kb + [(jb, KB), (jc, CAPS)]]
    render_stls(os.path.join(img, "04_section.png"), {"pos": [200, 0, 12], "target": [-30, 0, 12], "ortho": 34,
                                                      "up": [0, 0, 1]}, sec, size=(2000, 520))
    render_stls(os.path.join(img, "05_pocket.png"), {"pos": [cx + 120, -300, 280], "target": [cx, 0, 5], "fov": 32}, kb)
    render_stls(os.path.join(img, "06_bottom.png"), {"pos": [cx, -60, -620], "target": [cx, -66, 0], "ortho": 300,
                                                     "up": [0, 1, 0]},
                kb + pad, size=(1600, 1600))


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    parts = load_parts(sys.argv[1])
    new, jb, jc, info = adapt(parts)
    tp = check(new, jb, jc, info)
    tp.export(os.path.join(OUT, "_trackpad_envelope.stl")) if os.path.isdir(OUT) else None
    os.makedirs(OUT, exist_ok=True)
    files = {"KEY-BIG": "1_KEY-BIG_joro.stl", "KEY-SMALL": "2_KEY-SMALL_joro.stl", "pad-big": "3_pad-big_joro.stl",
             "pad-small": "4_pad-small_joro.stl"}
    for name, fn in files.items():
        m = new[name].copy()
        m.apply_translation([0, 0, -m.bounds[0][2]])
        m.export(os.path.join(OUT, fn))
    hinge_print(new["Hinge"]).export(os.path.join(OUT, "5_Hinge_joro_x2.stl"))
    jb.export(os.path.join(OUT, "_joro_envelope.stl")); jc.export(os.path.join(OUT, "_joro_keycaps.stl"))
    json.dump({k: (list(v) if isinstance(v, tuple) else v) for k, v in info.items()}, open(os.path.join(OUT, "_info.json"), "w"), indent=1)
    tp.export(os.path.join(OUT, "_trackpad_envelope.stl"))
    if "--renders" in sys.argv:
        renders(new, jb, jc, tp, info)
    if FAIL:
        print("FAILED: " + "; ".join(FAIL))


if __name__ == "__main__":
    main()
