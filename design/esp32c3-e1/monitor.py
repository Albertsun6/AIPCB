"""E1 only. Drive an EN equivalent circuit from explicit timing hypotheses."""
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile

if not __debug__:
    raise SystemExit('Assertions required')
vmin, vmax = 3.2003, 3.3497
# Widen to cover 0.7% of nominal OR of the trip point.
uv_lo, uv_hi = 3.135-.007*3.3, 3.135+.007*3.3
ov_lo = 3.465*(1-.007)
first, last = uv_lo*1.003, uv_hi*1.008
assert 3 < uv_lo < first < last < vmin < vmax < ov_lo*.992
print('TPS3703A5330 widened UV %.5f..%.5fV release %.5f..%.5fV, headroom %.2fmV; OV >=%.5fV return >=%.5fV' %
      (uv_lo,uv_hi,first,last,(vmin-last)*1000,ov_lo,ov_lo*.992))
assert vmin-.020<last and uv_lo*.003<.010 and 3.1*1.015+.225>vmin
print('REJECT guaranteed release with 20mV extra path loss; 10mV ripple exceeds minimum hysteresis. TPS3840 3.1V worst release %.4fV.'%(3.1*1.015+.225))
for r in (10000,5360,4700):
    minimum = lambda v: 1000*(v-.25)/(1.01*r)
    print('R=%d min low-state trial mA @3.2003/2/1.7V %.4f %.4f %.4f; max @1.7V %.4f' %
          (r,minimum(vmin),minimum(2),minimum(1.7),1700/(.99*r)))
    assert (minimum(vmin)>.3)==(r!=10000)
    assert (minimum(1.7)>.3)==(r==4700)
    assert 1700/(.99*r)<.4
assert (1-.25)/4700>15e-6 and (1-.25)/10000>15e-6
assert 140+3>100 and 13+3<100
assert .25<.25*1.7 and 3.35/(4700*.99)<.001
print('REJECT 10k as proof of 0.3mA minimum. 4.7k trial improves load; timing no longer at TI test point. REJECT 140ms option with 100ms BOOT hold.')
# 3.0V cannot guarantee 5% overdrive. The widened high corner just crosses 5%.
assert 1-3/uv_lo < .05 < 1-3/uv_hi and 1-2/uv_lo > .05
limit = (uv_lo-3)/.030
assert 1.3/.001>limit and 1.3/.1>limit
print('At 3V overdrive %.2f..%.2f%%; at 2V %.2f..%.2f%%. Reference-only slew to catch 3V in 30us %.3fV/ms.' %
      (100*(1-3/uv_lo),100*(1-3/uv_hi),100*(1-2/uv_lo),100*(1-2/uv_hi),limit))
print('UNKNOWN 3V detection, pulse <=30us, 2V actual delay, startup bound and low-VDD clamp.')
# Times in ms. Use ideal RESET asserted before startup; tSD not guaranteed.
def run(name, circuit):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder)/'e1.cir'
        path.write_text('E1 '+name+'\n.model od SW(Ron=700 Roff=1e12 Vt=0.5 Vh=0)\n'+circuit+'\n.end\n')
        result = subprocess.run([os.environ.get('NGSPICE','ngspice'),'-n','-b',path.name],
                                cwd=folder,capture_output=True,text=True,check=True)
        log = result.stdout+result.stderr
        assert not re.search('error|failed|aborted',log,re.I),log[-500:]
        return {k:float(v) for k,v in re.findall(r'^(e1_\w+)\s*=\s*([-+0-9.e]+)',log,re.M)}
for ramp,trip,delay in [(30,first,7),(30,last,13),(300,first,7),(1000,first,7)]:
    release = ramp*trip/3.3+delay
    stop = max(ramp,release)+2
    m=run('cold',f"""
Vrail rail 0 PWL(0 0 {ramp}m 3.3 {stop}m 3.3)
R3 rail en 10k
Cload en 0 10p
Smon en 0 reset 0 od
Vreset reset 0 PWL(0 1 {release}m 1 {release+1e-6}m 0)
Btest a 0 V=v(en)-0.25*v(rail)
.tran 5u {stop}m
.meas tran e1_leave WHEN v(a)=0 RISE=1 TD=1m
.meas tran e1_high WHEN v(en)=2.475 RISE=1""")
    t = 1000*m['e1_leave']
    assert abs(t-release)<.002 and m['e1_high']>=m['e1_leave']
    assert (t>=ramp+.05)==(ramp==30)
    print('ngspice ramp %dms tD %dms EN leaves low %.3fms high(2.475V) %.3fms margin %.3fms' %
          (ramp,delay,t,1000*m['e1_high'],t-ramp-.05))
print('Earliest-release crossing to full settling must be <=6.95ms; linear 3.3V limit %.2fms.'%(6.95/(1-first/3.3)))
# Rebase the 80 ms event of R1 to 10 us; settled steady state at t=0.
for edge,cap in [(1,10),(.1,10),(1,100)]:
    fall = 10+edge*(3.3-uv_lo)/1.3
    recover = 1010+edge*(first-2)/1.3
    on,off = fall+30,recover+7000
    m=run('dip',f"""
Vrail rail 0 PWL(0 3.3 10u 3.3 {10+edge}u 2 1010u 2 {1010+edge}u 3.3)
R3 rail en 10k
Cload en 0 {cap}p
Smon en 0 reset 0 od
Vreset reset 0 PWL(0 0 {on}u 0 {on+.001}u 1 {off}u 1 {off+.001}u 0)
Bdelta d 0 V=v(en)-v(rail)
.tran 20n 8100u
.meas tran e1_lag MAX v(d) FROM=10u TO=20u
.meas tran e1_low WHEN v(en)=0.5 FALL=1
.meas tran e1_leave WHEN v(en)=0.825 RISE=1 TD=1012u
.meas tran e1_dip MAX v(en) FROM=45u TO=1000u""")
    tau = .01*cap # microseconds
    lag = 1.3*tau/edge*(1-math.exp(-edge/tau))
    assert abs(m['e1_lag']-lag)<.005 and (lag>.3)==(edge<1 or cap>10)
    tlo,tup = 1e6*m['e1_low'],1e6*m['e1_leave']
    assert on<=tlo<on+1 and tup>1010+edge+50 and tup-tlo>50 and m['e1_dip']<.5
    print('ngspice 1ms dip edge %.1fus C %dpF peak EN-rail %.4fV; below-3V before low %.3fus; low >=%.2fus; post-ramp %.2fus' %
          (edge,cap,m['e1_lag'],tlo-10-edge*.3/1.3,tup-tlo,tup-1010-edge))
m=run('manual',"""
Vrail rail 0 3.3
R3 rail en 10k
Cload en 0 10p
R4 en key 101
Skey key 0 press 0 button
.model button SW(Ron=0.1 Roff=1e12 Vt=0.5 Vh=0)
Vkey press 0 PWL(0 0 1m 0 1.000001m 1 51m 1 51.000001m 0)
.tran 1u 52m
.meas tran e1_low WHEN v(en)=0.825 FALL=1
.meas tran e1_leave WHEN v(en)=0.825 RISE=1
.meas tran e1_high WHEN v(en)=2.475 RISE=1""")
width = (m['e1_leave']-m['e1_low'])*1000
hold = 100-3-(1000*m['e1_high']-51)
assert width>.05 and hold>96.9
print('ngspice SW1 stable 50ms: low %.3fms, SW2 hold margin %.3fms. UNKNOWN bounce.'%(width,hold))
print('NO RELEASE. Timed switch model only; supervisor, LDO and ESP internals not simulated.')
