# R1 数字验收记录 · 2026-12-14

[整板文件](README.md) · [复跑及版本](replay.md) · [决策](../../docs/adr/0019-C3接口与工艺.md) · [待审经验](../../docs/讨论记录.md)

**结论为部分通过。** 名义图板和制造数据通过下列检查。N4X 对应 ROM 在一套模拟器上冷启、命令应答通过，联合下载握手失败。旧 ROM 和专用模式的成功记录降为对照。电源实际工作包络和失电注入缺证据。当前版本只供数字评审。没有订单、实物、上电或射频结论。

## 1　功能与几何

依据[乐鑫模组 v2.3](https://documentation.espressif.com/esp32-c3-mini-1_datasheet_en.pdf)表 1-1、3-1、4-2、4-3、6-2 至 6-4 和图 11-1。[源文件摘要](sources.csv)固定参考版本。引脚矩阵单独写入[回读程序](verify.py)，不从原图或板反推验收值。以下编号为模组焊盘。

|目的|端点和工况|结果|
|---|---|---|
|供电和使能|J1.1 → U2.8、5，U2.1 和 2 → V33 → M1.3。M1.8 经 R3、C3、R4 和 SW1。|网表与铜一致。U2 EP 接地。|
|绑带与状态|M1.5、22、23 分别接 IO2、8、9 独立上拉。SW2 只拉低 IO9。M1.6 为 IO3 经 R2 驱动 D1。|3 脚未复用到排针。指示灯不占 UART。|
|UART0|M1.31 GPIO21 → R5 → U3.2 → U3.7 → J2.2；J2.3 → U3.6 → U3.3 → M1.30 GPIO20。|方向逐脚核对，ISO6721B 与 RB 引脚方向不同。|
|扩展|M1.12、13、16、18～21 分别对应 J3 的 0、1、10、4、5、6、7，J3.8 接地。|IO18/19、14 个 NC 及 U2 两个 NC 各自独立。J3 验收时空载。|
|封装|原厂 61 块焊盘与自绘封装比对，检查 49 号九分块和倒角、模组 1 脚、U2/U3、D1 和按键顶视方向。|[126 个逻辑脚、41 个含 NC 网络](reports/readback.txt)通过。调换收发、错误料号和 180° 反例被拒。|

[天线建议](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c3/pcb-layout-design.html)优先板外放置。天线投影宽 13.2 mm、深 5.4 mm，名义超出板边 5.42 mm，余量只有 0.02 mm，实际切边、模组和贴装公差叠加仍未知。铜到北边最小 0.28 mm，高于工程下限 0.25 mm。对照 [CNC 板边指南](https://jlcpcb.com/blog/pcb-board-outline)最小 0.2 mm、建议 0.3 mm，未达到建议值。若要求公差后完全外伸，先重核铣边轮廓与装配基准。不能凭几何判定天线效率。

## 2　供电、复位和接口

[角点程序](electrical.py)和[ngspice 47 电路](reset.cir)产生[数值记录](reports/electrical.txt)。固定条件均为设计约束或筛查假设，超出时不外推。电源仿真只覆盖集总 RC 和给定电压源，不包含实际稳压器环路。

- [TI TLV767 数据手册 SLVSE84D](https://www.ti.com/lit/ds/symlink/tlv767.pdf)表 5-1、6.3～6.5 及 9.1.3～4。J1 输入 4.9～5.1 V，至 U2 预留 30 mV。输出按 ±1% 再叠加 0.5% 负载、0.02%/V 线调整和低侧 50 mV 路损预算，得到 3.2003～3.3497 V，在模组 3.0～3.6 V 内。以 0.55 A 总负载扣除 U3、LED、最小负载和四个上拉的预算，M1 可分 536.9 mA，高于 500 mA 供源要求。数据表 Wi-Fi 发射示例 350 mA 不作峰值保证，J3 不带负载。
- 压差筛查用 DGN 在 1 A 的 1.5 V 上限，保守余量 37 mV，4.75 V 反例不满足。0.55 A 具体极值没有同点保证。假设地电流 3 mA，1 A 典型 1.5 mA 不是上限。环境 40 °C、损耗上界估算 1.060 W，用 JEDEC 60.1 K/W 估得 103.71 °C，距 125 °C 约 21.29 °C。板级热阻须低于 80.18 K/W，85 K/W 反例超温。真实热阻与工况未定。
- 输出要求名义 1～220 µF、有效至少 0.5 µF、ESR 2～500 mΩ。C2 与 C5 各 10 µF，另有旁路。假设总有效 10 µF、20 mΩ、0.5 A 负载阶跃，调节未介入 1 µs 时估算 3.140 V，6 µs 仅 2.890 V。[TI 公开瞬态模型](https://www.ti.com/product/TLV767) SLVMCY1 是 TLV76701 可调版本，对固定 33 版参数不可直接套用。缺容值偏压、温度、ESR、真实源阻抗与闭环响应。输入突然拉零且输出带电可能越过 VIN+0.3 V 限值，禁止以该方式关机。实际关断和逆流仍未验证。
- [乐鑫复位建议](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c3/schematic-checklist.html)及模组门限。R3 10 kΩ ±1%，假设 C3 有效 0.5～1.2 µF、初值 ≤30 mV、EN 注入绝对值 ≤5 µA、V33 由零单调且 1 ms 内稳定，按低门限 0.25 VDD 保守计算，稳定后距最早越界至少 284 µs，扣除 50 µs 余 234 µs。最高释放阈值 0.75 VDD，最迟 19.36 ms。SW1 稳定按下 50 ms，放电至低约 0.18 ms。SW2 在复位前按下且释放复位后维持 100 ms，扣除 3 ms 绑带保持尚余 77.64 ms。按键抖动、EN 实际泄漏和电源斜率待核。
- ngspice 快角 1 ms 斜坡越低、高门限为 1.9324、7.3706 ms，解析式差值要求小于 2 µs。慢斜坡 30 ms 在 27.43 ms 已超过 2.475 V，未满足先稳压后使能。1 ms 下陷至 2 V 时不含钳位的 EN 仍达 3.19 V，可能触发钳位，不能用此模型算真实注入电流。短失电不是干净冷启动。
- [TI ISO6721R 数据手册 SLLSFJ0F](https://www.ti.com/lit/ds/symlink/iso6721.pdf)图 5-3、6.11～12、6.18、8.4。按模组 3.3 V、25 °C 高阻直流比例和 10 µA 输入电流作延伸筛查。TX 高/低噪声裕量 0.210/0.620 V，RX 为 0.488/0.600 V。桥端要求 3.3 V ±5%、VOH ≥0.8 VBR、VOL ≤0.1 VBR、VIH ≤0.75 VBR、VIL ≥0.25 VBR，接收负载不超过 2 mA。按 15 pF、499 Ω、18 ns 传播估算 34.6 ns，小于位宽 8.68 µs 的 10%。未验证线束和实桥。高阻门限不外推为全温带载保证。
- 两端共地且电源分开。J1 失电、J2 供电时桥 RX 的驱动侧有电，跨通道输入侧无电，RB 版输出默认高。J2 失电、J1 供电时同理，模组 RX 空闲高。两边失电时无主动电源。输出域无电时自身状态不确定。根据 TI 8.4 注 2，VBR=0 但桥 TX=3.3 V 会超输入上限 2.8 V，可能经钳位反灌。禁止此工况，不声称具体漏电流或热插拔安全。扩展口也不能向掉电模组供电。

## 3　冷启、双向命令与恢复

**更正 [3137baa 的判断](https://github.com/Albertsun6/AIPCB/blob/3137baa/design/esp32c3-r1/evidence.md)。** 过去两套模拟器都能启动，曾据此把 4.4.1 标为完成。它们默认使用较早的 ROM。指定 N4X 对应 ROM 后，又读出模拟器仍报芯片 v0.3。现在将启动降为分项核对，保留旧记录用于回归。以下是同版映像的分组复验，未改动原板、实物或任何实际熔丝。

### 输入与判据

- [乐鑫模组 v2.3](https://documentation.espressif.com/esp32-c3-mini-1_datasheet_en.pdf)表 1-1、表 1-2 注 5～6 将 N4X 对应到 ESP32-C3FH4X v1.1。排除禁用下载的后缀。假设量产设置允许 UART ROM 下载。[兼容公告 AR2024-009 v1.2](https://documentation.espressif.com/ar2024-009_en.pdf)列出 4.4 分支最低 v4.4.7，该分支已停止维护。选用向下兼容配置，保留 SRAM 函数，不依赖 v1.1 新增可用空间。
- [构建配置实读](reports/revision.txt)中 SDK 最低版本字段为 3，最高 199，未启用 SPI_FLASH_ROM_IMPL，控制台保留 UART0 115200。应用描述为 v4.4.7-dirty。bootloader 和应用头分别容许 0～65535，比 SDK 窗口宽。版本和头字段只能筛查，不足以证明预编译库和补丁兼容。[检查器](firmware/revision.py)拒绝把控制台改成 UART1 的副本。
- 按[乐鑫 TRM v1.4](https://documentation.espressif.com/esp32-c3_technical_reference_manual_en.pdf)第 7 章表 7.2-1 和[启动选择](https://docs.espressif.com/projects/esptool/en/latest/esp32c3/advanced-topics/boot-mode-selection.html)核对。GPIO2、3、8、9 对应位 0～3。2 和 8 上拉，SW2 只将 9 拉低。灯脚 3 在这两种启动模式为无关位，覆盖低和高两种读数。正常为 0xD 或 0xF，按键为 0x5 或 0x7。0x2 在模拟器显示 UART0_BOOT，但 GPIO8 与 9 同低且 GPIO2 低，TRM 列为无效组合，板上不可用。
- 冷启须从 SPI 闪存经 ROM 及引导器到 READY。双向须核对 PING、ECHO、LED ON/OFF 四组回复。稳定性要求每组 20 个新实例虚拟 UART0 同步全部成功。完整恢复另行破坏 app0 首字节，必须观察至少两次软件重启且无 READY，随后进入下载、同步、写回、检查 MD5 与整片 4 MB 相等，再重启读回 PONG。esptool 4.5.1，无 stub。手动复位以重新加载闪存模拟。没有建模按键抖动、模拟电平、前端或光输出。
- [编译和映像](reports/images.txt)验证 C3、DIO、40 MHz、4 MB、应用 SHA 与 XOR、分区 MD5 和地址范围。程序 271104 字节，app0 容量 1310720 字节。隔离目录[二次构建](reports/rebuild.txt)并非字节相同，差异只在两次 ELF 各自的 SHA、映像校验与尾部 SHA。重新构建应按实际摘要复验，不沿用旧映像通过结论。

### 同一映像的对照

[原厂 rev101 ELF](https://github.com/espressif/esp-rom-elfs/releases/tag/20260528)的串口标识为 esp32c3-eco7-20230720。默认标识为 esp32c3-api1-20210207。ESP-Emulator 直接读 ELF，QEMU 试用 objcopy 转换的裸文件，两种加载方式分开判定。模拟芯片版本通过另一个实例的 0x2 ROM 寄存器读回，所有目标实例用同一组临时输入。模拟修订字段不含真实出厂校准、批次信息或完整外设模型。

|模拟器、ROM、模拟修订|冷启与应答|联合模式 UART0 握手|允许作出的判断|
|---|---|---|---|
|ESP-Emulator 1.5.0，rev101，模拟 v1.1|0xD 通过|[0x5，0/20](reports/match-sync.txt)，无串口数据|[损坏恢复](reports/match-recovery.txt)捕获软件复位和下载提示，单实例再试 5 次均无响应，未开始写入。|
|同上，GPIO3 高|0xF 通过|[0x7，0/20](reports/gpio3-high.txt)，无串口数据|改变灯脚采样没有恢复握手。|
|同上，虚拟 USB 下载禁用|0xD 通过|[0x5，0/20](reports/no-usb-control.txt)|仅作为排查假设，已读回虚拟标志为 1。没有隔离整个 USB 外设模型。|
|同一 rev101，模拟 v0.3|0xD 通过|[0x5，0/20](reports/mismatch-sync.txt)|只修正芯片修订字段未使应答恢复。|
|同一 rev101，工具默认设置|0xD 通过|[0x5，0/20](reports/cross-v11.txt)|[读回仍为 v0.3](reports/identity.txt)。[损坏后无应答](reports/recovery-v11.txt)，[专用对照成功](reports/control-v11.txt)。|
|ESP-Emulator 默认 ROM，模拟 v1.1|0xD 通过|[0x5，0/20](reports/oldrom-wafer11.txt)，访问异常|故意让旧 ROM 与模拟修订不匹配，错误表现改变。|
|ESP-Emulator 默认 ROM，默认修订|0xD 通过|[0x5，0/20](reports/cross.txt)，访问异常|旧基线，没有覆盖 N4X。|
|ESP-Emulator 1.5.0，rev101，原厂脚本生成模拟 v1.1|0xD 通过|[0x5，0/20](reports/vendor-sync.txt)|[破坏后 5 次无应答](reports/vendor-recovery.txt)，使用工具的默认虚拟地址与校准标志。|
|QEMU 9.2.2，20261109，rev101 转换，模拟 v1.1|[冷启访问异常](reports/qemu-nov-boot.txt)|[0x5，0/20](reports/qemu-nov-sync.txt)|同一构建的[默认 ROM](reports/qemu-nov-stock.txt) 2/20，只测同步。|
|QEMU 9.2.2，20260417，rev101 转换，模拟 v1.1|[0xD 访问异常](reports/qemu-match-boot.txt)|[0x5，0/20](reports/qemu-match-sync.txt)，访问异常|0x2 预检读回 v1.1。转换文件未证明与仿真器所需 ROM 布局一致。|
|QEMU 9.2.2，20260417，rev101 转换，默认修订|[未到 READY](reports/qemu-v11-boot.txt)|[0x5，0/20](reports/qemu-v11-sync.txt)|故障在加载适配未确认的组合中出现。|
|QEMU 9.2.2，20260417，默认 ROM|[0xD 通过](reports/rom.txt)，含错误后应答|[0x5，13/20](reports/sync-target.txt)|[早期完整恢复](reports/rom-first.txt)和后续单次成功保留供回归。|
|QEMU 9.0.0，同一默认 ROM|本次只比较同步|[0x5，6/20](reports/sync-9.0.txt)|仅变更仿真器版本就观察到不同计数。未固定宿主时序，不能推断概率。|

**对照原厂工具**　[模拟器说明](https://github.com/espressif/esp-emulator/blob/v1.5.0/docs/guides/CLI.md)的示例默认值与本次读回结果不同，以实际 ROM 读取为准。用同版 make-efuse 脚本分别生成包含默认虚拟地址和全零虚拟地址的 v1.1 文件。后一份与本项目 336 字节模拟输入完全相同。前一份只在地址字段有差异，冷启仍通过，联合模式仍无应答。它不包含实物出厂数据。

**对照加载格式**　取同一发布包的 rev3 ELF 做可证伪测试。转换后与三套 QEMU 自带的相同 ROM 对比，重合区 1022 个字节不同，另外短 5432 字节，补零仍不相等。[比较记录](reports/rom-format.txt)也显示在两个 QEMU 9.2.2 构建上，rev101 转换版冷启错误地址落在 spi_dummy_len_fix 符号范围，各 20 次同步异常地址均落在 UartConnCheck 范围。该定位仅供模型适配排查。它不能证明 rev101 缺哪段数据，更不能据此拼接或修改原厂内容。

**控制组能说明什么**　ESP-Emulator 用 rev101 和模拟 v1.1，在 [0x2](reports/match-control.txt) 将同一损坏应用写回 265 块，ROM MD5、整片内容、重启后 READY 和 PONG 均通过。QEMU 默认 ROM 的 [0x2 同步](reports/sync-control.txt)为 20/20，也有[写回样本](reports/uart-control.txt)。这能排查写回链和主机端协议，不能补上按键进入的联合模式。早期一次虚拟端口接入过迟，只收到启动末段，未确认 ROM 标识即停止，未计入上述握手样本。

**已证失败和未知的分界**　上述 0x5、0x7 组没有达到数字握手判据。无应答和访问异常分别记录。没有证据把原因锁定在芯片、电路、USB 仲裁、ROM 文件布局或模拟时钟，也无法估计实物成功率。重新验收至少需要支持该修订的 UART0 与 USB 联合下载模型、可核对的模拟出厂设置和复位行为。固定整片映像、工具与发送时序，先验证两种灯脚状态，再做损坏写回与重启。换料、升级框架或换 ROM 都要重新读回版本、绑带、编译配置和下载结果。[命令与失败判据](replay.md)随板留存。

## 4　图板与输出回读

KiCad 10.0.8。[ERC](reports/erc.txt) 和 [DRC](reports/drc.json)按项目配置检查错误、警告和排除项，结果 0，未连接和原理图一致性差异均为 0。工具默认未启用项见原报告，包括部分封装过滤器和 SPICE 模型检查。未通过添加豁免消除违规。

[Gerbonara 与 Shapely 回读](reports/readback.txt)对照顶底焊盘、112 个锡膏开口、上下阻焊、123 段线、四层铜及 59 孔。以解析后的铜几何与金属化孔合并导通域，不依赖 X2 网络名重建连通性，再对比端点。区域为名义正片，圆弧离散，孔按导通中心处理。未仿真钻偏造成的断环、蚀刻或阻焊偏移。丝印按层用途、非空、DRC 和人工预览检查，未做字符识别。Excellon 的 G90 位置触发一个解析警告，另按绝对公制解析器逐孔复核一致。坐标输出三位小数，单轴偏差上限 0.0005 mm，四处到达该上限，偏孔 0.001 mm 仍会失败。

### 可复用的 R1 整板重建

将原先分开的绘图、器件放置、封装和布线过程整理到[同一份生成源](rebuild_cad.py)。在独立新目录中先导出网表，再由 KiCad 10.0.8 填铜、检查和导出。首次按文件差异看见 PCB UUID、Gerber 光圈编号及顺序、网表和钻孔时间戳变化。[比较实录](reports/cad-rebuild.txt)中原理图、符号库、封装、BOM 和坐标逐字节相同，去除 UUID 并忽略顶层顺序后 PCB 的 222 个顶层记录相符。9 层 Gerber 共 1462 个绘制图元，保留重复项比较相符。重建板的 ERC、DRC、未连线与图板差异仍均为零，[独立回读输出](reports/readback.txt)逐字节一致。

原生成过程仅适合 R1，不能证明设计意图正确。整理脚本时曾引入 Python 3.9 不支持的 pairwise，实跑报 ImportError，改回相邻点配对，复测拒绝覆盖已有路径并在新目录重建成功。主机导出 PDF 曾有字体配置警告，PDF 视觉和字体不在程序等价判定内。故意将副本中首段走线横移一个端点 1 µm，板文件比较与旧 Gerber 回读分别失败。另一个丝印端点反例也被检出。[复现实验](replay.md)和[台账](../../docs/讨论记录.md)保留适用范围。

## 5　过程、独立复核和最小解除条件

|实际反例|处理及复验|复用边界|
|---|---|---|
|[初排](reports/drc-placement.json) 3 处封装重叠，87 项未连，V33 未接。首次 ERC 本地库未落盘出现 25 条提示。|补齐本地库，移动 R5、C4/C5 和 J1。布线后[复查](reports/drc-routing.json)又见复位与地、桥 TX 与地短接、间距及交叉。移 R6、R9 和过孔，再修正 VBR 走线与 J2 丝印。|原生检查和独立铜域回读都需通过。|
|[初版](https://github.com/Albertsun6/AIPCB/tree/6c512e5/design/esp32c3-r1) 10 kΩ 按键电流约 0.33 mA 低于银触点 1 mA 额定低端。|改 B3F-1002-G，额定低端 100 µA。按 3.6 V 和 99 Ω 估计放电初始峰值 <37 mA。R5 按乐鑫建议 33 → 499 Ω。D1 改 0.8 mm 方焊盘，中心距 1.5 mm。重新导出和复验。|按键额定为电阻负载，未验证容性负载寿命。|
|[通用算例](reports/review-input.txt)独立送 Claude Opus 5.5 与 Gemini 4 Neon High。|两者均指出慢斜坡、短失电和桥先失电。接受并加入电气反例。只部分采纳热估算，增加线损和调节预算。拒绝把未带噪的模型阈值直接当作实板重启结论。|只提交最小公开参数，限制工具和工程读取，两模型没有看到完整 PCB。复核意见不作验收凭证。|
|Claude 独立复核公开 CI 与协议，指出初测漏掉容量上界。|注入 sizeof(buf) 代替 sizeof(buf)-1，旧测试实际漏检。新增 31/32 字节和 CR 边界，UBSan 捕获 index 32。[本地反例](reports/mutations.txt)、[PR 检查](https://github.com/Albertsun6/AIPCB/actions/runs/49188193964)和[公开清单检查](https://github.com/Albertsun6/AIPCB/actions/runs/49188193960)分开记录。|变体故意引入错误，原程序未发生该越界。应答指针必须在下次接收前消费。[PR #1](https://github.com/Albertsun6/AIPCB/pull/1) 未自批、未合并。|
|模拟器全局参数短写不生效，初期用 UART 专用模式，FLASH_END 在一次运行报不支持。|改用完整 driver 参数并经 QMP 读回，按手动重启场景校验后重启。试过不同发送间隔、分块、虚拟时钟与模拟器版本，联合模式仍有失败。|保留严格失败返回值。不得挑单次成功放行。|
|Claude Opus 5.5 对[通用 ROM 算例](reports/review-rom.txt)独立复核。|接受修订混淆、需 20 次分组和 0x2 不能替代的意见。两组修订字段已实跑，另比对旧 ROM 和关闭模拟 USB 下载。补测评审未覆盖的 GPIO3 高位。|部分采纳归因建议。未控制全部时钟与 USB 外设，版本字段和 USB 下载标志均不足以证明根因。|

下一版先用支持联合下载的已核实 ROM 模型或修正后的仿真器，保持同一绑带和镜像，重做 20/20 与完整损坏恢复。电源需固定版稳压器的极限参数或经验证的等效模型、负载包络、板级热阻上界、有效容值与 ESR、上电及关断波形，串口需明确桥端规格和掉电注入数据。若约束不能保证，按 [ADR-0019](../../docs/adr/0019-C3接口与工艺.md)回退后重新检查。公开项目与审查权限见[发布说明](../../publication/README.md)。未以任何实物流程替代数字验证。
