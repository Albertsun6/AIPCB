# RK3588 · A0 候选设计与局部验证

2026-12-14 · [双环状态](../../看板.md) · [首板需求](../../docs/RK3588最小系统核心板.md) · [工程范围](../../docs/adr/0012-RK3588分级验证.md) · [归档哈希](SHA256SUMS)

**只有 RK3588 最小系统核心板目标已定。** A0 是隔离的设计研究版本。已画并布通的范围限 UART 单元。不能从这里出生产包、接入目标芯片或宣称实物可用。以下项目在第 2 阶段未放行时并行验证。

## 方案与冲突

[候选器件表](parts.csv) · [引脚互斥结果](mux.txt) · [恢复故障矩阵](recovery.csv) · [结果](recovery.txt)

- **主线提议**　测试底板提供独立受控主电源与测试端口。核心板评估 RK3588、双 RK806-2、24 MHz 基准、LPDDR4X 和本地 eMMC，保留独立复位、ROM 入口、OTG0 和调试路径。只保留一个默认引导介质，暂不加入 FSPI M0。供电版本、频率、容量与叠层均未定。
- **物料边界**　[公开板研究](../../boards/RK3588.md)的两颗 CXDB5CCAM-ML 只提供容量与形态线索，未移植该板设计。先核颗粒与[模板、固件](../../docs/RK3588可行性.md)兼容性。[Kingston 目录](https://media.kingston.com/pdfs/emmc/emmc_flyer_en.pdf)的 EMMC32G-TS0A 作焊接式存储候选，仅核到 32 GB、eMMC 5.1、11.5 × 13 × 1.0 mm。没有据此采用 HS400 或确定球位和供电。
- **实际互斥**　[瑞芯微 EVB1](https://github.com/rockchip-linux/kernel/blob/77168c8d5ab82399f65a80e9f807b50ba37cf483/arch/arm64/boot/dts/rockchip/rk3588-evb1-lp4.dtsi#L8-L10)引入双 PMIC。[复用定义](https://github.com/rockchip-linux/kernel/blob/77168c8d5ab82399f65a80e9f807b50ba37cf483/arch/arm64/boot/dts/rockchip/rk3588s-pinctrl.dtsi)可抽取 12 个 eMMC、2 个 UART2 M0 和 5 个 SPI2 M2 信号。19 点无重复。FSPI M0 抢 eMMC 的 CMD、D0–3、D6。JTAG M2 与 I²C1 M0 均抢 UART2。把 I²C1 挪到 M1 又会抢双 PMIC 的两个片选。只核所列并用组，不能证明完整引脚无冲突。
- **空介质恢复**　[指南镜像](https://dl.xkwy2018.com/downloads/RK3588/01_Official%20Release/01_Common%20Document/RK3588%20Hardware%20Design%20Guide-V1.0.pdf)印刷页 64 的 eMMC → USB 顺序和 [ROCK 5B FAQ Q8](https://docs.radxa.com/en/rock5/rock5b/faq)支持验证空白回退。前提是启动配置有效、没有优先的其他来源、介质仍可写并已观测 ROM。引导头有效却挂起时可能根本不回退。强制恢复仍需独立验证，不能用 AL16 或上电延时替代。
- **维修分支**　若选[可拆 eMMC 和外写读卡器](https://docs.radxa.com/en/rock5/rock5b/getting-started/install-os/boot-from-emmc)，断电取下后可独立写入、回读再复装验证。它绕开的是写入时对目标启动的依赖。它不适用于上述焊接方案，不能抵扣 K-05 或证明复装后启动。还须核连接器、时序、空间与镜像。8 个合成故障只检查判断逻辑。

## 供电和复位

[42 路对照](rails.csv) · [相对先后](sequence.csv) · [检查结果](sequence.txt) · [预算和反例](budget.txt)

1. 指南 V1.0 图 2-60 的 4 V 分支与[原厂双 PMIC 设备树](https://github.com/rockchip-linux/kernel/blob/77168c8d5ab82399f65a80e9f807b50ba37cf483/arch/arm64/boot/dts/rockchip/rk3588-rk806-dual.dtsi)引用的 [5 V 系统电源](https://github.com/rockchip-linux/kernel/blob/77168c8d5ab82399f65a80e9f807b50ba37cf483/arch/arm64/boot/dts/rockchip/rk3588-evb.dtsi)分开评估。软件约束无法确定实际上电值。按图记各路能力，用印刷页 54 的分组与软件供电引用推候选上游，PLDO6 保留待查。图示 BUCK4 为 3 A，邻近文字列 5 A，未据较大值放行。
2. 表 2-13 的 8 个峰值工况独立。按图示标称值比较，从侧 DCDC10 的 VDD_DDR_S0 为 2.5 A 对 2.5 A，**没有名义余量**。主侧 GPU 为 6.5 A 对 6 A，但 0.850 V × 6 A 为 5.10 W，与表列 5.27 W 不合。两项均待验证。两路 DCDC9 在该软件片段缺上下限，禁止由网名推压。图 2-62 人工抄录上升次序，序号无时间单位，组内不设先后。37 个规范化名称可对上，14 条内部上游依赖与先后一致。5 路未直接对应，不强认同名。不从图中推出 NPOR、AM16 采样时间或稳态裕量。
3. 用假设的同时输出功率 P、效率 η、回路电阻 R 和供电端电压 V 扫描。取稳态高压根 U = (V + √(V² − 4RP/η))/2，I = P/(ηU)。判别式等于零为临界，小于零无直流解。**示例**为 P 20 W、η 90%、R 30 mΩ，4 V 支路约 5.81 A，回路损耗 1.01 W，5 V 支路约 4.57 A、0.63 W。转换损耗均约 2.22 W。未核峰值持续时间、效率曲线和散热，不用这组假设选电源或推温升。需按实际同时负载折算，去掉上下级重复项。

## 串口候选单元 · 独立 KiCad 工程

[原理图 PDF](uart/uart.pdf) · [顶层走线 PDF](uart/layout.pdf) · [工程](uart/uart.kicad_pro) · [图源](uart/uart.kicad_sch) · [板源](uart/uart.kicad_pcb) · [ERC](uart/erc.txt) · [DRC](uart/drc.txt) · [反例与复验](cell.txt) · [几何与时序](geometry.txt)

**边界**　这个 15 × 13 mm 双层区域验证 K-06 和 K-08 的一部分。可评估放在核心板侧，J 号为测点边界，不是两板连接器针号。与原 2.9 相比，若采用此方案需新增独立调试侧 VIO_BR 及受控 DBG_EN。两域共地，无电气隔离。VIO_BR 只供转换器 B 侧，不并入核心电源。夹具移除后 OE 由 R1 下拉，主控 RX 侧空闲电平仍要核对。没有指定主控 I/O 电压，也未实现电源监控、使能握手、防护或 USB 下载电路。

|方向或用途|实际连接|可核查条件|
|---|---|---|
|核心发 → 桥收|J5 → U1.5 → U1.8 → J8|桥接收不应驱动此线|
|桥发 → 核心收|J1 → U1.1 → U1.4 → J4|撤夹具后不能假定 RX 自然为高|
|供电与观测|J3 / J7 分别供 A / B，C1 / C2 各 100 nF。J2 和 J9 共地。J6 接 U1.6，R1 为 10 kΩ 下拉候选|分别量两域电压、失电电流和 OE。两端稳定才许可使能，先撤 OE 再掉电。突降需验证硬件联锁|

[TI TXU0202 SCES942A](https://www.ti.com/lit/ds/symlink/txu0202.pdf) 表 6-1、§7.5、§7.8、表 8-1、§9.1 及 DCU0008A 为依据。另一侧正常且一侧低于 100 mV 时输出高阻。单侧 0 V 在表列条件下的 Ioff 界限为 ±2.5 µA（−40 至 125°C），不能外推为整板漏电。0.5 V 停留期间未知。假定 1.8 / 3.3 V、5 pF 与 10 kΩ 规定测试条件，双向最大传播时间 15 / 19 ns，约为 1.5 Mbaud 位周期的 2.25% / 2.85%。实际夹具负载、时钟误差、波形和裕量未测。延迟占比不能作为误码验收。

**检查范围**　初始表缺库，补项目库后修正测点与标题栏重叠。布线前 15 个未连项、10 条丝印高度告警。修正丝印并布线铺地后，原生检查零报错、零警告、零未连、零图板差异。默认未查项见报告。8 网 23 端点。故障副本中原生检查能发现断线、短路及单边改线，双边同错由独立端点清单拦截。恢复后复验通过。未自动读回制造文件。

**工艺预检**　U1 按 TI 焊盘图，0603 焊盘尺寸参考 KiCad 10.0.8 通用库，待实料核实。按 [JLCPCB 公布能力](https://jlcpcb.com/capabilities/pcb-capabilities)普通双层 1 oz 分支比较。项目候选间距 0.15 mm，最小实画线宽 0.20 mm，6 个地过孔径 / 盘径 0.30 / 0.60 mm。孔盘径差按普通 via 条目核，不能套器件插孔或激光盲孔。测点节距最小 1.65 mm，仍需夹具公差和实际可达性验证。没有指定板厂或申请豁免。

## 增量复核与移交

[记录模板](bench.csv)覆盖 18 类证据。另存实测副本后按每轨、测点、工况分别增行。每批同一版次、样机和固件，附同目录内相对路径、原始文件 SHA-256 和批准限值出处。数值项需上下限，复核项填 CONFORMS 或 FAIL。执行 `python3 -B evidence.py 副本.csv`。拒绝返回 2，未知返回 3，完整只送人审。不能验证文件真伪、测试覆盖充分性或专家身份。[空表与合成反例](evidence.txt)不含实测。

**只重跑受影响项。** 在本目录核归档用 `shasum -a 256 -c SHA256SUMS`。设计输入变动先核[外部输入哈希](inputs.sha256)，其中六个源文件来自上述瑞芯微仓库同一提交同目录，hw.pdf、ti.pdf、emmc.pdf 对应上面的三个 PDF，无需外发工程。以资料目录作为唯一参数运行 mux.py 或 rails.py。sequence.py 读本地先后表及轨表，budget.py 读轨表，recovery.py 读故障表，geometry.py 读实画 PCB，evidence.py 无参数重放验收反例。用 Python 3 执行，同名 txt 或 rails.csv 是预期输出。CAD 改版后用 `python3 -B check_cell.py /path/to/kicad-cli` 在临时副本复核。仅适配本版结构，改坐标、料号、格式或工况须先更新反例依据。

**2026-12-14 定向更正**　[供电比较及缺证据反例](../power-review/README.md)。原 8 个恢复场景仅覆盖表内输入，已另加 4 例并明确区分实际写入与只读旧数据。供电检查中的 OE 只接收已判定的布尔值或整数 0 / 1，不把模拟电压当作逻辑电平。此前缺测输入的判断失效。A0 原版受影响文件已留档。
