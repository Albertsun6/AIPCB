# R1 数字验收记录 · 2026-12-14

[整板文件](README.md) · [复跑及版本](replay.md) · [决策](../../docs/adr/0019-C3接口与工艺.md) · [待审经验](../../docs/讨论记录.md)

**结论为部分通过。** 名义图板和制造数据通过下列检查。模拟器上见到启动、应答、应用损坏、ROM 写回和恢复应答的完整路径。联合下载同步复验不稳定，电源实际工作包络和失电注入缺证据。当前版本只供数字评审。没有订单、实物、上电或射频结论。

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

按[乐鑫 TRM v1.4](https://documentation.espressif.com/esp32-c3_technical_reference_manual_en.pdf)第 7 章、GPIO_STRAPPING 和[启动选择](https://docs.espressif.com/projects/esptool/en/latest/esp32c3/advanced-topics/boot-mode-selection.html)。GPIO2、8、9 分别是位 0、2、3。冷启全高取 0xD，BOOT 按下取 0x5，8 与 9 同低拒绝。假设出厂允许联合下载，未对硬件或 eFuse 做操作。

1. [编译和映像](reports/images.txt)验证 C3、DIO、40 MHz、4 MB、应用 SHA 与 XOR、分区 MD5 和地址范围。程序 271104 字节，app0 容量 1310720 字节。隔离目录[二次构建](reports/rebuild.txt)并非字节相同，差异只在两次 ELF 各自的 SHA、映像校验与尾部 SHA。重新构建应按实际摘要复验，不沿用旧映像通过结论。
2. [QEMU 9.2.2 主样本](reports/rom.txt)从 4 MB 模拟闪存到 READY。实际程序返回 PONG R1、灯状态、随机串回显、超长错误和后续正常应答。只证明模拟 UART 字节及命令逻辑，不证明 LED 发光或模拟真实电平。
3. 改坏 app0 首字节，要求捕获至少两次 RTC_SW_SYS_RST 且没有 READY。重新建模手动复位，0x5 联合下载，通过虚拟 UART0 使用 esptool 4.5.1 的 ROM 命令，不加载 stub。擦写 265 块，校验 ROM MD5 和整片字节，再以 0xD 重新启动重放命令。[首次完整记录](reports/rom-first.txt)及最终脚本均有成功样本。手动重启通过重新加载同一闪存实现，不包含按键机械动作。
4. **稳定性未通过。** 每组 20 个独立实例，要求 20/20 同步。[目标组 9.2.2](reports/sync-target.txt) 13/20，[9.0.0](reports/sync-9.0.txt) 6/20，出现 Load access fault。两版本 ROM 的 SHA256 相同。[模拟器说明](https://github.com/espressif/esp-toolchain-docs/blob/main/qemu/esp32c3/README.md)推荐的 0x2 是 UART 专用控制组，[同步](reports/sync-control.txt) 20/20 并[完成写回](reports/uart-control.txt)，它不等于 0x5。探针仅测握手，次数不代表整链次数或实物成功率。

## 4　图板与输出回读

KiCad 10.0.8。[ERC](reports/erc.txt) 和 [DRC](reports/drc.json)按项目配置检查错误、警告和排除项，结果 0，未连接和原理图一致性差异均为 0。工具默认未启用项见原报告，包括部分封装过滤器和 SPICE 模型检查。未通过添加豁免消除违规。

[Gerbonara 与 Shapely 回读](reports/readback.txt)对照顶底焊盘、112 个锡膏开口、上下阻焊、123 段线、四层铜及 59 孔。以解析后的铜几何与金属化孔合并导通域，不依赖 X2 网络名重建连通性，再对比端点。区域为名义正片，圆弧离散，孔按导通中心处理。未仿真钻偏造成的断环、蚀刻或阻焊偏移。丝印按层用途、非空、DRC 和人工预览检查，未做字符识别。Excellon 的 G90 位置触发一个解析警告，另按绝对公制解析器逐孔复核一致。坐标输出三位小数，单轴偏差上限 0.0005 mm，四处到达该上限，偏孔 0.001 mm 仍会失败。

## 5　过程、独立复核和最小解除条件

|实际反例|处理及复验|复用边界|
|---|---|---|
|[初排](reports/drc-placement.json) 3 处封装重叠，87 项未连，V33 未接。首次 ERC 本地库未落盘出现 25 条提示。|补齐本地库，移动 R5、C4/C5 和 J1。布线后[复查](reports/drc-routing.json)又见复位与地、桥 TX 与地短接、间距及交叉。移 R6、R9 和过孔，再修正 VBR 走线与 J2 丝印。|原生检查和独立铜域回读都需通过。|
|[初版](https://github.com/Albertsun6/AIPCB/tree/6c512e5/design/esp32c3-r1) 10 kΩ 按键电流约 0.33 mA 低于银触点 1 mA 额定低端。|改 B3F-1002-G，额定低端 100 µA。按 3.6 V 和 99 Ω 估计放电初始峰值 <37 mA。R5 按乐鑫建议 33 → 499 Ω。D1 改 0.8 mm 方焊盘，中心距 1.5 mm。重新导出和复验。|按键额定为电阻负载，未验证容性负载寿命。|
|[通用算例](reports/review-input.txt)独立送 Claude Opus 5.5 与 Gemini 4 Neon High。|两者均指出慢斜坡、短失电和桥先失电。接受并加入电气反例。只部分采纳热估算，增加线损和调节预算。拒绝把未带噪的模型阈值直接当作实板重启结论。|只提交最小公开参数，限制工具和工程读取，两模型没有看到完整 PCB。复核意见不作验收凭证。|
|Claude 独立复核公开 CI 与协议，指出初测漏掉容量上界。|注入 sizeof(buf) 代替 sizeof(buf)-1，旧测试实际漏检。新增 31/32 字节和 CR 边界，UBSan 捕获 index 32。[本地反例](reports/mutations.txt)、[PR 检查](https://github.com/Albertsun6/AIPCB/actions/runs/49188193964)和[公开清单检查](https://github.com/Albertsun6/AIPCB/actions/runs/49188193960)分开记录。|变体故意引入错误，原程序未发生该越界。应答指针必须在下次接收前消费。[PR #1](https://github.com/Albertsun6/AIPCB/pull/1) 未自批、未合并。|
|模拟器全局参数短写不生效，初期用 UART 专用模式，FLASH_END 在一次运行报不支持。|改用完整 driver 参数并经 QMP 读回，按手动重启场景校验后重启。试过不同发送间隔、分块、虚拟时钟与模拟器版本，联合模式仍有失败。|保留严格失败返回值。不得挑单次成功放行。|

下一版先用支持联合下载的已核实 ROM 模型或修正后的仿真器，保持同一绑带和镜像，重做 20/20 与完整损坏恢复。电源需固定版稳压器的极限参数或经验证的等效模型、负载包络、板级热阻上界、有效容值与 ESR、上电及关断波形，串口需明确桥端规格和掉电注入数据。若约束不能保证，按 [ADR-0019](../../docs/adr/0019-C3接口与工艺.md)回退后重新检查。公开项目与审查权限见[发布说明](../../publication/README.md)。未以任何实物流程替代数字验证。

### 联合下载的另一实现

用独立的 [Espressif ESP-Emulator 1.5.0](https://github.com/espressif/esp-emulator/releases/tag/v1.5.0) 复核同一映像，关闭自动更新，仿真器虚拟 UART0 仅绑定本机回环。[原始记录](reports/cross.txt)显示 0xD 冷启到 READY，PING、ECHO、LED 双向命令通过。0x5 打印联合下载模式，20 次同步均报 Load access fault。判据为 20/20，程序按预期非零退出。不同工具可能共用 ROM 代码，不能把失败直接归因于芯片、电路或仿真器某一方。下一步必须对照与 N4X 所配芯片修订匹配的 ROM、默认熔丝和 UART/USB 联合下载模型。串口专用的 0x2 证据不能替代。这一阻塞独立于供电和权限问题。
