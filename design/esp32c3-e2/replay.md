# E2 复跑与版本

[返回结果](README.md) · [源文件与哈希](sources.csv) · [R1 输入](../esp32c3-r1/sources.csv) · [E1 输入](../esp32c3-e1/sources.csv)。发布目录只包含自有增量和实验结果。所有操作都在临时副本中，禁止连接设备或写入真实 eFuse。

## 离线回归

保留同一提交的相邻 R1、E1、E2 目录。从 E2 运行下列命令。第一项核对 R1 网表、两组记录、时序、故障反例和电气算例。第二项额外要求 ngspice 47。单独执行 reset.py 7 应因慢升提前释放退出 1，140 仍会报告快速跌落失败。离线检查仅验证留档，不能证明模拟器实际跑过。

```sh
python3 -IB check.py
NGSPICE=ngspice python3 -IB check.py --spice
```

## 载入和编译

在 E2 目录记下绝对路径 E。参考 [R1 复跑](../esp32c3-r1/replay.md) 第 41～55、77～91、129～151 行对应的小节，依据固定散列在空目录取得原厂输入。在 R1 的临时副本运行 firmware/build.sh，构建后设 B 为该副本根目录。设 ELF_DIR 为原厂 20260528 包中 esp32c3_rev3_rom.elf 和 esp32c3_rev101_rom.elf 所在的同一目录，STOCK 为乐鑫 20261109 发布包 share/qemu/esp32c3-rom.bin 的绝对路径，C3_EMU_PROFILE 指向 make-efuse.py 默认模拟地址生成的 sim11.efuse。不要使用旧 rom_format.py 所得的诊断镜像。运行器拒绝不匹配的完整 4 MiB 闪存、ROM 或模拟配置。

本次在 macOS arm64，Apple Clang 21、Python 3.12、Meson 1.5.0、Ninja 1.13.2、pkgconf 2.3.0、GLib 2.90.2、pixman 0.46.4 上构建。需可见的编译依赖和 Python 虚拟环境。运行环境用 esptool 4.5.1 与 pyelftools 0.33，可与编译环境分开。适配器只在指定版本的干净 QEMU 源树安装一次，先核三份输入摘要。编译需要 slirp，模拟器运行时用 -nic none。第三方源码和镜像按各自条款从上游取得，不提交构建目录。

```sh
set -eu
export E="$PWD" B C3_EMU_PROFILE
work=$(mktemp -d)
cd "$work"
export C3_ROM_DIR="$work/rom"
python3 -IB "$E/rom.py" "$ELF_DIR" "$STOCK" "$C3_ROM_DIR"
python3 -IB - "$E/sources.csv" <<'PY'
import csv,hashlib,subprocess,sys
for item in csv.DictReader(open(sys.argv[1])):
    n=item['name']
    if n.endswith('.tar.gz'):
        subprocess.run(['curl','-fsSL','--proto','=https','--proto-redir','=https',item['url'],'-o',n],check=True)
        assert hashlib.sha256(open(n,'rb').read()).hexdigest()==item['sha256'],n
PY
mkdir src build
tar xf q.tar.gz -C src --strip-components=1
for k in dtc keycodemapdb berkeley-softfloat-3 berkeley-testfloat-3 slirp; do
  d=src/subprojects/$k
  mkdir "$d"
  tar xf "$k.tar.gz" -C "$d" --strip-components=1
  p=src/subprojects/packagefiles/$k
  if test -d "$p"; then cp -R "$p/." "$d/"; fi
done
python3 -IB "$E/adapter.py" src
cd build
../src/configure --target-list=riscv32-softmmu --python="$(command -v python3)" --disable-download --enable-fdt=internal --disable-werror --disable-docs --disable-tools --disable-user --disable-gtk --disable-sdl --disable-opengl --disable-cocoa --enable-slirp --disable-debug-info --disable-capstone --disable-vnc --disable-plugins
ninja qemu-system-riscv32
export QEMU="$PWD/qemu-system-riscv32"
```

## 重放

保持上述环境，清除额外的 E2_ 前缀环境变量。每个模式的七组分别检查旧时钟失败、直接计数对照、详细事件、20 个新会话、完整破坏恢复、错速断帧及端点仲裁、独立评审挑战。

```sh
set -eu
for s in 5 7; do
  for case_name in old direct pilot sessions restore negative challenge; do
    python3 -Bu "$E/run.py" "$s" "$case_name" > "$work/$s-$case_name.txt"
  done
done
```

[适配脚本](adapter.py)插入[接收模型](wave.inc)与[端点模型](ep1.inc)。[运行器](run.py)只接子进程管道。0x30 读边沿数，0x28/2c 与 0x70/74 读脉冲计数，0x18 读写毛刺过滤配置，0x20 位 27 控制检测，0x14 观察整数和小数分频，0x78 读写时钟配置。串口后端先缓存输入，再按虚拟时间送至外设；记录限前 100 个接收字节、前 5 个字节的边沿和若干 FIFO 读出。帧间的主机间隔、CPU 轮询次数、检测关闭字节和虚拟起点随调度变化。对比单包和整会话数量、计数、回复、版本、全盘摘要及错误类型，不能用整份文本相等判定新的模拟器运行。复验若出现新失败须单列。
