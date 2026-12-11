"""Design checks. Prints a report and exits non-zero if a hard check fails.

usage: python check.py
"""
import math, sys
from build123d import Align, Cylinder, Pos
import params as P
import deck as Dk
import split as S

FAIL = []
CN = "tray" if P.LID else "cover"
TN = "dock" if P.ONE_PIECE else "top case"


def line(ok, msg):
    print(("  ok   " if ok else "  FAIL ") + msg)
    if not ok:
        FAIL.append(msg)


def note(msg):
    print("  info " + msg)


def overlap(a, b):
    r = a & b
    return sum(s.volume for s in r.solids()) if r is not None else 0.0


def _top_at(shp, x, y):
    """Highest z of shp in a 0.4 x 0.4 column at (x, y)."""
    r = shp & Dk.box(x - 0.2, x + 0.2, y - 0.2, y + 0.2, -5, P.H + 5)
    return r.bounding_box().max.Z - 0.2 * P.tan_th        # column max sits at y + 0.2 on a slope


def main():
    print("== layout")
    print(P.summary())
    top, cov = Dk.top_case(), Dk.cover()
    kb, caps, tp = Dk.keyboard(), Dk.keycaps(), Dk.trackpad()
    socks = Dk.socket_bodies()

    print("== measurements")
    line(P.MEASURED, "measurements.json confirmed (real caliper readings, not estimates)"
         + ("" if P.MEASURED else "  -> order files are blocked until this passes"))
    if P.PORTS or P.CABLES:
        line(P.KB_PORT_FACE == "back", f"Joro USB-C port face: {P.KB_PORT_FACE} (the layout routes it from the back face)")

    print("== solids")
    line(top.is_valid and len(top.solids()) == 1, f"{TN}: valid single solid, {top.volume / 1000:.1f} cm3")
    if cov is not None:
        line(cov.is_valid and len(cov.solids()) == 1, f"{CN}: valid single solid, {cov.volume / 1000:.1f} cm3")
    else:
        note("one printed part: nothing to join, no screws, clips or glue")
    if P.SVC:   # MJF: a sealed cavity fills with unsintered powder that can never be removed
        for name, part in [(TN, top)] + ([(CN, cov)] if cov is not None else []):
            n = len(part.shells())
            line(n == 1, f"{name}: no sealed cavities (trapped powder): {n - 1} found")

    print("== device fit (interference volume, mm3)")
    sp = list(zip(Dk.holder_specs(), Dk.holders())) if P.SVC else []
    v = overlap(kb, top)
    v_sp = sum(overlap(kb, h) for spec, h in sp if spec[1] == "kb")
    line(abs(v - v_sp) < 1.0, f"Joro body vs {TN}: {v:.2f} (all of it is spring preload: {v_sp:.2f})")
    if cov is not None:
        v = overlap(kb, cov); line(v < 1.0, f"Joro body vs {CN}: {v:.2f}")
    v = overlap(caps, top); line(v < 1.0, f"key caps vs {TN}: {v:.2f}")
    if cov is not None:
        v = overlap(tp, cov); line(v < 1.0, f"trackpad vs {CN}: {v:.2f}")
    v = overlap(tp, top)
    ribs = Dk.crush_ribs() + [h for spec, h in sp if spec[1] == "tp"]
    v_rib = sum(overlap(tp, r) for r in ribs)
    line(abs(v - v_rib) < 1.0, f"trackpad vs {TN}: {v:.2f} (all of it is crush-rib / spring preload: {v_rib:.2f})")
    for s, b in zip(P.sockets, socks):
        vt, vc = overlap(b, top), overlap(b, cov)
        line(vt < 1.0 and vc < 1.0, f"{s['name']} socket body vs top / cover: {vt:.2f} / {vc:.2f}")

    print("== clearances (mm)")
    if P.DEVICES_FLAT:
        d = kb.distance_to(top)
        line(d < 0.15, f"Joro stands on its {len(P.kb_feet)} feet on its flat floor (z {P.KB_FLOOR:.2f}): gap {d:.3f}")
        if P.KB_TOTAL_H:   # the one overall reading the user gave: desk -> highest key cap, feet included
            tot = caps.bounding_box().max.Z - kb.bounding_box().min.Z
            line(abs(tot - P.KB_TOTAL_H) < 0.1, f"Joro total height in the model (feet + body + key caps): {tot:.2f} "
                                               f"(measured K21 {P.KB_TOTAL_H}; key caps {P.KEYCAP_H:.2f} above the plate)")
        d = tp.distance_to(top)
        line(d < 0.05, f"trackpad lies on its floor (tilted {math.degrees(P.pt):.2f} deg to match the deck): gap {d:.3f}")
    elif P.kb_posts:
        posts = Dk.kb_rail_solids()
        d = min(kb.distance_to(q) for q in posts) if posts else kb.distance_to(top)
        line(d < 0.05, f"Joro stands on its {len(P.kb_feet)} feet ({'on ' + str(len(posts)) + ' posts' if posts else 'on the floor'}): "
                       f"gap {d:.3f}; body {P.KB_PAD:.1f} above the pocket floor at the back")
    else:
        d = kb.distance_to(cov) if cov is not None else min(kb.distance_to(r) for r in Dk.kb_rail_solids())
        line(abs(d - P.KB_PAD) < 0.05, f"Joro bottom -> rails: {d:.3f} (gap {P.KB_PAD})")
    if not P.DEVICES_FLAT:
        d = min(tp.distance_to(r) for r in Dk.tp_rail_solids())
        line(abs(d - P.TP_PAD) < 0.05, f"trackpad bottom -> rails: {d:.3f} (pad {P.TP_PAD})")
    # measured on the solids: deck top (thin columns through the palm rest next to the trackpad), glass, Joro plate
    col = lambda shp, x, y: _top_at(shp, x, y)
    xp = P.tp_gx0 - 6.0                                       # palm rest just left of the trackpad pocket
    xg = P.tp_gx0 + 20.0
    for name, y in (("front", P.tp_gy0 + 1.0), ("back", P.tp_gy1 - 1.0)):
        drop = col(top, xp, y) - col(tp, xg, y)
        line(abs(drop - P.TP_DROP) < 0.02, f"glass below the deck top at its {name} edge: {drop:.3f} (target {P.TP_DROP})")
    xk = P.kb_x0 + P.KB_CLR + 3.0                             # Joro frame, outside the key field
    for name, y in (("front", P.kb_ty0 + 1.0), ("back", P.kb_ty1 - 1.0)):
        if P.ONE_PIECE:                                       # open pocket: the frame shows, a little below the deck
            drop = col(top, 2.0, y) - col(kb, xk, y)          # deck top on the side rim
            line(abs(drop - P.KB_SKIN) < 0.02, f"Joro top plate below the deck top at its {name} edge: {drop:.3f} "
                                               f"(target {P.KB_SKIN})")
        else:
            g = P.z_kb_top(y) - col(kb, xk, y)
            line(abs(g) < 0.02, f"Joro top plate against the panel underside at its {name} edge: gap {g:.3f}")
    if P.ONE_PIECE:
        lips = top & Dk.above(-P.SKIN - 0.05)                 # deck top skin, lips and wall tops (not the springs)
        d = kb.distance_to(lips)
        line(d >= 0.3, f"Joro -> opening edges (visible gap): {d:.3f} at the front datum, {P.KB_GAP} at the sides / back")
        d = tp.distance_to(lips)
        line(d >= 0.3, f"trackpad -> opening edges (visible gap): {d:.3f}")
    else:
        d = caps.distance_to(top); line(d > P.KEY_CLR - 0.05, f"key caps -> opening edge: {d:.3f}")
    proud = P.KEYCAP_H - P.KB_SKIN
    if P.ONE_PIECE:   # open pocket: the deck edge is outside the Joro's frame, away from the keys
        note(f"key caps {proud:.2f} above the deck top ({P.KEYCAP_H:.2f} above the Joro's plate, plate {P.KB_SKIN} below the deck)")
    else:
        line(proud - P.KEY_TRAVEL >= 0.3, f"key cap still {proud - P.KEY_TRAVEL:.2f} proud of the deck when pressed "
             f"(cap {P.KEYCAP_H}, panel {P.KB_SKIN}, travel {P.KEY_TRAVEL}); needs >= 0.3")
    hf = col(top, 20.0, 1.5) - 1.5 * P.tan_th                 # 1.5 mm in from the edge chamfer, back to y = 0
    hb = col(top, 20.0, P.D - 1.5) + 1.5 * P.tan_th
    hmax = (24.0 if P.HAS_SPLITTER or P.HAS_TP_SOCKET else 22.0) if P.CABLES else 21.0   # cable bay / socket
    line(hb <= hmax, f"deck height at the back edge: {hb:.2f} (<= {hmax:.0f})")
    if P.WEDGE:
        line(abs(hf - P.H_FRONT) < 0.02 and hf >= 10.0,
             f"wedge: front edge {hf:.2f} (wrist rest, >= 10), back {hb:.2f}, slope {math.degrees(P.theta):.2f} deg")

    if P.ONE_PIECE:
        print("== one-piece dock: devices drop in from the top, push out from below")
        lips = top & Dk.above(-P.SKIN - 0.05)
        for name, body in (("Joro", kb), ("trackpad", tp)):
            hits = [(dz, overlap(Pos(0, 0, dz) * body, lips)) for dz in (1, 3, 6, 10, 20)]
            line(max(v for _, v in hits) < 0.01, f"{name} lifts straight out past the lips: "
                 + ", ".join(f"+{dz} {v:.2f}" for dz, v in hits) + " mm3")
        w, l = P.PUSH_HOLE
        for (x, y), body, bottom, name in zip(P.push_holes, (kb, tp), (P.kb_bottom, P.tp_bottom), ("Joro", "trackpad")):
            z_dev = min(bottom(y - l / 2 + w / 2), bottom(y + l / 2 - w / 2))
            shaft = Dk.box(x - w / 2 + 1, x + w / 2 - 1, y - 3, y + 3, -1, z_dev - 0.1)
            clear = overlap(shaft, top)
            reach = overlap(Dk.box(x - 2, x + 2, y - 2, y + 2, -1, 40), body)
            line(clear < 0.01 and reach > 0, f"{name} push-out hole {w:.0f} x {l:.0f} at ({x:.0f}, {y:.0f}): "
                 f"clear up to the device ({z_dev:.1f} above the desk), finger reaches it")

    if P.SVC and not P.SPRINGS:
        print("== plain pockets (no springs): the devices just sit in them")
        note(f"Joro: {P.KB_GAP} gap at the sides and back of its opening, front against the divider; "
             f"trackpad: {P.TP_CLR} all round. Play = up to twice that, minus the print's tolerance")
    if P.SVC and P.SPRINGS:
        print("== printed spring fingers (opposing pairs centre each device; nothing to buy)")
        specs = Dk.holder_specs()
        for (kind, dev, o, u, n, r, z0, z1, low), h in zip(specs, Dk.holders()):
            body = kb if dev == "kb" else tp
            name = "Joro" if dev == "kb" else "trackpad"
            if kind == "pad":
                d = h.distance_to(body)
                line(d < 0.15, f"{name} datum pad at ({o[0]:.0f}, {o[1]:.0f}): {d:.2f} mm from the device")
                continue
            lo, hi = 0.0, r                                       # bisect: how far back until it stops touching
            for _ in range(10):
                mid = (lo + hi) / 2
                if overlap(Pos(-n[0] * mid, -n[1] * mid, 0) * h, body) > 1e-4:
                    lo = mid
                else:
                    hi = mid
            travel = r - P.SPRING_T                                # tip can be pushed until the finger lies flat
            ok = 0.6 <= hi <= travel - 0.8 and z1 - z0 >= 2.5
            line(ok, f"{name} spring at ({o[0]:.0f}, {o[1]:.0f}): preload {hi:.2f} mm, travel {travel:.1f} mm "
                     f"(absorbs {hi:.1f} wider / {travel - hi:.1f} narrower), {z1 - z0:.1f} tall, "
                     f"lead-in {'below' if low else 'on top'}")
        # opposing springs must be equally stiff (stiffness ~ finger height), or the device settles off centre
        def side(dev, n):
            return sum(z1 - z0 for kind, d, o, u, nn, r, z0, z1, low in specs if kind == "spring" and d == dev and nn == n)
        pairs = [("trackpad", "tp", (1, 0), (-1, 0), "left / right"), ("trackpad", "tp", (0, 1), (0, -1), "front / back"),
                 ("Joro", "kb", (1, 0), (-1, 0), "left / right")]
        for name, dev, na, nb, lab in pairs:
            ka, kb_ = side(dev, na), side(dev, nb)
            shift = P.SPRING_PRELOAD * abs(ka - kb_) / (ka + kb_)
            line(shift <= 0.1, f"{name} springs {lab} balanced: {ka:.1f} / {kb_:.1f} mm of finger, "
                               f"settles {shift:.2f} mm off centre (<= 0.1)")
        eps = 1.5 * P.SPRING_T * (P.SPRING_PRELOAD + 0.8) / P.SPRING_L ** 2
        line(eps <= 0.03, f"spring strain at preload + 0.8 mm tolerance: {eps * 100:.1f}% (PA12 limit ~3%)")

    if P.CABLES:
        cables_report(top, kb, tp)
    if P.ONE_PIECE:
        switches_report(top, kb, tp)

    if P.LID:
        print("== lid on tray: printed snap clips + back hooks (no screws, magnets, foam or glue)")
        v = overlap(top, cov); line(v < 0.5, f"lid vs tray interference when closed: {v:.2f} mm3")
        line(len(P.SNAP_X) >= 2 and len(P.HOOK_X) >= 2,
             f"{len(P.SNAP_X)} front snap clips, {len(P.HOOK_X)} back hooks, {len(P.PIN_POS)} alignment pins")
        defl = (P.SNAP_TOOTH - P.SNAP_GAP) + 0.3                    # snap arm deflection while closing (+tolerance)
        eps = 1.5 * P.SNAP_T * defl / P.snap_l ** 2
        line(eps <= 0.03, f"snap arm strain while closing: {eps * 100:.1f}% (arm {P.SNAP_T} x {P.SNAP_W} x {P.snap_l:.1f}; "
                          f"PA12 limit for repeated use ~3%)")
        for sx in P.SNAP_X:                                     # the arm's free space must not reach the top skin
            sk = top & Dk.box(sx - 0.2, sx + 0.2, P.WALL + 1.0, P.WALL + 1.4, 0, P.H + 2)
            zs = sorted((q.bounding_box().min.Z, q.bounding_box().max.Z) for q in sk.solids())
            t = zs[-1][1] - zs[-1][0]
            line(t >= P.SKIN, f"panel above the snap clip at x {sx:.0f}: {t:.2f} thick (>= {P.SKIN})")
        from build123d import Axis
        hinge = Axis((0, P.D, P.COVER_T), (1, 0, 0))            # the lid pivots on its back bottom edge
        tray_rigid = cov - [t for t in Dk.snap_teeth()]           # the teeth are meant to flex out of the way
        hit = []
        for a in (1, 3, 6, 10, 15, 20, 30, 45, 60, 80):
            v = overlap(top.rotate(hinge, -a), tray_rigid) + overlap(kb.rotate(hinge, -a), tray_rigid) \
                + overlap(tp.rotate(hinge, -a), tray_rigid)
            hit.append((a, v))
        line(max(v for _, v in hit) < 0.5, "lid (with the Joro and trackpad inside) swings open about the back edge "
             "without hitting the tray: " + ", ".join(f"{a}deg {v:.1f}" for a, v in hit) + " mm3")


    if P.sockets:
        print("== sockets on the left face")
    for s in P.sockets:
        y_lo, y_hi = s["y"] - P.slot_w / 2, s["y"] + P.slot_w / 2
        flat = P.CORNER_R <= y_lo and y_hi <= P.D - P.CORNER_R
        line(flat, f"{s['name']}: slot y {y_lo:.1f}..{y_hi:.1f} lies on the flat part of the left face")

    if P.SPLIT:
        tiles_report(top, cov)
    else:
        print("== one-piece parts vs bureau build volume " + " x ".join(f"{v:.0f}" for v in P.BUILD_VOLUME))
        lim = sorted(P.BUILD_VOLUME)
        for name, part in [(TN, top)] + ([(CN, cov)] if cov is not None else []):
            bb = part.bounding_box()
            dims = sorted((bb.size.X, bb.size.Y, bb.size.Z))
            line(all(d <= l - 5 for d, l in zip(dims, lim)),
                 f"{name}: {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} fits (5 mm margin, any orientation)")
        print("== bureau tolerance budget (worst case +/-0.4% of length, JLC3DP MJF spec)")
        tol = 0.004
        kf_len = max(P.kf_x1 - P.kf_x0, P.kf_y1 - P.kf_y0)
        if P.ONE_PIECE:
            left = P.KB_GAP - tol * (P.KB_W + 2 * P.KB_GAP) / 2
            line(left >= 0.15, f"Joro -> opening edge, sides: {P.KB_GAP:.2f} nominal, {left:.2f} worst case (needs >= 0.15)")
            span = P.kb_open_box[3] - P.kb_open_box[1]
            left = (P.KB_GAP + P.KB_CLR_F) - tol * span
            line(left >= 0.15, f"Joro -> opening, front + back together: {P.KB_GAP + P.KB_CLR_F:.2f} nominal, "
                               f"{left:.2f} worst case (needs >= 0.15)")
        else:
            left = P.KEY_CLR - tol * kf_len / 2
            line(left >= 0.15, f"key caps -> opening edge: {P.KEY_CLR:.2f} nominal, {left:.2f} worst case (needs >= 0.15)")
        left = P.TP_CLR - tol * (P.TP_W + 2 * P.TP_CLR) / 2
        line(left >= 0.1, f"trackpad -> opening edge: {P.TP_CLR:.2f} nominal, {left:.2f} worst case (needs >= 0.10)")
        if P.SPRINGS:
            left = P.KB_CLR - tol * (P.KB_W + 2 * P.KB_CLR) / 2
            line(left >= 0.2, f"Joro -> bay wall: {P.KB_CLR:.2f} nominal, {left:.2f} worst case (needs >= 0.20; springs fill it)")
            left = P.tp_ring_in - tol * (P.TP_W + 2 * P.tp_ring_in) / 2
            line(left >= 0.3, f"trackpad -> pocket wall: {P.tp_ring_in:.2f} nominal, {left:.2f} worst case (springs fill it)")
        if P.LID:
            note("tray position does not affect any visible gap: both devices are centred by the lid itself")
        elif not P.ONE_PIECE:
            note("cover <-> wall gap is not budgeted: both parts come out of the same build and scale together")

    print("== mass")
    vols = [top.volume] + ([cov.volume] if cov is not None else [])
    g = sum(vols) / 1000 * P.DENSITY
    parts = " + ".join(f"{v / 1000 * P.DENSITY:.0f} g" for v in vols)
    note(f"solid {'MJF PA12' if P.SVC else 'PETG'} {g:.0f} g ({parts}); "
         f"with devices (374 + 230 g) about {(g + 604) / 1000:.2f} kg")

    print()
    print("FAILED: " + "; ".join(FAIL) if FAIL else "all checks passed")
    return 1 if FAIL else 0


