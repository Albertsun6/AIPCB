"""R2 J2 trial. Bridge pin names, no hot plug. No IC model."""
from pathlib import Path
import math,sys
p=Path(__file__).resolve().parent
sys.path[:0]=[str(p),str(p.parent/'esp32c3-e3')]
from fast import solve
from budget import head,hi as vboard
lo,hi=3.135,3.465
rmin,rmax=2178,2222
err=.05
bit=1e6/115200
for up,dn in [(1.87,.84),(2.74,1.41)]:
    h=lo-.7-err-up
    l=dn-.6-err
    assert (min(h,l)>0)==(up<2)
    print('bridge TX to U7 VT+ %.2f VT- %.2f margins H/L %+.3f/%+.3fV'%(up,dn,h,l))
for up,dn in [(1.92,.89),(2.74,1.51)]:
    h=.8*head-5e-6*504-err-up
    l=dn-(.1*vboard+(5e-6+vboard/46530)*504+err)
    assert (min(h,l)>0)==(up<2)
    print('M1 TX to U3 H/L %+.3f/%+.3fV'%(h,l))
print('U3 to U6 H/L %+.3f/%+.3fV; U7 to M1 RX %+.3fV at 100uA'%(head-.1-err-2,.8-.1-err,.25*head-.1-err))
assert head-.1-err>2 and .25*head>.1+err
for r in (504,47470):
    slope=r*10e-12/(head-2)*1e9
    print('10pF U3 input release via %dohm %.2fns/V near 2V. U6 input now driven; its edge still unknown.'%(r,slope))
    assert (slope<10)==(r==504)
for i in (10e-6,250e-6):
    assert (.6-err-rmax*i>0)==(i<20e-6)
    print('U6 released leakage %.0fuA high margin %+.3fV'%(i*1e6,.6-err-rmax*i))
print('U6 low margin %.3fV. 0.55V point leaves %.3fV. Pull current ceiling %.3fmA.'%(.6-err-.4,.6-.55-err,1000*hi/rmin))
for c in (100,500):
    # high from zero: compare exact RC to independent transistor-open trial
    v=hi-rmax*1e-5
    delay=math.log(v/(.6-err-rmax*1e-5))*rmax*c*1e-6
    m=solve(f"""
Vio io 0 {hi}
Ra io rx {rmax}
Cl rx 0 {c}p ic=0
Il rx 0 10u
.tran 1n 8u uic
.meas tran m_edge when v(rx)={hi-.6+err} rise=1""")
    assert abs(m['m_edge']*1e6-delay)<.001 and (delay<bit/10)==(c==100)
    print('line %dpF rise %.3fus vs %.3fus, slack %+.3fus'%(c,delay,bit/10,bit/10-delay))
# Board power on only. If bridge vanishes with pins high-Z, VIO and TX decay through bias.
for c in (100,500):
    t=33330*c*1e-6*math.log((hi-.16665)/(.84-.16665))
    print('unplugged VIO %dpF under .84V after %.3fus for +5uA'%(c,t))
    assert (t<bit)==(c==100)
# U7 function table. Floating BR_TX with VIO attached can report a break.
for vio,tx in [(1,1),(1,0),(0,1),(0,0)]:
    out=tx if vio else 1
    assert out==int(bool(tx or not vio))
    print('logic VIO TX -> RX',vio,tx,out)
# Active low, pulldowns, three lines charging, plus explicit 2mA reserve.
for us in (100,.05):
    for c in (100,500):
        peak=hi*(2/32670+1/rmin)*1000+3*c*.001*hi/us+2
        print('J2 %gus %dpF/line load %.3fmA slack %+.3fmA'%(us,c,peak,20-peak))
        assert (peak<20)==(us==100)
