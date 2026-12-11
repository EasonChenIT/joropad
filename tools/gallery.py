"""Product gallery: renders from every side, details, the opening sequence and dimensioned part drawings.

writes docs/gallery/*.png and site/models.json (for the interactive 3D page in site/)
usage: python tools/gallery.py [names...]
"""
import base64, json, math, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cad"))
sys.path.insert(0, HERE)
from build123d import Axis, Pos, export_stl
import params as P
import deck as Dk
from render import render

OUT = os.path.join(HERE, "..", "docs", "gallery" if P.ONE_PIECE else "gallery_" + P.PROFILE)
SITE = os.path.join(HERE, "..", "site")
os.makedirs(OUT, exist_ok=True)

BLACK, BLACK2 = "#3b3d42", "#45474d"                  # MJF PA12 dyed black (lightened so details read)
GREY, GREY2 = "#c9ccd1", "#9fb4c7"                    # light study colours
KB, CAPS, TP, SPR = "#26272a", "#3a3b40", "#ececec", "#d08030"
CAB = "#e07b2c"
cx, cy = P.W / 2, P.D / 2


def png(name):
    return os.path.join(OUT, name + ".png")


def parts():
    top, tray = Dk.top_case(), Dk.cover()
    if getattr(P, "HAS_SLOT_COVER", False):              # show the plug cover plate in place
        top = top.fuse(Dk.slot_cover()).clean()
    if getattr(P, "HAS_SPLITTER", False):                # and the cable bay lid
        top = top.fuse(Dk.bay_lid()).clean()
    kb, caps, tp = Dk.keyboard(), Dk.keycaps(), Dk.trackpad()
    return top, tray, kb, caps, tp


def hinge():
    return Axis((0, P.D, P.COVER_T), (1, 0, 0))


def jobs():
    return jobs_dock() if P.ONE_PIECE else jobs_lid()


def drawings():
    return drawings_dock() if P.ONE_PIECE else drawings_lid()


