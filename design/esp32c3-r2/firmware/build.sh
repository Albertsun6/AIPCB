#!/bin/sh
# Build only, never invoke upload. Work in a disposable copy if comparing to archived images.
set -eu
cd "$(dirname "$0")"
pio run -e c3r2
d=${PLATFORMIO_BUILD_DIR:-.pio/build}/c3r2
pkgs=${PLATFORMIO_PACKAGES_DIR:-${PLATFORMIO_CORE_DIR:-$HOME/.platformio}/packages}
mkdir -p images
for name in bootloader partitions firmware; do cp "$d/$name.bin" images/; done
cp "$pkgs/framework-arduinoespressif32/tools/partitions/boot_app0.bin" images/
python3 -B check.py images
