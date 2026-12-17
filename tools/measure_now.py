"""Diagrams for docs/to_measure.md (what is still to be measured): the trackpad, the extension cable, the 1-to-2
cable. SVG -> PNG with the helpers of measure_diagrams.py.

usage: python tools/measure_now.py
"""
import math
from measure_diagrams import Svg, render, INK, DIM, KEY

GLASS, BODY, PLUG, SOFT, SOCK = "#f2f2f2", "#d9d9d9", "#4a4a4a", "#8a8a8a", "#c98a4b"


def trackpad(port=False):
    """port: also ask for the USB-C port position (only needed when the cables run inside the dock)."""
    s = Svg(1400, 780, "图 A  Magic Trackpad（USB-C）：要量的地方（单位 mm，示意图不按比例）")
    # ---------------- (a) top view, front toward you
    x0, y0, W, D, r = 110, 190, 560, 400, 34
    s.text(x0 - 20, y0 - 60, "(a) 俯视：最薄的一边（前）朝你", 18, weight="bold")
    s.rect(x0, y0, W, D, rx=r, fill=GLASS)
    s.text(x0 + W / 2, y0 + D + 34, "前（最薄的一边，靠近你）", 16, anchor="middle")
    s.text(x0 - 40, y0 + 14, "后", 16, anchor="middle")
    s.text(x0 - 40, y0 + D / 2, "左", 16, anchor="middle")
    s.dim(x0, y0 - 28, x0 + W, y0 - 28, "T1 宽（最宽处）", side=-1)
    s.dim(x0 + W + 40, y0, x0 + W + 40, y0 + D, "T2 深", side=-1, off=26)
    # port in the middle of the back edge, power switch at its right end
    px = x0 + W / 2
    s.rect(px - 22, y0 + 4, 44, 12, rx=6, fill=PLUG, stroke=PLUG)
    s.text(px, y0 + 36, "USB-C 口" + ("" if port else "（不用量）"), 14, anchor="middle")
    if port:
        s.dim(x0, y0 + 70, px, y0 + 70, "T9 左边 → 口的中心", side=-1, size=16)
        s.line(px, y0 + 18, px, y0 + 78, KEY, 1, dash="4 4")
    sx = x0 + W - 32
    s.rect(sx - 14, y0 + 5, 28, 10, rx=3, fill="#aaa", stroke="#888")
    s.text(sx - 10, y0 + 36, "电源开关" + ("" if port else "（不用量）"), 14, anchor="middle")
    if port:
        s.dim(x0, y0 + 120, sx, y0 + 120, "T12 左边 → 开关的中心", side=-1, size=16)
        s.line(sx, y0 + 18, sx, y0 + 128, KEY, 1, dash="4 4")
    # corner: trace method
    cx, cy = x0 + W - 210, y0 + D - 160
    s.text(cx - 40, cy - 30, "T5 圆角 d（描图法）：", 16, weight="bold")
    s.text(cx - 40, cy - 6, "把触控板放在纸上，沿一个角描下来，", 14)
    s.text(cx - 40, cy + 16, "把两条直边延长交于一点，", 14)
    s.text(cx - 40, cy + 38, "量这个交点到描线的距离 d（沿 45°）。", 14)
    s.text(cx - 40, cy + 60, "四个角都量，写最大的。", 14)
    ax, ay, R = x0 + W, y0 + D, r
    s.line(ax - 90, ay, ax, ay, KEY, 1, dash="5 4")
    s.line(ax, ay - 90, ax, ay, KEY, 1, dash="5 4")
    dx = ax - R + R * math.cos(math.pi / 4)
    dy = ay - R + R * math.sin(math.pi / 4)
    s.dim(ax, ay, dx, dy, "d", side=1, off=-2, size=16)

    # ---------------- (b) side view, from the right
    bx, by, L = 820, 330, 400
    s.text(bx - 10, by - 140, "(b) 侧视：平放在桌上，从右边看", 18, weight="bold")
    hf, hb, gap = 30, 70, 10                          # front / back thickness, gap under the bottom (exaggerated)
    s.line(bx - 60, by + gap, bx + L + 60, by + gap, "#999", 3)
    s.text(bx + L + 64, by + gap + 22, "桌面", 14)
    s.poly([(bx, by), (bx + L, by), (bx + L, by - hb), (bx, by - hf)], fill=BODY)
    for fx in (bx + 40, bx + L - 70):                 # rubber feet (if any)
        s.rect(fx, by, 30, gap, fill="#777", stroke="#777", sw=1)
    s.text(bx + L / 2 - 60, by - 8, "（玻璃在上面）", 13, anchor="middle")
    s.dim(bx - 22, by + gap, bx - 22, by - hf, "T3 前厚", side=-1, off=34, size=15)
    s.dim(bx + L + 22, by + gap, bx + L + 22, by - hb, "T4 后厚", side=1, off=34, size=15)
    s.text(bx, by + gap + 34, "量桌面到玻璃面（含底下的空隙）。", 14)
    s.text(bx, by + gap + 58, "T11：底面离桌面的空隙，前、后各一个（贴着桌面写 0）。", 14)
    s.text(bx, by + gap + 82, "底下有脚垫的话，拍一张带尺子的底面照片。", 14)
    if port:
        s.text(bx, by + gap + 106, "T13：开关拨钮中心离桌面多高（量法同 T10）。", 14)
    # port height on the back face
    if port:
        s.rect(bx + L - 4, by - 38 - 6, 8, 12, fill=PLUG, stroke=PLUG)
        s.dim(bx + L - 60, by + gap, bx + L - 60, by - 38, "T10 口中心离桌面", side=-1, off=62, size=15)
        s.line(bx + L - 66, by - 38, bx + L - 4, by - 38, KEY, 1, dash="4 4")

    # ---------------- (c) back protrusion
    s.text(bx - 10, by + 170, "(c) 背面：T6 凸起", 18, weight="bold")
    s.text(bx, by + 200, "后边上有没有东西凸出来（开关、口的边框等），凸出多少。", 14)
    s.text(bx, by + 224, "没有就写 0。主板口袋后面按这个留缝。", 14)

    s.text(x0 - 20, y0 + D + 100, "加粗的项最重要：口袋四周只留 0.5 mm 缝（T1、T2、T5），玻璃要和面板差 0.3 mm（T3、T4、T11），", 16)
    s.text(x0 - 20, y0 + D + 126, ("后面的小窗按口和开关的位置开（T9、T10、T12、T13）。" if port else "") + "每项量两次，写到 0.1 mm。", 16)
    return s