def cables_report(top, kb, tp):
    print("== charging cables, hidden (plug envelopes from measurements.json: cables)")
    kb_plug, kb_cab, tp_plug, tp_cab = Dk.cables()
    for name, sh in (("Joro plug", kb_plug), ("Joro cable", kb_cab), ("trackpad plug", tp_plug),
                     ("trackpad cable", tp_cab)):
        vt, vk, vp = overlap(sh, top), overlap(sh, kb), overlap(sh, tp)
        line(vt < 0.5 and vk < 0.5 and vp < 0.5,
             f"{name} vs dock / Joro / trackpad: {vt:.2f} / {vk:.2f} / {vp:.2f} mm3")
    if P.HAS_SLOT_ROOF:   # the slot is roofed: the plug comes and goes through the tunnel, from the Joro's pocket
        run = P.kb_y0 - P.tp_port_y                               # until the plug is out of the tunnel
        hits = [(dy, overlap(Pos(0, dy, 0) * tp_plug, top)) for dy in (2, 7, 15, 25, round(run, 1))]
        line(max(v for _, v in hits) < 0.01, "trackpad plug slides straight back through the roofed slot and the "
             "tunnel into the bay at its mouth (trackpad in first, then push the plug in from the Joro's pocket): "
             + ", ".join(f"+{dy} {v:.2f}" for dy, v in hits) + " mm3")
        roof = P.top_z(P.tp_gy1 + P.TP_CLR) - P.groove_hi
        line(roof >= 1.2, f"deck roof over the trackpad plug slot: {roof:.2f} thick (>= 1.2), part of the dock")
    else:
        hits = [(dz, overlap(Pos(0, 0, dz) * tp_plug, top)) for dz in (1, 3, 6, 10, 20)]
        line(max(v for _, v in hits) < 0.01, "trackpad plug lifts straight out of its open-top notch (the trackpad "
             "comes out with the cable still in): " + ", ".join(f"+{dz} {v:.2f}" for dz, v in hits) + " mm3")
    hits = [(dy, overlap(Pos(0, dy, 0) * kb_plug, top)) for dy in ((2, 5, 10) if P.HAS_SPLITTER else (2, 5, 10, 20))]
    line(max(v for _, v in hits) < 0.01, ("Joro plug pulls straight back into the bay: " if P.HAS_SPLITTER else
                                          "Joro plug pulls straight back out through the window: ")
         + ", ".join(f"+{dy} {v:.2f}" for dy, v in hits) + " mm3")
    x0, x1, z0, z1 = P.kb_window
    out = top & Dk.box(x0 - 30, x1 + 30, P.D - 3, P.D + 1, -1, P.H + 1)
    faces = [f for f in top.faces() if f.center().Y > P.D - 0.5 and abs(f.normal_at().Y - 1) < 1e-3]
    if P.HAS_TP_SOCKET:
        sx0, sx1, sz0, sz1 = P.sock_window
        line(len(faces) == 1 and len(faces[0].inner_wires()) == 2,
             f"back face: two windows side by side - the Joro's port {x1 - x0:.1f} x {z1 - z0:.1f} "
             f"(x {x0:.1f}..{x1:.1f}), the trackpad's socket {sx1 - sx0:.1f} x {sz1 - sz0:.1f} (x {sx0:.1f}..{sx1:.1f})")
    else:
        line(len(faces) == 1 and len(faces[0].inner_wires()) == 1,
             f"ONE window in the back face for both cables: {x1 - x0:.1f} x {z1 - z0:.1f}, x {x0:.1f}..{x1:.1f} "
             f"(the trackpad cable runs {'under' if abs(P.tp_exit_x - P.kb_port) < 0.01 else 'beside'} the Joro plug)"
             + ("" if P.KB_SWITCH[0] is not None else "; mode switch position not measured yet (K18 / K19)"))
    # hidden: above every point of the trackpad cable inside the deck (outside the notch) there is dock or a device
    cvr = Dk.slot_cover()
    lid = Dk.bay_lid()
    shield = [top, kb, tp] + [q for q in (cvr, lid) if q is not None]
    pts, vis = 0, []
    nx0, nx1, ny0, ny1, nzb = P.tp_notch
    for e in tp_cab.edges():
        for t in (0.1, 0.3, 0.5, 0.7, 0.9):
            q = e.position_at(t)
            inside = 1.0 < q.X < P.W - 1.0 and 1.0 < q.Y < P.D - 1.0
            in_notch = cvr is None and not P.HAS_SLOT_ROOF and nx0 - 1 <= q.X <= nx1 + 1 and ny0 - 1 <= q.Y <= ny1 + 1
            if not inside or in_notch:
                continue
            pts += 1
            col = Dk.box(q.X - 0.2, q.X + 0.2, q.Y - 0.2, q.Y + 0.2, q.Z + 2.5, P.H + 5)
            if not any(overlap(col, sh) > 0.01 for sh in shield):
                vis.append((round(q.X), round(q.Y)))
    line(not vis, f"trackpad cable hidden: covered from above at {pts - len(vis)} of {pts} points along its path"
         + (f"; visible at {vis[:5]}" if vis else "")
         + (" (the plug too: under the cover plate)" if cvr is not None else
            " (the plug too: under the deck's roof)" if P.HAS_SLOT_ROOF else " (only the plug shows, in its notch)"))
    if cvr is not None:
        line(cvr.is_valid and len(cvr.solids()) == 1, f"cover plate: valid single solid, {cvr.volume / 1000:.2f} cm3, "
                                                      f"{P.cover_t:.2f} thick")
        bumps = overlap(cvr, top)
        line(bumps < 3.0, f"cover plate vs dock: {bumps:.2f} mm3 (only its two friction bumps)")
        v = overlap(cvr, tp_plug) + overlap(cvr, tp_cab) + overlap(cvr, tp)
        line(v < 0.01, f"cover plate clear of the plug, cable and trackpad: {v:.2f} mm3")
        x0, x1, y0, y1 = P.cover_box
        flush = max(abs(_top_at(cvr, (x0 + x1) / 2, y) - _top_at(top, x0 - 3.0, y)) for y in (y0 + 2, y1 - 2))
        line(flush < 0.02, f"cover plate flush with the deck: {flush:.3f}")
        note("the trackpad drops in with its cable attached; then press the cover plate into its recess")
    if lid is not None:
        splitter_report(top, kb, tp, lid, kb_cab, tp_cab, cvr)
    if P.HAS_TP_SOCKET:
        socket_report(top, kb, tp, kb_plug, kb_cab, tp_cab)
    if P.TP_STRAIGHT:
        line(P.CABLE_BEND_R >= 3.5 * P.cab_d and P.GROOVE_TURN_R >= P.CABLE_BEND_R,
             f"trackpad cable: straight plug in {'a roofed' if P.HAS_SLOT_ROOF else 'an open-top'} slot "
             f"{nx1 - nx0:.1f} x {ny1 - ny0:.1f}, then an S-bend of "
             f"radius {P.CABLE_BEND_R:.0f} over {P.tp_s_len:.1f} mm in a tunnel under the divider, turns of radius "
             f"{P.GROOVE_TURN_R:.0f} under the Joro; no bend tighter than {P.CABLE_BEND_R:.0f} mm ({P.CABLE_BEND_R / P.cab_d:.1f} x cable)")
    else:
        wall = P.kb_y0 - ny1
        line(wall >= 0.95, f"trackpad plug notch {nx1 - nx0:.1f} x {ny1 - ny0:.1f} ({P.CAB['C3_tp_plug_type']} plug): "
                           f"{wall:.2f} mm wall left to the Joro pocket (>= 1.0)")
    skin = P.top_z(P.groove[0]) - P.groove_hi
    line(skin >= P.SKIN - 0.01, f"deck skin over the channel under the divider: {skin:.2f} (>= {P.SKIN})")
    if P.DEVICES_FLAT:
        depth = P.KB_FLOOR - P.GROOVE_BASE
        line(depth >= P.cab_d + 0.5 and P.groove_w >= P.cab_d + 0.8 and P.GROOVE_BASE >= 1.0,
             f"cable groove in the Joro's floor: {P.groove_w:.1f} wide x {depth:.1f} deep for a {P.cab_d} cable, "
             f"{P.GROOVE_BASE} of solid under it")
    else:
        hp = P.pass_z - P.COVER_T
        line(hp >= P.cab_d + 0.8, f"passage under the Joro's front edge: {hp:.1f} tall for a {P.cab_d} cable")
        line(P.KB_PAD >= P.cab_d + 0.4, f"under the Joro: {P.KB_PAD:.1f} between the pocket floor and its body at the "
                                        f"back (cable {P.cab_d}); the cable keeps clear of the posts under its feet")
    x0, x1 = P.kb_window[0], P.kb_window[1]
    if P.HAS_TP_SOCKET:
        x0 = min(x0, P.sock_window[0])
    line(P.CORNER_R <= x0 and x1 <= P.W - P.CORNER_R, f"window{'s' if P.HAS_TP_SOCKET else ''} on the flat part of "
                                                      f"the back face ({x0:.1f}..{x1:.1f} within {P.CORNER_R}.."
                                                      f"{P.W - P.CORNER_R:.1f})")
    bot = [f for f in top.faces() if f.center().Z < 0.01 and f.normal_at().Z < -0.99]
    line(len(bot) == 1 and len(bot[0].inner_wires()) == len(P.push_holes),
         f"bottom is one flat face: {len(bot)} face(s), {len(bot[0].inner_wires()) if bot else 0} holes "
         f"(the {len(P.push_holes)} push-out holes), no grooves")


