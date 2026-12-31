# ailink v2.0（ailink-hv2）产品板工程

打开 **`hardware/ailink-hv2.kicad_pro`**（KiCad 10.0.8）。在原理图层次结构中选 `系统架构` 看框图，选 `ailink-hv2` 看完整电路。本工程为基于 `HPM5301IEG1` 的独立硬件仓库，不依赖或回写 `../ailink-pcb` 与 `../ai-link`。

| 内容 | 入口 |
| --- | --- |
| 产品与装配基线 | [product.md](product.md) · [设计基线](docs/design/hv2-design-baseline.md) · [制造条件](docs/design/fab-notes.md) |
| 电气设计 | [第 1 页：系统架构](hardware/ailink-hv2-architecture.kicad_sch) · [第 2 页：完整电气原理图](hardware/ailink-hv2.kicad_sch) |
| 布局与布线 | [主 PCB](hardware/ailink-hv2.kicad_pcb) · [布局示意](docs/design/layout-options.svg) |
| 固件与引脚交接 | [HPM5301IEG1 逐脚分配表](docs/design/hpm5301-pinout.md) · [配套固件](https://github.com/Huanfiy/ailink-sw-v2) |

**当前状态：全部 6 项数字门禁通过（`digital_checks_passed: true`），已生成 [v2.0 首样制造包](outputs/ailink-hv2-fab.zip)；[样板接口实测](https://github.com/Huanfiy/ailink-sw-v2/blob/main/docs/validation.md)覆盖 USB、双串口、SWD 与 GPIO。电气与制造验证尚未全部闭环，未放行量产（`production_qualified: false`）。**

**J2 供电**只允许目标取一路。两路 SGM2593D 随板上电，5 V 约 300 mA、3.3 V 约 150 mA。持续输出能力待首样按[单路供电预算](product.md#j2-单路供电预算)验证，3.3 V 支路在高压、高温下须降额。

## 数字门禁汇总

本次导出匹配当前源文件 SHA-256（完整哈希清单见 `outputs/reports/verification.json`）：

- `hardware/ailink-hv2.kicad_pcb`：`eb8567def3fde042e34bc604faab23d874baa61e16f7b15393bdce4dbe99def5`
- `hardware/ailink-hv2.kicad_sch`：`f67bfc282cc3fd814be4dfe0fe680880e5d59161d793a20efaaea6855277e12d`
- `hardware/ailink-hv2-architecture.kicad_sch`：`2a18dc92cdbcc22eda8ab0d614f957df6436eb98f3fde93b4838af7bb45a57bd`
- `hardware/ailink-hv2.kicad_pro`：`6a8b5bc3368ef29dfc1ae9571d780ed57f4386c0f43a9e2f999da5d5a3c46108`

| 门禁 | 报告文件（`outputs/reports/`） | 结果与关键指标 |
| --- | --- | --- |
| 网表一致性 | `netlist-check.txt` | **PASS** — 96 网络、74 封装，HPM5301 逐脚/保护/DCDC/双限流断言全过 |
| 原理图 ERC | `erc-report.txt` | **PASS** — `0 Errors, 0 Warnings` |
| 重填铜 PCB DRC | `drc-report.json` | **PASS** — `0 violations, 0 unconnected_items, 0 schematic_parity` |
| USB HS 几何 | `si-report.txt` | **PASS** — `D1` 正面内联、`F.Cu` 零换层；`HS/A` 7.867 / 6.222 mm（偏斜 1.645 mm ≤ 2.0）；`HS/B` 5.343 / 5.310 mm（偏斜 0.033 mm ≤ 2.0） |
| 产品规则检查 | `product-check.txt` | **PASS** — `110 / 110` 通过；背面沉金横标开窗由接地铜完整覆盖且避开过孔，32 × 18 mm 四层板、109 颗 0.50/0.30 mm 双面盖油过孔、`L2` 零信号线且 USB 下地完整、`U1` EP 2×2 非 VIPPO + 背面避空、24 MHz 晶振正面零过孔、4/8/16 mil 线宽、电源与地焊盘入口、分支变宽及 IN/OUT/EN 检查通过 |
| 装配与锁定料检查 | `assembly-check.txt` | **PASS** — 70 BOM 位号、69 SMT 贴片坐标（正面 21 / 背面 48，`J2` 二次夹板焊）、锁定 MPN 与 R36/R37 阻值、立创编号跨文件核验、DNP 无锡膏、`U1` EP 9 窗正面锡膏与 4 过孔零重叠（≥ 0.10 mm 避让）、`U4/U5` EP 各 2 窗背面锡膏 |

> 说明：`outputs/` 为生成目录不入 Git；运行下方命令可本地复现全部报告、PDF、BOM/POS 与制造包。紧凑布局与布线见 [设计基线 §2.8](docs/design/hv2-design-baseline.md#28-紧凑布局与布线)。

## 检查与制造导出命令

```bash
python3 scripts/verify_netlist.py
bash scripts/export_all.sh review       # 隔离副本重填铜检查；任一项失败返回非零
bash scripts/export_all.sh fabrication  # 仅全部 6 项通过时生成 outputs/ailink-hv2-fab.zip
```

`outputs/` 顶层交付一份两页原理图 `ailink-hv2-schematic.pdf`、一份已装 `ailink-hv2-bom.csv`、一份双面 SMT 坐标 `ailink-hv2-positions.csv`；全部数字检查通过并执行 `fabrication` 时，额外生成 `ailink-hv2-fab.zip`（含 11 层 Gerber、PTH/NPTH 钻孔与钻孔图、BOM/POS、`FAB-NOTES.md`、`verification.json`、`LICENSE` 和 `NOTICE`）。

## 实物验证边界与后续阶段

数字门禁通过不代表已获量产资格，投板与首样回板须闭环以下事项（详见 [fab-notes.md](docs/design/fab-notes.md) 与 [product.md](product.md#首样物理验证要求不可由数字门禁替代)）：

1. **投板前与板厂确认**：32 × 18 mm 邮票孔/铣槽拼板（禁 V 割，避开 J1/J2/J3/J4）、背面沉金横标的阻焊桥及对位能力、按实际四层叠层场求解 USB 正面 8 mil / 0.15 mm 间隙的 90 Ω ±10% 阻抗（附 coupon）。
2. **首样实物台架验证**：USB HS/FS 正反插枚举与眼图、双路 10 Mbaud 全双工 UART + CMSIS-DAP 并发压力、`U4` / `U5` 限流拐点/短路自恢复/反灌保护与 [持续输出上限与 `U3` 温升](product.md#电源限流与启动)、24 MHz 晶振起振裕量、16 位 ADC0 实测噪声、`J6` UART0 ISP 与 `J7` JTAG/SPI0 连通性、`J2` 同板厚试片夹板焊接。
