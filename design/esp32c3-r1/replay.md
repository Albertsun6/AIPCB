# 复跑与输入 · R1

从同一提交取得 [R1](README.md) 全目录，在本目录运行。先检查清单，需重导出或构建时用副本，避免覆盖原始证据。清单不包含自身、编辑器会话、依赖和二进制固件。运行时保留 Python 断言。下面命令不访问串口或上传硬件。

## CAD 与回读

KiCad CLI 10.0.8，Python 3.15.2，Gerbonara 1.5.0、sexpdata 1.0.2、Shapely 2.2.0。原厂文件另取，脚本内校验 SHA256。KiCad 输出携带日期，跨次复跑以几何、网络和判据比较。

```sh
set -eu
shasum -a 256 -c SHA256SUMS
work=$(mktemp -d)
python3 -m venv "$work/check"
"$work/check/bin/python" -m pip install -r requirements.txt
curl -fsSL https://raw.githubusercontent.com/espressif/kicad-libraries/d5b68fd9269c639b3a60681e00b91df33b4db4a3/footprints/Espressif.pretty/ESP32-C3-MINI-1.kicad_mod -o "$work/official.mod"
"$work/check/bin/python" -B verify.py "$work/official.mod"
cp -R . "$work/r1"
(cd "$work/r1" && sh export.sh && "$work/check/bin/python" -B verify.py "$work/official.mod")
python3 -B electrical.py
sh firmware/mutations.sh
```

可用 KICAD_CLI 和 NGSPICE 指定程序，默认调用 kicad-cli 与 ngspice。实测 ngspice 47，只使用内置线性元件和电压控制开关。BOM 是单独受控的物料表，改料时同时更新原图、PCB 值、BOM、独立核对表和装配说明，不从同一表自动重建验收值。初排与布线失败报告只供历史比对。

### 重建整板，比较差异

在 R1 根目录完成上面的 Python 依赖和原厂封装下载后运行。新目录必须不存在。脚本从 R1 读取工程规则 c3.kicad_pro 和导出程序，**不读取现有原理图、网表、PCB、库或 BOM 来生成新板**。先绘制符号和电路，由 KiCad 导出中间网表，再依据封装、摆位和显式走线坐标构建 PCB。KiCad 重填铺铜、保存并导出。交付文件均留在原处。

```sh
root="$PWD"
python3 -B rebuild_cad.py "$work/rebuilt"
"$work/check/bin/python" -B compare_cad.py "$work/rebuilt"
(cd "$work/rebuilt" && "$work/check/bin/python" -B "$root/verify.py" "$work/official.mod")
```

- [生成源](rebuild_cad.py)里的 ic、dev 定义符号引脚和逐件网络。原理图用 1.27 mm 网格，布局用相对板左上角的 mm 坐标，y 向下。packet 给出本体朝向下的焊盘，pin 应用旋转，route 和 via 逐段记录实际布线。贴片输出坐标再转到板左下角。改用其他型号时先更新独立验收端点和厂商依据，不要把旧引脚表当作新板真值。
- [比较器](compare_cad.py)用于检查**本版**能否重建。先逐字节比对原理图、符号、两份库表、11 个封装、BOM 和两份坐标。网表和钻孔略过时间戳。PCB 排除 UUID 和顶层顺序，保留路径、数量、几何和内部顺序。Gerbonara 按毫米图元及可读属性逐项计数，不按光圈编号判断。仅支持本版全深色绘制对象，遇到需考虑先后顺序的清除对象会停止。PDF 和编辑会话未做二进制等价判断。
- [实际重建](reports/cad-rebuild.txt)通过后再独立核对[铜层连通与装配](verify.py)。改版会使同版比较失败，先分清有意变更和附带漂移，再为新版建立单独基线。直接在 KiCad 编辑的改动不会自动回传到生成程序。
- **故障复验**　在独立副本里保留制造文件不动，把 PCB 第一段 segment 的起点 X 从 106.775 改成 106.776 mm。比较器应报 PCB 差异，verify.py 应在走线和 Gerber 的端点比对失败。比较器另在内存中将丝印一条线的端点挪动 1 µm，数量不变也要检出。复验完保留对照结果，不把错误工件混入主板。

## 软件与数字路径

