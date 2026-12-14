# AiPCB · C3 MINI R2 整板评审

**工程已出图，数字验收未通过，禁止直接制板。** 目标是带板载天线的 ESP32-C3-MINI-1-N4X。76 × 41 mm，四层，53 件。2026-12-14。R1、E1～E3 和暂停的 RK3588 分开留存。

[原理图 PDF](assembly/schematic.pdf) · [KiCad 工程](cad/c3.kicad_pro) · [可编辑原理图](cad/c3.kicad_sch) · [PCB](cad/c3.kicad_pcb) · [符号](cad/C3.kicad_sym) · [封装](cad/C3.pretty) · [网表](cad/c3.xml) · [BOM](bom.csv) · [顶面装配](assembly/README.md) · [制造图层](fab) · [钻孔](fab/c3.drl) · [贴装](assembly/smt.csv) · [固件](firmware/src/main.cpp)

[验收约定](plan.md) · [电气与来源](design.md) · [反例与独立复核](review.md) · [重建与复跑](replay.md) · [报告目录](reports) · [输入清单](sources.csv) · [版本散列](SHA256SUMS)

![R2 顶面装配](preview/assembly.png)

## 本次评审看什么

|项目|[R1](../esp32c3-r1/README.md)|R2 实际改动及结果|
|---|---|---|
|电源和复位|TLV767、EN 阻容，慢升和瞬断有反例|U1 限斜率并隔离输入，C4 储能，U2 低压差，U4 与 U5 双窗口。输入消失有条件余量，强制输出跌落仍晚，热和启动未闭合。[瞬态](reports/transient.txt)|
|串口|隔离器桥侧由桥供电|同地，桥侧只对检测与 R17 偏置供电，U3 整形、U6 开漏、U7 选通。无安全隔离。部分上电注入及错序未获保证。[边界](reports/uart.txt)|
|板框和天线|48 × 41 mm，25 件，名义余量 0.02 mm|电源区向左扩 18 mm，串口区向右扩 10 mm，模组外移 0.03 mm。净空余量 0.05 mm，铜至边缘 0.25 mm。装配偏差仍可吃掉余量。[公差](reports/mechanics.txt)|
|可编辑图板和输出|独立历史版本|KiCad 10.0.8 [ERC](reports/erc.txt)、[DRC](reports/drc.json)、未连与图板差异全零，按当前工程规则。另查 199 逻辑针脚、55 网含 NC、9 张 Gerber、96 个孔、224 段走线和实际铜连通。[独立回读](reports/fab.txt) · [空目录重建](reports/rebuild.txt)|
|测试程序|旧身份|R2 READY 与 PONG R2，独立编译两次。[镜像](reports/images.txt) · [元数据](reports/revision.txt) · [构建差异](reports/fw-compare.txt) · [故障注入](reports/mutations.txt)|

## 三条数字路径

M1.3 为 V33，8 为 EN，5、22、23 分别为 IO2、8、9，31/30 为 UART0 TX/RX，6 为 IO3 指示灯。2、8、9 各独立 10 kΩ 上拉，SW2 只拉 9。无 USB 枚举依赖，J3 空载。按 N4X 的 1.1 数字配置，保留两组绑带，检查正常模式和按键可达的联合下载模式。寄存器取值由模型固定，未测实体采样。

|场景|0xD / 0x5|0xF / 0x7|验收范围|
|---|---|---|---|
|从 SPI 闪存启动|[原厂模型](reports/stock-5.txt)|[原厂模型](reports/stock-7.txt)|在原厂和 E2 适配版均经 v1.1 ROM 到测试程序，DIO 40 MHz|
|双向 UART 与损坏恢复|[完整事务](reports/rom-5-restore.txt)|[完整事务](reports/rom-7-restore.txt)|适配版检查 PING、灯命令、ECHO、溢出后再应答。破坏应用后至少两轮复位无 READY，ROM 同步、擦写 265 块、MD5、4 MiB 全闪存一致、重启应答|
|独立握手|[20/20](reports/rom-5-sessions.txt)|[20/20](reports/rom-7-sessions.txt)|两组首包均 0/20，均第 2 包同步。每组另跑一遍全恢复。不可解读为 40 次完整恢复|
|对抗|[旧模型](reports/rom-5-old.txt) · [负例](reports/rom-5-negative.txt) · [扰动](reports/rom-5-challenge.txt)|[旧模型](reports/rom-7-old.txt) · [负例](reports/rom-7-negative.txt) · [扰动](reports/rom-7-challenge.txt)|旧接收、断帧、校准后改速、错时钟、USB 端点先到均能区分。小幅改速可重新同步|

数字模型只覆盖所列场景。没有硬件上电、焊接、射频、实际灯光、持续负载或芯片批次结论。**保持未放行**，下一步优先取得[电源与接口边界](design.md)列出的联合条件，先解决直接欠压和对瞬态误复位之间的冲突。

[四层 PDF](assembly/copper.pdf) · [顶层](preview/layer-1.png) · [地层](preview/layer-2.png) · [电源层](preview/layer-3.png) · [底层](preview/layer-4.png)
