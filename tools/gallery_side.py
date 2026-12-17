"""Renders, dimensioned drawings and the 3D page data for the side-by-side dock (cad/side.py).

writes docs/gallery_side/*.png, copies them to site/img and writes site/models.json
usage: python tools/gallery_side.py [names...]
"""
import base64, glob, json, os, shutil, struct, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cad"))
sys.path.insert(0, HERE)
from build123d import Compound, Pos, export_stl
import side as S
from render import render

OUT = os.path.join(HERE, "..", "docs", "gallery_side")
SITE = os.path.join(HERE, "..", "site")
os.makedirs(OUT, exist_ok=True)
BLACK, GREY, GREY2 = "#3b3d42", "#c9ccd1", "#9fb4c7"
KB, CAPS, TP, CAB = "#26272a", "#3a3b40", "#ececec", "#e07b2c"
cx, cy = S.W / 2, S.D / 2


def png(name):
    return os.path.join(OUT, name + ".png")


def jobs():
    L, R = S.parts()
    kb, caps, tp = S.keyboard(), S.keycaps(), S.trackpad()
    dev = [(kb, KB), (caps, CAPS), (tp, TP)]
    cab = [(c, CAB) for c in S.cables()]
    lift = lambda s, dz: Pos(0, 0, dz) * s
    back = lambda s, dy: Pos(0, dy, 0) * s
    J = {}
    J["01_front_left"] = lambda: render([(L, BLACK), (R, BLACK)] + dev, png("01_front_left"),
                                        dict(pos=(cx - 230, -560, 430), target=(cx, cy, 0), fov=30))
    J["02_front_low"] = lambda: render([(L, BLACK), (R, BLACK)] + dev, png("02_front_low"),
                                       dict(pos=(cx + 60, -820, 95), target=(cx, cy, 6), fov=30))
    J["03_rear_right"] = lambda: render([(L, BLACK), (R, BLACK)] + dev + cab, png("03_rear_right"),
                                        dict(pos=(cx + 260, S.D + 600, 380), target=(cx, cy, 0), fov=30))
    J["04_top_plan"] = lambda: render([(L, BLACK), (R, BLACK)] + dev, png("04_top_plan"),
                                      dict(pos=(cx, cy, 700), target=(cx, cy, 0), ortho=(S.W + 30) * 0.3, up=(0, 1, 0)),
                                      size=(2000, 600))
    J["05_assemble"] = lambda: render([(L, GREY, 1, True), (back(R, 70), GREY2, 1, True), (lift(kb, 60), KB),
                                       (lift(caps, 60), CAPS), (back(lift(tp, 45), 70), TP)], png("05_assemble"),
                                      dict(pos=(cx - 180, -600, 470), target=(cx + 10, cy + 40, 10), fov=32))
    J["06_dock_empty"] = lambda: render([(L, GREY, 1, True), (R, GREY, 1, True)], png("06_dock_empty"),
                                        dict(pos=(cx - 230, -560, 430), target=(cx, cy, 0), fov=30))
    J["07_joint"] = lambda: render([(L, GREY, 1, True), (back(R, 30), GREY2, 1, True)], png("07_joint"),
                                   dict(pos=(S.xs + 45, S.D + 95, 60), target=(S.xs - 3, S.D, 5), fov=30))
    J["08_back_windows"] = lambda: render([(L, BLACK), (R, BLACK)] + dev, png("08_back_windows"),
                                          dict(pos=(S.tp_port_x - 40, S.D + 260, 60), target=(S.kb_port_x + 70, S.D, 9),
                                               fov=30))
    J["09_bottom"] = lambda: render([(L, GREY, 1, True), (R, GREY, 1, True)], png("09_bottom"),
                                    dict(pos=(cx, cy, -700), target=(cx, cy, 0), ortho=(S.W + 30) * 0.3, up=(0, 1, 0)),
                                    size=(2000, 600))
    J["10_dock_black"] = lambda: render([(L, BLACK), (R, BLACK)], png("10_dock_black"),
                                        dict(pos=(cx + 230, -560, 420), target=(cx, cy, 0), fov=30))

    def cross_section():                                    # across both devices at mid-depth
        y = 60.0
        c = S.box(-10, S.W + 10, y, S.D + 10, -10, 60)
        render([(L & c, GREY, 1, True), (R & c, GREY2, 1, True), (kb & c, KB), (caps & c, CAPS), (tp & c, TP)],
               png("11_cross_section"), dict(pos=(cx, y - 600, 9), target=(cx, y, 9), ortho=40, up=(0, 0, 1)),
               size=(3000, 240))
    J["11_cross_section"] = cross_section

    def seam_section():                                     # close-up of the rail in its groove
        y = 60.0
        c = S.box(S.xs - 40, S.xs + 40, y, S.D + 10, -10, 60)
        render([(L & c, GREY, 1, True), (R & c, GREY2, 1, True), (kb & c, KB), (caps & c, CAPS), (tp & c, TP)],
               png("12_seam_section"), dict(pos=(S.xs, y - 300, 9), target=(S.xs, y, 9), ortho=26, up=(0, 0, 1)),
               size=(1600, 520))
    J["12_seam_section"] = seam_section

    def long_section():                                     # through the trackpad, front to back
        x = S.tp_port_x
        c = S.box(x, S.W + 10, -10, S.D + 10, -10, 60)
        render([(R & c, GREY2, 1, True), (tp & c, TP)] + [(q & c, CAB) for q in S.cables()],
               png("13_tp_section"), dict(pos=(x - 500, cy + 10, 9), target=(x, cy + 10, 9), ortho=30, up=(0, 0, 1)),
               size=(2000, 420))
    J["13_tp_section"] = long_section

    # ortho views for the drawings
    k = 4.0

    def ortho(name, shapes, pos, tgt, up, w_mm, h_mm):
        render(shapes, png(name), dict(pos=pos, target=tgt, ortho=h_mm, up=up), size=(int(w_mm * k), int(h_mm * k)))
    both = [(L, GREY, 1, True), (R, GREY, 1, True)]
    J["v_top"] = lambda: ortho("v_top", both, (cx, cy, 700), (cx, cy, 0), (0, 1, 0), S.W + 20, S.D + 20)
    J["v_front"] = lambda: ortho("v_front", both, (cx, -700, S.H / 2), (cx, 0, S.H / 2), (0, 0, 1), S.W + 20, 40)
    J["v_back"] = lambda: ortho("v_back", both, (cx, S.D + 700, S.H / 2), (cx, S.D, S.H / 2), (0, 0, 1), S.W + 20, 40)
    J["v_side"] = lambda: ortho("v_side", both, (-700, cy, S.H / 2), (0, cy, S.H / 2), (0, 0, 1), S.D + 20, 40)
    J["v_bottom"] = lambda: ortho("v_bottom", both, (cx, cy, -700), (cx, cy, 0), (0, 1, 0), S.W + 20, S.D + 20)
    return J