def jobs_lid():
    top, tray, kb, caps, tp = parts()
    dev = [(kb, KB), (caps, CAPS), (tp, TP)]
    J = {}

    # ---------------- whole deck
    J["01_front_left"] = lambda: render([(top, BLACK), (tray, BLACK2)] + dev, png("01_front_left"),
                                        dict(pos=(cx - 260, -300, 260), target=(cx, cy - 20, 0), fov=30))
    J["02_front_low"] = lambda: render([(top, BLACK), (tray, BLACK2)] + dev, png("02_front_low"),
                                       dict(pos=(cx + 60, -420, 70), target=(cx, cy, 5), fov=30))
    J["03_rear_right"] = lambda: render([(top, BLACK), (tray, BLACK2)] + dev, png("03_rear_right"),
                                        dict(pos=(P.W + 260, P.D + 300, 230), target=(cx, cy, 0), fov=30))
    J["04_left_side"] = lambda: render([(top, GREY, 1, True), (tray, GREY2, 1, True)] + dev, png("04_left_side"),
                                       dict(pos=(-500, cy, 10), target=(0, cy, 10), ortho=34, up=(0, 0, 1)), size=(2400, 320))
    J["05_top_plan"] = lambda: render([(top, BLACK), (tray, BLACK2)] + dev, png("05_top_plan"),
                                      dict(pos=(cx, cy, 600), target=(cx, cy, 0), ortho=max(P.W, P.D) + 15, up=(0, 1, 0)))
    J["06_bottom"] = lambda: render([(tray, GREY2, 1, True), (top, GREY, 1, True)], png("06_bottom"),
                                    dict(pos=(cx - 260, -320, -200), target=(cx, cy, 5), fov=30))

    def exploded(name, pos, tgt):
        lift = lambda s, dz: Pos(0, 0, dz) * s
        render([(lift(top, 80), GREY, 1, True), (lift(kb, 40), KB), (lift(caps, 40), CAPS), (lift(tp, 40), TP),
                (tray, GREY2, 1, True)], png(name), dict(pos=pos, target=tgt, fov=30))
    J["07_exploded_above"] = lambda: exploded("07_exploded_above", (cx - 300, -330, 330), (cx, cy, 40))
    J["08_exploded_below"] = lambda: exploded("08_exploded_below", (cx + 330, -380, -170), (cx, cy, 40))

    # ---------------- the two printed parts on their own
    J["09_lid_top"] = lambda: render([(top, GREY, 1, True)], png("09_lid_top"),
                                     dict(pos=(cx - 240, -280, 280), target=(cx, cy, 0), fov=30))
    J["10_lid_underside"] = lambda: render([(top, GREY, 1, True)] + [(h, SPR) for h in Dk.springs_only()],
                                           png("10_lid_underside"),
                                           dict(pos=(cx + 200, -230, -330), target=(cx, cy, 8), fov=30))
    J["11_lid_underside_plan"] = lambda: render([(top, GREY, 1, True)] + [(h, SPR) for h in Dk.springs_only()],
                                                png("11_lid_underside_plan"),
                                                dict(pos=(cx, cy, -600), target=(cx, cy, 0), ortho=max(P.W, P.D) + 15, up=(0, 1, 0)))
    J["12_tray_top"] = lambda: render([(tray, GREY2, 1, True)], png("12_tray_top"),
                                      dict(pos=(cx - 220, -280, 260), target=(cx, cy, 0), fov=30))
    J["13_tray_bottom"] = lambda: render([(tray, GREY2, 1, True)], png("13_tray_bottom"),
                                         dict(pos=(cx, cy, -600), target=(cx, cy, 0), ortho=max(P.W, P.D) + 15, up=(0, 1, 0)))

    # ---------------- opening sequence (both devices stay in the lid, held by the springs)
    def opened(name, ang):
        h = hinge()
        render([(tray, GREY2, 1, True), (top.rotate(h, -ang), GREY, 1, True), (kb.rotate(h, -ang), KB),
                (caps.rotate(h, -ang), CAPS), (tp.rotate(h, -ang), TP)], png(name),
               dict(pos=(cx - 380, -330, 230), target=(cx, cy, 40), fov=32))
    J["14_open_25"] = lambda: opened("14_open_25", 25)
    J["15_open_70"] = lambda: opened("15_open_70", 70)

    # ---------------- details
    def snap_section():
        sx = P.SNAP_X[0]
        c = Dk.box(sx - 0.1, sx + 40, -2, 30, -1, 25)
        render([(top & c, GREY, 1, True), (tray & c, GREY2, 1, True)], png("16_snap_section"),
               dict(pos=(sx - 200, 10, 9), target=(sx, 10, 9), ortho=24, up=(0, 0, 1)), size=(1200, 900))
    J["16_snap_section"] = snap_section

    def hook_section():
        hx = P.HOOK_X[1]
        c = Dk.box(hx - 0.1, hx + 40, P.D - 22, P.D + 2, -1, 25)
        render([(top & c, GREY, 1, True), (tray & c, GREY2, 1, True), (kb & c, KB)], png("17_hook_section"),
               dict(pos=(hx - 200, P.D - 9, 9), target=(hx, P.D - 9, 9), ortho=24, up=(0, 0, 1)), size=(1200, 900))
    J["17_hook_section"] = hook_section

    def kb_springs():
        c = Dk.box(-1, 60, P.kb_y0 - 5, P.D + 1, -1, 25)
        render([(top & c, GREY, 1, True)] + [(h & c, SPR) for h in Dk.springs_only()], png("18_kb_springs"),
               dict(pos=(110, P.kb_y0 - 60, -90), target=(10, P.kb_y0 + 70, 12), fov=32))
    J["18_kb_springs"] = kb_springs

    def tp_springs():
        c = Dk.box(P.tp_gx0 - 15, P.tp_gx0 + 70, -1, P.cf + 6, -1, 25)
        render([(top & c, GREY, 1, True)] + [(h & c, SPR) for h in Dk.springs_only()] + [(tp & c, TP, 0.45)],
               png("19_tp_springs"), dict(pos=(P.tp_gx0 + 120, -40, -80), target=(P.tp_gx0 + 20, 55, 14), fov=32))
    J["19_tp_springs"] = tp_springs

    def pin_section():
        px, py = P.PIN_POS[0]
        c = Dk.box(px - 12, px + 12, py - 0.05, py + 20, -1, 25)
        render([(top & c, GREY, 1, True), (tray & c, GREY2, 1, True)], png("20_pin_section"),
               dict(pos=(px, py - 200, 6), target=(px, py, 6), ortho=16, up=(0, 0, 1)), size=(1200, 900))
    J["20_pin_section"] = pin_section

    J["21_finger_notch"] = lambda: render([(top, BLACK, 1, True), (tray, BLACK2, 1, True)], png("21_finger_notch"),
                                          dict(pos=(cx + 25, -70, -10), target=(cx, 2, 3), fov=30))

    def key_corner():
        render([(top, GREY, 1, True), (kb, KB), (caps, "#55575d")], png("22_key_corner"),
               dict(pos=(P.kf_x0 + 95, P.kf_y0 - 110, 120), target=(P.kf_x0 + 25, P.kf_y0 + 15, P.H), fov=30))
    J["22_key_corner"] = key_corner

    def tp_corner():
        render([(top, BLACK, 1, True), (tp, TP)], png("23_trackpad_corner"),
               dict(pos=(P.tp_gx0 + 45, P.tp_gy0 - 35, 55), target=(P.tp_gx0 + 6, P.tp_gy0 + 8, P.H), fov=30))
    J["23_trackpad_corner"] = tp_corner

    def long_section():
        xc = P.W / 2 + 0.6
        c = Dk.box(-10, xc, -10, P.D + 10, -10, 60)
        render([(top & c, GREY, 1, True), (tray & c, GREY2, 1, True), (kb & c, KB), (caps & c, CAPS), (tp & c, TP)],
               png("24_long_section"), dict(pos=(xc + 500, P.D / 2, 10), target=(xc, P.D / 2, 10), ortho=30,
                                           up=(0, 0, 1)), size=(2400, 300))
    J["24_long_section"] = long_section

    def cross_section():
        yc = P.kb_fy + 50.0
        c = Dk.box(-10, P.W + 10, yc, P.D + 10, -10, 60)
        render([(top & c, GREY, 1, True), (tray & c, GREY2, 1, True), (kb & c, KB), (caps & c, CAPS)]
               + [(h & c, SPR) for h in Dk.springs_only()],
               png("25_cross_section"), dict(pos=(P.W / 2, yc - 500, 10), target=(P.W / 2, yc, 10), ortho=34,
                                            up=(0, 0, 1)), size=(2400, 330))
    J["25_cross_section"] = cross_section

    # ---------------- ortho views for the dimensioned drawings
    S = 4.0                                                # px per mm
    def ortho(name, shapes, pos, tgt, up, w_mm, h_mm):
        render(shapes, png(name), dict(pos=pos, target=tgt, ortho=h_mm, up=up), size=(int(w_mm * S), int(h_mm * S)))
    J["v_lid_top"] = lambda: ortho("v_lid_top", [(top, GREY, 1, True)], (cx, cy, 600), (cx, cy, 0), (0, 1, 0), P.W + 20, P.D + 20)
    J["v_lid_front"] = lambda: ortho("v_lid_front", [(top, GREY, 1, True), (tray, GREY2, 1, True)], (cx, -600, P.H / 2),
                                     (cx, 0, P.H / 2), (0, 0, 1), P.W + 20, 40)
    J["v_lid_side"] = lambda: ortho("v_lid_side", [(top, GREY, 1, True), (tray, GREY2, 1, True)], (P.W + 600, cy, P.H / 2),
                                    (P.W, cy, P.H / 2), (0, 0, 1), P.D + 20, 40)   # +y (back) on the right
    J["v_tray_top"] = lambda: ortho("v_tray_top", [(tray, GREY2, 1, True)], (cx, cy, 600), (cx, cy, 0), (0, 1, 0), P.W + 20, P.D + 20)
    return J


