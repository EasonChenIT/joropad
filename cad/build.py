"""Build everything and write the deliverables to ../out.

service profile (default; ONE printed part, the open dock, for JLC3DP MJF):
  python build.py             # order files -> ../out/service   (refused until measurements.json is confirmed)
  python build.py --preview   # same geometry from the estimates -> ../out/service_preview (never order these)
lid profile (previous design: lift-off lid + tray, two parts):
  DECK_PROFILE=lid python build.py [--preview]     # -> ../out/lid[_preview]
fdm profile (v9 tiles for a 256 mm home printer):
  DECK_PROFILE=fdm python build.py [--no-step]
"""
import os, sys, time, zipfile
import numpy as np
from build123d import Color, Compound, export_step, export_stl
import params as P
import deck as Dk
import split as S

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out")
NAMES = {  # tile -> display name (Chinese, as used in the docs)
    "top_FL": "上壳-左前", "top_FR": "上壳-右前", "top_RL": "上壳-左后", "top_RR": "上壳-右后",
    "cover_FL": "底盖-左前", "cover_FR": "底盖-右前", "cover_RL": "底盖-左后", "cover_RR": "底盖-右后",
    "fit_kb_L": "试配-键区左", "fit_kb_R": "试配-键区右", "fit_tp": "试配-触控板", "fit_sock": "试配-USB座",
}


def weld(verts, tris):
    """tessellate() gives every B-rep face its own vertices; merge them so the mesh is one closed manifold."""
    v = np.array([(p.X, p.Y, p.Z) for p in verts])
    key = np.round(v / 1e-4).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    t = inv.ravel()[np.array(tris, dtype=np.int64)]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    return v[first], t