def socket_report(top, kb, tp, kb_plug, kb_cab, tp_cab):
    print("== two USB-C sockets at the back (Joro's own port + the trackpad extension's socket; the 1-to-2 cable "
          "plugs in outside)")
    C = P.CAB
    sw, st, sl = C["C13_tp_socket_width"], C["C14_tp_socket_thickness"], C["C15_tp_socket_length"]
    x0, x1, y0, y1, z0, z1 = P.sock_box
    hs = Dk.box(P.sock_x - sw / 2, P.sock_x + sw / 2, y0 + P.SOCK_FIT, y1 - 0.02, z0 + 0.02, z0 + st)
    v = overlap(hs, top)
    line(v < 0.01, f"socket housing {sw} x {st} x {sl} in its pocket: {v:.2f} mm3 against the dock")
    d = hs.distance_to(kb)
    line(d >= 0.2, f"socket housing under the Joro's back edge: {d:.2f} clear of the Joro (feet and body)")
    out = [(dy, overlap(Pos(0, dy, 0) * hs, top)) for dy in (0.6, 1.0)]
    inn = [(dy, overlap(Pos(0, -dy, 0) * hs, top)) for dy in (0.6, 1.0)]
    lx, lz = P.sock_lips
    line(min(v for _, v in out) > 1.0 and min(v for _, v in inn) > 1.0,
         f"socket can't move: pulling the plug out it hits the lip ({max(lx, 0):.1f} per side"
         + (f", {lz:.1f} top and bottom" if lz > 0.05 else "") + f", {P.SOCK_LIP} thick), pushing the plug in "
         f"it hits the stop in front of it (cable slot {P.groove_w:.0f} wide)")
    if lx < 0.4 and lz < 0.4:
        line(False, "socket lip too small to hold it: the socket housing must be wider or thicker than the "
                    "1-to-2 cable's plug (C13 / C14 vs C1 / C2)")
    v = overlap(kb_cab, top)
    line(v < 0.5, f"both plugs of the 1-to-2 cable reach their sockets through the windows: {v:.2f} mm3 against the dock")
    yf = P.sock_face_y
    hits = [(dy, overlap(Pos(0, dy, 0) * kb_cab, top)) for dy in (3, 8, 15)]
    line(max(v for _, v in hits) < 0.5, "the 1-to-2 cable pulls straight out of both: "
         + ", ".join(f"+{dy} {v:.2f}" for dy, v in hits) + " mm3")
    need, lo, hat, hi = C["C16_tp_cable_length"], P.tray_len_min, P.tray_len_hat, P.tray_len_max
    route = Dk.CABLE_LEN["tp_route"]
    tray_need = need - Dk.CABLE_LEN["tp_head"]                         # the plug's tail -> the tunnel's mouth
    line(lo - 2.0 <= tray_need <= hi, f"extension cable {need:.0f} mm between its plug and its socket: {tray_need:.0f} "
         f"of it in the tray, which takes {lo:.0f}..{hi:.0f} (straight across up to {lo:.0f}, gentle waves up to "
         f"{hat:.0f}, then a loop with turns of R{P.tray_r:.0f}); modelled route {route:.0f}")
    gap = P.KB_FLOOR - P.GROOVE_BASE
    line(gap >= P.cab_d + 0.5, f"tray {P.tray[1] - P.tray[0]:.0f} x {P.tray[3] - P.tray[2]:.0f}, {gap:.1f} deep, clear of "
                               f"the Joro's feet and its push-out hole")
    bad = [f for f in P.kb_feet if not (f[1] + 2 < P.tray[0] or f[0] - 2 > P.tray[1] or f[3] + 2 < P.tray[2]
                                         or f[2] - 2 > P.tray[3])]
    line(not bad, f"no foot over the tray or the socket: {len(bad)} in the way")


