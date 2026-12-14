"""Replay only the E2 observables required by E3, never edit its baseline."""
from pathlib import Path
from hashlib import sha256
import re, subprocess, sys
if not __debug__:raise SystemExit('Run without -O')
e2=Path(__file__).resolve().parent.parent/'esp32c3-e2'
def read(name):
    return (e2/name).read_text()
for f,d in {'reset.py': '7b474ba281b5f51ad5b7eae6fb84c4b7bf8404305838f343cab3820f6e556c68', 'reset.txt': '82a01e8220dfac351838140d281e2936b68c28d5808bf9a95525296b3e2463ee', 'bounds.txt': '1879740893d71a2a3fa3ba09f99d5224d4ce759c1ee2b1243bf5641daa52cbd0'}.items():
    assert sha256((e2/f).read_bytes()).hexdigest()==d
p=subprocess.run([sys.executable,'-IB',str(e2/'reset.py'),'140'],capture_output=True,text=True,check=True)
assert p.stdout==read('reset.txt').split('premature release on slow supply\n')[1]
late=float(re.search(r'before low ([.0-9]+)us',p.stdout)[1])
assert abs(late-29.925)<.002
print('E2 forced V33: 1us to 2V, 1ms dip. REJECT low margin %.3fus.'%-late)
print('E2 200ms plateau can outlast minimum 140ms timer. REJECT.')
b=read('bounds.txt')
for t in ['R1 1.0601W theta 85.0K/W','100us equal falls skew 20us','VBR capacitor count 3','input 47uF']:
    print(next(l for l in b.splitlines() if l.startswith(t)))
assert 3.465*.2>.5 and 8.784+3*.1265*3.465*10>20 and 40+1.0601*85>125
print('E2 ideal 3.465V TX delayed 20us exceeds VBR+0.5. Added bypass exceeds 20mA. 85K/W exceeds 125C.')
if '--expect-safe' in sys.argv:assert late<=0,'EN still high when V33 falls below 3 V'
