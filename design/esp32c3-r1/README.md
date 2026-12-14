# C3 · R1 设计与验证

[当前目标](../../GOAL-ESP32-C3.md) · [双环](../../看板.md) · [固件源码](firmware/src/main.cpp) · [构建设置](firmware/platformio.ini)

使用 [乐鑫 v2.3](https://documentation.espressif.com/esp32-c3-mini-1_datasheet_en.pdf) 表 1-1、3-1、4-2、4-3 和图 11-1。模组选用 ESP32-C3-MINI-1-N4X，裸露天线伸出板缘，GPIO2、8、9 分别上拉，按 BOOT 只把 GPIO9 拉低。[ROM 操作条件](https://docs.espressif.com/projects/esptool/en/latest/esp32c3/advanced-topics/boot-mode-selection.html)与[电源复位建议](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c3/schematic-checklist.html)分别核查。测试程序独占 GPIO3 驱动灯、GPIO20 接收和 GPIO21 发送，UART0 115200 8N1，按行发送 PING、LED ON、LED OFF 或 ECHO 加空格和随机串。保留默认串口下载，未设安全熔丝。

## R1 数字评审版

[可编辑 KiCad 工程](cad/c3.kicad_pro) · [原理图](cad/c3.kicad_sch) · [PCB](cad/c3.kicad_pcb) · [元件库](cad/C3.kicad_sym) · [封装库](cad/C3.pretty) · [网表](cad/c3.xml) · [BOM](bom.csv)

[原理图 PDF](assembly/schematic.pdf) · [装配图](assembly/assembly.pdf) · [铜层](assembly/copper.pdf) · [贴片坐标](assembly/smt.csv) · [全部器件](assembly/all.csv) · [Gerber](fab) · [钻孔](fab/c3.drl) · [层清单](fab/c3-job.gbrjob)

[ERC](reports/erc.txt) · [DRC 和图板一致性](reports/drc.json) · [映像核验](reports/images.txt) · [重新导出](export.sh) · [离线恢复检查](firmware/check.py) · [命令测试](firmware/test.cpp)

**未放行，禁止直接送厂。** 48 × 41 mm，天线向上伸出板外 5.42 mm。5 V 受控输入。J2 按外部串口侧命名，V 为同一桥的 3.3 V 电源输入，RX 对接桥 RX，TX 对接桥 TX，G 接地。共地，禁止带电插拔。未实测启动、通信、下载和射频。

## 验收与复用

**下一版从这里开始**　[空目录重建与对照步骤](replay.md) · [整板生成源](rebuild_cad.py) · [异同检查](compare_cad.py) · [实跑记录](reports/cad-rebuild.txt)。R1 的可编辑 KiCad 文件是本版基线。脚本另建新目录，不回写工程。

[分项证据、失败样本和最小解除条件](evidence.md) · [复跑指南](replay.md) · [装配及电气接口](assembly/README.md) · [选型与回退](../../docs/adr/0019-C3接口与工艺.md) · [来源版本](sources.csv) · [版本清单](SHA256SUMS) · [经验候选](../../docs/讨论记录.md)

|路径|当前证据|
|---|---|
|闪存冷启与 UART0|[ESP-Emulator 1.5.0](reports/match-sync.txt) 读回模拟修订 v1.1，原厂 rev101 ROM 下 READY、PING、ECHO 和灯命令通过。[QEMU 转换试验](reports/qemu-match-boot.txt) 未到 READY，交叉核验未完成。|
|应用损坏后 ROM 恢复|按键对应的联合模式[进入下载后无应答](reports/match-recovery.txt)。[0x5](reports/match-sync.txt) 和 [0x7](reports/gpio3-high.txt) 各 0/20。[0x2 完整恢复](reports/match-control.txt)只作工具对照。旧 ROM 成功样本不计入 N4X 验收。|
|制造文件|[独立解析和断线注入](reports/readback.txt)通过设计名义几何，未包含制造误差与实物射频。|
|供电和信号|[边界与 ngspice](reports/electrical.txt)按限定条件成立。具体瞬态、热和掉电参数未齐。|
|协作与发布|[PR #1](https://github.com/Albertsun6/AIPCB/pull/1) 未合并。自动测试和跨模型意见分开记录。|
