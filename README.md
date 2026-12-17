# joropad

Razer Joro + Apple Magic Trackpad（USB-C）的桌面底座，用 3D 打印制作。

## 现在的方向：DuoKey 折叠壳改 Joro 版

选定用 MakerWorld 上的 DuoKey 折叠壳（3504068）改成 Joro 用。原模型是 MakerWorld Exclusive License，
所以仓库里只放生成脚本，不放模型：

```bash
python tools/duokey_joro.py <DuoKey1.1.3mf> [--renders]   # 输出到 out/duokey_joro/（已 git-ignore，只供自己打印）
```

改了什么、怎么打印见 [docs/duokey_joro.md](docs/duokey_joro.md)。下面的左右底座和前后底座留作备选。

## 备选：左右底座（键盘在左，触控板在右）

![front](docs/gallery_side/01_front_left.png)
![back](docs/gallery_side/03_rear_right.png)
![assemble](docs/gallery_side/05_assemble.png)

- **布局**：键盘在左、触控板在右，前沿对齐，中间隔 10 mm。外形约 481 × 122 mm，整块斜面，前高 12.0 mm、后高 17.1 mm，坡度 2.4°（就是 Joro 放在桌上时顶面的斜度）。约 250 g。
- **高度**：Joro 站在自己的橡胶脚垫上；触控板躺在垫高的实心底上，玻璃和键盘铝面一样高。触控板本身比键盘薄，放在桌上要低 5 mm 左右，这里给垫平了。两个设备顶面都比底座顶面低 0.3 mm。想让触控板再高一点或低一点，改 `TP_RAISE`。
- **两件拼成**：481 mm 超过 JLC3DP MJF 一次能打的 370 mm，所以分成左件（键盘，312 mm）和右件（触控板，169 mm）。拼缝在触控板开口的左边。右件带一条半燕尾滑轨，从后面往前推，插进左件隔断下面的槽；槽的前端是封死的，推到底就停。拼好以后左右、上下都拉不开，只能往后抽出来。滑轨间隙 0.2 mm，不用螺丝、不用胶。顶面只在触控板前后两条窄边上看得到拼缝。
- **充电和开关**：两个设备的 Type-C 口和开关都在后边，后墙上对着它们开小窗：充电线直接插进去，开关用指甲或笔尖拨。顶面只有两个设备开口，其他什么都不开。
- **取出**：底面每件有一个长圆孔，手指从下面一推设备就出来。底面是平的。
- **材料**：MJF 尼龙 PA12，两件都是实心的，没有封闭空腔。

模型 `cad/side.py`，检查 `cad/side_check.py`（报告 [docs/check_side_estimates.txt](docs/check_side_estimates.txt)），下单文件 `cad/side_build.py`，图和 3D 页面 `tools/gallery_side.py`（图在 [docs/gallery_side](docs/gallery_side)，3D 页面在 `site/`）。

1. 按 [待测量表](docs/to_measure.md) 量触控板和充电线插头。
2. 下单和装配看 [下单与装配指南](docs/order_guide.md)。
3. **实测值没确认之前，程序不会生成下单文件**（`side_build.py --preview` 只出预览）。

```bash
cd cad
python side.py                    # 尺寸摘要
python side_check.py              # 全部检查
python side_build.py --preview    # 预览 -> ../out/side_preview（不要拿去下单）
python side_build.py              # 下单文件 -> ../out/side（要求 measurements.json 里 confirmed 为 true）
cd .. && python tools/gallery_side.py   # 重新出图、部件图和 3D 页面
```

调参数可以直接改 `cad/side.py` 开头那一段，也可以临时覆盖：`SIDE_PARAMS='{"TP_RAISE": 1.0}' python side_check.py`。

## 以前的设计：前后布局（触控板在键盘前面）

键盘在后、触控板在前，一整块打印（304.4 × 251.0 mm）。代码在 `cad/params.py` / `cad/deck.py`（service 档），图在 [docs/gallery](docs/gallery)，用 `python tools/gallery.py` 重新生成。两个设备都用蓝牙，主板里不走线；Joro 的开关正对后面一个小窗。旧的走线做法也还在程序里：`CABLES = True` 把线藏在主板里，`TOP_NOTCHES = True` 在顶面开手指位。

![deck](docs/img/svc_hero.png)

用 build123d（OpenCascade）建模，可以直接输出 STEP。前后布局有三种生成方式：

- **service**：一体式开口底座，交给打印服务商一次成型（JLC3DP MJF 尼龙 PA12），只有主板 1 件。两个口袋直上直下，没有弹片：键盘开口左右和后面留 0.8 mm、前面 0.3 mm，触控板四周留 0.5 mm。
- **lid**（已不适用）：上壳 + 底盘两件。Joro 的键帽只高出铝面 1.2 mm，上壳会把键帽盖平，只作参考。用 `DECK_PROFILE=lid` 生成，图在 [docs/gallery_lid](docs/gallery_lid)。
- **fdm**（v9）：用自己的 256 mm 打印机打，拆成 8 块，带两个 USB-C 充电口，用螺丝固定。见 [docs/v9_notes.md](docs/v9_notes.md)。

上一版的交接文档：[docs/v8_handoff.md](docs/v8_handoff.md)

## 文件

**左右底座**：实测值确认后，由 `python side_build.py` 生成到 `out/side/`，内容包括：
- `dock_left_keyboard.stl/.step`（左件）和 `dock_right_trackpad.stl/.step`（右件）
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
cad/side.py       左右底座（现在的设计）：两件、燕尾滑轨、后面的小窗
cad/side_check.py / side_build.py   左右底座的检查和下单文件
cad/params.py     全部参数和派生布局（service / lid / fdm 三套）
cad/deck.py       一体式主板、上壳和底盖（lid / fdm）、设备包络、试配件
cad/split.py      分块（直缝 / 燕尾缝）和打印朝向
cad/check.py      设计校验
cad/build.py      导出 STEP / STL / 3MF
tools/            渲染工具、实测示意图
legacy_v8/        v8 的 SDF + marching cubes 管线（仅作参考）
```