# ---------------------------------------------------------------- dimensioned drawings
def sheet(name, title, views, dims, w, h):
    """views: [(png, x, y, w, h, label)]; dims: callables(svg) drawing on top. Renders to docs/gallery/name.png."""
    sys.path.insert(0, HERE)
    from measure_diagrams import Svg
    s = Svg(w, h, title)
    for f, x, y, vw, vh, label in views:
        data = base64.b64encode(open(f, "rb").read()).decode()
        s.add(f'<image href="data:image/png;base64,{data}" x="{x}" y="{y}" width="{vw}" height="{vh}"/>')
        s.text(x, y - 10, label, 17, weight="bold")
    for d in dims:
        d(s)
    s.text(20, h - 16, "单位 mm。尺寸来自当前参数（设备尺寸尚为估计值，实测后会更新）。", 14)
    svg_path = os.path.join(OUT, name + ".svg")
    open(svg_path, "w", encoding="utf-8").write(s.svg())
    js = """
const { chromium } = require('playwright');
(async () => {
  const [svg, out, w, h] = process.argv.slice(-4);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: 2 });
  await p.setContent(`<html><body style="margin:0">${require('fs').readFileSync(svg, 'utf8')}</body></html>`);
  await p.screenshot({ path: out, clip: { x: 0, y: 0, width: +w, height: +h } });
  await b.close();
})();
"""
    subprocess.run(["node", "-e", js, svg_path, png(name), str(w), str(h)], check=True)
    os.remove(svg_path)


def drawings_lid():
    S = 4.0
    f = lambda v: f"{v:.1f}"
    # lid sheet: top view (plan), front view, right side view
    tw, th = (P.W + 20) * S, (P.D + 20) * S
    ox, oy = 60, 90                                        # top view origin on the sheet (top-left of image)
    X = lambda x: ox + tw / 2 + (x - P.W / 2) * S         # model x -> sheet px (top view)
    Y = lambda y: oy + th / 2 - (y - P.D / 2) * S         # model y -> sheet px (top view)
    fy0 = oy + th + 90                                     # front view
    FZ = lambda z: fy0 + 40 * S / 2 - (z - P.H / 2) * S
    side_w, side_h = (P.D + 20) * S, 40 * S                # right side view (camera on +x looking at -x: +y is right)
    sx0, sy0 = ox + (tw - side_w) / 2, fy0 + 40 * S + 90
    SY = lambda y: sx0 + side_w / 2 + (y - P.D / 2) * S
    SZ = lambda z: sy0 + side_h / 2 - (z - P.H / 2) * S
    kf = (P.kf_x0, P.kf_y0, P.kf_x1, P.kf_y1)
    to = (P.tp_gx0 - P.TP_CLR, P.tp_gy0 - P.TP_CLR, P.tp_gx1 + P.TP_CLR, P.tp_gy1 + P.TP_CLR)

    def lid_dims(s):
        s.dim(X(0), Y(P.D) - 30, X(P.W), Y(P.D) - 30, f"总宽 {f(P.W)}", side=-1)
        s.dim(X(P.W) + 40, Y(P.D), X(P.W) + 40, Y(0), f"总深 {f(P.D)}", side=-1, off=60)
        s.dim(X(to[0]), Y(to[1]) + 34, X(to[2]), Y(to[1]) + 34, f"触控板开口 {f(to[2] - to[0])}", side=1)
        s.dim(X(to[2]) + 30, Y(to[3]), X(to[2]) + 30, Y(to[1]), f"{f(to[3] - to[1])}", side=-1, off=24)
        s.dim(X(to[0]) - 30, Y(0), X(to[0]) - 30, Y(to[1]), f"{f(to[1])}", side=1, off=18)
        s.dim(X(kf[0]), Y(kf[3]) + 40, X(kf[2]), Y(kf[3]) + 40, f"键区开口 {f(kf[2] - kf[0])}", side=1)
        s.dim(X(kf[0]) + 30, Y(kf[3]), X(kf[0]) + 30, Y(kf[1]), f"{f(kf[3] - kf[1])}", side=1, off=24)
        s.dim(X(kf[2]) - 30, Y(kf[1]), X(kf[2]) - 30, Y(to[3]), f"{f(kf[1] - to[3])}", side=1, off=20)
        s.dim(X(P.W) + 60, FZ(0), X(P.W) + 60, FZ(P.H_BACK), "", side=-1)
        s.text(X(P.W) + 80, FZ(P.H_BACK / 2) + 6, f"后端高 {f(P.H_BACK)}", 17, "#c0392b", weight="bold")
        s.text(X(P.W) + 80, FZ(0) + 30, f"其中底盘 {f(P.COVER_T)}", 15, "#c0392b")
        # side view: the wedge
        s.dim(SY(0) - 40, SZ(0), SY(0) - 40, SZ(P.H_FRONT), "", side=1)
        s.text(SY(0) - 60, SZ(P.H_FRONT / 2) + 6, f"前端高 {f(P.H_FRONT)}", 17, "#c0392b", anchor="end", weight="bold")
        s.dim(SY(P.D) + 40, SZ(0), SY(P.D) + 40, SZ(P.H_BACK), "", side=-1)
        s.text(SY(P.D) + 60, SZ(P.H_BACK / 2) + 6, f"后端高 {f(P.H_BACK)}", 17, "#c0392b", weight="bold")
        s.text(SY(P.D / 2), SZ(P.H_BACK) - 22, f"顶面前低后高，坡度 {math.degrees(P.theta):.2f}°（每 100 mm 升高 "
                                              f"{100 * P.tan_th:.1f} mm）", 16, "#c0392b", anchor="middle")
        s.text(SY(0), SZ(0) + 34, "← 前（手腕）", 15)
        s.text(SY(P.D), SZ(0) + 34, "后（键盘）→", 15, anchor="end")
        s.text(X(0), sy0 + side_h + 50, f"触控板玻璃比面板低 {P.TP_DROP}（与面板平行），开口四周缝 {P.TP_CLR}；键帽四周缝 "
                                        f"{P.KEY_CLR}。前缘正中是开盖用的手指凹口。", 15)
    views = [(png("v_lid_top"), ox, oy, tw, th, "俯视图（上壳，顶面朝上）"),
             (png("v_lid_front"), ox, fy0, tw, 40 * S, "主视图（从前面看，含底盘）"),
             (png("v_lid_side"), sx0, sy0, side_w, side_h, "右视图（从右边看，含底盘）：楔形")]
    sheet("D1_lid_drawing", "部件图 1　上壳（MJF PA12，1 件）", views, [lid_dims], int(ox + tw + 300), int(sy0 + side_h + 90))

    # tray sheet
    def tray_dims(s):
        s.dim(X(0), Y(P.D) - 30, X(P.W), Y(P.D) - 30, f"总宽 {f(P.W)}", side=-1)
        s.dim(X(P.W) + 40, Y(P.D), X(P.W) + 40, Y(0), f"总深 {f(P.D)}", side=-1, off=60)
        for sx in P.SNAP_X:
            s.text(X(sx), Y(0) + 40, "卡扣", 15, anchor="middle")
        s.dim(X(0), Y(0) + 70, X(P.SNAP_X[0]), Y(0) + 70, f"{f(P.SNAP_X[0])}", side=1)
        for hx in P.HOOK_X:
            s.text(X(hx), Y(P.D) + 50, "挂钩", 15, anchor="middle")
        s.text(X(P.kb_rails[1]) + 10, Y((P.kb_fy + P.kb_end) / 2), "键盘支撑条（5 条）", 15)
        for px, py in P.PIN_POS:
            s.text(X(px) + 14, Y(py) + 5, "定位销", 14)
        s.text(X(0), Y(0) + 120, f"底板厚 {P.COVER_T}；触控板的支撑条在上壳里；卡扣臂 {P.SNAP_T} × {P.SNAP_W} × {f(P.snap_l)}"
                                  f"（厚 × 宽 × 高）。", 15)
    views = [(png("v_tray_top"), ox, oy, tw, th, "俯视图（底盘，内侧朝上）")]
    sheet("D2_tray_drawing", "部件图 2　底盘（MJF PA12，1 件）", views, [tray_dims], int(ox + tw + 300), int(oy + th + 160))