def switches_report(top, kb, tp):
    print("== the top face, the bottom and the two switches")
    tf = Dk.top_face(top)
    wires = tf.inner_wires()
    want = [((P.tp_gx0 - P.TP_CLR, P.tp_gy0 - P.TP_CLR, P.tp_gx1 + P.TP_CLR, P.tp_gy1 + P.TP_CLR), "trackpad"),
            (P.kb_open_box, "Joro")]
    got = []
    for w in wires:
        bb = w.bounding_box()
        got.append((bb.min.X, bb.min.Y, bb.max.X, bb.max.Y))
    match = len(got) == 2 and all(any(all(abs(g[i] - b[i]) <= P.PC + 0.15 for i in range(4)) for g in got)
                                  for b, _ in want)
    line(match or P.TOP_NOTCHES, f"top face whole: {len(got)} openings (trackpad and Joro), nothing else cut into it"
         + ("" if match else f" - openings {[tuple(round(v, 1) for v in g) for g in got]}"))
    if not P.CABLES:
        bot = [f for f in top.faces() if f.center().Z < 0.01 and f.normal_at().Z < -0.99]
        line(len(bot) == 1 and len(bot[0].inner_wires()) == len(P.push_holes),
             f"bottom is one flat face: {len(bot)} face(s), {len(bot[0].inner_wires()) if bot else 0} holes "
             f"(the {len(P.push_holes)} push-out holes), no grooves")
    if P.KB_SWITCH[0] is not None and P.KB_BACK_PROTRUSION > 0:   # the knob must not press on the pocket wall
        sx, zs, kp = P.kb_sw_x, P.kb_sw_z, P.KB_BACK_PROTRUSION
        sw = (P.KB_SWITCH[1] or 6.0) / 2
        knob = Dk.box(sx - sw, sx + sw, P.kb_tb - 0.2, P.kb_tb + kp, zs - 1.5, zs + 1.5)
        v = overlap(knob, top)
        line(v < 0.01, f"Joro switch knob ({kp} out of its back, its travel {2 * sw:.0f} wide) clear of the dock: "
                       f"{v:.2f} mm3")
    if P.TP_SWITCH[0] is not None:
        room = P.TP_RING[3] - P.TP_BACK_PROTRUSION
        note(f"trackpad power switch (back edge, x {P.tp_sw_x:.1f}): {room:.1f} of room behind it, nothing presses "
             f"on it; " + ("finger notch from the top" if P.tp_sw_notch is not None else
                           ("not reachable while the trackpad is in: switch it before putting it in (leave it on)"
                            if P.CABLES else "push the trackpad up from below to reach it")))
    if P.tp_sw_notch is not None:
        x0, x1, y0, y1, zb = P.tp_sw_notch
        xs = (x0 + x1) / 2
        probe = Dk.box(xs - 3.0, xs + 3.0, P.tp_gy1 + 1.0, P.tp_gy1 + 5.0, P.tp_sw_z - 1.5, P.H + 2)
        vd, vt = overlap(probe, top), overlap(probe, tp)
        line(vd < 0.01 and vt < 0.01, f"trackpad power switch (x {xs:.1f}, {P.tp_sw_z:.1f} high): finger notch "
                                      f"{x1 - x0:.0f} wide, {y1 - P.tp_gy1:.1f} deep, open from the top down to "
                                      f"{zb:.1f}; probe vs dock / trackpad {vd:.2f} / {vt:.2f} mm3")
    if P.kb_sw_notch is not None:
        x0, x1, y0, y1, zb = P.kb_sw_notch
        sx, zs = P.kb_sw_x, P.kb_sw_z
        probe = Dk.box(sx - 3.0, sx + 3.0, P.kb_tb + 0.6, P.kb_tb + 4.5, zs - 1.5, P.H + 2)
        vd, vk = overlap(probe, top), overlap(probe, kb)
        line(vd < 0.01 and vk < 0.01, f"Joro WIRED / BT switch (x {sx:.1f}, {zs:.1f} high): finger notch {x1 - x0:.0f} "
                                      f"wide, {y1 - P.kb_tb:.1f} deep behind the Joro, open from the top down to "
                                      f"{zb:.1f}, back face left whole; probe vs dock / Joro {vd:.2f} / {vk:.2f} mm3")
    elif P.kb_sw_window is not None:
        sx, zs = P.kb_sw_x, P.kb_sw_z
        x0, x1, z0, z1 = P.kb_sw_window
        probe = Dk.box(sx - 2.0, sx + 2.0, P.kb_tb + 1.2, P.D + 3.0, zs - 1.0, zs + 1.0)
        vd, vk = overlap(probe, top), overlap(probe, kb)
        line(vd < 0.01 and vk < 0.01, f"Joro WIRED / BT switch (x {sx:.1f}, {zs:.1f} high): small window in the back "
                                      f"face {x1 - x0:.0f} x {z1 - z0:.0f}, hidden from the top; the knob is "
                                      f"{P.D - P.kb_tb - P.KB_BACK_PROTRUSION:.1f} in from the back face - a finger nail "
                                      f"or a pen tip; probe vs dock / Joro {vd:.2f} / {vk:.2f} mm3")
    elif P.KB_SWITCH_ACCESS and P.KB_SWITCH[0] is not None:
        sx, zs = P.kb_sw_x, P.kb_sw_z
        probe = Dk.box(sx - 2.0, sx + 2.0, P.kb_tb + 1.2, P.D + 3.0, zs - 1.0, zs + 1.0)
        vd, vk = overlap(probe, top), overlap(probe, kb)
        x0, x1, z0, z1 = P.kb_window
        line(vd < 0.01 and vk < 0.01, f"Joro WIRED / BT switch (x {sx:.1f}, {zs:.1f} high): in the back window next to "
                                      f"the port ({x1 - x0:.1f} x {z1 - z0:.1f}), {P.D - P.kb_tb - P.KB_BACK_PROTRUSION:.1f} "
                                      f"in from the back face - a finger nail or a pen tip; probe vs dock / Joro "
                                      f"{vd:.2f} / {vk:.2f} mm3")


