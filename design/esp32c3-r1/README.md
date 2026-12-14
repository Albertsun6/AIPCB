# C3 · R1 设计与验证

[当前目标](../../GOAL-ESP32-C3.md) · [双环](../../看板.md) · [固件源码](firmware/src/main.cpp) · [构建设置](firmware/platformio.ini)

使用 [乐鑫 v2.3](https://documentation.espressif.com/esp32-c3-mini-1_datasheet_en.pdf) 表 1-1、3-1、4-2、4-3 和图 11-1。模组选用 ESP32-C3-MINI-1-N4X，裸露天线伸出板缘，GPIO2、8、9 分别上拉，按 BOOT 只把 GPIO9 拉低。[ROM 操作条件](https://docs.espressif.com/projects/esptool/en/latest/esp32c3/advanced-topics/boot-mode-selection.html)与[电源复位建议](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c3/schematic-checklist.html)分别核查。测试程序独占 GPIO3 驱动灯、GPIO20 接收和 GPIO21 发送，UART0 115200 8N1，按行发送 PING、LED ON、LED OFF 或 ECHO 加空格和随机串。保留默认串口下载，未设安全熔丝。

## R1 数字评审版

[可编辑 KiCad 工程](cad/c3.kicad_pro) · [原理图](cad/c3.kicad_sch) · [PCB](cad/c3.kicad_pcb) · [元件库](cad/C3.kicad_sym) · [封装库](cad/C3.pretty) · [网表](cad/c3.xml) · [BOM](bom.csv)

[原理图 PDF](assembly/schematic.pdf) · [装配图](assembly/assembly.pdf) · [铜层](assembly/copper.pdf) · [贴片坐标](assembly/smt.csv) · [全部器件](assembly/all.csv) · [Gerber](fab) · [钻孔](fab/c3.drl) · [层清单](fab/c3-job.gbrjob)

[ERC](reports/erc.txt) · [DRC 和图板一致性](reports/drc.json) · [映像核验](reports/images.txt) · [重新导出](export.sh) · [离线恢复检查](firmware/check.py) · [命令测试](firmware/test.cpp)

**未放行，禁止直接送厂。** 48 × 41 mm，天线向上伸出板外 5.42 mm。5 V 受控输入。J2 按外部串口侧命名，V 为同一桥的 3.3 V 电源输入，RX 对接桥 RX，TX 对接桥 TX，G 接地。共地，禁止带电插拔。未实测启动、通信、下载和射频。