# ---------------------------------------------------------------- one-piece dock (service profile)
def jobs_dock():
    top, _, kb, caps, tp = parts()
    dev = [(kb, KB), (caps, CAPS), (tp, TP)]
    lift = lambda sh, dz: Pos(0, 0, dz) * sh
    J = {}
    # ---------------- with the devices
    J["01_front_left"] = lambda: render([(top, BLACK)] + dev, png("01_front_left"),
                                        dict(pos=(cx - 260, -300, 260), target=(cx, cy - 20, 0), fov=30))
    J["02_front_low"] = lambda: render([(top, BLACK)] + dev, png("02_front_low"),
                                       dict(pos=(cx + 60, -420, 70), target=(cx, cy, 5), fov=30))
    J["03_rear_right"] = lambda: render([(top, BLACK)] + dev, png("03_rear_right"),
                                        dict(pos=(P.W + 260, P.D + 300, 230), target=(cx, cy, 0), fov=30))
    J["04_left_side"] = lambda: render([(top, GREY, 1, True)] + dev, png("04_left_side"),
                                       dict(pos=(-500, cy, 10), target=(0, cy, 10), ortho=34, up=(0, 0, 1)), size=(2400, 320))
    J["05_top_plan"] = lambda: render([(top, BLACK)] + dev, png("05_top_plan"),
                                      dict(pos=(cx, cy, 600), target=(cx, cy, 0), ortho=max(P.W, P.D) + 15, up=(0, 1, 0)))
    J["06_bottom"] = lambda: render([(top, GREY, 1, True), (kb, KB), (tp, TP)], png("06_bottom"),
                                    dict(pos=(cx - 260, -320, -200), target=(cx, cy, 5), fov=30))
    J["07_drop_in"] = lambda: render([(top, GREY, 1, True), (lift(kb, 45), KB), (lift(caps, 45), CAPS),
                                      (lift(tp, 30), TP)], png("07_drop_in"),
                                     dict(pos=(cx - 300, -330, 330), target=(cx, cy, 25), fov=30))
    J["08_push_out"] = lambda: render([(top, GREY, 1, True), (lift(kb, 9), KB), (lift(caps, 9), CAPS), (lift(tp, 7), TP)],
                                      png("08_push_out"), dict(pos=(cx - 260, -300, 200), target=(cx, cy - 10, 5), fov=30))
    # ---------------- the dock on its own
    J["09_dock_empty"] = lambda: render([(top, GREY, 1, True)], png("09_dock_empty"),
                                        dict(pos=(cx - 220, -260, 300), target=(cx, cy, 0), fov=30))
    J["10_dock_plan"] = lambda: render([(top, GREY, 1, True)], png("10_dock_plan"),
                                       dict(pos=(cx, cy, 600), target=(cx, cy, 0), ortho=max(P.W, P.D) + 15, up=(0, 1, 0)))
    J["11_dock_underside"] = lambda: render([(top, GREY, 1, True)], png("11_dock_underside"),
                                            dict(pos=(cx + 150, -250, -330), target=(cx, cy, 5), fov=30))
    J["12_dock_underside_plan"] = lambda: render([(top, GREY, 1, True)], png("12_dock_underside_plan"),
                                                 dict(pos=(cx, cy, -600), target=(cx, cy, 0), ortho=max(P.W, P.D) + 15, up=(0, 1, 0)))
    J["13_dock_black"] = lambda: render([(top, BLACK, 1, True)], png("13_dock_black"),
                                        dict(pos=(cx + 240, -250, 260), target=(cx, cy, 0), fov=30))

    # ---------------- details
    cab = [(c, CAB) for c in Dk.cables()] if P.CABLES else []
    if P.SPRINGS:
        def kb_springs():
            c = Dk.box(-1, 70, P.kb_y0 - 3, P.D + 1, -1, 30)
            render([(top & c, GREY, 1, True)] + [(h & c, SPR) for h in Dk.springs_only()], png("14_kb_springs"),
                   dict(pos=(95, P.kb_y0 + 40, 60), target=(4, P.kb_y0 + 60, 9), fov=32))
        J["14_kb_springs"] = kb_springs

        def tp_springs():
            c = Dk.box(P.tp_gx0 - 15, P.tp_gx0 + 75, -1, P.cf + 6, -1, 30)
            render([(top & c, GREY, 1, True)] + [(h & c, SPR) for h in Dk.springs_only()], png("15_tp_springs"),
                   dict(pos=(P.tp_gx0 + 95, 95, 70), target=(P.tp_gx0 + 5, 30, 6), fov=32))
        J["15_tp_springs"] = tp_springs
    if P.CABLES:
        J["14_cable_xray"] = lambda: render([(top, GREY, 0.35), (kb, KB, 0.25), (tp, TP, 0.35)] + cab, png("14_cable_xray"),
                                            dict(pos=(cx, cy, 600), target=(cx, cy, 0), ortho=max(P.W, P.D) + 15, up=(0, 1, 0)),
                                            size=(1500, 1300))
        J["15_cable_path"] = lambda: render([(top, GREY, 1, True)] + cab, png("15_cable_path"),
                                            dict(pos=(-120, -200, 260), target=(cx - 40, cy + 20, 0), fov=30))

    def under_section():                                  # across the Joro at mid-depth, round the cable lane
        y = (P.kb_fy + P.kb_by) / 2
        xc = P.lane_x if P.CABLES else P.W / 2
        c = Dk.box(xc - 45, xc + 45, y, P.D + 1, -1, 30)
        render([(top & c, GREY, 1, True), (kb & c, KB), (caps & c, CAPS)] + [(q & c, CAB) for q, _ in cab],
               png("16_under_section"), dict(pos=(xc, y - 200, 9), target=(xc, y, 9), ortho=30, up=(0, 0, 1)),
               size=(1600, 700))
    J["16_under_section"] = under_section

    def back_section():
        x = (P.sock_x if getattr(P, "HAS_TP_SOCKET", False) else         # through the trackpad's socket
             P.kb_sw_x if getattr(P, "kb_sw_window", None) is not None else P.kb_port)   # / the switch window
        c = Dk.box(x, P.W + 1, P.D - 26, P.D + 30, -1, 30)
        render([(top & c, GREY, 1, True), (kb & c, KB), (caps & c, CAPS)] + [(q & c, CAB) for q, _ in cab]
               + [(h & c, SPR) for h in Dk.springs_only()],
               png("17_back_section"), dict(pos=(x - 200, P.D - 2, 10), target=(x, P.D - 2, 10), ortho=34,
                                           up=(0, 0, 1)), size=(1200, 900))
    J["17_back_section"] = back_section

    def hole_section():
        x, y = P.push_holes[1]
        c = Dk.box(x, P.W + 1, -1, P.cf + 8, -5, 30)
        render([(top & c, GREY, 1, True), (tp & c, TP)], png("18_hole_section"),
               dict(pos=(x - 300, y, 6), target=(x, y, 6), ortho=30, up=(0, 0, 1)), size=(2000, 500))
    J["18_hole_section"] = hole_section

    def palm_section():
        y = 50.0
        c = Dk.box(-1, P.tp_gx0 + 25, y, P.D + 1, -1, 30)
        render([(top & c, GREY, 1, True), (tp & c, TP)], png("19_palm_section"),
               dict(pos=(45, y - 300, 4), target=(45, y, 6), ortho=24, up=(0, 0, 1)), size=(2000, 450))
    J["19_palm_section"] = palm_section

    J["20_key_corner"] = lambda: render([(top, GREY, 1, True), (kb, KB), (caps, "#55575d")], png("20_key_corner"),
                                        dict(pos=(P.kb_jx0 + 70, P.kb_y0 - 90, 95), target=(P.kb_jx0 + 10, P.kb_y0 + 15,
                                             P.top_z(P.kb_y0)), fov=30))
    J["21_trackpad_corner"] = lambda: render([(top, BLACK, 1, True), (tp, TP)], png("21_trackpad_corner"),
                                             dict(pos=(P.tp_gx0 + 45, P.tp_gy0 - 35, 55),
                                                  target=(P.tp_gx0 + 6, P.tp_gy0 + 8, P.top_z(P.tp_gy0)), fov=30))

    def long_section():
        xc = P.W / 2 + 0.6
        c = Dk.box(-10, xc, -10, P.D + 10, -10, 60)
        render([(top & c, GREY, 1, True), (kb & c, KB), (caps & c, CAPS), (tp & c, TP)],
               png("22_long_section"), dict(pos=(xc + 500, P.D / 2, 10), target=(xc, P.D / 2, 10), ortho=30,
                                           up=(0, 0, 1)), size=(2400, 300))
    J["22_long_section"] = long_section

    def cross_section():
        yc = P.kb_fy + 20.0
        c = Dk.box(-10, P.W + 10, yc, P.D + 10, -10, 60)
        render([(top & c, GREY, 1, True), (kb & c, KB), (caps & c, CAPS)] + [(q & c, CAB) for q, _ in cab]
               + [(h & c, SPR) for h in Dk.springs_only()],
               png("23_cross_section"), dict(pos=(P.W / 2, yc - 500, 10), target=(P.W / 2, yc, 10), ortho=34,
                                            up=(0, 0, 1)), size=(2400, 330))
    J["23_cross_section"] = cross_section

    # ---------------- the hidden switch window (no cables)
    if getattr(P, "kb_sw_window", None) is not None:
        J["25_switch_window"] = lambda: render([(top, BLACK), (kb, KB), (caps, CAPS), (tp, TP)], png("25_switch_window"),
                                               dict(pos=(P.kb_sw_x + 70, P.D + 120, 45),
                                                    target=(P.kb_sw_x - 10, P.D - 4, P.kb_sw_z - 2), fov=30))

    # ---------------- charging cables
    if P.CABLES:
        J["24_cables"] = lambda: render([(top, BLACK)] + dev + cab, png("24_cables"),
                                        dict(pos=(-170, -230, 260), target=(cx - 20, cy + 10, 0), fov=30))
        J["25_back_window"] = lambda: render([(top, BLACK), (kb, KB), (caps, CAPS), (tp, TP)] + cab, png("25_back_window"),
                                             dict(pos=(P.kb_port - 120, P.D + 220, 140),
                                                  target=(P.kb_port + 60, P.D - 20, 5), fov=30))
        nx0, nx1, ny0, ny1, nzb = P.tp_notch
        bare = Dk.top_case()                                  # the dock without its cover plate
        cvr = [(lift(Dk.slot_cover(), 45), GREY2)] if P.HAS_SLOT_COVER else []
        if P.HAS_SLOT_ROOF:    # trackpad in, Joro out: the plug sits in the bay at the tunnel's mouth, ready to push
            run = P.kb_y0 - P.tp_port_y + 2.0
            tail = Dk._rod([(P.tp_port, P.tp_port_y + run + P.CAB["C4_tp_plug_depth"] - 1.0, P.tp_port_z),
                            (P.tp_port, P.tp_port_y + run + P.CAB["C4_tp_plug_depth"] + 40.0, P.tp_port_z + 6.0)],
                           P.cab_d / 2)
            J["26_tp_cable_notch"] = lambda: render(
                [(bare, GREY, 1, True), (tp, TP), (Pos(0, run, 0) * Dk.cables()[2], CAB), (tail, CAB)],
                png("26_tp_cable_notch"), dict(pos=(P.tp_port - 90, P.kb_y0 + 120, 120),
                                               target=(P.tp_port, P.kb_y0 - 5, 5), fov=32))
        else:
          J["26_tp_cable_notch"] = lambda: render(           # seen from behind, Joro left out, trackpad half-way in
            [(bare, GREY, 1, True), (lift(tp, 30), TP)] + [(lift(c, 30), CAB) for c in Dk.cables()[2:3]]
            + [(c, CAB) for c in Dk.cables()[3:4]] + cvr,
            png("26_tp_cable_notch"), dict(pos=((nx0 + nx1) / 2 - 110, ny1 + 150, 150),
                                           target=((nx0 + nx1) / 2 - 20, ny0 - 10, 12), fov=32))

        if getattr(P, "HAS_TP_SOCKET", False):
            sx = P.sock_x
            J["27_socket_tray"] = lambda: render(            # Joro lifted: tray, extension cable, socket, 1-to-2 plugs
                [(bare, GREY, 1, True), (lift(kb, 70), KB), (lift(caps, 70), CAPS), (tp, TP)] + cab,
                png("27_socket_tray"), dict(pos=(sx + 110, P.D + 170, 190), target=(sx - 50, P.D - 60, 5), fov=32))
            if P.TOP_NOTCHES:
                J["30_tp_switch"] = lambda: render(          # finger notch at the trackpad's power switch
                    [(bare, GREY, 1, True), (tp, TP), (kb, KB), (caps, CAPS)] + cab,
                    png("30_tp_switch"), dict(pos=(P.tp_sw_notch[0] + 60, P.tp_gy1 + 95, 85),
                                              target=((P.tp_sw_notch[0] + P.tp_sw_notch[1]) / 2, P.tp_gy1 + 2, 6),
                                              fov=30))
                J["31_kb_switch"] = lambda: render(          # finger notch at the Joro's WIRED / BT switch
                    [(bare, GREY, 1, True), (kb, KB), (caps, CAPS), (tp, TP)] + cab,
                    png("31_kb_switch"), dict(pos=(P.kb_sw_x - 70, P.kb_tb - 90, 95),
                                              target=(P.kb_sw_x, P.kb_tb + 2, 14), fov=30))
            J["32_back_sockets"] = lambda: render(           # the back without the 1-to-2 cable: two sockets
                [(top, BLACK), (kb, KB), (caps, CAPS), (tp, TP), (Dk.cables()[3], CAB)], png("32_back_sockets"),
                dict(pos=((P.sock_x + P.kb_port) / 2 - 30, P.D + 150, 40),
                     target=((P.sock_x + P.kb_port) / 2 + 8, P.D - 5, 12), fov=28))

        if P.HAS_SPLITTER:
            bx0, bx1, by0, by1 = P.bay_box
            J["27_cable_bay"] = lambda: render(              # lid lifted: Joro plug, junction, trunk
                [(bare, GREY, 1, True), (kb, KB), (caps, CAPS), (lift(Dk.bay_lid(), 40), GREY2)]
                + ([(Dk.slot_cover(), GREY)] if P.HAS_SLOT_COVER else []) + [(c, CAB) for c in Dk.cables()],
                png("27_cable_bay"), dict(pos=((bx0 + bx1) / 2 - 60, by1 + 150, 170),
                                          target=((bx0 + bx1) / 2, (by0 + by1) / 2, 8), fov=32))

        def drop_section():
            x = sum(P.tp_drop) / 2
            c = Dk.box(x, P.W + 1, P.tp_gy1 - 25, P.kb_y0 + 25, -1, 30)
            render([(top & c, GREY, 1, True), (tp & c, TP), (kb & c, KB), (caps & c, CAPS)]
                   + [(q & c, CAB) for q, _ in cab], png("28_drop_section"),
                   dict(pos=(x - 200, P.kb_y0 - 2, 8), target=(x, P.kb_y0 - 2, 8), ortho=34, up=(0, 0, 1)),
                   size=(1400, 900))
        J["28_drop_section"] = drop_section

        def notch_section():
            x = P.tp_port - 4.0
            c = Dk.box(x, P.W + 1, P.tp_gy1 - 25, P.kb_y0 + 15, -1, 30)
            render([(top & c, GREY, 1, True), (tp & c, TP), (kb & c, KB), (caps & c, CAPS)]
                   + [(q & c, CAB) for q, _ in cab], png("29_notch_section"),
                   dict(pos=(x - 200, P.tp_gy1 + 5, 8), target=(x, P.tp_gy1 + 5, 8), ortho=30, up=(0, 0, 1)),
                   size=(1400, 900))
        J["29_notch_section"] = notch_section

    # ---------------- ortho views for the dimensioned drawings
    S = 4.0
    def ortho(name, shapes, pos, tgt, up, w_mm, h_mm):
        render(shapes, png(name), dict(pos=pos, target=tgt, ortho=h_mm, up=up), size=(int(w_mm * S), int(h_mm * S)))
    J["v_dock_top"] = lambda: ortho("v_dock_top", [(top, GREY, 1, True)], (cx, cy, 600), (cx, cy, 0), (0, 1, 0), P.W + 20, P.D + 20)
    J["v_dock_bottom"] = lambda: ortho("v_dock_bottom", [(top, GREY, 1, True)], (cx, cy, -600), (cx, cy, 0), (0, 1, 0),
                                       P.W + 20, P.D + 20)
    J["v_dock_front"] = lambda: ortho("v_dock_front", [(top, GREY, 1, True)], (cx, -600, P.H / 2), (cx, 0, P.H / 2),
                                      (0, 0, 1), P.W + 20, 40)
    J["v_dock_side"] = lambda: ortho("v_dock_side", [(top, GREY, 1, True)], (P.W + 600, cy, P.H / 2), (P.W, cy, P.H / 2),
                                     (0, 0, 1), P.D + 20, 40)   # +y (back) on the right
    J["v_dock_back"] = lambda: ortho("v_dock_back", [(top, GREY, 1, True)], (cx, P.D + 600, P.H / 2), (cx, P.D, P.H / 2),
                                     (0, 0, 1), P.W + 20, 40)   # seen from behind: x runs right to left
    return J


