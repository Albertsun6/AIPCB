"""Text-only check of pinned regulator parser precedence, no external source executed."""
from pathlib import Path
import hashlib,re,sys
source=Path(sys.argv[1])/'of_regulator.c'
data=source.read_bytes()
requirement=hashlib.sha256(data).hexdigest()+'  '+source.name
if requirement not in Path(__file__).with_name('driver.sha256').read_text().splitlines():
    raise ValueError('parser revision')
text=' '.join(data.decode().split())
pattern=r'if \(of_property_read_bool\(suspend_np, "regulator-(on|off)-in-suspend"\)\) suspend_state->enabled = (ENABLE|DISABLE)_IN_SUSPEND;'
pairs=re.findall(pattern+' else '+pattern,text)
if pairs!=[('on','ENABLE','off','DISABLE')]:raise ValueError('parser branch changed')
a,va,b,vb=pairs[0]
def parsed(props):
    return va if a in props else vb if b in props else 'UNKNOWN'
for flags,want in [(set(),'UNKNOWN'),({'on'},'ENABLE'),({'off'},'DISABLE'),({'on','off'},'ENABLE')]:
    result=parsed(flags)
    if result!=want:raise ValueError('branch')
    print(sorted(flags),result)
print('Conditional on properties reaching this kernel parser together. No DTB or suspend run.')