def write_3mf(path, items, title):
    """Minimal 3MF core file: one object per item, laid out side by side (use Arrange in the slicer)."""
    objs, build, x = [], [], 0.0
    for i, (key, shape) in enumerate(items, 1):
        verts, tris = weld(*shape.tessellate(0.02, 0.15))
        bb = shape.bounding_box()
        vs = "".join(f'<vertex x="{x - bb.min.X:.4f}" y="{y - bb.min.Y:.4f}" z="{z - bb.min.Z:.4f}"/>' for x, y, z in verts)
        ts = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in tris)
        objs.append(f'<object id="{i}" name="{NAMES.get(key, key)} ({key})" type="model"><mesh><vertices>{vs}</vertices>'
                    f'<triangles>{ts}</triangles></mesh></object>')
        build.append(f'<item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {x:.2f} 0 0"/>')
        x += bb.size.X + 10
    model = ('<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="zh-CN" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<metadata name="Title">{title}</metadata><resources>' + "".join(objs) +
             '</resources><build>' + "".join(build) + '</build></model>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr("3D/3dmodel.model", model)


def labelled(shape, label, color):
    shape.label = label
    shape.color = Color(color)
    return shape


HEAD = """Joro + Magic Trackpad 主板 - 打印订单说明 / Order notes
==========================================================
"""
COMMON = """单位 mm，按 1:1 打印，不要缩放 / Units mm, print 1:1, do not scale.
工艺/材料 Process: MJF 尼龙 PA12 (HP) / MJF PA12 nylon. 染黑或本色灰 / Dyed black, or natural grey.
不需要螺纹嵌件、铜螺母、攻牙（设计里没有螺丝）/ No threaded inserts, no tapping (the design uses no screws).
"""


def order_note(parts):
    """parts: [(file name, Chinese name, English name, shape)]"""
    sz = lambda s: " x ".join(f"{v:.1f}" for v in (s.bounding_box().size.X, s.bounding_box().size.Y, s.bounding_box().size.Z))
    one = len(parts) == 1
    t = HEAD
    t += "文件 Files: " + ", ".join(f"{f}.stl ({c} {e})" for f, c, e, _ in parts) + "\n" + COMMON
    t += ("数量 Qty: 1 件（只有这一个零件）/ 1 piece (this is the only part).\n" if one else
          "数量 Qty: 各 1 件 / 1 of each.\n")
    if P.ONE_PIECE:
        t += ("不要打磨或额外后处理：口袋按设备尺寸开，只留很小的间隙 / No sanding or extra post-processing: the "
              "pockets are sized to the devices with small gaps.\n")
        t += "外观面 Cosmetic face: 主板顶面（有两个大开口的那一面）/ the top face of the dock (the one with the two large openings).\n"
        if not one:
            t += ("盖板的顶面也是外观面，要和主板同一批、同颜色打印。/ The cover plates show on top too: print them in "
                  "the same batch and colour as the dock.\n")
    else:
        t += ("不要打磨或额外后处理：零件上有 1 mm 的弹片和卡扣 / No sanding or extra post-processing: "
              "the parts have 1 mm spring fingers and snap clips.\n")
        t += "外观面 Cosmetic face: 上壳顶面（有两个大开口的平面）/ the flat top face of top_case (the one with the two large openings).\n"
    if P.WEDGE:
        t += (f"顶面是斜面：前低后高的楔形（前缘高 {P.H_FRONT:.1f}，后缘高 {P.H_BACK:.1f}），是设计如此，不是变形。\n"
              f"    The top face is sloped on purpose (wedge: {P.H_FRONT:.1f} mm at the front, {P.H_BACK:.1f} mm at the back); "
              "it is not warping.\n")
    if P.ONE_PIECE:
        t += ("底面的两个长圆孔是取出设备用的手指孔，是设计如此。/ The two slots through the bottom are finger holes, on purpose.\n")
    if P.CABLES and getattr(P, "HAS_TP_SOCKET", False):
        n = P.TOP_NOTCHES
        t += ("后面的两个方孔、触控板后面的插头槽和隔断下面的通道、键盘口袋底上的浅槽和小方坑是充电线和插座的位置"
              + ("；两个开关旁边从顶面开下去的小缺口是手指拨开关用的" if n else "") + "。都是设计如此。\n"
              "    The two windows in the back face, the plug slot and tunnel behind the trackpad opening, the shallow "
              "tray and the small pocket in the keyboard pocket floor are for the cables and a socket"
              + ("; the two small notches from the top face next to the openings are finger notches for the devices' "
                 "switches" if n else "") + ". All on purpose.\n")
    elif P.CABLES:
        t += ("后面的方孔、触控板后面的插头槽、隔断下面的通道和键盘口袋底上的线槽是充电线的走线位置，是设计如此。\n"
              "    The window in the back face, the plug slot behind the trackpad opening, the tunnel under the divider and "
              "the groove in the keyboard pocket floor are cable paths, on purpose.\n")
    if getattr(P, "kb_sw_window", None) is not None:
        t += ("后面靠右的小方孔是拨键盘开关用的，是设计如此。/ The small window in the back face, at the right, is for "
              "reaching the keyboard's switch, on purpose.\n")
    if P.SOLID_PALM:
        t += (f"零件是实心的（没有封闭空腔），最厚处约 {P.H_BACK:.1f} mm。/ The part is solid (no enclosed cavities), "
              f"up to about {P.H_BACK:.1f} mm thick.\n")
    t += ("包装 Packing: 平放，用泡棉或纸板夹住，防止运输中压弯、划伤顶面。寄往澳大利亚。\n"
          "              Pack flat between foam or cardboard so it cannot bend; the top face must not be scratched. "
          "Shipping to Australia.\n")
    t += "尺寸 Size: " + "; ".join(f"{c} {e} {sz(sh)}" for f, c, e, sh in parts) + "\n"
    t += "体积 Volume: " + ", ".join(f"{c} {sh.volume / 1000:.1f} cm3" for f, c, e, sh in parts) + "\n"
    t += "生成参数 Data: " + ("实测值 measured (confirmed)" if P.MEASURED else "估计值 ESTIMATES - preview only, DO NOT ORDER") + "\n"
    return t


def build_service():
    preview = "--preview" in sys.argv
    if not P.MEASURED and not preview:
        print("measurements.json is not confirmed: refusing to write order files.\n"
              "Fill in the caliper readings, set \"confirmed\": true, run check.py, then build again.\n"
              "(python build.py --preview writes the same geometry from the estimates to out/<profile>_preview.)")
        sys.exit(2)
    out = os.path.join(OUT, P.PROFILE + ("_preview" if preview else ""))
    os.makedirs(out, exist_ok=True)
    t0 = time.time()
    top, cov = Dk.top_case(), Dk.cover()
    if P.ONE_PIECE:
        parts = [("joro_dock", "主板", "dock", top)]
        if Dk.slot_cover() is not None:
            parts.append(("plug_cover", "插头盖板", "plug cover plate", Dk.slot_cover()))
        if Dk.bay_lid() is not None:
            parts.append(("bay_lid", "线仓盖板", "cable bay lid", Dk.bay_lid()))
    else:
        parts = [("top_case", "上壳", "top lid", top), ("bottom_cover", "底盘", "bottom tray", cov)]
    for name, _, _, part in parts:
        export_step(labelled(part.moved(part.location), name, "#2A2B2E"), os.path.join(out, f"{name}.step"))
        export_stl(part, os.path.join(out, f"{name}.stl"), tolerance=0.01, angular_tolerance=0.1)
    asm = Compound(label="joro_trackpad_deck", children=[
        labelled(part.moved(part.location), name, "#2A2B2E") for name, _, _, part in parts] + [
        labelled(Dk.keyboard().moved(Dk.keyboard().location), "joro_envelope", "#303030"),
        labelled(Dk.keycaps().moved(Dk.keycaps().location), "joro_keycaps_envelope", "#505050"),
        labelled(Dk.trackpad().moved(Dk.trackpad().location), "trackpad_envelope", "#EDEDED"),
    ] + [labelled(b, f"usbc_module_{s['name']}_envelope", "#D08030") for s, b in zip(P.sockets, Dk.socket_bodies())]
      + [labelled(c, n, "#E07B2C") for n, c in zip(("joro_plug_envelope", "joro_cable_envelope", "trackpad_plug_envelope",
                                                    "trackpad_cable_envelope"), Dk.cables())])
    export_step(asm, os.path.join(out, "assembly_reference.step"))
    with open(os.path.join(out, "订单说明.txt"), "w", encoding="utf-8") as f:
        f.write(order_note(parts))
    print(f"wrote {out} in {time.time() - t0:.0f}s")


def main():
    if not P.SPLIT:
        return build_service()
    step = "--no-step" not in sys.argv
    t0 = time.time()
    for d in ("step/tiles", "print/stl"):
        os.makedirs(os.path.join(OUT, d), exist_ok=True)
    top, cov = Dk.top_case(), Dk.cover()
    tiles = {**S.top_tiles(), **S.cover_tiles()}
    kl, kr = Dk.fit_keyboard()
    fits = {"fit_kb_L": kl, "fit_kb_R": kr, "fit_tp": Dk.fit_trackpad(), "fit_sock": Dk.fit_socket()}
    print(f"geometry {time.time() - t0:.0f}s")

    if step:
        export_step(labelled(top.moved(top.location), "top_case", "#C9CCD1"), os.path.join(OUT, "step", "top_case_v9.step"))
        export_step(labelled(cov.moved(cov.location), "bottom_cover", "#8FA9C2"), os.path.join(OUT, "step", "bottom_cover_v9.step"))
        asm = Compound(label="joro_trackpad_deck_v9", children=[
            labelled(top.moved(top.location), "top_case", "#C9CCD1"),
            labelled(cov.moved(cov.location), "bottom_cover", "#8FA9C2"),
            labelled(Dk.keyboard().moved(Dk.keyboard().location), "joro_envelope", "#303030"),
            labelled(Dk.keycaps().moved(Dk.keycaps().location), "joro_keycaps_envelope", "#505050"),
            labelled(Dk.trackpad().moved(Dk.trackpad().location), "trackpad_envelope", "#EDEDED"),
        ] + [labelled(b, f"usbc_module_{s['name']}_envelope", "#D08030") for s, b in zip(P.sockets, Dk.socket_bodies())]
      + [labelled(c, n, "#E07B2C") for n, c in zip(("joro_plug_envelope", "joro_cable_envelope", "trackpad_plug_envelope",
                                                    "trackpad_cable_envelope"), Dk.cables())])
        export_step(asm, os.path.join(OUT, "step", "deck_v9_assembly.step"))
        for n, t in tiles.items():
            export_step(labelled(t, n, "#C9CCD1" if n.startswith("top") else "#8FA9C2"), os.path.join(OUT, "step", "tiles", f"{n}.step"))
        with zipfile.ZipFile(os.path.join(OUT, "joro_deck_v9_step.zip"), "w", zipfile.ZIP_DEFLATED) as z:
            for root, _, files in os.walk(os.path.join(OUT, "step")):
                for f in files:
                    p = os.path.join(root, f)
                    z.write(p, os.path.relpath(p, OUT))
        print(f"step {time.time() - t0:.0f}s")

    printed = {n: S.print_pose(n, t) for n, t in tiles.items()}
    printed_fit = {n: S.print_pose("top", t) for n, t in fits.items()}   # all fit pieces print face-down
    for n, t in {**printed, **printed_fit}.items():
        export_stl(t, os.path.join(OUT, "print", "stl", f"{n}.stl"), tolerance=0.02, angular_tolerance=0.15)
    write_3mf(os.path.join(OUT, "print", "joro_deck_v9.3mf"), list(printed.items()), "Joro + Magic Trackpad deck v9")
    write_3mf(os.path.join(OUT, "print", "joro_deck_v9_fit_test.3mf"), list(printed_fit.items()), "Joro deck v9 fit tests")
    print(f"done {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
