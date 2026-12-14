"""Input interruption, release and restart sensitivities. No vendor transient macro."""
import math, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fast import solve

# Inputs in V, A, uF, us. After overdrive discard all feed. Reverse current included.
floor=3.333+.400
od=.95*(4.75-.007*5)
def reserve(start,cap=264,esr=.017,current=.61):
    q=cap*(start-current*esr-floor)
    t=q/current
    r=solve(f"""
Ch cell 0 {cap}u ic={start}
Res cell hold {esr}
Iload hold 0 {current}
.tran .02u {t+3}u uic
.meas tran m_floor when v(hold)={floor} fall=1""")
    assert abs(t-r['m_floor']*1e6)<.002
    print('start %.5fV C %.1fuF ESR %.3fohm I %.3fA floor %.3fus spare after 80us %+.3fuC'%(start,cap,esr,current,t,q-80*current))
    return t
fast=reserve(4.9-.48)
slow=reserve(od-.48)
assert fast>slow>80 and fast<1000
assert reserve(od-.48,180)<80 and reserve(od-.48,264,.09,.8)<80
assert reserve(od-.48,47)<30
print('C needed for 80us %.2fuF, for 1ms %.1fuF. At 25uF V33 forced 1us edge needs %.1fA net.'%(
    .61*80/(od-.48-.61*.017-floor),.61*1000/(4.42-.61*.017-floor),25*1.3))
# Two loss modes. Raw is driven low or disconnected. For open, envelope with
# reverse injection and no forward load bounds raw decay time from above.
for c in (.1,1,10,100):
    r=131.3
    v=.03*r
    t=r*c*math.log((5.1-v)/(od-v))
    m=solve(f"""
Craw raw 0 {c}u ic=5.1
Irev 0 raw .030
R10 raw 0 {r}
.tran {t/1000}u {t+10}u uic
.meas tran m_cross when v(raw)={od} fall=1""")
    assert abs(m['m_cross']*1e6/t-1)<.0001
    print('open cable %.1fuF OD by %.2fus, no-feed margin %+.2fus (tracking feed excluded)'%(c,t,fast-t-80))
assert .035*131.3>od and .030*131.3<od
print('35mA -> %.3fV: open-cable OD no longer follows from R10 alone'%(.035*131.3))
# A full input removal plus two returns with limited recharge. Keep positive headroom
# model only up to first Vhold=floor, no extrapolation into dropout.
for charge in (.2,1.3):
    v=4.42
    minima=[]
    for n in range(8):
        v-=.61*100/264
        minima.append(v-.61*.017)
        if minima[-1]<floor: break
        v=min(4.42,v+charge*50/264)
    print('100us off / 50us on, %.1fA net refill: minima V'%charge,' '.join('%.3f'%x for x in minima))
    assert (min(minima)>floor)==(charge>1)
# 5% OD trial at 10pF. Delay is a sensitivity at the new load.
# Independent full EN event. No CT extrapolation during long unpowered time.
ct_lo=2*74.94
ct_hi=2*126.5
tmin=2.7427*ct_lo+.3
tmax=3.4636*ct_hi+.7
start=(2.495-.010)*(1+260.739/1001)-5e-6*260.739
last=(2.505+.010)*(1+261.261/999)+5e-6*261.261
assert 3<start<last<3.217
print('trip %.5f..%.5fV; headroom at low line %.2fmV, CT zero-start %.3f..%.3fms'%(start,last,(3.217-last)*1000,tmin,tmax))
assert 4.785*1.008<4.9 and 5.1<(5.25-.035)*.992
def ramp(ms,v,trip,delay,pause=0):
    # J1 already in window; allow countdown as early as the monitor threshold.
    a=ms*3.19/v
    b=ms+pause
    off=ms*trip/v+delay
    assert trip<3.19
    mid=f'{a}m 3.19 {a+pause}m 3.19' if pause else ''
    m=solve(f'''
Vrail rail 0 PWL(0 0 {mid} {b}m {v})
R3 rail en 4700
Cload en 0 10p
Smon en 0 reset 0 od
.model od SW(Ron=700 Roff=1e12 Vt=.5 Vh=0)
Vreset reset 0 PWL(0 1 {off}m 1 {off+1e-6}m 0)
Btest a 0 V=v(en)-0.25*v(rail)
Bhigh h 0 V=v(en)-0.75*v(rail)
.tran 5u {max(b,off)+2}m
.meas tran m_leave TRIG v(reset) VAL=.5 FALL=1 TARG v(a) VAL=0 RISE=1 TD=1m
.meas tran m_high TRIG v(reset) VAL=.5 FALL=1 TARG v(h) VAL=0 RISE=1 TD=1m''')
    assert 0<m['m_leave']<m['m_high']<1e-6
    margin=off+1000*m['m_leave']-b-.05
    print('rise %gms %.4fV plateau %gms CT delay %.4fms settle margin %+.4fms'%(ms,v,pause,delay,margin))
    return margin
