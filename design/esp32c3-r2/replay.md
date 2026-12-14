# 从评审提交复跑 R2

取同一提交的整个仓库，保留 R1、E1、E2、E3 的相对路径。以下从 design/esp32c3-r2 运行，使用临时空目录，禁止 Python 优化模式。报告与库来自同一版。不要在原始快照中原地重导出。

## 校验、仿真和独立重建

工具为 KiCad CLI 10.0.8、Poppler、ngspice 47、Python 3.12.13，回读另用 Python 3.15.2 与[固定依赖](requirements.txt)。可设置 KICAD_CLI 和 NGSPICE。需要命令行 C++ 编译器和 UBSan。CI 仅覆盖工作流显式执行项。

~~~sh
set -eu
R="$PWD"
tmp=$(mktemp -d)
shasum -a 256 -c SHA256SUMS
python3 -IB validate.py --spice
sh firmware/mutations.sh
python3 -m venv "$tmp/eda"
Y="$tmp/eda/bin/python"
"$Y" -m pip install -r requirements.txt
curl -fsSL https://raw.githubusercontent.com/espressif/kicad-libraries/d5b68fd9269c639b3a60681e00b91df33b4db4a3/footprints/Espressif.pretty/ESP32-C3-MINI-1.kicad_mod -o "$tmp/official.mod"
"$Y" -IB verify.py "$tmp/official.mod"
python3 -IB rebuild_cad.py "$tmp/new"
"$Y" -IB compare_cad.py "$tmp/new"
(cd "$tmp/new" && "$Y" -IB "$R/verify.py" "$tmp/official.mod")
~~~

[构建脚本](rebuild_cad.py)从库生成原理图并让 KiCad 重导网表后布板，拒绝覆盖目录。[导出脚本](export.sh)仅在副本运行，PDF 通过 pdftocairo 消除交互动作。可编辑 KiCad 文件为基线，直接修改不会自动回填脚本。[对照](compare_cad.py)忽略时间戳、板对象顺序及 UUID，比较 Gerber 图形原语、属性、钻孔、BOM、坐标、网表和库，PDF 不做二进制一致性承诺。[物理回读](verify.py)用 Gerbonara、Shapely 按正片图形并集和孔位重建导通，另读绝对坐标核对 Excellon G90 警告。含重复闪绘，未模拟蚀刻、镀孔和成品阻抗。

## 编译与恢复

[环境来源](../esp32c3-r1/sources.csv)与[加载步骤](../esp32c3-r1/replay.md)沿用工具和原厂输入。使用全新虚拟环境及独立 PlatformIO 缓存。平台 espressif32 6.10.0、Arduino 3.20017.241212、GCC 8.4.0 esp-2021r2-patch5，板型只提供 SDK 编译参数。macOS arm64 若安装器选择了不可执行的 x86 编译器，在隔离缓存改用同版 arm.tar.gz，核对 SHA 后解开，保留对应 PlatformIO 包识别文件。不得修改系统工具链或换用默认 ROM。

~~~sh
python3.12 -m venv "$tmp/fw"
. "$tmp/fw/bin/activate"
python -m pip install platformio==6.2.0 esptool==4.5.1 pyelftools
export PLATFORMIO_CORE_DIR="$tmp/pio"
for name in first second; do
    cp -R firmware "$tmp/$name"
    sh "$tmp/$name/build.sh"
    python -IB "$tmp/$name/revision.py" "$PLATFORMIO_CORE_DIR/packages/framework-arduinoespressif32/tools/sdk/esp32c3/sdkconfig"
done
python -IB firmware/compare.py "$tmp/first/.pio/build/c3r2" "$tmp/second/.pio/build/c3r2"
~~~

[首建镜像清单](reports/images.txt)记录引导器、分区、boot_app0 和应用。完整模拟闪存 SHA-256 为 aff6c568b2f735b7faaf8566c2684ecfbb6395ef19796ea972e34ff331ac1815。两个目录构建的应用只允许 ELF 标识、异或校验和末尾 SHA 差异。[独立比较](firmware/compare.py)验证 ELF 与校验，运行器对归一化映像另设固定摘要，实际写入未归一化。变化须调查，禁止直接刷新期望。SDK、原厂 ROM、下载工具及含第三方代码的镜像不转载。

按 [E2 复跑](../esp32c3-e2/replay.md) 的载入和编译部分准备原厂 9.2.2 esp_develop_9.2.2_20261109、20260528 ROM ELF、1.1 芯片配置和经过 E2 适配的模拟器。[输入散列](../esp32c3-e2/sources.csv)须先核对。当前环境重新编译时 configure 追加 --enable-gcrypt --disable-gnutls，避免缺少 C3 AES 设备，使用 Meson 1.5.0 和 Ninja。使用上游 make-efuse.py 的 --chip esp32c3 --chip-rev 1.1 生成仿真文件，严禁操作实体 eFuse。导出 C3_EMU_PROFILE、C3_ROM_DIR、STOCK（原厂可执行文件）、QEMU（E2 适配版可执行文件）的绝对路径。主机环境不要预设任何 E2_ 参数。

~~~sh
for s in 5 7; do
    QEMU="$STOCK" python -IBu "$tmp/first/run.py" "$s" boot
    for mode in sessions restore negative challenge old; do
        python -IBu "$tmp/first/run.py" "$s" "$mode"
    done
done
~~~

[运行器](firmware/run.py)只连接仿真进程管道。每个 sessions 要求 20 个新会话，可观察首包失败与第二包同步。restore 必须破坏应用、确认未启动、走 ROM 协议、整闪存回读再重启，不接受外部强写恢复结果。对照、计时和 USB 竞争的可执行负例应仍成立。仿真轮询数字和耗时可能不同。
