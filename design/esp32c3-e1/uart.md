# UART0 联合下载的外设诊断

[返回 E1](README.md) · [R1 旧判据与失败记录](../esp32c3-r1/evidence.md) · [采样程序](uart_probe.py) · [原始观察](joint.txt) · [独立程序](autobaud.cpp) · [跨工具记录](counter.txt)

**新增结果。** 在 ESP-Emulator 1.5.0 的两条虚拟输入路径中，应用读到每一个字节，自动波特率的五个计数却保持初值。QEMU 的三个非零读数可由外设实现中的固定值解释。这使联合模式的 UART 边沿模型成为下一项要验证的对象。尚未定位唯一成因，未修改 ROM 或模拟器，也未把应用层接收替代联合下载。

## 1　ROM 和 UART 状态

使用与 R1 相同的 4 MB 映像、rev101 ELF、原厂脚本生成的模拟修订 v1.1 和虚拟串口。每一格创建新实例，先核 ROM 标识、启动横幅和绑带，读完下载提示后按主机时间等待，发一个标准 [SYNC 帧](https://docs.espressif.com/projects/esptool/en/latest/esp32c3/advanced-topics/serial-protocol.html)，收集 250 ms。空白对照不发帧。随后 GDB 仅读寄存器、PC 和返回地址，不读会出队的 FIFO。此实验增加了观测量，未重复 20 次准入试验。

|GPIO_STRAP|不发帧|2 ms|50 ms|350 ms|CONF0 / RX_FILT|采样位置|
|---|---|---|---|---|---|---|
|0x5 联合|0|0|0|0|0x0c00001c / 0x104|ets_delay_us，返回 UartConnCheck|
|0x7 联合|0|0|0|0|0x0c00001c / 0x104|同上|
|0x2 专用对照|0|8|8|8|0x0400001c / 8|recv_packet 或 uart_rx_readbuff|

数字为完整 ACK 帧数，一次 SYNC 的 8 帧只算一次命令回复。0x2 不能由 R1 按键进入。三个等待点均未使 0x5 或 0x7 恢复。受主机调度影响，未穷尽其它时序。PC 偏移也可能变化。

按[乐鑫 TRM v1.4](https://documentation.espressif.com/esp32-c3_technical_reference_manual_en.pdf) §26.4.3.2、§26.5.1.1 和寄存器 26.8、26.9、26.19、26.21、26.23～27、26.33，CONF0 位 27 是自动波特率使能。0x104 启用毛刺滤波，阈值为 4。两种联合模式中该功能开启，四项脉宽计数均为 4095，RXD 边沿为 0。FIFO 地址快照在能正常应答的 0x2 同样为零，**读零不能证明字节从未进入**。一次采样也不能证明 CPU 没读寄存器。

## 2　单独检验字节与边沿

隔离的模拟器测试程序保留 R1 的引导、分区和 UART 引脚，以 0xD 引导临时应用。先经 SDK HAL 切换自动波特率，再按 TRM 清 UPDATE_CTRL、等待同步、设 0x104 并请求寄存器更新。在每个阶段前后读五个计数，中间逐个核对 32 个 0x55。8N1 的理想交替波形每字节有十次电平变化，共 320 个。这里只用“至少有一个可观测变化”挑战模型，不要求外设与理想波形逐边相等。

|工具和输入|两次读回|边沿计数前后|低 / 高 / 正 / 负脉冲计数前后|
|---|---|---|---|
|ESP-Emulator rev101，UART TCP|32 + 32|0 → 0|均为 4095|
|同一模拟器，内部 inject|32 + 32|0 → 0|均为 4095|
|QEMU 9.2.2 20261109，自带旧 ROM，stdio|32 + 32|1023 → 1023|337 / 337 / 0 / 0|

QEMU 在发送前就有最大边沿读数。对照[同标签的 C3 适配层](https://github.com/espressif/qemu/blob/esp-develop-9.2.2-20261109/hw/char/esp32c3_uart.c#L57-L76)和[通用 UART 层](https://github.com/espressif/qemu/blob/esp-develop-9.2.2-20261109/hw/char/esp32_uart.c#L119-L122)，[使能路径](https://github.com/espressif/qemu/blob/esp-develop-9.2.2-20261109/hw/char/esp32_uart.c#L197-L207)直接给出边沿值，低高脉冲也为常量。该组尝试写 0x104 后仍读到 1。它只说明本次工具对照存在差异。没有证明从源代码重建的二进制与发布包逐字节相等。来源摘要见[清单](sources.csv)。

**异构评审与处理。** [复核问题](uart-review.txt)提出后，独立评审建议比较同步时机、实际 FIFO 和总线读写、滤波开启与否及替代外设模型。采纳时机扫描、两种输入和两组寄存器配置。拒绝把“前后相同”推为“从未计数”。两组还同时改变了同步设置，不能独立归因于滤波。另依[模拟器 CLI](https://github.com/espressif/esp-emulator/blob/v1.5.0/docs/guides/CLI.md)试用 RUST_LOG=trace，0x5 下见到两次 CLKDIV 配置及下载提示触发的 8 字节注入，未得到可对账的 UART 逐次读写。这只是日志覆盖检查。发行仓库提供[工具和预构建程序](https://github.com/espressif/esp-emulator/tree/v1.5.0)，未取得可对照替换的同版本 UART 实现。

**最小下一步。** 需要在 rev101 和当前模拟身份下能连续记录 UART FIFO 入队、ROM 访问的计数、分频写入、USB 与 UART 仲裁的模型。先验证注入和计数确有因果，再只替换外设时序模型作对照。仍须回到 R1 两种实际绑带，每组新实例 20/20 同步，损坏后恢复原映像、MD5 与整片一致，重启和 PONG 均通过。禁止把改寄存器、强制计数、改绑带或仅模拟专用模式当作验收。

## 3　复跑

按 [R1 说明](../esp32c3-r1/replay.md)在私有临时目录重建四份映像、核对摘要和模拟身份。环境变量 ESP_EMU、C3_ROM_ELF、C3_EMU_PROFILE、QEMU 分别指向 ESP-Emulator 1.5.0、rev101、默认模拟地址的 v1.1 文件、20261109 QEMU。另设 C3_GDB 指向同工具链 esp-2021r2-patch5 的 riscv32-esp-elf-gdb，R1_IMAGES 指向本次重建的 images。均用绝对路径。模拟配置会由模拟器写回，脚本只传临时副本并检查退出后的内容。仅在本机隔离环境使用模拟器和回环端口，无物理串口。漏掉横幅的试跑中止，不补记为无应答。

```sh
set -eu
python3 -IB uart_probe.py "$R1_IMAGES"
work=$(mktemp -d)
mkdir "$work/src"
cp ../esp32c3-r1/firmware/platformio.ini "$work/"
cp autobaud.cpp "$work/src/main.cpp"
(cd "$work" && pio run -e c3r1)
python3 -IB uart_probe.py "$R1_IMAGES" "$work/.pio/build/c3r1/firmware.bin"
```

第一条采集寄存器，第二组只测临时程序。工具固定到 R1 构建版本。脚本对整片初始摘要不匹配即停，不接受改过的 R1 输入。记录中独立测试程序摘要仅用于追溯该次构建。若采样或计数有变化，保存新样本并重新判断，不覆盖历史记录。
