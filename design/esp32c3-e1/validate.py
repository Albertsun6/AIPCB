"""Reproduce the frozen E1 results. A change triggers review, not an automatic design verdict."""
import csv
import hashlib
from pathlib import Path
import re
import subprocess
import sys

if not __debug__ or sys.argv[1:] not in ([], ['--spice']):
    raise SystemExit('validate.py [--spice] without -O')
here = Path(__file__).resolve().parent
for script, report in [('check.py','report.txt'),('monitor.py','monitor.txt')]:
    if script=='monitor.py' and not sys.argv[1:]: continue
    result=subprocess.check_output([sys.executable,'-IB',script],cwd=here)
    assert result==(here/report).read_bytes(),report
    print('Reproduced',report)
for name,sha in [('review-input.txt','d85a850d5db57156f9edb76c8da73ee4eece9a6cd1e5a376dd68e9018e78eeac'),
                 ('uart-review.txt','d830ff8378910fd2e012cbb5723c7d52ff838689af2523f2793bd4c7e6cc494c')]:
    assert hashlib.sha256((here/name).read_bytes()).hexdigest()==sha
with (here/'sources.csv').open() as f:
    rows=list(csv.DictReader(f))
assert len(set(r['file'] for r in rows))==len(rows)==8
assert all(re.fullmatch('[a-f0-9]{64}',r['sha256']) and r['url'].startswith('https://') for r in rows)
joint = (here/'joint.txt').read_text().splitlines()
counter = (here/'counter.txt').read_text().splitlines()
assert len(joint)==26 and joint[0]==counter[0] and joint[0].endswith('8ca2364ddf92fc783be973d4aa30315c59c3ce73afff48bf091208d281e50712')
def snapshots(data):
    for i,(mode,case) in enumerate((m,t) for m in [5,7,2] for t in ['idle','SYNC+2ms','SYNC+50ms','SYNC+350ms']):
        line,values=data[2+i*2:4+i*2]
        ack=8 if mode==2 and case!='idle' else 0
        if not line.startswith(f'{hex(mode)} {case} bytes {ack*14} acks {ack} '): return False
        if mode!=2 and 'UartConnCheck+' not in line: return False
        strap,div,filt,status,conf,low,high,edge,addr,pos,neg,ident=[int(x,16) for x in values.split()]
        if strap!=mode or (conf>>27)&1!=int(mode!=2) or filt!=(8 if mode==2 else 0x104): return False
        if (low,high,edge,pos,neg)!=(4095,4095,0,4095,4095): return False
    return True
assert snapshots(joint)
assert not snapshots([s.replace('0x7 SYNC+2ms bytes 0 acks 0','0x7 SYNC+2ms bytes 112 acks 8') for s in joint])
def readings(lines):
    points=[l.split() for l in lines if l.startswith(('BEFORE ','AFTER '))]
    if len(points)!=12 or lines.count('RECEIVED 32')!=6: return False
    for i,p in enumerate(points):
        if p[0]!=('BEFORE','AFTER')[i%2] or p[2]!='CONF=0c00001c': return False
        if i<8:
            if p[3]!=('FILTER=00000008','FILTER=00000104')[(i//2)%2]: return False
            if p[4:]!=['EDGE=0','PULSE=4095,4095,4095,4095']: return False
        elif p[3:]!=['FILTER=00000001','EDGE=1023','PULSE=337,337,0,0']: return False
    return True
assert readings(counter)
assert not readings([s.replace('EDGE=0 ','EDGE=320 ') if s.startswith('AFTER') else s for s in counter])
print('Archive: 12 register snapshots, 6 byte bursts, 2 counterexamples reproduced.')
print('No simulator, hardware, power integrity or board sign-off implied.')
