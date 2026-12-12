# AGENTS.md — ailink-hv2

适用于整个仓库。首轮读本文建立概貌，再按任务查索引；不要默认遍历大体积 KiCad 文件或生成物。

## 1. 项目概貌

`ailink-hv2`（板上丝印 `ailink v2.0`）是基于先楫 **`HPM5301IEG1`**（QFN48）的独立 KiCad 硬件工程，提供单 USB-C（片内高速 PHY）双 10 Mbaud UART、CMSIS-DAP v2 与 8 路多功能 GPIO。采用 32 × 18 mm、四层、1.6 mm、双面布局、无用户按键基线；取消外置 USB3300、取消外部 W25Q64、取消 VIPPO 盘中孔（`U1` EP 采用 2×2 常规盖油接地过孔），并在 J2 5 V / 3.3 V 对外输出新增双路独立限流开关。

本项目与旧版 `../ailink-pcb` 完全独立推进；配套固件后续将另开 `ailinkv2` 仓库，不在本仓库构建，也不修改 `../ai-link`。

## 2. 按任务查入口

| 任务 | 文件 / 目录与用途 |
| --- | --- |
| 查产品硬件基线与接口 | [product.md](product.md)：外形、接口脚序、限流供电、保护与首样物理验证要求 |
| 查交付状态与数字门禁 | [DELIVERY.md](DELIVERY.md)：当前 SHA-256、门禁结果、运行命令与实物闭环边界 |
| 查制板与装配工艺条件 | [fab-notes.md](docs/design/fab-notes.md)：32 × 18 mm 四层板规、去 VIPPO 与装配核对 |
| 查已冻结的迁移与架构决策 | [hv2-design-baseline.md](docs/design/hv2-design-baseline.md)：主控、工艺、限流、BOM 锁定与脚本边界 |
| 查完整 48+EP 逐脚表与新增物料 | [hpm5301-pinout.md](docs/design/hpm5301-pinout.md)：硬/固件共用引脚交接表、J6/J7 定义、BOM 增量 |
| 查项目立项与目标 | [project.md](project.md)：项目背景、核心接口目标与推进顺序 |
| 原生 KiCad 源文件 | `hardware/`：`.kicad_pro`、两页 `.kicad_sch`、`.kicad_pcb`、`.kicad_dru` 与本地库 `hardware/lib/` |
| 检查与制造导出门禁 | `scripts/`：`product_config.py`（唯一配置源）、`verify_netlist.py`、`check_product.py`、`si_check.py`、`check_assembly.py`、`pcb_drc.py`、`render_layout.py`、`export_all.sh` |
| Blender 建景与宣传片 | [拍摄与出片](DELIVERY.md#blender-宣传片) · `scripts/promo.py`、`scripts/studio/`；工程和成片在 `outputs/promo/` |
| 查文档治理与清理规范 | [docs-rules.md](docs-rules.md)：信息分层、落档门槛与清理准则 |

> 说明：`outputs/` 为检查报告、PDF、BOM/POS 与制造包导出目录，不入 Git。

## 3. 环境约定

在仓库根目录执行。使用 **KiCad 10 的 `kicad-cli`、标准库及能 `import pcbnew` 的系统 Python 3**（环境为 KiCad 10.0.8），不要默认虚拟环境可用。制造打包需 `zip`。

**测试按需，不入库。** 优先使用工程检查门禁；确需复现具体问题时，在仓库外的临时目录编写用例，不创建或提交测试套件。

## 4. 修改与验收底线

**关闭整个工程只针对写主 `.kicad_pro`。** 改设计规则、网络类、预设尺寸等工程配置前先查会话和锁；若项目仍打开或无法确认已关闭，先请用户保存并关闭本项目的编辑器和项目管理器，确认后重读磁盘配置再改，改后从磁盘核对。

**看图不阻塞改图。** 只读检查、隔离副本，以及不写 `.kicad_pro` 的图纸或 PCB 局部修改，无需仅因有锁就请用户退出。写回前核对磁盘未被外部改写，写回后提醒从磁盘重新载入。

1. **原生维护 KiCad 源文件，不引入全量覆写生成脚本**。原理图与 PCB 均直接原生维护，严禁写从零重建覆盖主工程的脚本；脚本只负责项目库管理、唯一配置源、规则检查、制造导出与只读渲染。
2. **严守关键物料锁定边界**。已筛选的 ESD（`USBLC6-2P6(UMW)`、`TPD4S010DQAR-N`、`H5VL10B`）、排阻（`4D02WGJ0101TCE`）、LDO（`BCT2057ELT33-TR`）、RGB（`WS2812B-2020-V6`）、USB-C（`HRO TYPE-C-31-M-12`）如需替换，**必须先与用户沟通**。HPM5301 片内 DCDC 外围电感与电容以超薄优雅为先（≤ 1.0 mm），不以低价妥协。
3. **守住关键电气与工艺边界**。
   - **USB 路径**：`J1 → 正面 D1 → HPM5301 (PA24/PA25)` 优先全程走 L1 并直接参考 L2 完整地平面，90 Ω 差分目标，尽量零换层；
   - **去 VIPPO**：QFN48 中央裸焊盘（唯一主地 `VSS`）背面严格避空不放器件，采用常规接地过孔阵列 + 分窗钢网；
   - **目标保护与复位安全**：全部 15 路外部目标脚均须落在复位高阻的普通 GPIO 上；J2.2（5 V）与 J2.6（3.3 V）各经独立限流开关输出，按 [J2 单路供电预算](product.md#j2-单路供电预算) 二选一取电，短路不得拉垮主控供电；
   - **布线美学偏好**：布局布线坚持**简洁、少过孔、对齐、对称**，不靠降低 DRC/间距标准或增加忽略项消除报错。
4. **源文件与检查同步、按证据交付**。改电路、封装、位置或脚序时，同步 `product_config.py` 与文档；交付结论须引用匹配当前源文件 SHA-256 的报告，并明确区分数字检查通过与实物实测项（含叠层阻抗、双路 10 Mbaud、限流与 LDO 温升）。
5. **3D 渲染边界**。以 KiCad 标准 STEP / `Alt+3` 为装配依据；Blender 顶标、光效和分层动画不回写硬件源文件，不覆盖已有手调工程。

## 5. 协作文档

按 [docs-rules.md](docs-rules.md) 在事实所属文件就地更新；本文只保留索引、环境与硬约束，不复制参数、交付计数或过程日志。尊重 [.gitignore](.gitignore)，不纳入 `outputs/`、第三方二进制或个人 AI 配置目录。
