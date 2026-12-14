"""Order only from Guide v1.0 Fig 2-62, normalized labels; no timing units or hardware claims."""
import csv
from pathlib import Path
groups=[r['labels'].split() for r in csv.DictReader(Path('sequence.csv').open())]
ref={net:i for i,g in enumerate(groups) for net in g}
if len(ref)!=sum(map(len,groups)):raise ValueError('repeated event')
source={r['rail_label']:r['dts_feed'] for r in csv.DictReader(Path('rails.csv').open())}
listed=set(ref)-{'reset','vcc12v_dcin','vcc4v0_sys'}
print('REFERENCE ONLY',len(listed & source.keys()),'exact normalized rail names out of',len(source))
print('DTS only',sorted(source.keys()-listed))
print('FIG output only',sorted(listed-source.keys()))
edges=[(parent,k) for k,parent in source.items() if k in ref and parent in ref]
if any(ref[k]<=ref[parent] for parent,k in edges):raise ValueError('upstream order')
print('Internal named feed precedes consumer:',len(edges),'edges | 4V/5V sources NOT equated')

def order(events):
    for older,first in enumerate(groups):
        for later in groups[older+1:]:
            if any(events[a]>=events[b] for a in first for b in later if a in events and b in events):
                return 'ORDER_FAULT'
    return 'UNKNOWN' if ref.keys()-events.keys() else 'ORDER_ONLY'
for label,state,want in [
  ('reference',ref,'ORDER_ONLY'),
  ('missing DDR', {k:v for k,v in ref.items() if k!='vdd2_ddr_s3'},'UNKNOWN'),
  ('early reset',dict(ref,reset=9),'ORDER_FAULT'),
  ('LDO feed late',dict(ref,vcc_1v1_nldo_s3=4),'ORDER_FAULT'),
  ('within-group skew',dict(ref,vdd_cpu_big1_s0=10.3),'ORDER_ONLY')]:
    actual=order(state)
    if actual!=want:raise ValueError(label)
    print('SYNTHETIC',label,actual)