def cables():
    s = Svg(1400, 760, "图 B  两根线：Type-C 公对母延长线（触控板用）和一拖二充电线（单位 mm，示意图不按比例）")
    # ---------------- (a) the extension's male plug, plugged into the trackpad
    x0, y0 = 90, 190
    s.text(x0 - 10, y0 - 95, "(a) 延长线的公头：插在触控板上量", 18, weight="bold")
    s.rect(x0, y0 - 60, 70, 140, fill=BODY)
    s.text(x0 + 35, y0 + 104, "触控板", 14, anchor="middle")
    s.rect(x0 + 70, y0 - 16, 120, 34, rx=6, fill=PLUG, stroke=PLUG)
    s.poly([(x0 + 190, y0 - 12), (x0 + 250, y0 - 6), (x0 + 250, y0 + 8), (x0 + 190, y0 + 14)], fill=SOFT, stroke=SOFT)
    s.path(f"M {x0 + 250} {y0 + 1} C {x0 + 330} {y0 + 1}, {x0 + 340} {y0 + 60}, {x0 + 420} {y0 + 60}", stroke="#333", sw=6)
    s.text(x0 + 210, y0 - 22, "软胶套", 13, anchor="middle")
    s.dim(x0 + 70, y0 - 44, x0 + 250, y0 - 44, "C4 触控板背面 → 软胶套末端", side=-1, size=15)
    s.dim(x0 + 130, y0 + 40, x0 + 130, y0 - 16, "", side=1)
    s.text(x0 + 140, y0 + 64, "C5 外壳厚", 15, DIM, weight="bold")
    s.text(x0, y0 + 140, "外壳宽（垂直于纸面）：量最宽处，直接写宽度。", 14)
    s.text(x0, y0 + 164, "C3：直头还是侧弯头（要直头）。C8：线的直径。", 14)

    # ---------------- (b) the extension's female socket
    fx, fy = 760, 190
    s.text(fx - 10, fy - 95, "(b) 延长线的母口", 18, weight="bold")
    s.path(f"M {fx - 120} {fy + 60} C {fx - 60} {fy + 60}, {fx - 70} {fy + 1}, {fx} {fy + 1}", stroke="#333", sw=6)
    s.poly([(fx, fy - 6), (fx + 50, fy - 14), (fx + 50, fy + 16), (fx, fy + 8)], fill=SOFT, stroke=SOFT)
    s.rect(fx + 50, fy - 22, 180, 46, rx=6, fill=SOCK, stroke="#a86d33")
    s.rect(fx + 222, fy - 8, 10, 18, rx=4, fill="#222", stroke="#222")
    s.text(fx + 255, fy + 6, "插口", 14)
    s.dim(fx, fy - 46, fx + 232, fy - 46, "C15 长：软胶套末端 → 插口那一面", side=-1, size=15)
    s.dim(fx + 150, fy + 50, fx + 150, fy - 22, "", side=1)
    s.text(fx + 160, fy + 72, "C14 厚（越薄主板越矮）", 15, DIM, weight="bold")
    s.text(fx - 120, fy + 140, "C13 宽（垂直于纸面）：最宽处。", 14)
    s.text(fx - 120, fy + 164, "母口外壳要比一拖二的插头（C1 × C2）宽或厚一点：", 14)
    s.text(fx - 120, fy + 188, "主板背后的窗口按插头开，比母口小一圈，母口才拔不出来。", 14)

    # ---------------- (c) soft cable length
    cy = 470
    s.text(x0 - 10, cy - 30, "(c) 延长线的软线长 C16", 18, weight="bold")
    s.rect(x0, cy - 10, 60, 22, rx=5, fill=PLUG, stroke=PLUG)
    s.poly([(x0 + 60, cy - 7), (x0 + 95, cy - 3), (x0 + 95, cy + 5), (x0 + 60, cy + 9)], fill=SOFT, stroke=SOFT)
    s.line(x0 + 95, cy + 1, x0 + 555, cy + 1, "#333", 6)
    s.poly([(x0 + 555, cy - 3), (x0 + 590, cy - 7), (x0 + 590, cy + 9), (x0 + 555, cy + 5)], fill=SOFT, stroke=SOFT)
    s.rect(x0 + 590, cy - 14, 100, 30, rx=5, fill=SOCK, stroke="#a86d33")
    s.dim(x0 + 95, cy + 40, x0 + 555, cy + 40, "C16 两头软胶套末端之间，拉直量", side=1, size=15)
    s.text(x0, cy + 100, "公头和母口之间能弯的那段线。约 195–355 mm 都放得下（一般标 0.3 m 的那种）。", 14)

    # ---------------- (d) the 1-to-2 cable's plugs
    dx, dy = 900, 470
    s.text(dx - 10, dy - 30, "(d) 一拖二的插头（两个一样就量一个）", 18, weight="bold")
    s.rect(dx + 20, dy + 10, 150, 70, rx=14, fill=PLUG, stroke=PLUG)
    s.rect(dx + 70, dy + 36, 50, 18, rx=8, fill="#bbb", stroke="#999")
    s.text(dx + 95, dy + 110, "从插头正面看", 14, anchor="middle")
    s.dim(dx + 20, dy - 2, dx + 170, dy - 2, "C1 宽", side=-1, size=15)
    s.dim(dx + 196, dy + 10, dx + 196, dy + 80, "C2 厚", side=-1, off=14, size=15)
    s.text(dx - 10, dy + 150, "要直头。最好宽 ≤ 12、厚 ≤ 6.5：", 14)
    s.text(dx - 10, dy + 174, "后面两个窗口按这个开。", 14)

    s.text(x0 - 10, 720, "插头和母口都量外壳（手捏的硬壳，连软胶套），不量插进去的金属头。每项量两次，写到 0.1 mm。", 16)
    return s


if __name__ == "__main__":
    render({"measure_now_trackpad": trackpad(port=True)})   # side-by-side dock: the back windows need the port
    # and the switch; cables(): only for the old cables-inside layout
