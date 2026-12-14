"""Executable hypotheses. No switching IC macromodel or physical prediction."""
from pathlib import Path
import math,sys
p=Path(__file__).resolve().parent
sys.path[:0]=[str(p),str(p.parent/'esp32c3-e2')]
from budget import floor,ctmin,ctmax,co,ch,hi,rbleed
from reset import solve,dip
# Use same E2 Ron=700 ohm, C=10p, input threshold and waveform. Assert failure itself.
old=dip(7)
assert abs(old-29.925)<.002
for edge in (1,.1):
    for threshold in (3.1119,3.1119*.95):
        detect=10+edge*(3.3-threshold)/1.3+30
        m=solve(f"""
Vrail rail 0 PWL(0 3.3 10u 3.3 {10+edge}u 2 1010u 2 1011u 3.3)
R3 rail en 10k
Cload en 0 10p
Smon en 0 reset 0 od
Vreset reset 0 PWL(0 0 {detect}u 0 {detect+.001}u 1)
Btest a 0 V=v(en)-0.25*v(rail)
.tran .01u 50u
.meas tran m_low WHEN v(a)=0 FALL=1
.meas tran m_limit WHEN v(rail)=3 FALL=1""")
        lag=(m['m_low']-m['m_limit'])*1e6
        assert lag>29
        if edge==1 and threshold==3.1119: assert abs(lag-old)<.002
        print('REJECT V33 to 2V in %gus at %.5fV lag %.4fus'%(edge,threshold,lag))
# Same tracking rail threshold. Plateau at 3.19 V. Input is already valid.
def ramp(ms,plateau=0,res=0):
    target=hi
    t=ms*3.19/target
    delay=ctmin if res==0 else .3+(1.133-res)*149.88/.413
    off=ms*3.1119*1.003/target+delay
    last=ms+plateau
    pause=f'{t}m 3.19 {t+plateau}m 3.19' if plateau else ''
    m=solve(f"""
Vrail rail 0 PWL(0 0 {pause} {last}m {target})
Vrst rst 0 PWL(0 1 {off}m 1 {off+1e-6}m 0)
R3 rail en 10k
Cload en 0 10p
Smon en 0 rst 0 od
Btest a 0 V=v(en)-.25*v(rail)
.tran 20u {max(off,last)+2}m
.meas tran m_leave WHEN v(a)=0 RISE=1 TD=1m""")
    margin=m['m_leave']*1000-last-.05
    print('ramp %gms, plateau %gms, CT init %.2fV, EN-rail-50us %+.4fms'%(ms,plateau,res,margin))
    return margin
for ms in (1,30,300,1000,2100):assert ramp(ms)>0
assert ramp(1000,200)>0>ramp(1000,600)
assert ramp(300,0,1.10)<0
# Sensitivity to reverse current during loss, charge impulse after the edge.
# Earliest feasible HOLD after allowing slow pre-sag to the overdrive point.
def reserve(start,cap,esr,amp,reverse):
    # Remove impulse before starting the service interval. ESR drop during
    # the impulse is checked separately. µC/µF = V.
    v0=start-reverse/cap
    expect=cap*(v0-amp*esr-floor)/amp
    if expect<=0:
        print('REJECT no stored margin after %.1fuC at %.3fV'% (reverse,start))
        return expect
    a=solve(f"""
Ch cell 0 {cap}u ic={v0}
Res cell hold {esr}
Iload hold 0 {amp}
.tran .02u {expect+2}u uic
.meas tran m_floor when v(hold)={floor} fall=1""")
    us=1e6*a['m_floor']
    assert abs(us-expect)<.01
    print('HOLD %.5fV %.1fuF %.3fohm %.2fA %.1fuC time %.3fus spare after 30+50 %+.3fus'%(start,cap,esr,amp,reverse,us,us-80))
    return us
slow=4.715*.95-.03-.15
assert reserve(slow,376,.008,.61,20)>80
assert reserve(slow,376,.008,.61,200)<80
assert reserve(slow,160,.05,.8,20)<80
for duration in (1,10):
    peak=20
    v=slow-peak*duration/376-.008*(.61+peak)
    print('reverse 20A %gus end HOLD %.4fV, headroom %+.4fV'%(duration,v,v-floor))
    assert (v>floor)==(duration==1)
