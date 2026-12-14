"""Shared load, thermal and charge limits. Values below are screens, not component guarantees."""
from pathlib import Path
from math import ceil,log,exp
import re
if not __debug__: raise SystemExit('Assertions required')
d=Path(__file__).resolve().parent
e1=(d.parent/'esp32c3-e1/report.txt').read_text()
def cap(part):
    return float(re.search(r'^'+part+r' .*?sensitivity=([.0-9]+)uF',e1,re.M)[1])
vin,vo,vl=5.1,3.333,3.267
load=.55
assert abs(.8+.1+.8+1.6-3.3)<1e-9
imin=vl/565.6
# IO2/8/9, LED short, EN, R5/R17, sense divider, bleed and 20mA V33 logic allocation
aux=vo*(3/9900+1/990+1/4653+1/46530+1/(1261*.999)+1/554.4)+.020
assert imin>.005 and load-aux>.5
# HOLD budget includes U2 ground 5mA, TLV3601 7mA and polymer leakage 415uA.
remain=.030-.005-.007-.000415
print('R9 %.3fmA minimum; V33 aux %.3fmA, module %.3fmA, remaining HOLD allocation %.3fmA'%(imin*1000,aux*1000,(load-aux)*1000,remain*1000))
bleed=vin/128.7
src=load+.03+bleed
print('J1 %.4fA static, incl R10 %.4fA %.4fW. HOLD reverse allowance separate.'%(src,bleed,bleed*vin))
pldo=(vin-vl)*load+vin*.005
pd=.24*.58+.068*.58**2
print('independent upper screens: U2 %.4fW limiting %.2fK/W; D2 forward formula %.4fW, reverse %.4fW; R9 %.4fW'%(pldo,85/pldo,pd,.03*vin,vo**2/554.4))
for theta in [43.4,85]:
    tj=40+theta*pldo
    imax=(85/theta-vin*.005)/(vin-vl)
    assert (tj<125)==(theta<85)
    print('theta %.1fK/W Tj %.2fC margin %+.2fC, current ceiling %.1fmA'%(theta,tj,125-tj,imax*1000))
cin=3*cap('C4')
cout=6*cap('C5')
assert cin>10 and cout>25 and .85*cout<25
print('ceramic in %.4fuF out %.4fuF; extra -15%% -> %.4f/%.4fuF'%(cin,cout,.85*cin,.85*cout))
# Independent adverse threshold. U6 may restart a compliant module.
trip=(2.5+.005+.010)*(1+261.261/999)+5e-6*261.261
head=vl-.05
def step(us,c=cout):
    return head-.5*(.02+us/c)
for t in (1,6,15):
    print('500mA deficit %dus -> %.4fV above floor %+.1fmV above high trip %+.1fmV'%(t,step(t),1000*(step(t)-3),1000*(step(t)-trip)))
assert step(1)>trip>step(6)>3>step(15)
n=ceil(.5*6/(head-trip-.5*.02)/cap('C5'))
assert step(6,n*cap('C5'))>trip>step(6,(n-1)*cap('C5'))
print('limit before trip %.3fus vs %.3fus to 3V. Require %d x 10uF at trial bias for 6us.'%(cout*((head-trip)/.5-.02),cout*((head-3)/.5-.02),n))
# Front capacitor and auxiliary bypass upper trial. C12 counted separately on REF.
ch=396+3*12.65+4*.1265
co=6*12.65+6*.1265
fixed=ch*vin+1.265*2.505+.1265*.8+.253*1.167+.00022*vin+.01265*vo
q=fixed+co*vo
for ms in (1,2,10):
    current=src+q/(1000*ms)
    print('coincident %dms %.4fA vs 2A screen %+.4fA'%(ms,current,2-current))
    assert (current>2)==(ms==1)
