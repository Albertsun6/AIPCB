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

另一实现使用 [ESP-Emulator v1.5.0](https://github.com/espressif/esp-emulator/blob/v1.5.0/docs/guides/FLASHING.md)。在上述构建副本和工具环境中设置 ESP_EMU 为校验后的 esp-emu 程序路径，执行 `python -B firmware/cross.py`。它只通过本机回环连接自己创建的虚拟 UART，检查冷启动和 20 次 0x5 握手。任一失败都会非零退出。当前版本未通过。
