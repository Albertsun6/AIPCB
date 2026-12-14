"""Incremental review of abstract OE transitions. No circuit or board sign-off."""
from hashlib import sha256
from inspect import getsource
from pathlib import Path
import re
import subprocess
import sys

here = Path(__file__).resolve().parent
if not __debug__:
    raise RuntimeError('Assertions required')

# Use the frozen S0 expression without importing its top-level CAD test suite.
def permit(a_ok, b_ok, uart_ready, bridge_req):
    return all(v is True for v in (a_ok,b_ok,uart_ready,bridge_req))

source = (here/'check.py').read_bytes()
assert sha256(source).hexdigest()=='f86c88cdeafa305905d610a055e812bdc8fa53842e0c29af460c7a1b07db6089'
assert getsource(permit) in source.decode()

def revised(flags, active, both_valid_through_disable):
    # Independent, fresh permissions are obligations, not existing hardware.
    return active is True and both_valid_through_disable is True and permit(*flags)

running = (True,True,True,True)
assert revised(running, True, True)
assert not permit(True, True, None, True)
for name, active, valid in [('sleep',False,True),('unknown mode',None,True),
                            ('planned power loss',True,False),('no advance evidence',True,None)]:
    assert permit(*running) and not revised(running,active,valid)
    print(name, '| old flags still 1111 -> ON | with independent veto -> OFF')
for i, side in enumerate('AB'):
    later = list(running)
    later[i] = False
    assert revised(running,True,True) and not revised(later,True,True)
    print(side,'lost before any flag changes | both commands ON until flag falls | unresolved')
print('Retained ready is not an unknown bit. If all permissions are stale neither rule protects.')

# Witness graphs only. An enabled edge models a hypothetical conducting path.
# Neither a cut nor a path proves current in a real, unspecified input circuit.
for live,dead,branch in [('B','A','request'),('A','B','pullup')]:
    for clamp in (True,False,None):
        edges = [(live,branch,True),(branch,dead,clamp),(live,dead,False)] # data isolated
        def reaches(allow_unknown):
            seen={live}
            for start,end,conducts in edges:
                if start in seen and (conducts is True or (conducts is None and allow_unknown)):
                    seen.add(end)
            return dead in seen
        actual='PATH' if reaches(False) else 'UNKNOWN' if reaches(True) else 'CUT_IN_MODEL'
        assert actual=={True:'PATH',False:'CUT_IN_MODEL',None:'UNKNOWN'}[clamp]
        print('Hi-Z data |',live,branch,dead,'clamp',clamp,actual)

# Read only the previously pinned local TI SCES942A. Fig. 8-4 threshold, not zero current.
raw=Path(sys.argv[1]).read_bytes()
assert sha256(raw).hexdigest()=='f8e3f51edcccf12c7e991bec54cf1747a7fd84dccd23b875f326a3e631241ef2'
pages=subprocess.run(['pdftotext','-layout','-','-'],input=raw,capture_output=True,check=True).stdout.decode().split('\f')
table=next(p for p in pages if '\n7.10 Switching Characteristics, VCCA = 3.3' in p)
head,tail=table.split('tdis',1)
assert re.findall(r'(\d\.\d) ±',next(l for l in head.splitlines() if 'PARAMETER' in l))[4]=='3.3'
def max_ns(text, side):
    match=re.search(r'OE\s+'+side+r'\s+-40°C to 125°C[ \t]+([\d. \t]+)', text)
    entries=match[1].split()
    assert len(entries)==12
    return int(entries[9])
limits=(max_ns(head,'A'),max_ns(tail,'B'))
assert limits==(39,42)
print('SCES942A 7.10 disable max A/B ns',limits,'3.3 +/- 0.3 V both, -40..125 C, 5 pF/10 kohm')
for lead in (40,42,43,None):
    margins=tuple(lead-n for n in limits) if lead is not None else None
    print('Synthetic OE threshold to validity deadline ns',lead,'| margin A/B',margins)
    if lead==40:
        assert margins[0]>0 and margins[1]<0
    if lead==42:
        assert min(margins)==0
    if lead==43:
        assert min(margins)>0
print('Actual OE timing, rail supervision, request and return paths UNKNOWN. No sign-off.')
