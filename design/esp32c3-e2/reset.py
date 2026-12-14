"""Compare the E1 and E2 reset hypotheses on identical ramps. No vendor SPICE model."""
import os, subprocess, re, tempfile
from pathlib import Path
if not __debug__: raise SystemExit('Assertions required')

def solve(deck):
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'trial.cir'
        p.write_text('E2 EN sensitivity\n.model od SW(Ron=700 Roff=1e12 Vt=.5 Vh=0)\n'+deck+'\n.end\n')
        r=subprocess.run([os.getenv('NGSPICE','ngspice'),'-n','-b',p.name],cwd=d,text=True,capture_output=True,check=True)
        assert not re.search('error|failed|aborted',r.stdout+r.stderr,re.I)
        return {k:float(v) for k,v in re.findall(r'^(m_\w+)\s*=\s*([-+0-9.e]+)',r.stdout,re.M)}

first=(3.135-.007*3.3)*1.003
late=(3.135+.007*3.3)*1.008
def ramp(ms,volts,trip,delay):
    release=ms*trip/volts+delay
    stop=max(ms,release)+2
    m=solve(f'''
Vrail rail 0 PWL(0 0 {ms}m {volts} {stop}m {volts})
R3 rail en 10k
Cload en 0 10p
Smon en 0 reset 0 od
Vreset reset 0 PWL(0 1 {release}m 1 {release+1e-6}m 0)
Btest a 0 V=v(en)-0.25*v(rail)
.tran 5u {stop}m
.meas tran m_leave TRIG v(reset) VAL=.5 FALL=1 TARG v(a) VAL=0 RISE=1 TD=1m
.meas tran m_high TRIG v(reset) VAL=.5 FALL=1 TARG v(en) VAL={.75*volts} RISE=1''')
    t=release+0.5e-6+m['m_leave']*1000
    assert 0<m['m_leave']<2e-6 and m['m_high']>=m['m_leave']
    margin=t-ms-.05
    print(f'ramp {ms}ms rail {volts}V delay {delay}ms leaves low {t:.3f}ms margin {margin:.3f}ms')
    return margin

def dip(delay):
    # E1 fast collapse, times in us. 30 us is a stress assumption, not a universal maximum.
    on=10+(3.3-3.1119)/1.3+30
    off=1010+(first-2)/1.3+1000*delay
    m=solve(f'''
Vrail rail 0 PWL(0 3.3 10u 3.3 11u 2 1010u 2 1011u 3.3)
R3 rail en 10k
Cload en 0 10p
Smon en 0 reset 0 od
Vreset reset 0 PWL(0 0 {on}u 0 {on+.001}u 1 {off}u 1 {off+.001}u 0)
Btest a 0 V=v(en)-0.25*v(rail)
.tran 2u {off+10}u
.meas tran m_low WHEN v(a)=0 FALL=1
.meas tran m_leave WHEN v(a)=0 RISE=1''')
    deficit=m['m_low']*1e6-10-.3/1.3
    width=1e6*(m['m_leave']-m['m_low'])
    print(f'dip 1us to 2V delay {delay}ms before low {deficit:.3f}us low {width:.1f}us')
    assert 29<deficit<31 and width>50
    return deficit

if __name__=='__main__':
    import sys
    delay=int(sys.argv[1])
    assert delay in [7,140]
    samples=[ramp(t,3.3,first,delay) for t in (30,300,1000)]
    dip(delay)
    assert min(samples)>0, 'premature release on slow supply'
    worst=ramp(1000,3.3497,first,delay)
    assert 71<worst<73
    latest=ramp(1000,3.2003,late,260)
    assert latest>250
    print('linear ramp limit at 3.3497V %.3fms'%((delay-.05)/(1-first/3.3497)))
    assert ramp(2100,3.3497,first,delay)<0
    # Early release after a plateau just above the worst-case release threshold.
    assert 200>delay
    print('REJECT 200ms plateau at 3.19V before final ramp, 140ms setting can expire during plateau')
    m=solve("""
Vrail rail 0 3.3
R3 rail en 10k
Cload en 0 10p
R4 en key 101
Skey key 0 press 0 button
.model button SW(Ron=.1 Roff=1e12 Vt=.5 Vh=0)
Vkey press 0 PWL(0 0 1m 0 1.000001m 1 51m 1 51.000001m 0)
.tran 1u 52m
.meas tran m_low WHEN v(en)=.825 FALL=1
.meas tran m_leave WHEN v(en)=.825 RISE=1
.meas tran m_high WHEN v(en)=2.475 RISE=1""")
    low=1e3*(m['m_leave']-m['m_low'])
    hold=151-1e3*m['m_high']-3
    assert low>.05 and hold>96 and 100-140-3<0
    print(f'Powered direct key low {low:.4f}ms hold margin {hold:.4f}ms. MR or concurrent cold reset can miss 100ms hold.')