# Board absent, bridge present. Exact-zero Ioff cannot close the floating solution.
print('conditional 30uA to off V33 with R9 only %.2fmV; 3x5uA board-to-cable upper trial %.2fuA'%(30e-3*565.6,15))
# Partial-power adversary. One possible path from R17 to V33, not a vendor model.
for vf in (.3,head):
    m=solve(f"""
Vio io 0 {hi}
Voff rail 0 {vf}
Ra io rx {rmin}
Btest rx rail I=max((V(rx)-V(rail)-.6)/1,0)
.tran .1u 1u
.meas tran m_in max I(Voff)""")
    i=m['m_in']*1000
    print('hypothetical 0.6V + 1ohm clamp, rail %.3fV injection %.4fmA'%(vf,i))
    assert (i>1)==(vf<1)
# Same connector skew as E2. CP TX could source a hypothetical internal path
# during partial power; held ideal 0.3V stress is distinct from a floating rail.
for mode in ('fall','rise'):
    for lag in (-20,0,20):
        def edge(a):
            x,y=(hi,0) if mode=='fall' else (0,hi)
            return f'PWL(0 {x} {a}u {x} {100+a}u {y})'
        m=solve(f"""
Vio io 0 {edge(30)}
Vtx tx 0 {edge(30+lag)}
R15 io 0 32670
R16 tx 0 32670
Bskew gap 0 V=abs(V(tx)-V(io))
Voff off 0 .3
Bclamp tx off I=max((V(tx)-V(off)-.6)/1000,0)
.tran .05u 160u
.meas tran m_diff max V(gap)
.meas tran m_tx max V(tx)
.meas tran m_charge integ I(Voff) from=30u to=130u""")
        assert abs(m['m_diff']-abs(lag)*hi/100)<.0001 and m['m_tx']<5.5
        print('%s %+dus peak mismatch %.3fV, U7 pin %.3fV, assumed 1k clamp in 100us %.2fnC'%(mode,lag,m['m_diff'],m['m_tx'],1e9*m['m_charge']))
# Collapse together vs either side first. Number of 1us samples with power partly present
# and at least one cable pin high enough to challenge a hypothetical clamp.
for shift in (-120,-20,0,20,120):
    samples=[(vboard*max(0,min(1,1-t/100)),hi*max(0,min(1,1-(t-shift)/100))) for t in range(-150,251)]
    a=sum(0<b<3 and u>b+.6 for b,u in samples)
    b=sum(0<u<lo and v>u+.6 for v,u in samples)
    print('bridge offset %+dus board/bridge exposed sample counts %d/%d (potential differences only)'%(shift,a,b))
    assert (a>0)==(shift>0) and (b>0)==(shift<0)
# Additional independent-review challenges. Separate bridge VIO current vs push-pull TX drive.
assert 2*.03>err
print('two 30mV returns exhaust 50mV budget by 10mV')
for pf in (100,500):
    txlimit=4.75-hi/32670*1000-.005
    print('bridge TX rise at %.2fmA net and %dpF needs >=%.2fns (charge only)'%(txlimit,pf,pf*hi/txlimit))
# A model that reaches zero leakage at zero VDD yet injects during a slow fall.
m=solve(f"""
Vio io 0 {hi}
V33 rail 0 PWL(0 3.3 100u 0 120u 0)
R17 io rx 2178
Btest rx rail I=min(1,max(0,V(rail)/.3))*max(0,V(rx)-V(rail)-.6)/10
.tran 10n 120u
.meas tran m_peak MAX I(V33)
.meas tran m_end FIND I(V33) AT=115u
.meas tran m_q INTEG I(V33) FROM=0 TO=120u""")
print('zero-at-zero adversary %.3fmA peak, %.3fnC, tail %.3fuA'%(m['m_peak']*1000,m['m_q']*1e9,m['m_end']*1e6))
assert abs(m['m_end'])<1e-9 and m['m_peak']>.001
# Independent review: what if a partially supplied drain behaves like a diode?
for resistance in (560,565.6):
    i=(hi-.6)/(rmin+resistance)
    assert i*resistance>.5
    print('partial-power 0.6V clamp, floating rail and R9 %g: %.3fmA -> %.3fV'%(resistance,i*1e3,i*resistance))
