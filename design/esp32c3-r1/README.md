# C3 · R1 设计与验证

[当前目标](../../GOAL-ESP32-C3.md) · [双环](../../看板.md) · [固件源码](firmware/src/main.cpp) · [构建设置](firmware/platformio.ini)

使用 [乐鑫 v2.3](https://documentation.espressif.com/esp32-c3-mini-1_datasheet_en.pdf) 表 1-1、3-1、4-2、4-3 和图 11-1。模组选用 ESP32-C3-MINI-1-N4X，裸露天线伸出板缘，GPIO2、8、9 分别上拉，按 BOOT 只把 GPIO9 拉低。[ROM 操作条件](https://docs.espressif.com/projects/esptool/en/latest/esp32c3/advanced-topics/boot-mode-selection.html)与[电源复位建议](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c3/schematic-checklist.html)分别核查。测试程序独占 GPIO3 驱动灯、GPIO20 接收和 GPIO21 发送，UART0 115200 8N1，按行发送 PING、LED ON、LED OFF 或 ECHO 加空格和随机串。保留默认串口下载，未设安全熔丝。