for ms in (30,300,1000,2100):
    assert ramp(ms,3.3,start,tmin)>0
assert ramp(1000,3.3497,start,tmin,200)>0
assert ramp(1000,3.3497,start,tmin,600)<0
assert ramp(1000,3.2003,last,tmax)>0
# Damaging restart: 1.10V residual on CT and missed re-discharge.
assert ramp(300,3.333,start,.3+(1.133-1.1)*ct_lo/.413)<0
# Full 1ms dip. Conditional handoff from the measured fast drain to timer at
# 500ns MR delay trial. 2us to assert slow path after dip onset for this example.
m=solve(f"""
V3 rail 0 PWL(0 3.3 10u 3.3 11u 2 1010u 2 1011u 3.3)
R3 rail en 4700
Cen en 0 10p
.model od SW(Ron=50 Roff=1e12 Vt=.5 Vh=0)
.model tm SW(Ron=700 Roff=1e12 Vt=.5 Vh=0)
Vf f 0 PWL(0 0 10.19u 0 10.191u 1 1011u 1 1011.001u 0)
Vt t 0 PWL(0 0 12u 0 12.001u 1 {1.011+tmin}m 1 {1.011001+tmin}m 0)
Sf en 0 f 0 od
St en 0 t 0 tm
Btest a 0 V=v(en)-0.25*v(rail)
.tran 2u {2+tmin}m
.meas tran m_max max v(a) from=10.231u to={1.01+tmin}m
.meas tran m_low when v(a)=0 fall=1
.meas tran m_leave when v(a)=0 rise=1
.meas tran m_high when v(en)=2.475 rise=1
.meas tran m_slew trig v(a) val=0 rise=1 targ v(en) val=2.475 rise=1""")
width=m['m_leave']-m['m_low']
assert m['m_max']<0 and width>50e-6 and m['m_slew']>0 and m['m_leave']>.001011+50e-6
print('conditional handoff: EN peak relative to V33/4 %.3fV, duration %.3fms, high %.3fms'%(m['m_max'],width*1000,m['m_high']*1000))
# Direct manual recovery on stable supply, no pending timer.
key=solve("""
V3 rail 0 3.3
R3 rail en 4653
Cen en 0 100p
R4 en key 101
Skey key 0 press 0 sw
.model sw SW(Ron=.1 Roff=1e12 Vt=.5 Vh=0)
Vkey press 0 PWL(0 0 1m 0 1.000001m 1 51m 1 51.000001m 0)
.tran 1u 52m
.meas tran m_low when v(en)=.825 fall=1
.meas tran m_leave when v(en)=.825 rise=1
.meas tran m_high when v(en)=2.475 rise=1""")
low=1e3*(key['m_leave']-key['m_low'])
hold=151-1e3*key['m_high']-3
assert low>.05 and hold>96 and 100-tmax-3<0
print('powered direct RESET %.4fms and BOOT margin %.4fms, concurrent timer margin %.2fms'%(low,hold,100-tmax-3))
