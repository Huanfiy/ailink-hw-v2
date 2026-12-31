# ailink v2.0 硬件工程

![hardware: v2.0](https://img.shields.io/badge/hardware-v2.0-0f172a?style=flat-square)
![MCU: HPM5301IEG1](https://img.shields.io/badge/MCU-HPM5301IEG1-1d4ed8?style=flat-square)
![PCB: 32×18 mm · 4-Layer](https://img.shields.io/badge/PCB-32%C3%9718%20mm%20%C2%B7%204--Layer-0f766e?style=flat-square)
![process: 去 VIPPO](https://img.shields.io/badge/process-%E5%8E%BB%20VIPPO-0369a1?style=flat-square)
![status: EVT · 样板验证](https://img.shields.io/badge/status-EVT%20%C2%B7%20%E6%A0%B7%E6%9D%BF%E9%AA%8C%E8%AF%81-b45309?style=flat-square)
[![license: CERN-OHL-P-2.0](https://img.shields.io/badge/license-CERN--OHL--P--2.0-475569?style=flat-square)](LICENSE)

**单芯片 RISC-V 高速 USB 调试工具：双路 10 Mbaud 串口、CMSIS-DAP v2、8 路多功能 GPIO（含 16 位 ADC / SPI / I²C）与双路独立限流供电，32 × 18 mm 去 VIPPO 四层板。**

本仓库是 **ailink v2.0（HPM5301IEG1）** 的独立开源 KiCad 10 硬件工程。相比第一代 STM32F446 + USB3300 方案（[Huanfiy/ailink-hw-v1](https://github.com/Huanfiy/ailink-hw-v1)），改为先楫 360 MHz RISC-V 单芯片（内置 USB 2.0 HS PHY 与 1 MB Flash），面积缩小约 24%，取消外置 PHY、外部 Flash 与盘中孔（VIPPO）工艺。

[项目官网](https://ailink.huanfly.com) · [配套固件](https://github.com/Huanfiy/ailink-sw-v2) · [署名说明](NOTICE)

![ailink v2.0 正反面 3D 渲染](docs/images/board-3d.png)

> **当前状态（EVT）**：6 项数字门禁通过。样板已验证 USB 升级、双路 10 Mbaud 并发、SWD 和 GPIO，见[实板记录与测试条件](https://github.com/Huanfiy/ailink-sw-v2/blob/main/docs/validation.md)。接口功能通过不等于量产放行，供电保护、温升等仍须按[实物验证要求](product.md#首样物理验证要求不可由数字门禁替代)闭环。

---

## 核心特性与版本对比

| 特性 | **ailink v2.0（本仓库）** | [ailink v1.0](https://github.com/Huanfiy/ailink-hw-v1)（STM32F446 版） |
| --- | --- | --- |
| 主控 MCU | **HPM5301IEG1**（360 MHz RISC-V，1 MB Flash，288 KB RAM，QFN48） | STM32F446VCT6（180 MHz Cortex-M4，256 KiB Flash，LQFP100） |
| USB 2.0 HS | **片内集成 HS PHY**，正面 L1 零换层直连 | 外置 USB3300（ULPI + 有源 24 MHz 时钟）+ 选焊跳线 |
| 板载存储 | **片内 1 MB Flash**（取消外部 Flash） | 外置 8 MB SPI Flash（W25Q64） |
| 尺寸与层叠 | **32 × 18 mm** · 4 层 · 1.6 mm（面积缩减 24%） | 38 × 20 mm · 4 层 · 1.6 mm |
| 关键工艺 | **全板去 VIPPO**（U1 裸焊盘 2×2 常规盖油孔 + 背面避空） | U6 裸焊盘需 3×3 VIPPO 树脂塞孔盖帽 |
| GPIO 复用 | `J4` 集齐 **4×16 位 ADC0 + 硬件 SPI2**；`J3` 含 **I²C3 + CAN* 兼容位** | I²C1 + 3 路 12 位 ADC |
| 背面工厂/扩展 | `J6` UART0 ISP（2×3）+ `J7` 4 线 JTAG / `SPI0`（1×4） | `J6` SWD + USART3 控制台（2×3） |
| 器件数量 | 70 BOM 位号（69 双面 SMT + 1 后焊 J2，30 种 MPN） | 81 BOM 位号（80 双面 SMT + 1 后焊 J2，34 种 MPN） |

---

## 引脚与接线速查

![ailink v2.0 引脚与接口速查](docs/images/pinout.svg)

- **J2 与第一代完全兼容**：2×6 / 2.54 mm 夹板直针在双面 SMT 后二次定位焊接（剖面见 [header-cross-section.svg](docs/design/header-cross-section.svg)）；`J3 / J4` 排针出厂 DNP。
- **目标信号固定 3.3 V**：两路限流电源随板上电，仅允许目标取一路；自供电目标两电源针均不接。

---

## 硬件架构与四层叠层

![ailink v2.0 硬件架构与四层叠层](docs/images/architecture.svg)

更多布局与逐脚复用见 [2D 布局图](docs/design/layout-options.svg) 与 [HPM5301IEG1 逐脚分配表](docs/design/hpm5301-pinout.md)。

---

## 本地打开与导出制造包

需要 **KiCad 10**（环境验证版本 `10.0.8`）、系统 Python 3（可 `import pcbnew`）及 `zip`。

1. 直接用 KiCad 10 打开 [hardware/ailink-hv2.kicad_pro](hardware/ailink-hv2.kicad_pro) 查看系统架构页、完整原理图与 PCB。
2. 在仓库根目录运行完整门禁并导出制造包（生成物在 `outputs/`，不入 Git）：

```bash
python3 scripts/verify_netlist.py
bash scripts/export_all.sh review       # 在隔离副本重填铜并执行全部 6 项门禁
bash scripts/export_all.sh fabrication  # 仅全部通过时生成 outputs/ailink-hv2-fab.zip
```

**制板核心要点**（完整条款见 [fab-notes.md](docs/design/fab-notes.md)）：
- 4 层 / 32 × 18 mm（R2）/ 1.6 mm / 外层 1 oz、内层 0.5 oz / 推荐 `JLC04161H-7628` 叠层（外层介质 0.21 mm，对应正面 8 mil / 0.15 mm USB 90 Ω 差分）；
- **无需 VIPPO**：全板 109 颗 0.50/0.30 mm 过孔均为常规双面盖油，普通四层板工艺即可制板；
- 推荐黑油白字沉金（ENIG），保留背面 `huan · ailink v2.0` 阻焊开窗；双面机贴须邮票孔拼板，**禁止 V 割**。

---

## 文档导航

| 文档 | 内容 |
| --- | --- |
| [product.md](product.md) | 现行产品硬件基线：电气接口、J2 单路供电与热预算、保护与首样实测要求 |
| [DELIVERY.md](DELIVERY.md) | 当前源文件 SHA-256、全部 6 项数字门禁结果与导出命令 |
| [docs/design/fab-notes.md](docs/design/fab-notes.md) | 随制造包交付给板厂/装配方的制造与装配条件 |
| [docs/design/hpm5301-pinout.md](docs/design/hpm5301-pinout.md) | HPM5301IEG1 完整 48+EP 逐脚映射、复位态与关键选型（硬/固件交接源） |
| [docs/design/hv2-design-baseline.md](docs/design/hv2-design-baseline.md) | 紧凑布局、去 VIPPO 过孔策略与 HPM5301 芯片设计要点 |

## 开源协议

本仓库硬件设计与配套文档采用 [CERN Open Hardware Licence Version 2 - Permissive (CERN-OHL-P-2.0)](LICENSE) 协议开源；原始设计归属与分发署名见 [NOTICE](NOTICE)。

品牌使用、第三方兼容表达、验证与官方渠道说明独立于许可条款，见官网[来源与认证](https://ailink.huanfly.com/brand.html)。