print('minimum common ramp for 2A %.3fms, 1A %.3fms; expanded %d-cap bank at 1ms %.3fA'%(q/(2-src)/1000,q/(1-src)/1000,n,src+(q+(n-6)*12.65*vo)/1000))
# Initial boost to controlled input. Even if U2 starts later, input ramp can exceed screen.
ssmin=.8*cap('C1')*1e6/9
ssmax=.8*.1265*1e6/4
assert src+ch*vin/1000>2
print('NR/SS estimated %.2f..%.2fms, Cout adds %.2fmA, input alone on 1ms %.3fA'%(ssmin/1000,ssmax/1000,1000*co*vo/ssmin,ch*vin/1000))
# Standalone discharge, then adversarial rapid collapse of HOLD. No internal reverse diode assumed.
tau=565.6*co/1000
print('isolated V33 R9 tau %.2fms to 0.3V %.2fms; 1ms residual %.3fV'%(tau,tau*log(vo/.3),vo*exp(-1/tau)))
assert vo*exp(-1/tau)>.3
# Alternative inlet (not fitted): TPS259470A, RILM 1.65k. Keep the same external ramp.
# Use 3.3nF -10%, scale by tabulated charge current as a sensitivity only.
assert (4.9-.03-3.733)/.58 < 5.1/2
print('fixed R min %.3fohm to limit to 2A, max %.3fohm even without D2'%(5.1/2,(4.9-.03-3.733)/.58))
for pf in (3300,1000):
    slew=3820/(pf*.9)
    peak=src+.00061+slew*ch/1000+co*vo/ssmin
    t=vin/slew
    pmax=vin*(peak-bleed)
    print('eFuse %dpF %.3fV/ms min rise trial %.3fms peak %.3fA vs 1.8A %+.3fA switch P0 %.2fW E %.2fmJ'%(pf,slew,t,peak,1.8-peak,pmax,.5*t*pmax))
    assert (peak<1.8)==(pf==3300)
# Need to bound integrated reverse charge (including transient) under abrupt short.
# A 0.15 V forward-loss trial is not an RON guarantee in linear ORing.
qmax=264*(.95*4.715-.03-.15-.61*.017-3.733)-.61*80
print('eFuse replacement reverse charge allowance %.1fuC; 20A for 1us vs 10us'%(qmax))
assert 20<qmax<200
# Necessary window for guaranteed no static crossing AND specified trigger overdrive.
# Optimistic lateness check: ignore Cmon and EN fall, co-locate monitor and module.
# Resistance in ohms, edge in ns, load duration in us. Do not infer that a
# crossing inevitably causes a reset, or that every comparator waits for 50mV.
def window(edge,us):
    deadline=3+1.3*9.2/edge
    normal=step(us) if us else head
    low=(deadline-2.435)/(.999*(2.435/1001-5e-6))
    high=(normal-2.515)/(1.001*(2.515/999+5e-6))
    # Independent nodal check at every integer resistance from 1 to 1000.
    good=[]
    for r in range(1,1001):
        a,b=r*.999,r*1.001
        decision=(deadline/a+5e-6)/(1/a+1/1001)
        quiet=(normal/b-5e-6)/(1/b+1/999)
        ok=decision<=2.435 and quiet>2.515
        assert ok==(low<=r<high)
        if ok: good.append(r)
    print('R11 %dns %dus low %.3f high %.3f span %+.3fohm integer choices %d'%(edge,us,low,high,high-low,len(good)))
    return high-low,good
assert 261 in window(1000,1)[1]
assert window(1000,6)[0]<0
assert window(100,0)[0]<0
assert window(100,6)[0]<0
# Alternative stimulus only. Keep M1 total rail current bounded by the same 550mA.
althigh=2.515*(1+243*1.001/999)+5e-6*243*1.001
altaux=aux+vo*(1/(1243*.999)-1/(1261*.999))
assert load-altaux>.5
for count in (8,9):
    quiet=step(6,count*cap('C5'))-althigh
    i=src+(q+(count-6)*12.65*vo)/1000
    print('Trial 243ohm %d caps quiet %+.3fmV, J1 at 1ms %.4fA, M1 %.3fmA'%(count,quiet*1000,i,(load-altaux)*1000))
    assert (quiet>0)==(count==9) and i>2
