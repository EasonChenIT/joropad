"""Order files for the side-by-side dock (side.py): two parts for JLC3DP MJF PA12.

  python side_build.py             # -> ../out/side          (refused until measurements.json is confirmed)
  python side_build.py --preview   # -> ../out/side_preview  (same geometry from the estimates; never order these)
"""
import os, sys, time
from build123d import Color, Compound, export_step, export_stl
import side as S

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out")


def labelled(shape, label, color):
    shape = shape.moved(shape.location)
    shape.label, shape.color = label, Color(color)
    return shape


def order_note(parts):
    sz = lambda s: " x ".join(f"{v:.1f}" for v in (s.bounding_box().size.X, s.bounding_box().size.Y,
                                                     s.bounding_box().size.Z))
    t = ("Joro + Magic Trackpad 左右底座 - 打印订单说明 / Order notes\n"
         "==========================================================\n")
    t += "文件 Files: " + ", ".join(f"{f}.stl ({c} {e})" for f, c, e, _ in parts) + "\n"
    t += ("单位 mm，按 1:1 打印，不要缩放 / Units mm, print 1:1, do not scale.\n"
          "工艺/材料 Process: MJF 尼龙 PA12 (HP) / MJF PA12 nylon. 两件同一批、同颜色：染黑或本色灰 / Both parts in "
          "the same batch and colour: dyed black, or natural grey.\n"
          "不需要螺纹嵌件、铜螺母、攻牙（设计里没有螺丝）/ No threaded inserts, no tapping (the design uses no screws).\n"
          "数量 Qty: 各 1 件，共 2 件 / 1 of each, 2 parts.\n"
          "两件靠一条燕尾滑轨拼在一起（间隙 0.2 mm），不要打磨滑轨和滑槽 / The two parts slide together on a dovetail "
          "rail (0.2 mm clearance): do not sand the rail or its groove.\n"
          "外观面 Cosmetic face: 顶面（有开口的那一面）/ the top faces (with the openings).\n"
          f"顶面是斜面：前低后高（前缘 {S.H_FRONT:.1f}，后缘 {S.H_BACK:.1f}），是设计如此，不是变形。\n"
          f"    The top faces are sloped on purpose ({S.H_FRONT:.1f} mm at the front, {S.H_BACK:.1f} mm at the back); "
          "it is not warping.\n"
          "底面的长圆孔是取出设备用的手指孔；后面的小方孔是充电口和开关用的。都是设计如此。\n"
          "    The slots through the bottoms are finger holes; the small windows in the back faces are for charging "
          "cables and switches. On purpose.\n"
          f"零件是实心的（没有封闭空腔），最厚处约 {S.H_BACK:.1f} mm。/ The parts are solid (no enclosed cavities), up "
          f"to about {S.H_BACK:.1f} mm thick.\n"
          "包装 Packing: 平放，用泡棉或纸板夹住，防止运输中压弯、划伤顶面。寄往澳大利亚。\n"
          "              Pack flat between foam or cardboard so they cannot bend; the top faces must not be scratched. "
          "Shipping to Australia.\n")
    t += "尺寸 Size: " + "; ".join(f"{c} {e} {sz(sh)}" for f, c, e, sh in parts) + "\n"
    t += "体积 Volume: " + ", ".join(f"{c} {sh.volume / 1000:.1f} cm3" for f, c, e, sh in parts) + "\n"
    t += "生成参数 Data: " + ("实测值 measured (confirmed)" if S.MEASURED else "估计值 ESTIMATES - preview only, DO NOT ORDER") + "\n"
    return t


def main():
    preview = "--preview" in sys.argv
    if not S.MEASURED and not preview:
        print("measurements.json is not confirmed: refusing to write order files.\n"
              "(python side_build.py --preview writes the same geometry from the estimates to out/side_preview.)")
        sys.exit(2)
    out = os.path.join(OUT, "side" + ("_preview" if preview else ""))
    os.makedirs(out, exist_ok=True)
    t0 = time.time()
    left, right = S.parts()
    parts = [("dock_left_keyboard", "左件（键盘）", "left part (keyboard)", left),
             ("dock_right_trackpad", "右件（触控板）", "right part (trackpad)", right)]
    for name, _, _, part in parts:
        export_step(labelled(part, name, "#2A2B2E"), os.path.join(out, f"{name}.step"))
        export_stl(part, os.path.join(out, f"{name}.stl"), tolerance=0.01, angular_tolerance=0.1)
    asm = Compound(label="joro_trackpad_side_dock", children=[labelled(p, n, "#2A2B2E") for n, _, _, p in parts] + [
        labelled(S.keyboard(), "joro_envelope", "#303030"), labelled(S.keycaps(), "joro_keycaps_envelope", "#505050"),
        labelled(S.trackpad(), "trackpad_envelope", "#EDEDED")]
        + [labelled(p, n, "#E07B2C") for n, p in zip(("joro_plug_envelope", "trackpad_plug_envelope"), S.plugs())])
    export_step(asm, os.path.join(out, "assembly_reference.step"))
    with open(os.path.join(out, "订单说明.txt"), "w", encoding="utf-8") as f:
        f.write(order_note(parts))
    print(f"wrote {out} in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