# ---------------------------------------------------------------- drawings
def sheet(name, title, views, dims, w, h):
    from measure_diagrams import Svg
    s = Svg(w, h, title)
    for f, x, y, vw, vh, label in views:
        data = base64.b64encode(open(f, "rb").read()).decode()
        s.add(f'<image href="data:image/png;base64,{data}" x="{x}" y="{y}" width="{vw}" height="{vh}"/>')
        s.text(x, y - 10, label, 17, weight="bold")
    for d in dims:
        d(s)
    s.text(20, h - 16, "单位 mm。尺寸来自当前参数（触控板尺寸尚为估计值，实测后会更新）。", 14)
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


def drawings():
    k = 4.0
    f = lambda v: f"{v:.1f}"
    tw, th = (S.W + 20) * k, (S.D + 20) * k
    ox, oy = 60, 90
    X = lambda x: ox + tw / 2 + (x - S.W / 2) * k
    Y = lambda y: oy + th / 2 - (y - S.D / 2) * k
    fy0 = oy + th + 90
    FZ = lambda z: fy0 + 40 * k / 2 - (z - S.H / 2) * k
    sw, sh = (S.D + 20) * k, 40 * k
    sx0, sy0 = ox, fy0 + 40 * k + 90
    SY = lambda y: sx0 + sw / 2 - (y - S.D / 2) * k        # left view: front (y = 0) on the right
    SZ = lambda z: sy0 + sh / 2 - (z - S.H / 2) * k

    def dims(s):
        s.dim(X(0), Y(S.D) - 30, X(S.W), Y(S.D) - 30, f"总宽 {f(S.W)}（两件拼成）", side=-1)
        s.dim(X(S.W) + 40, Y(S.D), X(S.W) + 40, Y(0), f"深 {f(S.D)}", side=-1, off=50)
        s.dim(X(0), Y(S.D) - 70, X(S.xs), Y(S.D) - 70, f"左件 {f(S.xs)}", side=-1, size=15)
        s.dim(X(S.xs), Y(S.D) - 70, X(S.W), Y(S.D) - 70, f"右件 {f(S.W - S.xs)}", side=-1, size=15)
        ko, to = S.kb_open, S.tp_open
        s.dim(X(ko[0]), Y(ko[1]) + 36, X(ko[2]), Y(ko[1]) + 36, f"键盘开口 {f(ko[2] - ko[0])} × {f(ko[3] - ko[1])}",
              side=1)
        s.dim(X(to[0]), Y(to[1]) + 36, X(to[2]), Y(to[1]) + 36, f"触控板开口 {f(to[2] - to[0])} × {f(to[3] - to[1])}",
              side=1, size=15)
        s.dim(X(ko[2]), Y(S.D / 2), X(to[0]), Y(S.D / 2), f"隔断 {f(S.DIVIDER)}", side=-1, size=14, off=6)
        s.line(X(S.xs), Y(0) + 6, X(S.xs), Y(S.D) - 6, "#2c7be5", 2, dash="8 6")
        s.text(X(S.xs) + 8, Y(S.D) + 22, "拼缝（燕尾滑轨在下面）", 15, "#2c7be5")
        s.dim(X(S.W) + 40, FZ(0), X(S.W) + 40, FZ(S.H_FRONT), "", side=-1)
        s.text(X(S.W) + 60, FZ(S.H_FRONT / 2) + 6, f"前高 {f(S.H_FRONT)}", 17, "#c0392b", weight="bold")
        s.dim(SY(0) + 40, SZ(0), SY(0) + 40, SZ(S.H_FRONT), "", side=-1)
        s.text(SY(0) + 60, SZ(S.H_FRONT / 2) + 6, f"前 {f(S.H_FRONT)}", 17, "#c0392b", weight="bold")
        s.dim(SY(S.D) - 40, SZ(0), SY(S.D) - 40, SZ(S.H_BACK), "", side=1)
        s.text(SY(S.D) - 60, SZ(S.H_BACK / 2) + 6, f"后 {f(S.H_BACK)}", 17, "#c0392b", anchor="end", weight="bold")
        s.text(SY(S.D / 2), SZ(S.H_BACK) - 22, f"顶面前低后高，坡度 {__import__('math').degrees(S.theta):.2f}°", 16,
               "#c0392b", anchor="middle")
        s.text(ox, sy0 + sh + 50, f"键盘铝面和触控板玻璃都比顶面低 {S.DROP}，两个设备顶面一样高；键盘开口四周 {S.KB_GAP} 缝，"
                                  f"触控板四周 {S.TP_CLR} 缝。", 15)
    views = [(png("v_top"), ox, oy, tw, th, "俯视图（顶面朝上）"),
             (png("v_front"), ox, fy0, tw, 40 * k, "主视图（从前面看）"),
             (png("v_side"), sx0, sy0, sw, sh, "左视图（从左边看）：楔形")]
    sheet("D1_drawing", "部件图 1　左右底座（两件，MJF PA12）", views, [dims], int(ox + tw + 300), int(sy0 + sh + 110))

    XB = lambda x: ox + tw / 2 - (x - S.W / 2) * k           # seen from behind / below: x mirrored
    by0, bh = oy + th + 90, 40 * k
    BZ = lambda z: by0 + bh / 2 - (z - S.H / 2) * k

    def bdims(s):
        w, l = S.PUSH_HOLE
        for (hx, hy), name in zip(S.push_holes, ("键盘取出孔", "触控板取出孔")):
            s.text(XB(hx), Y(hy + l / 2) - 14, f"{name} {f(w)} × {f(l)}", 16, "#c0392b", anchor="middle", weight="bold")
        names = {"Joro port + WIRED/BT switch": "键盘充电口 + 开关", "trackpad port": "触控板充电口",
                 "trackpad power switch": "触控板开关", "trackpad port + power switch": "触控板充电口 + 开关"}
        for i, (n, (x0, x1, z0, z1), _) in enumerate(S.windows):
            s.dim(XB(x1), BZ(z1) - 22, XB(x0), BZ(z1) - 22, f"{names.get(n, n)} {f(x1 - x0)} × {f(z1 - z0)}",
                  side=-1, size=14, off=4 + 16 * (i % 2))
        s.text(ox, by0 + bh + 50, "后面的小窗：充电线从这里直接插进设备的 Type-C 口，指甲或笔尖从这里拨开关。从顶面看不到。", 15)
    views = [(png("v_bottom"), ox, oy, tw, th, "仰视图（翻过来看底面，左右和正放时相反）"),
             (png("v_back"), ox, by0, tw, bh, "后视图（从后面看，左右和正放时相反）")]
    sheet("D2_back_bottom", "部件图 2　底面和后面：取出孔、充电口和开关小窗", views, [bdims], int(ox + tw + 300),
          int(by0 + bh + 110))


