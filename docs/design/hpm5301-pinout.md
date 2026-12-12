# HPM5301IEG1（QFN48）逐脚分配、接口定义与 BOM 变更表

> **状态**：引脚冻结于 2026-12-10，BOM 更新于 2026-12-12。本表为 `ailink-hv2`（板上丝印 `ailink v2.0`）硬件原理图、PCB 扇出与未来 `ailinkv2` 固件共用的唯一引脚交接源。芯片与限流开关电气事实分别核自官方《HPM5300 系列数据手册 Rev0.11》（`HPM5300DSV011.pdf`）与[《SGM2593/SGM2593D 数据手册 Rev.B.2》](https://www.sg-micro.com/rect/assets/4c0699d6-d8dc-4bdd-bbb6-45bdec34c0f8/SGM2593_SGM2593D.pdf)。

## 1. 器件方位与整体扇出策略

- **U1 封装与方位**：`HPM5301IEG1`（QFN48，6.0 × 6.0 × 0.85 mm，0.4 mm 间距，带中央 `VSS` 裸焊盘），置于 `32 × 18 mm` 板面中轴（正面 `rot = +90°`，**1 脚在左下角**）：
  - **左侧（#37–#48，自上而下）**：`PA31–PA28` 连续 4 脚接正面 `RN4`，每路经一个过孔转至 L3 接上排 `J3`（`G4–G7`，兼容 `I2C3` 与 `MCAN3`）；`PA27/PA26`（SWD）；`PA25 (USB_DM)` / `PA24 (USB_DP)` 居左正中，**正面 L1 零过孔直连 `D1` → `J1`（USB-C）**；下部 `PA07–PA05` 与左下 `#1 PA04` 汇成 `J7`（JTAG / `SPI0`）测试区；
  - **下侧（#1–#12，自左而右）**：`PA03`（`RGB_DI`）贴近左下 `D8`；`PA00/PA01/PA02` 从主控右下沿板下侧接背面 `J6` 工厂口；
  - **右侧（#13–#24，自下而上）**：`RESETN/WAKEUP/DCDC_LP/VPMC/VDD_PMCCAP` 构成紧凑电源/复位区；`PY01/PY00` 正对 `D10/D11`（`TX1/RX1`）活动灯；`PB15/PB14`（`UART3` → `TX1/RX1`）就近对齐 `J2` 下半区；`PB13–PB10`（与上侧 `#25` 连成连续 4 脚 `ADC0_IN2..5` + `SPI2`）整体归入下排 `J4`（`G0–G3`）；
  - **上侧（#25–#36，自右而左）**：`PB08/PB09`（`UART2` → `TX2/RX2`）就近对齐 `J2` 上半区（与 `UART3` 互换后双串口零交叉）；`VREFL/VREFH/VANA` 与 `XTALI/XTALO` 位于上侧偏左，`Y1` 24 MHz 无源晶振与 `C10/C11` 置于**正面**紧贴 `U1.35/36` 实现零过孔极短走线。
- **去 VIPPO 约束**：QFN48 中央裸焊盘（EP/#49）是芯片**唯一主数字/DCDC 地（`VSS`）**。采用 **`2×2 = 4` 颗 0.50/0.30 mm 常规盖油接地过孔**直连 L2 地平面，背面对应区（`3.1 × 3.1 mm`）严格避空不放元器件 + 钢网分窗防漏锡。

---

## 2. HPM5301IEG1 完整 48 脚 + EP 逐脚表

### 2.1 GPIO 引脚分配（29 / 29 满配，零冲突）

| QFN48 脚号 | 芯片脚名 | 网络名 | 归属 | 复用功能（HPM5301 实有） | 复位态（手册表 6） | 硬件与固件要点 |
| ---: | --- | --- | --- | --- | --- | --- |
| 44 | `PA24` | `USB_DP` | USB0 | `USB0_DP`（模拟模式） | GPIO 输入保持 | 必须置 `PAD[FUNC_CTL].ANALOG=1`；正面 L1 直连 D1→J1；**QFN48 无外部 `USB0_VBUS` 脚，固件初始化 USB 协议栈前必须调用 `usb_phy_using_internal_vbus(HPM_USB0)`**（启用片内 VBUS 覆盖，否则设备无法枚举） |
| 43 | `PA25` | `USB_DM` | USB0 | `USB0_DM`（模拟模式） | GPIO 输入保持 | 同上；差分 90 Ω 目标 |
| 12 | `PA00` | `ISP_UART0_TX` | J6 工厂口 | `UART0_TXD (ALT2)` | GPIO 输入保持 | 经 220 Ω 串阻接 `J6.3`（板端 TX）；ROM ISP 专用 |
| 11 | `PA01` | `ISP_UART0_RX` | J6 工厂口 | `UART0_RXD (ALT2)` | GPIO 输入保持 | 经 220 Ω 串阻接 `J6.4`（板端 RX）；ROM ISP 专用 |
| 8 | `PA02` | `BOOT0` | J6 工厂口 | `BOOT_MODE0`（独立不复用） | GPIO 输入保持 | 10 kΩ 下拉至 GND，直连 `J6.6`；拉高+复位进 UART0 ISP |
| 27 | `PB08` | `TX2` | J2 目标串口 2 | `UART2_TXD (ALT2)` | GPIO 输入保持 | 经 RN2.4 → D3 → `J2.1`（CDC1 TX2）；对齐 J2 上半区零交叉；复位高阻 |
| 26 | `PB09` | `RX2` | J2 目标串口 2 | `UART2_RXD (ALT2)` | GPIO 输入保持 | 经 RN2.3 ← D3 ← `J2.3`（CDC1 RX2）；对齐 J2 上半区零交叉；复位高阻 |
| 20 | `PB15` | `TX1` | J2 目标串口 1 | `UART3_TXD (ALT2)` | GPIO 输入保持 | 经 RN2.2 → D3 → `J2.7`（CDC0 TX1）；对齐 J2 下半区零交叉；复位高阻 |
| 21 | `PB14` | `RX1` | J2 目标串口 1 | `UART3_RXD (ALT2)` | GPIO 输入保持 | 经 RN2.1 ← D3 ← `J2.9`（CDC0 RX1）；对齐 J2 下半区零交叉；复位高阻 |
| 41 | `PA27` | `T_SWCLK` | J2 目标 SWD | GPIO / `SPI1_SCLK (ALT5)` | GPIO 输入保持 | 经 RN1.2 → D2 → `J2.8`；复位高阻，可选 SPI 加速 |
| 42 | `PA26` | `T_SWDIO` | J2 目标 SWD | GPIO | GPIO 输入保持 | 经 RN1.1 → D2 → `J2.10`；复位高阻 |
| 4 | `PA10` | `T_nRESET` | J2 目标 SWD | GPIO（开漏输出） | GPIO 输入保持 | 经 RN1.3 → D2 → `J2.4`；复位高阻 |
| 22 | `PB13` | `TGPIO0` | J4 用户 GPIO | `ADC0_IN5` / `SPI2_MOSI` / `UART3_RTS(DE)` / `GPTMR1_COMP_3` / `ACMP` | GPIO 输入保持 | **G0**（J4.1），经 RN3.4 → D4；与 G1–G3 组成完整 SPI2 + 4 路 16 位 ADC；高配兼容 `QEI0_B` |
| 23 | `PB12` | `TGPIO1` | J4 用户 GPIO | `ADC0_IN4` / `SPI2_MISO` / `UART3_CTS` / `ACMP` | GPIO 输入保持 | **G1**（J4.2），经 RN3.3 → D4；高配兼容 `QEI0_A` |
| 24 | `PB11` | `TGPIO2` | J4 用户 GPIO | `ADC0_IN3` / `SPI2_SCLK` / `UART2_CTS` / `ACMP` | GPIO 输入保持 | **G2**（J4.3），经 RN3.2 → D4；16 位 ADC + SPI2 |
| 25 | `PB10` | `TGPIO3` | J4 用户 GPIO | `ADC0_IN2` / `SPI2_CS_0` / `UART2_RTS(DE)` / `GPTMR0_COMP_2` / `ACMP` | GPIO 输入保持 | **G3**（J4.4），经 RN3.1 → D4；支持 SPI2/ADC/PWM/流控 |
| 40 | `PA28` | `TGPIO4` | J3 用户 GPIO | `I2C3_SDA (ALT4)` | GPIO 输入保持 | **G4**（J3.1），经 RN4.1 → D5；预留 I²C SDA（外置上拉） |
| 39 | `PA29` | `TGPIO5` | J3 用户 GPIO | `I2C3_SCL (ALT4)` | GPIO 输入保持 | **G5**（J3.2），经 RN4.2 → D5；预留 I²C SCL（外置上拉） |
| 38 | `PA30` | `TGPIO6` | J3 用户 GPIO | GPIO | GPIO 输入保持 | **G6**（J3.3），经 RN4.3 → D5；高配兼容 `MCAN3_RXD` (CAN-FD) |
| 37 | `PA31` | `TGPIO7` | J3 用户 GPIO | GPIO | GPIO 输入保持 | **G7**（J3.4），经 RN4.4 → D5；高配兼容 `MCAN3_TXD` (CAN-FD) |
| 1 | `PA04` | `JTAG_TDO_SPI0_CS` | J7 背面预留口 | `JTAG_TDO (ALT24)` / `SPI0_CS_0 (ALT5)` | 高阻 (`JTAG.TDO`) | `J7.1`（方盘）；4 线 JTAG 与独立 `SPI0` 双用 |
| 48 | `PA05` | `JTAG_TDI_SPI0_SCK` | J7 背面预留口 | `JTAG_TDI (ALT24)` / `SPI0_SCLK (ALT5)` | 输入上拉 (`JTAG.TDI`) | `J7.2` |
| 47 | `PA06` | `JTAG_TCK_SPI0_MISO` | J7 背面预留口 | `JTAG_TCK (ALT24)` / `SPI0_MISO (ALT5)` | 输入下拉 (`JTAG.TCK`) | `J7.3` |
| 46 | `PA07` | `JTAG_TMS_SPI0_MOSI` | J7 背面预留口 | `JTAG_TMS (ALT24)` / `SPI0_MOSI (ALT5)` | 输入上拉 (`JTAG.TMS`) | `J7.4` |
| 7 | `PA03` | `RGB_DI` | 板上 RGB 灯 / `BOOT1` | `BOOT_MODE1` 复用 + `FGPIO` | GPIO 输入保持 | 接 `D8`（WS2812B-2020-V6）高阻 `DI` + 10 kΩ 下拉；复位严格 `0 V` 且灯灭；`FGPIO`+`mcycle` 30 µs 精确发帧 |
| 19 | `PY00` | `LED_TX1` | 板上活动灯 | `PGPIO_Y_00` / `SOC_GPIO_Y_00` | **输出高电平** (`PUART.TXD`) | 驱 `D10`（TX1 黄/琥珀 `19-213/Y2C-CQ2R2L/3T(CY)`），**统一低有效**（复位输出高=天然灭灯），1.5 kΩ |
| 18 | `PY01` | `LED_RX1` | 板上活动灯 | `PGPIO_Y_01` / `SOC_GPIO_Y_01` | 输入上拉 (`PUART.RXD`) | 驱 `D11`（RX1 绿 `KT-0603G`，与 `D9` 同料），**统一低有效**（复位上拉=天然灭灯），1 kΩ |
| 2 | `PA08` | `LED_TX2` | 板上活动灯 | GPIO | 输入上拉 (`JTAG.TRST`) | 驱 `D12`（TX2 黄/琥珀 `19-213/Y2C-CQ2R2L/3T(CY)`），**统一低有效**（复位上拉=天然灭灯），1.5 kΩ |
| 3 | `PA09` | `LED_RX2` | 板上活动灯 | GPIO | GPIO 输入保持 | 驱 `D13`（RX2 绿 `KT-0603G`，与 `D9` 同料），**统一低有效**（复位高阻=天然灭灯），1 kΩ |

> **关键复位安全与零多余元件校验**：
> - 全部 15 根外部目标脚（4 UART + 3 SWD/nRST + 8 GPIO）100% 落在纯 GPIO 复位态，无任何 `JTAG` 上下拉、`PUART` 输出或 `BOOT` 绑带串扰。
> - `PA03 (BOOT_MODE1)` 复用给高阻输入的 `WS2812B DI`，仅保留原本必需的 10 kΩ 下拉电阻，复位期严格锁定 `0.00 V`；`PA02 (BOOT_MODE0)` 独立配 10 kΩ 下拉接 `J6.6`。
> - 4 颗 UART 活动灯（`D10–D13`）**100% 统一低有效**（沿用旧板 `+3V3 → LED → 限流阻 → MCU` 电路与对称布局；TX 配 1.5 kΩ、RX 与 `D9` 同料配 1 kΩ），无需任何额外下拉电阻，复位/ISP 期间全部天然熄灭。
> - **USB VBUS 检测（QFN48 固件必填）**：`HPM5301IEG1`（QFN48）未引出外部 `USB0_VBUS` 脚且板子为纯总线供电设备；`ailinkv2` 固件在 USB0 初始化阶段**必须调用 `usb_phy_using_internal_vbus(HPM_USB0)`**（启用片内 VBUS 覆盖），否则硬件无法上报连接态。

### 2.2 电源、时钟与系统控制引脚（19 脚 + EP）

| QFN48 脚号 | 芯片脚名 | 网络名 | 外部连接与去耦要求（核对手册 §3.1 表 7） |
| --- | --- | --- | --- |
| 5, 9, 28, 33, 45 | `VDD_SOC` | `VDD_SOC` | 片内 DCDC 输出（1.05–1.275 V），经 `L1` 供电；总滤波 `C_SOC1/2 = 2 × 22 µF (0603)` + 各脚就近 `100 nF (0402)` |
| 15 | `DCDC_LP` | `DCDC_LP` | 片内 DCDC 开关输出，极短粗线接 `L1 (4.7 µH)` 至 `VDD_SOC` |
| 16 | `VPMC` | `+3V3` | 电源管理域与片内 DCDC/LDO 输入 3.3 V；就近 `4.7 µF (0603) + 100 nF (0402)` |
| 17 | `VDD_PMCCAP` | `VDD_PMCCAP` | 片内 `LDOPMC` (1.1 V) 退耦：就近 **`4.7 µF (0603) + 100 nF (0402)`** 至 GND，不接外部负载 |
| 10 | `VDD_OTPCAP` | `VDD_OTPCAP` | 片内 `LDOOTP` (2.5 V) 退耦：就近 **`4.7 µF (0603) + 100 nF (0402)`** 至 GND，不接外部负载 |
| 6, 34 | `VIO_B00` | `+3V3` | Port A IO 电源 3.3 V，每脚就近 `100 nF (0402)` |
| 29 | `VIO_B01` | `+3V3` | Port B IO 电源 3.3 V，就近 `100 nF (0402)` |
| 31, 32 | `VREFH`, `VANA` | `VDDA` | 模拟电源与 ADC 参考正压：经 `FB1 (600 Ω @ 100 MHz)` 取自 `+3V3`，就近 `1 µF (0603) + 100 nF (0402)` |
| 30 | `VREFL` | `GND` | ADC 参考地，短接中央 EP 后经接地过孔连 L2 |
| 35, 36 | `XTALI`, `XTALO` | `XTAL24M_IN / OUT` | 接 `Y1` 24 MHz 无源晶振（`CL = 9 pF`）+ 2 × `12 pF (0402 C0G)` 负载电容；正面直连，L2 连续地参考 |
| 13 | `RESETN` | `MCU_RESETN` | `10 kΩ` 上拉至 `+3V3` + `100 nF` 至 GND（满足手册表 12 ≥300 µs 低电平脉宽），直连 `J6.5` |
| 14 | `WAKEUP` | `MCU_WAKEUP` | `10 kΩ` 上拉至 `+3V3`（低有效唤醒输入，固定拉高严禁悬空） |
| 49 (EP) | `VSS` | `GND` | 中央裸焊盘，芯片唯一主地：多过孔阵列直连 L2 地，背面避空去 VIPPO |

---

## 3. 背面维护口（J6）与预留测试口（J7）脚序

### 3.1 J6 工厂烧录 / 救砖口（背面 2×3，1.27 mm，Ø0.80 mm 无孔盘，内移远离板边）

| J6 脚号 | 信号 | 连接说明 |
| ---: | --- | --- |
| 1（方盘） | `+3V3` | 本机 3.3 V 电压参考（USB 供电时治具不得灌电） |
| 2 | `GND` | 公共地 |
| 3 | `ISP_UART0_TX_J` | 经 220 Ω 接 `PA00`（板端 TX，ROM UART0 ISP / 调试日志） |
| 4 | `ISP_UART0_RX_J` | 经 220 Ω 接 `PA01`（板端 RX，ROM UART0 ISP） |
| 5 | `MCU_RESETN` | 直连 `RESETN`（治具拉低触发硬件复位） |
| 6 | `BOOT0` | 直连 `PA02`（治具拉高至 3.3 V 后复位进入 ROM UART0 ISP） |

### 3.2 J7 预留 4 线 JTAG / `SPI0` 测试焊盘（背面 1×4，1.27 mm，Ø0.80 mm 无孔盘）

| J7 脚号 | 芯片脚 | JTAG 模式 | `SPI0` 扩展模式 |
| ---: | --- | --- | --- |
| 1（方盘） | `PA04` | `JTAG_TDO` | `SPI0_CS_0` |
| 2 | `PA05` | `JTAG_TDI` | `SPI0_SCLK` |
| 3 | `PA06` | `JTAG_TCK` | `SPI0_MISO` |
| 4 | `PA07` | `JTAG_TMS` | `SPI0_MOSI` |

> J7 无器件不贴装；需要供电参考与共地时就近取自 J6.1 / J6.2 或 J2。

---

## 4. 关键物料清单（相对原 RET6 版）

> 已筛选的 ESD（`USBLC6-2P6(UMW)`、`TPD4S010DQAR-N`、`H5VL10B`）、排阻（`4D02WGJ0101TCE`）、LDO（`BCT2057ELT33-TR`）、RGB（`WS2812B-2020-V6`）、USB-C（`HRO TYPE-C-31-M-12`）与绿灯（`KT-0603G`）均保持原 MPN；通用阻容、磁珠与活动黄灯统一收口到国产/立创基础库。

### 4.1 删除的旧料

- 主控与 PHY：`STM32F446RET6` (U1)、`USB3300-EZK-TR` (U6)、`JP1 / JP2`（0 Ω 选焊电阻）、`R43` (12 kΩ)、`R44` (820 Ω)、`R45` (0 Ω)、`C20–C27`（USB3300 专用去耦 8 颗）；
- 外部 Flash：`W25Q64JVZPIQ` (U2)、`R7`（Flash CS 上拉）、Flash 专用去耦；
- 旧有源晶振：`ASE-24.000MHZ-L-R-T` (旧 Y1) 及其专用去耦 `C19`。

### 4.2 新增 / 替换物料

| 位号 | 角色 | 选定型号（MPN） | 关键规格与封装 | 高度 / 选型依据 |
| --- | --- | --- | --- | --- |
| `U1` | 主控 MCU | **`HPM5301IEG1`** | 360 MHz RISC-V, 1 MB Flash, 288 KB SRAM, HS USB PHY；**QFN48 (6×6 mm, P0.4)** | 0.85 mm 高；无需换 HPM5321 |
| `L1` | 片内 DCDC 功率电感 | **`WPN201610H4R7MT`**（Sunlord 顺络，LCSC `C97006`） | **4.7 µH ±20%**，全屏蔽功率电感，Isat ~1.5 A，DCR ≤ 425 mΩ；**2016 (2.0×1.6 mm)** | **最大高度 1.0 mm**，国产低成本直替，同 2016 封装 |
| `C_SOC1, C_SOC2` | DCDC 输出主滤波电容 | **`CL10A226MQ8NRNC`**（Samsung，立创基础库 `C59461`） | **22 µF ±20%**，6.3 V，X5R；**0603**（2 颗并联 = 44 µF） | 约 0.9 mm 高；落在手册 33–66 µF 居中区间 |
| `Y1` | 24 MHz 无源晶振 | **`X322524MLB4SI`**（YXC 扬兴，常用现货） | **24.000 MHz**，±10 ppm，**`CL = 9 pF`**；**SMD3225-4P (3.2×2.5 mm)** | **0.7 mm 高**；低 CL 贴合 HPM5300 表 13，外壳 2/4 脚接地 |
| `C_X1, C_X2` | 晶振负载电容 | **`0402CG120J500NT`**（Fenghua 风华，立创基础库 `C1547`） | **12 pF ±5%**，50 V，**C0G/NP0**；**0402**（2 颗） | $(12\times12)/(12+12) + 3\text{ pF} = 9.0\text{ pF}$ 精准匹配 `Y1` |
| `U4, U5` | J2 双路独立限流开关 | **`SGM2593DXTDI6G/TR`** | 2.5–6 V，典型 60 mΩ，短路折返、反向电压保护和快速泄放；TDFN-2×2-6AL | 高 ≤ 0.80 mm；1=VOUT，2=ILIM，3=nFAULT（NC），4=EN（接各自 VIN），5=GND，6=VIN，7=EP 接地 |
| `R36` | U4 / 5 V 限流 | `0402WGF2402TCE`（厚声基础库 `C25769`） | 24 kΩ ±1%，0402 | U4.2 → R36 → GND（典型 292 mA） |
| `R37` | U5 / 3.3 V 限流 | `0402WGF4702TCE`（厚声基础库 `C25792`） | 47 kΩ ±1%，0402 | U5.2 → R37 → GND（典型 151 mA） |
| `C16, C18` | 开关输出 | `CL21A476MQYNNNE`（三星基础库 `C16780`） | 47 µF ±20%，6.3 V X5R，0805 | 高 ≤ 1.45 mm（低于 J2 背面 1.74 mm），须核对偏压下有效容量 |

目标板只能取一路。限流点和持续带载验证条件见 [J2 单路供电预算](../../product.md#j2-单路供电预算)。

> 全板 0603 `4.7 µF`（含 `C1 / C2 / C7 / C15 / C17 / C25 / C27`）统一合并为 `CL10A475KO8NNNC`（4.7 µF / 16 V / 0603，基础库 `C19666`）。整机上电浪涌验证见 [电源、限流与启动](../../product.md#电源限流与启动)。
