"""Static what-if cases for input path and OE state. No target setpoints."""
from math import sqrt,isclose,isfinite
import csv
from pathlib import Path

def feed(v,r,p,eta):
    if not all(type(x) in (int,float) and isfinite(x) for x in (v,r,p,eta)):
        raise ValueError('missing or nonfinite input')
    if not (v>0 and r>=0 and p>=0 and 0<eta<=1):raise ValueError('input')
    d=v*v-4*r*p/eta
    if d<=0:return 'LIMIT' if d==0 else 'NO_DC_SOLUTION'
    load=(v+sqrt(d))/2
    current=p/(load*eta)
    loss=r*current**2
    conv=p/eta-p
    if not isclose(v*current,loss+conv+p):raise ValueError('conservation')
    return tuple(round(x,4) for x in (load,current,loss,conv))

def isol(a,b,enable):
    if any(type(v) not in (int,float) or not isfinite(v) or v<0 or v>5.5 for v in [a,b]):return 'UNKNOWN'
    if min(a,b)<.1 and max(a,b)>=1.1:return 'OUTPUT_HIZ'
    if min(a,b)<1.1:return 'UNKNOWN'
    if type(enable) not in (int,bool) or enable not in (0,1):return 'UNKNOWN'
    return 'ENABLED' if enable else 'OUTPUT_HIZ'

if __name__=='__main__':
    print('HYPOTHETICAL | Vsrc loop_ohm aggregate_output_W eff => Vload A I2R_W conversion_W')
    for vin in (4,5):
        for load in (10,20,25):
            print(vin,.03,load,.90,'=>',*feed(vin,.03,load,.9))
    for p,want in [(10,'LIMIT'),(10.01,'NO_DC_SOLUTION')]:
        if feed(5,.5,p,.8)!=want:raise ValueError(p)
        print('5 .50',p,'.80 =>',want)
    print('Individually feasible, simultaneous overload:')
    if not isinstance(feed(5,.5,6,.8),tuple) or feed(5,.5,12,.8)!='NO_DC_SOLUTION':raise ValueError()
    print('6 W alone feasible, two simultaneous 6 W loads NO_DC_SOLUTION')
    rows=list(csv.DictReader(Path('rails.csv').open()))
    for r in rows:
        if 'NO_HEADROOM' in r['flags'] or 'POWER_MISMATCH' in r['flags']:
            print('HOLD',r['rail_label'],r['flags'])
    if not any('NO_HEADROOM' in r['flags'] for r in rows):raise ValueError('lost DDR zero margin example')
    for a,b,en,want in [(1.8,3.3,1,'ENABLED'),(1.8,3.3,0,'OUTPUT_HIZ'),(0,3.3,1,'OUTPUT_HIZ'),
                        (1.8,0,1,'OUTPUT_HIZ'),(.1,3.3,1,'UNKNOWN'),(.5,3.3,1,'UNKNOWN'),(0,0,0,'UNKNOWN')]:
        if isol(a,b,en)!=want:raise ValueError((a,b,en))
        print('OE model',a,b,en,want)
    for a,b,en in [(1.8,3.3,None),(1.8,3.3,.5),(float('nan'),3.3,1),(1.8,float('nan'),0)]:
        if isol(a,b,en)!='UNKNOWN':raise ValueError('unobserved state')
        print('OE model',a,b,en,'UNKNOWN')
    if isol(0,3.3,None)!='OUTPUT_HIZ':raise ValueError('supply-defined isolation')