def splitter_report(top, kb, tp, lid, kb_cab, tp_cab, cvr):
    print("== one 1-to-2 cable (splitter in the bay behind the Joro; sizes from measurements.json: splitter)")
    line(lid.is_valid and len(lid.solids()) == 1, f"bay lid: valid single solid, {lid.volume / 1000:.1f} cm3, "
                                                  f"{P.LID_T} thick")
    v = overlap(lid, top)
    line(v < 6.0, f"bay lid vs dock: {v:.2f} mm3 (only its three friction bumps)")
    v = sum(overlap(lid, q) for q in (kb, tp, kb_cab, tp_cab) + ((cvr,) if cvr is not None else ()))
    line(v < 0.01, f"bay lid clear of the Joro, its plug and both cables: {v:.2f} mm3")
    x0, x1, y0, y1 = P.lid_box
    flush = max(abs(_top_at(lid, x, y) - P.top_z(y)) for x in (x0 + 5, x1 - 5) for y in (y0 + 3, y1 - 3))
    line(flush < 0.03, f"bay lid flush with the deck: {flush:.3f}")
    jx, jy, jz = P.spl_jc
    jl, jw, jt = P.spl_j
    bx0, bx1, by0, by1 = P.bay_box
    inside = bx0 < jx - jl / 2 and jx + jl / 2 < bx1 and by0 < jy - jw / 2 and jy + jw / 2 < by1 and \
        jz + jt / 2 < P.top_z(by0) - P.LID_T
    line(inside, f"junction {jl:.0f} x {jw:.0f} x {jt:.0f} sits in the bay ({bx1 - bx0:.0f} x {by1 - by0:.0f}, "
                 f"{P.top_z(by0) - P.LID_T - P.GROOVE_BASE:.1f} tall)")
    for name, need, have in (("trackpad", Dk.CABLE_LEN.get("tp_branch", 0.0), P.SPL["S5_branch_tp_length"]),
                             ("Joro", Dk.CABLE_LEN.get("kb_branch", 0.0), P.SPL["S6_branch_kb_length"])):
        line(have >= need, f"{name} branch: {have:.0f} mm long, the route needs {need:.0f}; "
                           f"{max(have - need, 0):.0f} mm to coil up in the bay")
    note("the WIRED switch on the Joro's back is under the lid too")


