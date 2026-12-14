"""Check land-edge trade from actual placement and bounded displacement."""
import csv,math
from pathlib import Path
if not __debug__: raise SystemExit('assertions required')
d=Path(__file__).resolve().parent
def trade(rev):
    root=d.parent/('esp32c3-'+rev)
    with (root/'assembly/all.csv').open() as f:
        m,=[r for r in csv.DictReader(f) if r['Ref']=='M1']
    y=float(m['PosY'])
    assert float(m['Rot'])==0
    # North land row at +2.2 mm and half-height .4 mm. Absolute copper is
    # independently checked from actual flashes by verify.py.
    gap=y+2.9-41
    copper=41-y-2.6
    print(rev,'overhang %.3f, nominal gap %.3f, copper %.3fmm, sum %.3f'%(gap+5.4,gap,copper,copper+gap))
    assert abs(copper+gap-.3)<1e-6
    return gap,copper
old=trade('r1')
gap,edge=trade('r2')
assert gap>old[0] and abs(edge-.25)<1e-6
for board,place,body,angle in [(0,0,0,0),(.02,.01,0,.1),(.05,.05,0,.2),(.1,.05,.15,.5)]:
    # Worst edges for RF and copper occur with opposite signs on the board cut.
    a=math.radians(angle)
    loss=board+place+body+6.6*math.sin(a)+2.9*(1-math.cos(a))
    print('cut %.3f XY %.3f datum %.3f yaw %.2fdeg -> gap %+.4f, Cu %.4f, Cu spare to .2 %+.4fmm'%(
          board,place,body,angle,gap-loss,edge-board,edge-board-.2))
    assert (gap-loss>=0)==(board<.05)
assert .2+.05+.05+.05>.3
print('REJECT simultaneous .05 cut, .05 placement and .20 finished copper clearance with straight edge')