def drawings_dock():
    S = 4.0
    f = lambda v: f"{v:.1f}"
    tw, th = (P.W + 20) * S, (P.D + 20) * S
    ox, oy = 60, 90
    X = lambda x: ox + tw / 2 + (x - P.W / 2) * S          # top view
    Y = lambda y: oy + th / 2 - (y - P.D / 2) * S
    fy0 = oy + th + 90                                      # front view
    FZ = lambda z: fy0 + 40 * S / 2 - (z - P.H / 2) * S
    side_w, side_h = (P.D + 20) * S, 40 * S                 # right side view: +y (back) on the right
    sx0, sy0 = ox + (tw - side_w) / 2, fy0 + 40 * S + 90
    SY = lambda y: sx0 + side_w / 2 + (y - P.D / 2) * S
    SZ = lambda z: sy0 + side_h / 2 - (z - P.H / 2) * S
    to = (P.tp_gx0 - P.TP_CLR, P.tp_gy0 - P.TP_CLR, P.tp_gx1 + P.TP_CLR, P.tp_gy1 + P.TP_CLR)
    ko = P.kb_open_box

    def dims(s):
        s.dim(X(0), Y(P.D) - 30, X(P.W), Y(P.D) - 30, f"总宽 {f(P.W)}", side=-1)
        s.dim(X(P.W) + 40, Y(P.D), X(P.W) + 40, Y(0), f"总深 {f(P.D)}", side=-1, off=60)
        s.dim(X(ko[0]), Y(ko[3]) + 40, X(ko[2]), Y(ko[3]) + 40, f"键盘开口 {f(ko[2] - ko[0])}", side=1)
        s.dim(X(ko[0]) + 40, Y(ko[3]), X(ko[0]) + 40, Y(ko[1]), f"{f(ko[3] - ko[1])}", side=1, off=24)
        s.dim(X(to[0]), Y(to[1]) + 34, X(to[2]), Y(to[1]) + 34, f"触控板开口 {f(to[2] - to[0])}", side=1)
        s.dim(X(to[2]) + 30, Y(to[3]), X(to[2]) + 30, Y(to[1]), f"{f(to[3] - to[1])}", side=-1, off=24)
        s.dim(X(to[0]) - 30, Y(0), X(to[0]) - 30, Y(to[1]), f"{f(to[1])}", side=1, off=18)
        s.dim(X(to[2]) + 60, Y(ko[1]), X(to[2]) + 60, Y(to[3]), f"隔断 {f(ko[1] - to[3])}", side=-1, off=34)
        s.dim(X(P.W) + 60, FZ(0), X(P.W) + 60, FZ(P.H_BACK), "", side=-1)
        s.text(X(P.W) + 80, FZ(P.H_BACK / 2) + 6, f"后端高 {f(P.H_BACK)}", 17, "#c0392b", weight="bold")
        s.dim(SY(0) - 40, SZ(0), SY(0) - 40, SZ(P.H_FRONT), "", side=1)
        s.text(SY(0) - 60, SZ(P.H_FRONT / 2) + 6, f"前端高 {f(P.H_FRONT)}", 17, "#c0392b", anchor="end", weight="bold")
        s.dim(SY(P.D) + 40, SZ(0), SY(P.D) + 40, SZ(P.H_BACK), "", side=-1)
        s.text(SY(P.D) + 60, SZ(P.H_BACK / 2) + 6, f"后端高 {f(P.H_BACK)}", 17, "#c0392b", weight="bold")
        s.text(SY(P.D / 2), SZ(P.H_BACK) - 22, f"顶面前低后高，坡度 {math.degrees(P.theta):.2f}°（每 100 mm 升高 "
                                              f"{100 * P.tan_th:.1f} mm）", 16, "#c0392b", anchor="middle")
        s.text(SY(0), SZ(0) + 34, "← 前（手腕）", 15)
        s.text(SY(P.D), SZ(0) + 34, "后（键盘）→", 15, anchor="end")
        s.text(X(0), sy0 + side_h + 50, f"键盘铝面比顶面低 {P.KB_SKIN}，开口左右和后面各留 {P.KB_GAP} 缝，前面贴着隔断；"
                                        f"触控板玻璃低 {P.TP_DROP}，四周 {P.TP_CLR} 缝。", 15)
        if P.CABLES:
            nx0, nx1, ny0, ny1, nzb = P.tp_notch
            if P.HAS_SLOT_ROOF:
                s.text(X(0), sy0 + side_h + 76, f"触控板插头槽 {f(nx1 - nx0)} × {f(ny1 - ny0)} 在隔断里面，上面有 "
                                                f"{f(P.top_z(P.tp_gy1 + P.TP_CLR) - P.groove_hi)} 厚的顶（和主板一体）。"
                                                f"两个开关处各有一个从顶面开下去的取手位；后面两个口见部件图 2。", 15)
            else:
                s.dim(X(nx0), Y(ny1) - 26, X(nx1), Y(ny1) - 26, f"触控板插头缺口 {f(nx1 - nx0)} × {f(ny1 - ny0)}",
                      side=-1, size=15)
                s.text(X(0), sy0 + side_h + 76, f"触控板插头缺口从顶面开到离桌面 {f(nzb)}。线从缺口下去，走在键盘下面，"
                                                f"顶面和底面都看不到；出线口见部件图 2。", 15)

    views = [(png("v_dock_top"), ox, oy, tw, th, "俯视图（顶面朝上）"),
             (png("v_dock_front"), ox, fy0, tw, 40 * S, "主视图（从前面看）"),
             (png("v_dock_side"), sx0, sy0, side_w, side_h, "右视图（从右边看）：楔形")]
    sheet("D1_dock_drawing", "部件图 1　主板（一整件，MJF PA12）", views, [dims], int(ox + tw + 300),
          int(sy0 + side_h + (120 if P.CABLES else 90)))

    # bottom view: seen from below, so left and right swap
    XB = lambda x: ox + tw / 2 - (x - P.W / 2) * S
    w, l = P.PUSH_HOLE
    by0, bh = oy + th + 90, 40 * S                          # back view under it
    BZ = lambda z: by0 + bh / 2 - (z - P.H / 2) * S

    def bottom_dims(s):
        s.dim(XB(P.W), Y(P.D) - 30, XB(0), Y(P.D) - 30, f"总宽 {f(P.W)}", side=-1)
        for (hx, hy), name in zip(P.push_holes, ("键盘取出孔", "触控板取出孔")):
            s.text(XB(hx), Y(hy + l / 2) - 14, f"{name} {f(w)} × {f(l)}", 16, "#c0392b", anchor="middle", weight="bold")
            s.dim(XB(0), Y(hy) + 0, XB(hx), Y(hy), f"{f(hx)}", side=1, size=15)
            s.dim(XB(hx) - w * S / 2 - 20, Y(0), XB(hx) - w * S / 2 - 20, Y(hy), f"{f(hy)}", side=1, size=15, off=10)
        if P.SOLID_PALM:
            s.text(XB(P.W - 45), Y(60), "掌托是实心的，底面平整", 16, anchor="middle")
        else:
            s.text(XB(P.W - 40), Y(60), "掌托下面是敞开的加强筋", 16, anchor="middle")
            s.text(XB(40), Y(60), "（打印时不能有封闭空腔）", 16, anchor="middle")
        if not P.CABLES and getattr(P, "kb_sw_window", None) is not None:
            x0, x1, z0, z1 = P.kb_sw_window
            XK = lambda x: ox + tw / 2 - (x - P.W / 2) * S
            s.dim(XK(x1), BZ(z1) - 24, XK(x0), BZ(z1) - 24, f"开关小窗 {f(x1 - x0)} × {f(z1 - z0)}", side=-1, size=15)
            s.dim(XK(0), BZ(-6), XK(x0), BZ(-6), f"{f(x0)}（到正放时的左边）", side=1, size=15)
            s.text(X(0), by0 + bh + 50, f"后面只有一个小窗，正对键盘的 WIRED / BT 开关，从后面用指甲或笔尖拨；"
                                        f"窗口底边离桌面 {f(z0)}。从顶面看不到。", 15)
        if P.CABLES:
            x0, x1, z0, z1 = P.kb_window
            XK = lambda x: ox + tw / 2 - (x - P.W / 2) * S          # back view: seen from behind, x mirrored
            s.dim(XK(x1), BZ(z1) - 24, XK(x0), BZ(z1) - 24,
                  f"{'键盘口' if getattr(P, 'HAS_TP_SOCKET', False) else '出线口'} {f(x1 - x0)} 宽", side=-1, size=15)
            s.dim(XK(x0) + 24, BZ(z0), XK(x0) + 24, BZ(z1), f"高 {f(z1 - z0)}", side=-1, size=15, off=10)
            s.dim(XK(0), BZ(-6), XK(x0), BZ(-6), f"{f(x0)}（到正放时的左边）", side=1, size=15)
            if getattr(P, "HAS_TP_SOCKET", False):
                a0, a1, c0, c1 = P.sock_window
                s.dim(XK(a1), BZ(c0) + 24, XK(a0), BZ(c0) + 24, f"触控板母口 {f(a1 - a0)}", side=1, size=15)
                s.text(X(0), by0 + bh + 50, f"后面两个口：键盘自己的 Type-C 口（窗口底边离桌面 {f(z0)}），旁边是触控板"
                                            f"延长线的母口（离桌面 {f(c0)}–{f(c1)}）。一拖二从外面插这两个口。", 15)
            else:
                s.text(X(0), by0 + bh + 50, f"两根线从同一个出线口出来：键盘的插头和触控板的线并排（或上下）穿过。"
                                            f"出线口底边离桌面 {f(z0)}。", 15)
        s.text(X(0), Y(0) + 70, "孔的位置从键盘那一侧（翻过来以后在右手边）量起：数字是到主板左边缘（正放时的左边）的距离。", 15)
    views = [(png("v_dock_bottom"), ox, oy, tw, th, "仰视图（翻过来看底面，左右和正放时相反）")]
    back = P.CABLES or getattr(P, "kb_sw_window", None) is not None
    if back:
        views.append((png("v_dock_back"), ox, by0, tw, bh, "后视图（从后面看，左右和正放时相反）"))
    title = (("部件图 2　主板底面和后面：取出孔、后面两个窗口" if getattr(P, "HAS_TP_SOCKET", False) else
              "部件图 2　主板底面和后面：取出孔、出线口") if P.CABLES else
             "部件图 2　主板底面和后面：取出孔、开关小窗" if back else "部件图 2　主板底面：两个取出孔")
    sheet("D2_dock_bottom", title, views, [bottom_dims], int(ox + tw + 300),
          int((by0 + bh + 110) if back else (oy + th + 120)))

