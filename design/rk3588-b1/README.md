# RK3588 B1 · 目标板候选

2026-12-14 · [阶段一判据](../../docs/RK3588最小系统核心板.md) · [公开范围](../../docs/adr/0017-公开交付与资料边界.md) · [看板](../../看板.md)

**状态为设计中，整板 D1 至 D5 未通过，不可投产。** 以下取舍用于验证设计输入，原 A0、A1、P0、S0 证据单列。量产料、板厂和适用芯片修订尚未确认。

## 3.3.1  存储与引导

|对象|B1 候选与依据|需停止或回退的条件|
|---|---|---|
|内存|两颗 [ISSI IS43LQ32256AL-062BLI](https://www.issi.com/WW/pdf/43-46LQ32256A-AL.pdf)，按 LPDDR4X、每颗 8 Gbit、两路 x16、200 球、合计 2 GiB，四路各 512 MiB。采用两颗等容量以符合[指南 §2.1.7](../../docs/RK3588可行性.md)的通道要求。选择理由是有具体频级、公开时序表和 200 球库对照。供电窗口 VDD1 1.70–1.95 V、VDD2 1.06–1.17 V、VDDQ 0.57–0.65 V。|原参考的 CXDB5CCAM-ML 继续只作资料线索。目标模板、颗粒兼容清单、实际 ODT、SoC 包延时和训练均未证实。资料不匹配即重选，不能直接沿用样板走线。|
|启动存储|优先 [ISSI IS21TF32G-BCLI](https://www.issi.com/WW/pdf/21-22TF16G-32G-64G-128G.pdf)，Rev A3 第 11、13、51 页，32 GB eMMC 5.1、153 球、8 位、焊接式。比 A0 的目录料有更多可核查的球位与电气信息。仅一个默认启动源。|BQLI 为另一封装。HS400 及增强 DS 暂不启用，先检查正常枚举、低速读写。VCC、VCCQ 与主控同域跟随、掉电、复位和 VDDi 电容未核完前不冻结。|
|下载|[rkbin 3e288fe](https://github.com/rockchip-linux/rkbin/tree/3e288fe814e059dd06833495f845cab04ac20a5c) 的 RK3588MINIALL 使用 DDR 1.24、USBPlug 1.11、SPL 1.14，Code471 与 FlashData 同路径。|必须重新封装并回读主机实际提供的加载器。仅改同名文件、空白介质回退或 USB 枚举不覆盖有效头后挂死。|
|冷启|[U-Boot v2026.01 EVB1](https://github.com/u-boot/u-boot/blob/v2026.01/configs/evb-rk3588_defconfig) 仅用于对照。拟用独立目标设备树、同一参数化 DDR TPL、U-Boot SPL、BL31 1.56 和 U-Boot proper。TRUST 还列 BL32 1.23，未认定必须引入。|双 RK806、UART2 M0、1.5 Mbaud、8 位 eMMC 的参考配置有对应。参考设备树开启 HS400，与首版意图不同，不能直接刷入。未构建本板启动镜像。|

### 可复算检查

[输入网址与 SHA-256](boot/inputs.csv) · [参数](boot/settings.txt) · [校核脚本](boot/verify.py) · [实际结果](boot/result.txt)。按表下载到独立目录，保留原文件名，阅读上游许可。用 Python 3 执行 `python3 -B boot/verify.py 资料目录`。脚本先核哈希，仅在临时副本上调用瑞芯微 ddrbin_tool.py v1.35，固件不执行、不随工程发布。工具写入时刻导致输出摘要变化，复验比较回读参数并保存当次摘要。

原厂 v1.24 构建 a4ba73facc 的 FSP0–3 为 2112、528、1068、1560 MHz，boot_fsp 为 0。默认档超出候选 1600 MHz 上限 512 MHz。副本改为 1560、528、1068、1332 MHz，FSP4、5 为零，UART2 M0 及 1500000 未变。LP4 和 LP4X 表同步限值，B1 只评估 LP4X。最高档名义差 40 MHz，不能视为时序裕量。未确认实际运行频率、四路训练、目标模板或冷启和恢复成品镜像。参数工具说明允许配置不等于此组合获支持。