# Coupled raw input and storage: forced 1us collapse or unplug, zero forward current,
# constant reverse split, no switch recovery. V33 considered valid only until HOLD floor.
def cut(cable,reverse):
    forced=cable==0
    source='Vcut raw 0 PWL(0 4.9 1u 0)' if forced else f'C3 raw 0 {cable}u ic=4.9'
    stop=1000 if reverse>.03 else 5000
    m=solve(f"""
{source}
Rinput raw 0 {rbleed}
Ireverse hold raw {reverse}
Ch cell 0 376u ic={4.9-.03-.15-20/376}
Rser cell hold .008
Iload hold 0 .58
Btrip detect 0 V=(v(raw)<4.47925)?1:0
Tpd detect 0 sink 0 Z0=50 TD=30u
Rt sink 0 50
Vout regulated 0 3.3
R3 regulated en 10k
Cen en 0 10p ic=3.3
Smon en 0 sink 0 od
.tran .1u {stop}u 0 .1u uic
.meas tran m_floor WHEN v(hold)={floor} FALL=1
.meas tran m_raw WHEN v(raw)=4.47925 FALL=1
.meas tran m_en WHEN v(en)=.825 FALL=1""")
    t,low,en=[1e6*m[k] for k in ('m_floor','m_raw','m_en')]
    assert abs(en-low-30)<.3
    slack=t-en-50
    print('input C %guF reverse %.0fmA OD %.2fus EN %.2fus floor %.2fus 50us spare %+.2fus'%(cable,1000*reverse,low,en,t,slack))
    return slack
assert cut(0,.03)>0 and cut(12.65,0)>0 and cut(12.65,.03)<0
assert cut(100,0)<0
assert .035*rbleed>4.47925
print('35mA sustained reverse gives raw asymptote %.4fV, OD not assured'%(.035*rbleed))
# Restart adversary. Repeated losses, best-case immediate net refill after each off.
for refill in (.2,1.3):
    v=4.72
    for cycle in range(1,9):
        v-=(.61*100+20)/376
        if v-.61*.008<floor:break
        v=min(4.72,v+refill*50/376)
    print('100us off / 50us refill %.2fA cycle %d Vmin(last) %.4fV'%(refill,cycle,v-.61*.008-(refill*50/376 if cycle==8 and v-.61*.008>=floor else 0)))
    assert (cycle==8)==(refill>1)
for dead in (50,800,110000):
    v=4.72-20/376-.61*(1+dead)/376-.61*.008
    print('1us off + %dus assumed no refill: %s'%(dead,'above floor' if v>floor else 'REJECT drops below regulation floor'))
    assert (v>floor)==(dead==50)
# Manual push independent of timer, stable V33. Send BOOT low first.
m=solve("""
Vrail v 0 3.3
R3 v en 10k
Cen en 0 10p
R4 en key 100
.model contact SW(Ron=1 Roff=1e12 Vt=.5 Vh=0)
Skey key 0 gate 0 contact
Vkey gate 0 PWL(0 0 1m 0 1.000001m 1 51m 1 51.000001m 0)
.tran 5u 52m
.meas tran m_low WHEN v(en)=.825 FALL=1
.meas tran m_leave WHEN v(en)=.825 RISE=1
.meas tran m_high WHEN v(en)=2.475 RISE=1""")
width=1000*(m['m_leave']-m['m_low'])
assert width>.05 and 100-3>0>100-3-ctmax
print('SW1 %.6fms, BOOT 100ms hold slack 97ms stable, %+.3fms if timer restarts'%(width,97-ctmax))
print('Independent CT/bridge/EN prebias, reverse diode and actual switch operation unproven.')
# Independent capacitor-current cross-check. No assertion that the LDO can
# simultaneously regulate during a ramp. Deliberately align the demands.
for pf,us in [(3300,500),(4700,500),(4700,250)]:
    rate=3820/(pf*.9)
    ramp_us=5.1*1000/rate
    m=solve(f"""
Vh h 0 PWL(0 0 {ramp_us}u 5.1)
Ch h 0 {ch}u
Vo o 0 PWL(0 0 3m 0 {3000+us}u {hi})
Co o 0 {co}u
Bsum sum 0 V=.58-I(Vh)-I(Vo)
.tran 1u 6m
.meas tran m_charge FIND v(sum) AT=3100u""")
    peak=m['m_charge']
    assert abs(peak-(.58+ch*rate/1000+co*hi/us))<.00001
    assert (peak<1.8)==(pf==4700 and us==500)
    print('coincident capacitor stress %gpF %gus peak %.4fA'%(pf,us,peak))
# Abnormal rapid HOLD discharge, LDO body diode omitted to expose forbidden demand.
delta=hi*math.exp(-1000/(565.6*co))-2
assert delta>.3
print('forced HOLD=2V at 1ms, isolated R9 V33-minus-HOLD %.3fV vs .3V. Protection required if feasible.'%delta)
