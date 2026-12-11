# joropad

Razer Joro + Apple Magic Trackpad（USB-C）组合成的笔记本式主板，用 3D 打印制作。整个主板是**一整块实心打印件**，照着淘宝上妙控键盘 + 妙控板的一体底座（Magic Duo Combo Stand）做，只是键盘口袋换成 Joro 的尺寸：后面是键盘口袋，前面是触控板口袋，中间隔一条 10 mm 的隔断。键盘和触控板直接放进口袋（没有弹片，口袋按设备尺寸开），要拿出来时，手指从底面的孔往上一推就出来。两个设备都平躺在口袋里，整个顶面是一块斜面，除了两个设备开口什么都不开。两个设备都用蓝牙，主板里不走线；充电时把设备拿出来充。Joro 的 WIRED/BT 开关正对后面一个小窗，从后面用指甲或笔尖拨，从顶面看不到这个窗；触控板的电源开关要拨时把触控板从底下推出来。底面整个是平的。键盘铝面和触控板玻璃都比面板低 0.3 mm。整块是斜的：前缘高 10.0 mm，后缘高 20.4 mm，坡度 2.4°。不需要螺丝、磁铁、泡棉、胶水。

![deck](docs/img/svc_hero.png)
![drop in](docs/img/svc_exploded.png)
![empty](docs/img/svc_empty.png)

用 build123d（OpenCascade）建模，可以直接输出 STEP。有三种生成方式：

- **service（默认）**：一体式开口底座，交给打印服务商一次成型（JLC3DP MJF 尼龙 PA12），只有主板 1 件（304.4 × 251.0 mm，约 560 g），没有盖板或其他零件。
  - 两个口袋直上直下，没有弹片：键盘开口左右和后面留 0.8 mm、前面 0.3 mm，触控板四周留 0.5 mm。键盘站在自己的 4 个橡胶脚垫上，平躺在口袋底上；触控板平躺在自己的口袋底上。顶面的坡度就是 Joro 放在桌上时的斜度，所以两个设备都不用垫斜。按服务商最坏的公差（打印偏小 0.4%）也还放得进。代价是设备会有一点晃动：正常是触控板约 1 mm、键盘左右约 1.6 mm；如果打印偏大，键盘左右最多约 2.8 mm。
  - 整块实心（不能有封闭空腔：MJF 打印时空腔里的未烧结粉末倒不出来），底面整个是平的，只有两个 20 × 50 的长圆取出孔。
  - 不走线（`CABLES = False`）：两个设备都用蓝牙，充电时拿出来充。后面只有一个 16 × 10 的小窗，正对 Joro 的 WIRED/BT 开关（开关拨钮凸出背面 1 mm，小窗也给它让位），从后面用指甲或笔尖拨，从顶面看不到。触控板的电源开关在隔断那边，要拨时把触控板从底下推出来。
  - 旧的走线做法都还在程序里：`CABLES = True` 是把线藏在主板里（插头槽、通道、键盘底下的浅槽、背后两个 Type-C 口），`TOP_NOTCHES = True` 是顶面开手指位。
  1. 先按 [待测量表](docs/to_measure.md) 量好还没量的尺寸（完整的旧表在 [实测表](docs/measure_sheet.md)）。
  2. 下单和装配看 [下单与装配指南](docs/order_guide.md)。
  3. **实测值没确认之前，程序不会生成下单文件。**
- **lid**（上一版，已不适用）：上壳 + 底盘两件，上壳用 2 个卡扣和 4 个挂钩扣在全封闭的底盘上，掀开上壳取设备。按实测值，Joro 的键帽只高出铝面 1.2 mm，上壳盖在键盘外框上会把键帽盖平，所以这个方案不能用了，只作参考。用 `DECK_PROFILE=lid` 生成，图在 [docs/gallery_lid](docs/gallery_lid)。
- **fdm**（v9）：用自己的 256 mm 打印机打，拆成 8 块，带两个 USB-C 充电口，用螺丝固定。见 [docs/v9_notes.md](docs/v9_notes.md)。`out/print/` 和 `out/joro_deck_v9_step.zip` 是 v9 按估计值生成的快照。

