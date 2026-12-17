"""Design checks for the side-by-side dock (side.py). Prints a report; exits non-zero if a hard check fails.

usage: python side_check.py
"""
import math, sys
from build123d import Pos
import side as S

FAIL = []


def line(ok, msg):
    print(("  ok   " if ok else "  FAIL ") + msg)
    if not ok:
        FAIL.append(msg)


def note(msg):
    print("  info " + msg)


def overlap(a, b):
    r = a & b
    return sum(s.volume for s in r.solids()) if r is not None else 0.0


def top_at(shp, x, y):
    """Highest z of shp in a 0.4 x 0.4 column at (x, y)."""
    r = shp & S.box(x - 0.2, x + 0.2, y - 0.2, y + 0.2, -5, S.H + 5)
    return None if r is None or not r.solids() else r.bounding_box().max.Z - 0.2 * S.tan_th


def main():
    print("== layout")
    print(S.summary())
    left, right = S.parts()
    kb, caps, tp = S.keyboard(), S.keycaps(), S.trackpad()
    kplug, tplug = S.plugs()

    print("== measurements")
    line(S.MEASURED, "measurements.json confirmed (real caliper readings, not estimates)"
         + ("" if S.MEASURED else "  -> order files are blocked until this passes"))

    print("== the two printed parts")
    for name, p in (("left part (keyboard)", left), ("right part (trackpad)", right)):
        line(p.is_valid and len(p.solids()) == 1, f"{name}: valid single solid, {p.volume / 1000:.1f} cm3")
        line(len(p.shells()) == 1, f"{name}: no sealed cavities (MJF powder): {len(p.shells()) - 1} found")
        bb = p.bounding_box()
        dims = sorted((bb.size.X, bb.size.Y, bb.size.Z))
        lim = sorted(v - S.BUILD_MARGIN for v in S.BUILD)
        line(all(d <= l for d, l in zip(dims, lim)), f"{name}: {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} fits "
                                                     f"the MJF build volume {' x '.join(f'{v:.0f}' for v in S.BUILD)}")
    note(f"the whole dock is {S.W:.1f} wide: more than {max(S.BUILD):.0f}, so it is two parts")
    line(overlap(left, right) < 0.01, "the two parts do not overlap when assembled")

    print("== the dovetail joint (the right part slides in from behind)")
    hits = [(dy, overlap(Pos(0, dy, 0) * right, left)) for dy in (2, 10, 40, 80, round(S.D + 1, 1))]
    line(max(v for _, v in hits) < 0.01, "right part slides straight back out: "
         + ", ".join(f"+{dy} {v:.2f}" for dy, v in hits) + " mm3")
    blocked = {k: overlap(Pos(*d) * right, left) for k, d in
               (("apart (+x)", (0.5, 0, 0)), ("into it (-x)", (-0.5, 0, 0)), ("up (+z)", (0, 0, 0.5)),
                ("down (-z)", (0, 0, -0.5)), ("forward (-y)", (0, -0.5, 0)))}
    line(all(v > 0.5 for v in blocked.values()), "locked every other way: " +
         ", ".join(f"{k} {v:.0f}" for k, v in blocked.items()) + " mm3 of collision at 0.5 mm")
    rail = S._dovetail(0.0, S.DT_STOP + S.DT_FIT, S.D, root=0.0)
    gap = rail.distance_to(left)
    line(0.1 <= gap <= 0.35, f"rail clearance in its groove: {gap:.2f} per side (MJF +/-0.3 mm)")
    top_rail = S.dt_zb + S.DT_ROOT_H
    floor_min = min(S.tp_bottom(y) for y in (S.tp_open[1], S.tp_open[3]))
    line(floor_min - top_rail >= 1.0, f"rail root inside the trackpad's floor: {floor_min - top_rail:.1f} of solid above it")
    line(S.DT_SKIN >= 1.2, f"solid under the groove: {S.DT_SKIN}")
    wall = S.DIVIDER - S.DT_DEPTH - S.DT_FIT
    line(wall >= 5.0, f"divider left beside the groove: {wall:.1f} (of {S.DIVIDER})")

    print("== devices")
    line(overlap(kb, left) < 0.01 and overlap(kb, right) < 0.01, "Joro vs both parts: no overlap")
    line(overlap(caps, left) < 0.01, "key caps vs dock: no overlap")
    line(overlap(tp, right) < 0.01 and overlap(tp, left) < 0.01, "trackpad vs both parts: no overlap")
    d = kb.distance_to(left)
    line(d < 0.15, f"Joro stands on its {len(S.KB_FEET)} feet on its floor (z {S.FLOOR}): gap {d:.3f}")
    d = tp.distance_to(right)
    line(d < 0.05, f"trackpad lies on its raised floor (tilted {math.degrees(S.pt):.2f} deg): gap {d:.3f}")
    if S.KB_TOTAL_H:
        tot = caps.bounding_box().max.Z - kb.bounding_box().min.Z
        line(abs(tot - S.KB_TOTAL_H) < 0.1, f"Joro total height in the model: {tot:.2f} (measured K21 {S.KB_TOTAL_H})")
    xk = S.kb_x0 + 3.0
    for name, y in (("front", S.y_dev + 1.0), ("back", S.kb_tb - 1.0)):
        dd = top_at(left, 1.5, y) - top_at(kb, xk, y)
        line(abs(dd - S.DROP) < 0.03, f"Joro top below the deck at its {name} edge: {dd:.3f} (target {S.DROP})")
    xg = S.tp_gx0 + 20.0
    for name, y in (("front", S.y_dev + 1.0), ("back", S.tp_gy1 - 1.0)):
        dd = top_at(right, S.W - 1.5, y) - top_at(tp, xg, y)
        line(abs(dd - (S.DROP - S.TP_RAISE)) < 0.03, f"trackpad glass below the deck at its {name} edge: {dd:.3f} "
                                                     f"(target {S.DROP - S.TP_RAISE})")
    gk = top_at(kb, S.kb_x1 - 3.0, 60.0)
    gt = top_at(tp, S.tp_gx0 + 3.0, 60.0)
    line(abs(gt - gk - S.TP_RAISE) < 0.05, f"trackpad glass level with the Joro's top: {gt - gk:+.2f} "
                                           f"(it was ~5 mm lower on the desk)")
    note(f"key caps {S.KEYCAP_H - S.DROP:.2f} above the deck")
    hits = [(dz, overlap(Pos(0, 0, dz) * kb, left)) for dz in (1, 3, 6, 10, 20)]
    line(max(v for _, v in hits) < 0.01, "Joro lifts straight out: " + ", ".join(f"+{dz} {v:.2f}" for dz, v in hits) + " mm3")
    hits = [(dz, overlap(Pos(0, 0, dz) * tp, right) + overlap(Pos(0, 0, dz) * tp, left)) for dz in (1, 3, 6, 10, 20)]
    line(max(v for _, v in hits) < 0.01, "trackpad lifts straight out: " + ", ".join(f"+{dz} {v:.2f}" for dz, v in hits) + " mm3")
    for (hx, hy), dev, part, name in zip(S.push_holes, (kb, tp), (left, right), ("Joro", "trackpad")):
        col = S.box(hx - 4, hx + 4, hy - 10, hy + 10, -1, S.H + 5)
        v = overlap(col, part)
        line(v < 0.01 and overlap(col, dev) > 0, f"{name} push-out hole {S.PUSH_HOLE[0]:.0f} x {S.PUSH_HOLE[1]:.0f} at "
                                                 f"({hx:.0f}, {hy:.0f}): a finger reaches the device from below")
    for name, dev, part, a, b in (("Joro", kb, left, None, None), ("trackpad", tp, right, None, None)):
        lip = part & S.plane_cut(lambda y: S.top_z(y) - 1.0, below=False)
        dd = dev.distance_to(lip) if lip is not None else 9.9
        line(dd >= 0.3, f"{name} -> its opening edge: {dd:.2f} visible gap")

    print("== the top face")
    tl, tr = S.top_face(left), S.top_face(right)
    line(len(tl.inner_wires()) == 1 and len(tr.inner_wires()) == 0,
         f"top shows only the two openings and the seam: left part {len(tl.inner_wires())} opening, right part "
         f"{len(tr.inner_wires())} (its opening runs out to the seam)")
    seam = (S.tp_open[1] + S.TP_R + S.TP_CLR) + (S.D - (S.tp_open[3] - S.TP_R - S.TP_CLR))
    note(f"the seam shows on top only in the strips in front of and behind the trackpad: about {seam:.0f} mm in all")

    print("== back windows: charging plugs and switches")
    faces = [f for f in left.faces() + right.faces() if f.center().Y > S.D - 0.5 and abs(f.normal_at().Y - 1) < 1e-3]
    nwin = sum(len(f.inner_wires()) for f in faces)
    line(nwin == len(S.windows), f"{nwin} windows in the back face: " + "; ".join(
        f"{n} {w[1] - w[0]:.1f} x {w[3] - w[2]:.1f}" for n, w, _ in S.windows))
    for w_name, w, _ in S.windows:
        line(S.CORNER_R + 1.0 <= w[0] and w[1] <= S.W - S.CORNER_R - 1.0 and w[3] <= S.top_z(S.D) - 2.0,
             f"{w_name}: on the flat part of the back face, {S.top_z(S.D) - w[3]:.1f} below the deck top")
    for name, plug, dev, part in (("Joro", kplug, kb, left), ("trackpad", tplug, tp, right)):
        v = overlap(plug, part) + overlap(plug, dev)
        line(v < 0.01, f"{name}: a {S.PLUG_W} x {S.PLUG_T} plug goes into its port through the window: {v:.2f} mm3")
        hits = [(dy, overlap(Pos(0, dy, 0) * plug, part)) for dy in (3, 10, 25)]
        line(max(v for _, v in hits) < 0.01, f"{name} plug pulls straight out: "
             + ", ".join(f"+{dy} {v:.2f}" for dy, v in hits) + " mm3")
    probes = [("Joro WIRED/BT switch", S.kb_sw_x, S.kb_sw_z, S.kb_tb, kb, left)]
    if S.tp_sw_x is not None:
        probes.append(("trackpad power switch", S.tp_sw_x, S.tp_sw_z, S.tp_gy1, tp, right))
    for name, x, z, yb, dev, part in probes:
        probe = S.box(x - 2.0, x + 2.0, yb + 1.2, S.D + 3.0, z - 1.0, z + 1.0)
        vd, vv = overlap(probe, part), overlap(probe, dev)
        line(vd < 0.01 and vv < 0.01, f"{name}: reached from behind, {S.D - yb:.1f} in from the back face "
                                      f"(finger nail or pen tip); probe vs dock / device {vd:.2f} / {vv:.2f} mm3")
    if S.KB_KNOB > 0:
        sw = S.KB_SW[1] / 2
        knob = S.box(S.kb_sw_x - sw, S.kb_sw_x + sw, S.kb_tb - 0.2, S.kb_tb + S.KB_KNOB, S.kb_sw_z - 1.5, S.kb_sw_z + 1.5)
        v = overlap(knob, left)
        line(v < 0.01, f"Joro switch knob ({S.KB_KNOB} proud of its back) clear of the dock: {v:.2f} mm3")

    print("== walls and corners")
    for (cx, cy), r_in, name in (((S.kb_open[0], S.kb_open[3]), S.KB_R + S.KB_GAP, "back-left"),
                                 ((S.tp_open[2], S.tp_open[3]), S.TP_R + S.TP_CLR, "back-right"),
                                 ((S.kb_open[0], S.kb_open[1]), S.KB_R + S.KB_GAP, "front-left"),
                                 ((S.tp_open[2], S.tp_open[1]), S.TP_R + S.TP_CLR, "front-right")):
        sx = 1 if cx > S.W / 2 else -1
        sy = 1 if cy > S.D / 2 else -1
        ic = (cx - sx * r_in, cy - sy * r_in)                      # centre of the opening's corner arc
        oc = (S.W - S.CORNER_R if sx > 0 else S.CORNER_R, S.D - S.CORNER_R if sy > 0 else S.CORNER_R)
        dx, dy = (ic[0] - oc[0]) * sx, (ic[1] - oc[1]) * sy
        t = S.CORNER_R - math.hypot(max(dx, 0), max(dy, 0)) - r_in if dx > 0 and dy > 0 else \
            min(abs((S.W if sx > 0 else 0) - cx), abs((S.D if sy > 0 else 0) - cy))
        line(t >= 1.5, f"{name} corner: {t:.1f} of wall between the opening and the outside")
    line(S.H_FRONT >= 10.0, f"front edge {S.H_FRONT:.1f} high (wrist), back {S.H_BACK:.1f}")

    print("== bottom")
    for name, p in (("left", left), ("right", right)):
        bot = [f for f in p.faces() if f.center().Z < 0.01 and f.normal_at().Z < -0.99]
        line(len(bot) == 1 and len(bot[0].inner_wires()) == 1, f"{name} part: bottom is one flat face with its push-out "
                                                               f"hole ({len(bot)} face(s))")

    print("== bureau tolerance budget (worst case +/-0.4% of length, +/-0.3 below 100 mm)")
    for name, gap, span in (("Joro, left/right", S.KB_GAP, S.KB_W), ("Joro, front/back", S.KB_GAP, S.KB_D),
                            ("trackpad, left/right", S.TP_CLR, S.TP_W), ("trackpad, front/back", S.TP_CLR, S.TP_D)):
        shrink = max(0.004 * span, 0.3) / 2
        line(gap - shrink >= 0.1, f"{name}: {gap:.2f} nominal, {gap - shrink:.2f} worst case (needs >= 0.10)")

    print("== mass")
    m = (left.volume + right.volume) / 1000 * 1.01
    note(f"MJF PA12: left {left.volume / 1000 * 1.01:.0f} g + right {right.volume / 1000 * 1.01:.0f} g = {m:.0f} g")

    if FAIL:
        print("\nFAILED: " + "; ".join(FAIL))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