def tiles_report(top, cov):
    print("== tiles")
    tiles = {**S.top_tiles(), **S.cover_tiles()}
    lim = P.BED - 2 * P.BED_MARGIN
    tot_top = tot_cov = 0
    for name, t in tiles.items():
        bb = S.print_pose(name, t).bounding_box()
        ok = t.is_valid and len(t.solids()) == 1 and bb.size.X <= lim and bb.size.Y <= lim
        line(ok, f"{name:9s} {bb.size.X:6.1f} x {bb.size.Y:6.1f} x {bb.size.Z:4.1f}  {t.volume / 1000:5.1f} cm3  "
                 f"solids={len(t.solids())}")
        if name.startswith("top"):
            tot_top += t.volume
        else:
            tot_cov += t.volume
    note(f"tiles hold {tot_top / top.volume * 100:.2f}% / {tot_cov / cov.volume * 100:.2f}% of the top case / cover volume "
         f"(the rest is the {P.GAP} joint gap)")

    print("== screw bosses vs seams (every boss and every cover screw must sit in exactly one tile)")
    for bx, by in P.bosses:
        cyl = Pos(bx, by, P.COVER_T) * Cylinder(P.BOSS_R, 5, align=(Align.CENTER, Align.CENTER, Align.MIN))
        owners_t = [n for n, t in S.top_tiles().items() if overlap(cyl, t) > 1.0]
        pad = Pos(bx, by, 0) * Cylinder(4.0, P.COVER_T, align=(Align.CENTER, Align.CENTER, Align.MIN))
        owners_c = [n for n, t in S.cover_tiles().items() if overlap(pad, t) > 1.0]
        ok = len(owners_t) == 1 and len(owners_c) == 1
        if not ok:
            line(False, f"boss ({bx:.1f}, {by:.1f}) in {owners_t} / {owners_c}")
    per_tile = {}
    for bx, by in P.bosses:
        pad = Pos(bx, by, 0) * Cylinder(4.0, P.COVER_T, align=(Align.CENTER, Align.CENTER, Align.MIN))
        for n, t in S.cover_tiles().items():
            if overlap(pad, t) > 1.0:
                per_tile[n] = per_tile.get(n, 0) + 1
        cyl = Pos(bx, by, P.COVER_T) * Cylinder(P.BOSS_R, 5, align=(Align.CENTER, Align.CENTER, Align.MIN))
        for n, t in S.top_tiles().items():
            if overlap(cyl, t) > 1.0:
                per_tile[n] = per_tile.get(n, 0) + 1
    for n in tiles:
        line(per_tile.get(n, 0) >= 3, f"{n}: {per_tile.get(n, 0)} screws")


if __name__ == "__main__":
    sys.exit(main())