[PlatformIO](https://platformio.org/platforms/espressif32) Core 6.2.0，Python 3.12.13，espressif32 6.10.0，Arduino 3.20017.241212+sha.dcc1105b，GCC 8.4.0+2021r2-patch5，esptool 4.5.1。板级定义 esp32-c3-devkitm-1 仅提供构建配置，显式选择 UART0 和本板引脚、容量与模式。第一次在 ARM Mac 遇到 x86 编译器 Bad CPU type，改用[乐鑫 IDF v4.4.7 工具清单](https://github.com/espressif/esp-idf/blob/v4.4.7/tools/tools.json)中校验通过的同版 macOS ARM64 编译器。应在独立工具目录按宿主选择对应发行包。

```sh
cd "$work/r1"
python3.12 -m venv "$work/build"
. "$work/build/bin/activate"
python -m pip install platformio==6.2.0 esptool==4.5.1
export PLATFORMIO_CORE_DIR="$work/pio"
sh firmware/build.sh
python -B firmware/check.py firmware/images
python -B firmware/revision.py "$PLATFORMIO_CORE_DIR/packages/framework-arduinoespressif32/tools/sdk/esp32c3/sdkconfig"
# 以下默认 ROM 仅供历史对照
unset C3_ROM_DIR C3_ROM_ELF C3_EMU_PROFILE
python -B firmware/emulate.py
python -B firmware/emulate.py --uart-control
python -B firmware/emulate.py --uart-control --probe
python -B firmware/emulate.py --probe
```

分别执行并记录退出码。目标 ROM 同步异常时会非零退出，不应跳过检查。若 shell 启用 set -e，首个失败即退出，其余命令请在副本中独立运行。复核 ELF 差异可传入两个含原始 .elf/.bin 的构建目录执行 `python firmware/compare.py BUILD_A BUILD_B`。本地四个文件位于 firmware/images，公开仓库只包含本板自有源码和[构建摘要](reports/images.txt)，避免再发布框架、ROM 或主机路径。

需要[乐鑫 QEMU](https://docs.espressif.com/projects/esp-idf/en/stable/esp32c3/api-guides/tools/qemu.html)，以 QEMU 环境变量指定 qemu-system-riscv32。版本 9.2.2 esp_develop_9.2.2_20260417，旧版 9.0.0 esp_develop_9.0.0_20240606 作比较。两者 esp32c3-rom.bin SHA256 为 0de1e65020e803bea0d7443dca149d61895e01fca3bb9c82d073234eebd73f99。使用独立临时模拟闪存、管道和本地 QMP，关闭虚拟网络。0x0000 引导器、0x8000 分区表、0xE000 boot_app0、0x10000 应用。模式与容量另见[esptool 说明](https://docs.espressif.com/projects/esptool/en/release-v4/esp32c3/esptool/flash-modes.html)。

## 料号依据

- [原始输入链接与哈希](sources.csv)含乐鑫模组与 TRM、TI 稳压器和串口、[Omron B3F 第 3～4 页](https://omronfs.omron.com/en_US/ecb/products/pdf/en-b3f.pdf)、[Samtec TSW 孔位图](https://suddendocs.samtec.com/prints/tsw-xxx-xx-x-x-xx-xxx-footprint.pdf)和 Yageo 逐型号规格。Samtec 按 2.54 mm 单排 102/104/108 选型。交付前重核尾长、镀层、配对高度与来料。
- [Lite-On LTST-C190KRKT](https://www.mouser.com/datasheet/2/239/LTST_C190KRKT-1141828.pdf) 的焊盘见文档第 7 页，镜像文件只留来源和哈希。LED 电流用 1 kΩ 约束，按正向压降为零的极端值上限 3.64 mA。未用 20 mA 下的光强保证小电流亮度。
- [Murata 型号清单](https://www.murata.com/-/media/webrenewal/tool/library/common-pdf/dynamic-model/component-list-d-mlcc-2506.ashx?cvid=20250805040419000000&la=en)核对基本料号。C1/C6/C7 为 0603 100 nF 50 V X7R，C3 为 0603 1 µF 16 V X7R，C2/C4/C5 为 0805 10 µF 16 V X5R。包装后缀、在售批次和实际偏压曲线须在冻结采购前再核。R1～R9 选 0603、1% 厚膜系列，例见 [499 Ω 原厂页](https://yageogroup.com/component-documentation/download/specsheet/RC0603FR-07499RL)。
- 器件引脚按顶视图，重新对照实物方向标、贴装库零角、模组天线方向和稳压器裸焊盘。所有外部手册与模型均保持来源边界。

## 复现实验与移植 · 从料号走到恢复

先看[分组结果](evidence.md)，再在上述构建副本内单独运行各组。装好 [ESP-Emulator 1.5.0](https://github.com/espressif/esp-emulator/releases/tag/v1.5.0) 并用 ESP_EMU 指向程序，或将 esp-emu 放在 PATH。锁定版本，关闭自动更新。只创建本机回环虚拟 UART 和临时模拟闪存，脚本不接实物。以下模拟数据不是出厂 eFuse 文件，不得用于硬件。

### 先确认 ROM 文件

从[原厂发布](https://github.com/espressif/esp-rom-elfs/releases/tag/20260528)取得指定 ELF。只提取所需成员，[来源表](sources.csv)留存下载包散列。若校验失败立即停用该输入。记录中 ESP-Emulator 的默认 ROM 由工具包版本、包哈希和启动标识共同定位，未单独取得其内嵌 ROM 文件。

```sh
curl -fsSL https://github.com/espressif/esp-rom-elfs/releases/download/20260528/esp-rom-elfs-20260528.tar.gz -o "$work/rom.tar.gz"
echo "caa463d3cbef2430a5a35847c1d9f2f152403b17a802050927ff60c8da54fe46  $work/rom.tar.gz" | shasum -a 256 -c -
export C3_ROM_ELF="$work/esp32c3_rev101_rom.elf"
tar -xOf "$work/rom.tar.gz" esp32c3_rev101_rom.elf > "$C3_ROM_ELF"
echo "9495e1453f36f7eec4112714ea1dca22d77808776adffa93dda7dda4393e8336  $C3_ROM_ELF" | shasum -a 256 -c -
python -B firmware/cross.py --identity
python -B firmware/cross.py --identity --wafer 1.1
```

第一条读回默认 v0.3，第二条读回模拟 v1.1。修订字段按 [esptool 4.5.1](https://github.com/espressif/esptool/blob/v4.5.1/esptool/targets/esp32c3.py) 和[字段定义](https://github.com/espressif/esptool/blob/v4.5.1/espefuse/efuse/esp32c3/mem_definition.py)生成。在相同 336 字节临时模板中只改变模拟芯片修订位。用 0x2 独立进程读回字段后，再启动目标模式的新进程，核验 UART 上的 ROM 标识和 boot 值。这个对照无法证明完整出厂配置。QEMU 的默认修订另见[对应实现](https://github.com/espressif/qemu/blob/esp-develop-9.2.2-20260417/hw/nvram/esp32c3_efuse.c)。

### 分别执行，每行留退出码和日志

以下有预期失败，逐行运行，禁止将失败转成通过。若标识缺失或 ROM 不匹配，记录为无效试次并单列，不能计作协议失败。0x5 或 0x7 应出现联合下载提示并在 20 个全新实例都握手成功。每次探针收到提示后等约 10 ms。同一损坏镜像的恢复试验在一个下载实例内最多试五次，每次发送前等约 50 ms。这五次不能算作五个独立实例。宿主调度与虚拟时钟未锁定，次数只描述当次观测。

```sh
python -B firmware/cross.py --wafer 1.1
python -B firmware/cross.py --wafer 1.1 --gpio3-high
python -B firmware/cross.py --wafer 1.1 --recovery joint
python -B firmware/cross.py --wafer 1.1 --recovery uart-control
python -B firmware/cross.py --wafer 0.3
python -B firmware/cross.py --wafer 1.1 --no-usb-control
python -B firmware/cross.py
python -B firmware/cross.py --recovery joint
python -B firmware/cross.py --recovery uart-control
env -u C3_ROM_ELF python -B firmware/cross.py --wafer 1.1
env -u C3_ROM_ELF python -B firmware/cross.py
```

前两项正常启动和四组应答通过，随后均因同步数未达标退出非零。第三项损坏后进入联合模式但握手失败。第四项仅为 UART 专用控制，应见整片相等、重启 READY 及 PONG。其余试次用于分离版本和默认值。no-usb-control 只改变本地模拟 metadata 的 USB 下载允许位，不能关闭整个 USB 模型。无论结果如何，都不改变板级验收输入。

### QEMU 文件格式诊断

仅供比较。使用与构建相同的 RISC-V objcopy。早期 rev3 ELF 转换与工具自带 ROM 的长度及部分内容不同，因此下列 rev101 转换也不能预设可替换。默认 ROM 的历史命令见前文，转换版另在子 shell 运行，逐行记录。

```sh
mkdir -p "$work/romdir"
"$PLATFORMIO_CORE_DIR/packages/toolchain-riscv32-esp/bin/riscv32-esp-elf-objcopy" -O binary "$C3_ROM_ELF" "$work/romdir/esp32c3-rom.bin"
echo "6b7eb12b8f9249908bf8bcffe987a1f3f0ec4265cb7c23eb71638668e89b62b6  $work/romdir/esp32c3-rom.bin" | shasum -a 256 -c -
C3_ROM_DIR="$work/romdir" python -B firmware/emulate.py
C3_ROM_DIR="$work/romdir" python -B firmware/emulate.py --probe
C3_ROM_DIR="$work/romdir" python -B firmware/emulate.py --wafer11
C3_ROM_DIR="$work/romdir" python -B firmware/emulate.py --wafer11 --probe
```

QEMU 9.2.2 中变更模拟修订号前后均在正常启动时访问异常，另跑同步检查也未通过。下一次需核对加载布局及联合模式的 UART0、USB 外设实现。下版从精确后缀重新查证，保留早期失败和成功样本，按当版映像哈希、工具、可达绑带和出厂状态重分组。详见[讨论台账 D-011](../../docs/讨论记录.md)。

### 原厂配置与第二个 QEMU 9.2.2 构建

[原厂临时配置工具](https://github.com/espressif/esp-emulator/blob/v1.5.0/tools/make-efuse.py)只在空目录生成供模拟器读取的文件。检查代码与哈希后运行，未向任何物理设备写入。cross.py 接受指定散列的默认模拟配置，另核对除模拟地址外的全部内容。以下各组分开执行，带 ROM 下载的目标命令当前预期非零，前置校验若失败应中止该组。

```sh
curl -fsSL https://raw.githubusercontent.com/espressif/esp-emulator/v1.5.0/tools/make-efuse.py -o "$work/make-efuse.py"
echo "5685ff8ab7f32471beeacee820377e86645b913bb870a1be107685dfc0d88d44  $work/make-efuse.py" | shasum -a 256 -c -
python -IB "$work/make-efuse.py" --chip esp32c3 --chip-rev 1.1 -o "$work/sim11.efuse"
python -IB "$work/make-efuse.py" --chip esp32c3 --chip-rev 1.1 --mac 00:00:00:00:00:00 -o "$work/zero11.efuse"
shasum -a 256 "$work/sim11.efuse" "$work/zero11.efuse"
C3_EMU_PROFILE="$work/sim11.efuse" python -B firmware/cross.py --wafer 1.1
C3_EMU_PROFILE="$work/sim11.efuse" python -B firmware/cross.py --wafer 1.1 --recovery joint
```

保持 C3_ROM_ELF 不变，勿全局设置 C3_EMU_PROFILE。两个散列分别见[原厂脚本组](reports/vendor-sync.txt)及[模拟 v1.1 组](reports/match-sync.txt)。误把全零地址文件作为原厂脚本默认组输入会被拒绝。

将 QEMU 指向 [9.2.2 20261109](https://github.com/espressif/qemu/releases/tag/esp-develop-9.2.2-20261109) 的 qemu-system-riscv32，在该版本和 20260417 两个版本都保留 rev101 转换试验记录。下列最后一条命令只比较公开文件与报告中的程序计数器范围。若发行包目录不同，按实际位置指定工具自带的 ROM 文件。

```sh
env -u C3_ROM_DIR python -B firmware/emulate.py --probe
C3_ROM_DIR="$work/romdir" python -B firmware/emulate.py --wafer11
C3_ROM_DIR="$work/romdir" python -B firmware/emulate.py --wafer11 --probe
python -B firmware/rom_format.py "$work/rom.tar.gz" "$(dirname "$QEMU")/../share/qemu/esp32c3-rom.bin" "$PLATFORMIO_CORE_DIR/packages/toolchain-riscv32-esp/bin"
```
