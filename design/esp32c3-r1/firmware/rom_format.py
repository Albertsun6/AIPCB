"""Reject byte-equivalence of an objcopy image to the C3 ROM shipped with the tested QEMU."""

import hashlib
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

if not __debug__ or len(sys.argv) != 4:
    raise SystemExit("rom_format.py ESP_ROM_TARBALL QEMU_C3_ROM TOOLCHAIN_BIN")
archive, stock_file, bindir = map(Path, sys.argv[1:])
stock = stock_file.read_bytes()
assert hashlib.sha256(stock).hexdigest() == "0de1e65020e803bea0d7443dca149d61895e01fca3bb9c82d073234eebd73f99"
assert (
    hashlib.sha256(archive.read_bytes()).hexdigest()
    == "caa463d3cbef2430a5a35847c1d9f2f152403b17a802050927ff60c8da54fe46"
)
with tempfile.TemporaryDirectory() as folder, tarfile.open(archive) as inputs:
    elf = Path(folder) / "rom.elf"
    raw = Path(folder) / "rom.bin"
    for rev in [3, 101]:
        elf.write_bytes(inputs.extractfile(f"esp32c3_rev{rev}_rom.elf").read())
        subprocess.run([bindir / "riscv32-esp-elf-objcopy", "-O", "binary", elf, raw], check=True)
        data = raw.read_bytes()
        print("rev", rev, "raw bytes", len(data), "SHA256", hashlib.sha256(data).hexdigest())
        if rev == 3:
            indices = [i for i, (a, b) in enumerate(zip(stock, data)) if a != b]
            assert len(data) < len(stock) and indices and all(data[i] == 0 for i in indices)
            print(
                "QEMU default",
                len(stock),
                "bytes. Overlap mismatch",
                len(indices),
                "range",
                hex(indices[0]),
                hex(indices[-1]),
            )
            print(
                "Extra tail", len(stock) - len(data), "bytes, nonzero", sum(bool(x) for x in stock[len(data) :])
            )
            print("REFUTED: converting the earlier ELF yields the bundled ROM, even with zero padding.")
    symbols = subprocess.check_output([bindir / "riscv32-esp-elf-nm", "-nS", elf], text=True)
    reports = Path(__file__).resolve().parents[1] / "reports"
    for kind, pc, name, count in [
        ("boot", 0x4004E72A, "spi_dummy_len_fix", 1),
        ("sync", 0x4004CE00, "UartConnCheck", 20),
    ]:
        match = [s.split() for s in symbols.splitlines() if s.endswith(" " + name)]
        [(address, size, _, _)] = match
        assert int(address, 16) <= pc < int(address, 16) + int(size, 16)
        for build in ["qemu-match", "qemu-nov"]:
            assert (reports / f"{build}-{kind}.txt").read_text().count(f"PC      : {hex(pc)} ") == count
        print("Observed in both QEMU builds:", kind, hex(pc), "within", name, "samples per build", count)
print("Only symbol ranges and a conversion counterexample. No cause or native v1.1 ROM equivalence inferred.")