def models():
    """site/models.json for the interactive page: each mesh as base64 float32 xyz triples (3 per triangle)."""
    import struct, tempfile
    top, tray, kb, caps, tp = parts()
    out = {}
    meshes = ([("dock", top)] if P.ONE_PIECE else [("lid", top), ("tray", tray)]) + [("keyboard", kb.fuse(caps)),
                                                                                    ("trackpad", tp)]
    if P.CABLES:
        c = Dk.cables()
        meshes += [("kb_cable", c[0].fuse(c[1])), ("tp_plug", c[2]), ("tp_cable", c[3])]
    with tempfile.TemporaryDirectory() as tmp:
        for name, shp in meshes:
            f = os.path.join(tmp, name + ".stl")
            export_stl(shp, f, tolerance=0.05, angular_tolerance=0.3)
            d = open(f, "rb").read()
            n = struct.unpack("<I", d[80:84])[0]
            pos = b"".join(d[84 + i * 50 + 12:84 + i * 50 + 48] for i in range(n))
            out[name] = base64.b64encode(pos).decode()
    out["meta"] = dict(W=P.W, D=P.D, H=P.H, h_front=P.H_FRONT, h_back=P.H_BACK, cover_t=P.COVER_T, tp_drop=P.TP_DROP,
                       measured=P.MEASURED, one_piece=P.ONE_PIECE)
    os.makedirs(SITE, exist_ok=True)
    open(os.path.join(SITE, "models.json"), "w").write(json.dumps(out))


if __name__ == "__main__":
    want = sys.argv[1:]
    J = jobs()
    for k, fn in J.items():
        if want and not any(k.startswith(w) for w in want):
            continue
        print("render", k, flush=True)
        fn()
    if not want or "drawings" in want:
        drawings()
    if P.ONE_PIECE and (not want or "models" in want):   # the interactive page shows the service design
        models()
    import glob, shutil                                   # the page's image folder is a copy of docs/gallery
    if P.ONE_PIECE:
        shutil.rmtree(os.path.join(SITE, "img"), ignore_errors=True)
        os.makedirs(os.path.join(SITE, "img"), exist_ok=True)
        for f in glob.glob(os.path.join(OUT, "[0-9D]*.png")):
            shutil.copy(f, os.path.join(SITE, "img"))