上一版的交接文档：[docs/v8_handoff.md](docs/v8_handoff.md)

一体式底座的效果图、细节图和部件图在 [docs/gallery](docs/gallery)。可以旋转的 3D 页面在 `site/`，用 `python tools/gallery.py` 重新生成。

## 文件

**服务商版**：实测值确认后，由 `python build.py` 生成到 `out/service/`，内容包括：
- `joro_dock.stl/.step`（主板，唯一的打印件）
- `assembly_reference.step`（含设备包络）
- `订单说明.txt`

目前还没有生成，因为要等实测值。

**v9 FDM 快照**（按估计值生成，自己打印用）：

| 文件 | 内容 |
|---|---|
| `out/print/joro_deck_v9.3mf` | 8 块打印件（上壳 4 块，底盖 4 块），已经摆好打印朝向，每块不超过 250 × 250 |
| `out/print/joro_deck_v9_fit_test.3mf` | 4 个试配件，**建议先打这个** |
| `out/print/stl/*.stl` | 和上面相同的零件，每块一个 STL |
| `out/joro_deck_v9_step.zip` | STEP 文件，可在 Shapr3D 中编辑：上壳、底盖、带设备包络的装配体，以及 8 块分块（装配坐标） |
| `docs/check_v9.txt` | `check.py` 的完整校验报告 |

## 重新生成

需要 Python 3.10 以上。

```bash
pip install -r requirements.txt
cd cad
python params.py              # 打印尺寸摘要
python check.py               # 干涉、间隙、公差余量、打印尺寸等检查，有失败时返回非零
python build.py               # 下单文件 -> ../out/service（要求 measurements.json 里 confirmed 为 true）
python build.py --preview     # 用估计值预览 -> ../out/service_preview（不要拿去下单）
DECK_PROFILE=lid python build.py   # 上一版：上壳 + 底盘两件
DECK_PROFILE=fdm python build.py   # v9 的 8 块分块版本
```

设备尺寸全部放在 `cad/measurements.json`，编号和实测表一一对应。

调参数时可以直接改 `cad/params.py`，也可以只在命令行临时覆盖：

```bash
DECK_PARAMS='{"SEAM_STYLE":"dovetail","KB_SKIN":0.8}' python build.py
DECK_PARAMS='{"DECK_FRONT_H":13.0}' python check.py    # 楔形前缘高度；后缘和坡度自动算（键盘要放得下）
```

楔形只改前缘高度 `DECK_FRONT_H` 一个数（一体式默认 10.0，是下限；`CABLES = True` 时键盘底下要放触控板母口，会自动抬高到约 11.2；lid 版 12.0）。后缘高度由键盘决定，一体式现在是 20.4：键盘本身是前低后高的，顶面倾斜以后键盘不用再垫那么高。一体式没有卡扣，前缘可以再低一些，`check.py` 要求不低于 10 mm（太低就托不住手腕）。lid 版前缘最低约 11.9 mm，再低前面卡扣臂的弯曲应变会超过 PA12 的 3%。

预览图由 `tools/make_images.py` 生成。它需要 node、playwright，并且要在 `RENDER_DIR` 里执行过 `npm install three`。

## 目录

```
cad/measurements.json  设备实测值（编号对应 docs/measure_sheet.md）
cad/params.py     全部参数和派生布局（service / lid / fdm 三套）
cad/deck.py       一体式主板、上壳和底盖（lid / fdm）、设备包络、试配件
cad/split.py      分块（直缝 / 燕尾缝）和打印朝向
cad/check.py      设计校验
cad/build.py      导出 STEP / STL / 3MF
tools/            渲染工具、实测示意图
legacy_v8/        v8 的 SDF + marching cubes 管线（仅作参考）
```
