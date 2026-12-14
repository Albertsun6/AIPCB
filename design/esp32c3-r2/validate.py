"""CI validates archived evidence and reruns screens. No inference of engineering acceptance."""
from pathlib import Path
import hashlib,subprocess,sys,re,json
if not __debug__: raise SystemExit('enable assertions')
d=Path(__file__).resolve().parent
def read(name):
    return (d/'reports'/name).read_text()
def run(script):
    return subprocess.check_output([sys.executable,'-IB',d/(script+'.py')],text=True,cwd=d)
for line in (d/'SHA256SUMS').read_text().splitlines():
    h,f=line.split('  ',1)
    pf=(d/f).resolve()
    assert d in pf.parents and hashlib.sha256(pf.read_bytes()).hexdigest()==h,f
drc=json.loads(read('drc.json'))
assert all(drc[k]==[] for k in ('violations','unconnected_items','schematic_parity'))
assert re.search(r'ERC messages: 0\s+Errors 0\s+Warnings 0',read('erc.txt'))
for name in ('budget','mechanics'):
    assert run(name)==read(name+'.txt'),name
assert 'PASS 4-layer nominal polygon connectivity' in read('fab.txt')
assert 'REJECT wrong thermal chamfer' in read('fab.txt')
assert 'PASS rebuilt ERC' in read('rebuild.txt')
assert 'both injected errors detected' in read('mutations.txt')
assert 'PASS equal outside' in read('fw-compare.txt')
assert 'PASS expected R2 build' in read('revision.txt')
def sessions(s):
    hits=re.findall(r'^(\d+) requests 2 ACKs 8 rev 1\.1 .* pop 100$',s,re.M)
    assert hits==list(map(str,range(1,21))) and s.endswith('sessions 20 / 20 first 0 / 20\n')
for i in (5,7):
    pref=f'rom-{i}-'
    for name in ('restore','sessions','negative','challenge','old','stock'):
        f=f'stock-{i}.txt' if name=='stock' else pref+name+'.txt'
        s=read(f)
        assert s.startswith(f'Joint {i:#x} SPI {i+8:#x} ')
        assert 'R2 SHA256 aff6c568b2f735b7faaf8566c2684ecfbb6395ef19796ea972e34ff331ac1815 ' in s
    assert 'DIO, R2 READY' in read(f'stock-{i}.txt')
    s=read(pref+'sessions.txt')
    sessions(s)
    try:sessions(s.replace('20 requests','19 requests'))
    except AssertionError:print('REJECT duplicated session',i)
    else:raise AssertionError('duplicate accepted')
    s=read(pref+'restore.txt')
    assert s.count('PING => PONG R2')>=4 and s.count('ECHO 735b194 => 735b194')==2
    assert s.index('REJECT corrupted app')<s.index('265 blocks, ROM MD5 matches')<s.index('entire emulated flash matches')<s.index('RESTORED aff6c568')
    n=read(pref+'negative.txt')
    assert 'truncated delimiter no response' in n and n.count('no ACK')>=2 and 'EP1 fixture serial result [False, False]' in n
    assert 'first frame rejected' in read(pref+'old.txt')
    assert 'UART TX 0' in read(pref+'challenge.txt')
if '--spice' in sys.argv:
    for name in ('transient','uart'):
        print(run(name),end='')
else:
    print('SPICE not executed in this mode')
print('Evidence check only. Electrical, assembly, RF and production qualification BLOCKED.')
