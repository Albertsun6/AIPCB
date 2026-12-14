"""Offline, revision-specific PDF label check. No netlist, routing or SI inference."""
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

# Independently transcribed from the two drawing views, not an approved footprint.
names = [f'DQ{i}' for i in range(8)] + ['DQS0P', 'DQS0N', 'DM0', 'CLKP', 'CLKN']
soc = 'U1 T2 T1 R2 W1 V2 V1 U2 U5 U4 Y4 N2 N1'.split()
dram = 'B2 C2 E2 F2 F4 E4 C4 B4 D3 E3 C3 J8 J9'.split()
pins = [f'DQ{i}_a' for i in range(8)] + ['DQS0_t_a','DQS0_c_a','DMI0_a','CK_t_a','CK_c_a']
expected = dict(zip(names, zip(soc, dram, pins)))
hashes = ['505218eb08b50967805a6073af6b7a7b82a5866514f3a03fc97221f26555352d',
          'b4d67828ebcae0837a833b19d8791935f38d7246d2591cc99b2da63fbb400c82']


def page_rows(pdf, page):
    xml = subprocess.check_output(['pdftotext', '-bbox', '-f', page, '-l', page, '-', '-'], input=pdf)
    words = [(float(w.get('xMin')), float(w.get('yMin')), w.text)
             for w in ET.fromstring(xml).iter() if w.tag.endswith('}word')]
    # Fixed page layout in points. Ball names are printed above the pin lines.
    rows = {}
    for x, y, label in words:
        match = re.fullmatch(r'DDR_CH0_(DQ[0-7]|DQS0[PN]|DM0|CLK[PN])_A', label or '')
        if x >= 70 or not match:
            continue
        name = match[1]
        balls = [t for a,b,t in words if 106<a<115 and -2.7<b-y<-1.3]
        fields = [t for a,b,t in words if 116<a<130 and 0.1<b-y<1.25]
        if name in rows or len(balls)!=1 or len(fields)!=1:
            raise ValueError((page, name, balls, fields))
        rows[name] = (balls[0], fields[0])
    if set(rows) != set(names):
        raise ValueError(('missing or unexpected signals', page, set(rows)^set(names)))
    return rows


def check(path, digest):
    pdf = Path(path).read_bytes()
    if hashlib.sha256(pdf).hexdigest() != digest:
        raise ValueError('Unexpected PDF revision or argument order')
    cpu, memory = page_rows(pdf, '12'), page_rows(pdf, '4')
    result = {}
    for n in names:
        symbol = {'CLKP':'CK', 'CLKN':'CKB'}.get(n,n)
        if cpu[n][1] != f'DDR_CH0_{symbol}_A':
            raise ValueError((n, cpu[n]))
        result[n] = (cpu[n][0], *memory[n])
    return result


def differences(rows):
    return {n for n in rows.keys() | expected.keys() if rows.get(n) != expected.get(n)}


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit('Usage: check_rk3588_byte.py rock5b-1.423.pdf rock5b-1.45.pdf')
    a, b = [check(path, digest) for path, digest in zip(sys.argv[1:],hashes)]
    if differences(a) or differences(b):
        sys.exit(f'Mismatch: {differences(a)}, {differences(b)}')
    print('ROCK 5B 1.423 and 1.45 | CH0 A | drawing labels only')
    for n in names:
        print(n, *a[n])
    for first, second in [('DQ0','DQ1'),('DQS0P','DQS0N'),('CLKP','CLKN')]:
        bad = b.copy()
        bad[first] = (b[first][0], *b[second][1:])
        bad[second] = (b[second][0], *b[first][1:])
        if differences(bad) != {first, second}:
            sys.exit('Missed a swapped endpoint')
        print('REJECT swap', first, second)
    bad = b.copy()
    del bad['DM0']
    if differences(bad) != {'DM0'}:
        sys.exit('Missed absent DM0')
    print('REJECT missing DM0')
