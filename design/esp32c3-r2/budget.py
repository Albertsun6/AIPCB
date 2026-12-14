"""R2 conditional screens. SI volts, amps, microfarads, microseconds unless labelled."""
import csv, math, sys
from pathlib import Path
if not __debug__: raise SystemExit("assertions required")
d=Path(__file__).resolve().parent
with (d/'bom.csv').open() as f: bom={r['Ref']:r for r in csv.DictReader(f)}
assert len(bom)==53
assert [bom['R'+str(i)]['Value'] for i in range(9,20)]=='560 270 26k1 10k 39k 10k 33k 33k 2k2 270 1k65'.split()
assert [bom['C'+str(i)]['Value'] for i in (2,5,17,18,19,20)]==['10u']*6
assert bom['C4']['Part']=='6SEPC470M'
# Normalize everything to the terminals. +30 mV each path is a design allocation.
load=.55
vin=5.1
lo=3.3*.985-.002-.069*load
hi=6.6-lo
floor=hi+.5
head=lo-.03
ctmin=2.7427*149.88+.3
ctmax=3.4636*253+.7
trip=3.135+.007*3.3
release=trip*1.008
ch=564+12.65+2*.1265
co=6*12.65+4*.1265
rbleed=270*1.01/2
def start(pf,us):
    # Limit screen, not proof of simultaneous ramps or current limit corner.
    slew=3820/(pf*.90)
    ic=ch*slew/1000
    charge=co*hi/us
    switch=.58+ic+charge
    source=switch+5.1*12.65/1000+vin/(270*.99/2)+.001
    print('C9 %dpF, U2 %dus, HOLD %.4fV/ms, Icap %.4f+%.4fA, U1 %.4fA (%+.4f), J1 %.4fA (%+.4f)'%
          (pf,us,slew,ic,charge,switch,1.8-switch,source,2-source))
    return switch<1.8 and source<2
def main():
    aux=.020+hi*(1/554.4+1/990+4/9900+1/46530)+2e-6
    assert load-aux>.5
    print('V33 auxiliary %.3fmA, module allocation %.3fmA, R9 %.3fmA min'% (1000*aux,1000*(load-aux),1000*lo/565.6))
    print('VIN static %.4fA, each bleed %.4fW; HOLD reserve after U2 5mA, polymer and both supervisors %.3fmA'%
          (.581+vin/133.65,vin**2/267.3,30-5-.592-.014))
    # Worst extrema use independent thresholds. Never cancel reference errors.
    def div(top,t):
        return t*(1+top*.99/10100)-top*1.01e-7,t*(1+top*1.01/9900)+top*1.01e-7
    for top in (26100,39000):
        rise=div(top,1.183)[0],div(top,1.223)[1]
        fall=div(top,1.076)[0],div(top,1.116)[1]
        print('Rtop',top,'rise %.4f..%.4fV'%rise,'fall %.4f..%.4fV'%fall)
        if top==26100: assert rise[1]<4.87 and fall[1]<4.715*.95
        else: assert 5.1<fall[0] and rise[0]>5.5
    print('input window recovery %.4f..%.4fV, OVLO cannot guarantee HOLD <=5.5V under supply fault'%(4.785*1.008,5.215*.992))
    print('U2 %.5f..%.5fV, HOLD floor %.5fV, monitor release %.5fV, drop budget %.3fmV, trial spare %.3fmV'%
          (lo,hi,floor,release,1000*(lo-release),1000*(head-release)))
    assert head<release<lo and hi<3.4419*.992
    pd=(vin-lo)*load+vin*.005
    print('U2 %.4fW, theta ceiling %.2f K/W, U1 loss at 150mV %.4fW'%(pd,85/pd,.58*.15+vin*.00061))
    for theta in (60.3,92.5):
        tj=40+pd*theta
        print('theta %.1f Tj %.2fC spare %+.2fK, Imax %.3fA'%(theta,tj,125-tj,(85/theta-.0255)/(vin-lo)))
        assert (tj<125)==(theta==60.3)
    assert not start(3300,500)
    chosen={'3n3':3300,'4n7':4700}[bom['C9']['Value']]
    for us in (550,500,250):
        ok=start(chosen,us)
        assert ok==(us!=250), 'insufficient startup margin'
    for i,c in [(3.82,.9),(.81,1.1)]:
        t=vin*chosen*c/i
        e=.5*ch*vin**2/1000+.58*t*vin/2000+co*hi*vin/1000
        print('U1 ramp %.3fms, linear+rated load energy screen %.2fmJ, mean %.3fW'%(t*.001,e,1000*e/t))
    print('raw simultaneous 1ms J1 %.3fA, fault retry 2.2A + bleeds >2A'%
          (.581+vin/133.65+((ch+12.65)*5.1+co*hi)/1000))
    for c in (6*4.70934,6*4.70934*.85):
        for t in (1,6,15):
            v=head-.5*(.02+t/c)
            print('C %.4fuF %.1fus deficit %.5fV: floor %+.2fmV, high trip %+.2fmV'%(c,t,v,1000*(v-3),1000*(v-trip)))
            assert (v>3)==(t!=15) and v<trip
    print('6us: C to 3V %.3fuF, to trip %.3fuF; Tdischarge(V33 to .3V, R9 only) %.3fms'%
          (3/(head-3-.01),3/(head-trip-.01),565.6*co*math.log(hi/.3)/1000))
    print('conditional EN CT %.3f..%.3fms, 1.0V POR requires %.1fuA at .25V vs test 15uA'%
          (ctmin,ctmax,1e6*.75/9900))
    # No hard inference from average values to transient guarantees.
    for edge in (1,.1):
        print('output forced 3.3->2V in %gus: %.2fA net at 28.256uF; low lead at trip %+gus, overdrive %+gus'%
              (edge,6*4.70934*1.3/edge,edge*(3.1119-3)/1.3-30,edge*(3.1119*.95-3)/1.3-30))
    print('BLOCKED: overload, early reset, restart, hot corner, partial power and assembly remain separate gates.')
if __name__=='__main__': main()
