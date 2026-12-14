# E3 · 供电、复位与串口联合复验

2026-12-14 ｜ ESP32-C3-MINI-1-N4X ｜ [看板 4.2.2](../../看板.md) · [局部图 PDF](cad/control.pdf) · [KiCad 工程](cad/control.kicad_pro) · [原理图](cad/control.kicad_sch) · [符号库](cad/Control.kicad_sym) · [XML 网表](cad/control.xml) · [原厂索引](sources.csv)

**判断：保留 R1，E3 仅供局部审查，暂缓合入 R2。** 新的检测通路能改善指定急降模型，但在更快掉电和较大 EN 负载下仍过晚。扩大滤波储能又会增加输入浪涌。J2 去掉了桥侧供电的板上芯片，仍缺半上电时的反灌保证。已确认的反例、按参数试算的余量、无法从资料判断的部分分开记录。不得按这张图生产。

|观察点|旧样本|同条件复验或新增反例|判定|
|---|---|---|---|
|V33 由 3.3 V 降至 2 V，EN 低于 0.25 V33 相对 3 V 的时间|[E2 晚 29.925 µs](before.txt)|[1 µs 边沿，近端 10 pF 提前 41.254 ns。远端高 50 mV 且 100 pF 时晚 3.842 ns](fast.txt)|原波形保留。更快 100 ns 仍晚 5.679 ns|
|慢升与复位保持|E2 的 140 ms 最短定时会在 200 ms 平台内结束|[零初值定时下，1 s 加 200 ms 平台余 146.032 ms。600 ms 平台提前 253.968 ms](rail.txt)|计时起点和残压关键|
|隔离后的 HOLD|E2 试算 47 µF|[同一 5% 过驱起点下 47 µF 仅 19.715 µs，264 µF 为 110.742 µs](rail.txt)|有条件覆盖 80 µs，无法撑过整个 1 ms|
|供电、热与浪涌|85 K/W、40 °C 下 R1 估计 130.11 °C|[新 LDO 同假设 127.86 °C，仍超 2.86 °C。1 ms 同步升压 3.095 A](budget.txt)|限流开关另算，热阻待证|
|桥端 100 µs 启动和失电|E2 缓冲方案试算 21.934 mA，20 µs 偏序可达 0.693 V 电压差|[三条线各 100 pF 试算 3.813 mA。0.3 V 板电源的假想钳位可注入 1.177 mA](port.txt)|降低负载，仍未知注入上界|

[先定判据](plan.md) · [计算、工况和解除条件](power.md) · [复核、试用和反例](review.md) · [前一版电气](../esp32c3-e2/power.md) · [完整 R1](../esp32c3-r1/README.md)

**门限补充试算**　[两条约束的交集](power.md#门限交集)显示，单改 R11 不能同时保证 1 µs 故障检测和 6 µs 正常负载不触发。另试 243 Ω 配九只输出电容，近端有所改善，采样偏差及浪涌仍超界。该增量在 PR #5 初次检查之后本地另跑，未变更图纸。

## 复跑

从仓库根目录运行。保留整个仓库相对路径。Python 3 标准库，禁止 -O。重现数值用 ngspice 47，重建图用 KiCad CLI 10.0.8 与 Poppler 26.12.0（pdftocairo 和 pdfinfo 将预览重新输出为无文档脚本的矢量 PDF），可用 NGSPICE 和 KICAD_CLI 指定程序。脚本只在临时目录重建，所有输出与冻结记录比较。不同仿真器版本或数值格式差异会中止逐字比较，需复核原始读数。

```sh
python3 -IB design/esp32c3-e3/validate.py
python3 -IB design/esp32c3-e3/validate.py --spice --cad
```

默认项逐文件核对[输入与快照](inputs.sha256)，按独立的封装脚号表检查网表和 19 个错接、断接、错件样本，重算功耗、电荷和启动预算。默认项仅读取已存波形测量值。加 --spice 重现预期失败的 E2、快通路、储能、复位与串口。加 --cad 另建目录重画原理图，核四份源文件、重新导出网表并做缺 RA1 的原生 ERC 反例。单独审计可执行以下入口，第一条预期以 1 退出且报 EN 仍高。

```sh
cd design/esp32c3-e3
python3 -IB old.py --expect-safe
python3 -IB fast.py
python3 -IB rail.py
python3 -IB budget.py
python3 -IB port.py
python3 -IB sheet.py review-copy
python3 -IB verify_sheet.py review-copy/control.xml
```

[原生 ERC](cad/erc.rpt) 0 错误、0 警告，保留工具默认忽略项。[独立核对](pins.txt) 含 54 个符号、164 个端点，含 NC 和逻辑散热焊盘 EP。X1 为模组边界，RA1 在外部桥接器，两者排除板内装配。未分配封装，无 PCB 或投产 BOM。局部图检查不覆盖封装、版图、焊盘朝向、实物、射频或固件运行。

R1、E1、E2 输入未改。[E2 两组联合恢复](../esp32c3-e2/README.md)在原模型仍各为首包 0/20、第二包 20/20，各完成一次损坏后写回与重启，未迁移为新电路结论。若 R2 采用候选，须重做原理图封装与 PCB、天线公差（R1 名义余 0.02 mm）、ERC/DRC、零未连、图板一致性、BOM、装配制造回读、固件与启动回归，按真实 EN 和 UART 波形复验 0x5 和 0x7 的可达性、同步、损坏、写回、重启与双向应答。原版只读。
