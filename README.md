# AIPCB · ESP32-C3-MINI-1 最小系统板

**[打开交互看板](https://albertsun6.github.io/AIPCB/)** · [双环任务](看板.md) · [阶段判据](GOAL-ESP32-C3.md) · [R1 工程](design/esp32c3-r1/README.md) · [装配预览](design/esp32c3-r1/assembly/assembly.pdf) · [原理图](design/esp32c3-r1/assembly/schematic.pdf) · [R1 物料](design/esp32c3-r1/bom.csv) · [E3 联合复验](design/esp32c3-e3/README.md) · [E3 局部图](design/esp32c3-e3/cad/control.pdf) · [E3 工程](design/esp32c3-e3/cad/control.kicad_sch) · [E3 预算](design/esp32c3-e3/power.md) · [E3 独立意见](design/esp32c3-e3/review.md) · [E3 重跑](design/esp32c3-e3/validate.py) · [E2 联合下载](design/esp32c3-e2/README.md) · [电气边界](design/esp32c3-e2/power.md) · [E2 复跑](design/esp32c3-e2/replay.md) · [E1 电气](design/esp32c3-e1/README.md) · [UART 诊断](design/esp32c3-e1/uart.md) · [R1 验证](design/esp32c3-r1/evidence.md) · [装配说明](design/esp32c3-r1/assembly/README.md) · [重跑](design/esp32c3-r1/replay.md) · [旧板暂停](RK3588-总纲.md) · [验证记录](docs/验证记录.md) · [设计决策](docs/adr/README.md) · [规范与反例](docs/规则与反例.md) · [方法论](docs/行业与复用.md) · [经验待审](docs/讨论记录.md) · [各版文件](FILES.md) · [公开范围](publication/README.md) · [变更与 PR](https://github.com/Albertsun6/AIPCB/pulls) · [自动检查](https://github.com/Albertsun6/AIPCB/actions) · [协议 PR](https://github.com/Albertsun6/AIPCB/pull/1) · [电气 CI](https://github.com/Albertsun6/AIPCB/pull/2) · [R1 整板评审](https://github.com/Albertsun6/AIPCB/pull/3) · [E2 CI](https://github.com/Albertsun6/AIPCB/pull/4) · [E3 CI 运行](https://github.com/Albertsun6/AIPCB/actions/runs/49207497198) · [最新 PR](https://github.com/Albertsun6/AIPCB/pull/5)

**开发中 · 尚未通过整板数字验收，不可投产。** 公开版按里程碑同步。[ADR-0018](docs/adr/0018-首板改用ESP32-C3模组.md) 冻结 RK3588，分开验收。

|2026-12-14 · 4.2.2|监控候选|
|---|---|
|当前|E3 局部图 ERC 零违规，复核 164 端点。1 µs 急降与 6 µs 正常负载的 R11 试算范围相差 5.90 Ω，4000 点复算。|
|阻塞|243 Ω 加九只电容仍有远端迟到和浪涌风险。高热阻、部分失电和高阻串口边沿未解决。|
|下一步|取得模组端阶跃包络、最迟检测和注入上界，核受控回充与板级散热后再定 R2。|
|完成标准|在模组端给出不迟到且不误触发的复位边界，含保持、再启动和按键。|

[当前目标](GOAL-ESP32-C3.md) · [双环看板](看板.md) · [公开网页](https://albertsun6.github.io/AIPCB/) · [R1 工程](design/esp32c3-r1/README.md) · [E3 电气复验](design/esp32c3-e3/README.md) · [局部原理图](design/esp32c3-e3/cad/control.pdf) · [E2 联合下载与电气复验](design/esp32c3-e2/README.md) · [E3 回归 #5](https://github.com/Albertsun6/AIPCB/pull/5) · [R1 整板评审 #3](https://github.com/Albertsun6/AIPCB/pull/3) · [E1 电气与外设验证](design/esp32c3-e1/README.md) · [设计决策](docs/adr/README.md) · [经验待审](docs/讨论记录.md) · [发布说明](publication/README.md)

现行范围见 [ADR-0018](docs/adr/0018-首板改用ESP32-C3模组.md)。验证包括闪存启动、双向 UART0 和不依赖原应用的手动 ROM 下载。数字验证不代表实物通过。未下单或上电。

**历史工程**　[RK3588 总纲](RK3588-总纲.md) · [暂停时看板](RK3588-看板.md) · [历史目标](GOAL-phase1.md) · [此前验证](docs/验证记录.md)。旧表中的进行中为冻结前状态。两个目标各自保留版本与结论。