def models():
    """site/models.json for the interactive page: each mesh as base64 float32 xyz triples (3 per triangle)."""
    L, R = S.parts()
    kb_cab, tp_cab = S.cables()
    meshes = [("dock", Compound(children=[L, R])), ("keyboard", S.keyboard().fuse(S.keycaps())),
              ("trackpad", S.trackpad()), ("kb_cable", kb_cab), ("tp_plug", tp_cab)]
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        for name, shp in meshes:
            fn = os.path.join(tmp, name + ".stl")
            export_stl(shp, fn, tolerance=0.05, angular_tolerance=0.3)
            d = open(fn, "rb").read()
            n = struct.unpack("<I", d[80:84])[0]
            out[name] = base64.b64encode(b"".join(d[84 + i * 50 + 12:84 + i * 50 + 48] for i in range(n))).decode()
    out["meta"] = dict(W=S.W, D=S.D, H=S.H, h_front=S.H_FRONT, h_back=S.H_BACK, cover_t=S.FLOOR, tp_drop=S.DROP,
                       measured=S.MEASURED, one_piece=False, layout="side")
    os.makedirs(SITE, exist_ok=True)
    open(os.path.join(SITE, "models.json"), "w").write(json.dumps(out))


if __name__ == "__main__":
    want = sys.argv[1:]
    for k, fn in jobs().items():
        if want and not any(k.startswith(w) for w in want):
            continue
        print("render", k, flush=True)
        fn()
    if not want or "drawings" in want:
        drawings()
    if not want or "models" in want:
        models()
    if not want:                                            # the page's images are a copy of this gallery
        shutil.rmtree(os.path.join(SITE, "img"), ignore_errors=True)
        os.makedirs(os.path.join(SITE, "img"))
        for f in glob.glob(os.path.join(OUT, "[0-9D]*.png")):
            shutil.copy(f, os.path.join(SITE, "img"))
