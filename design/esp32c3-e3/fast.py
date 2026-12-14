"""Conditional EN responses. Time in ns. External supply at the module is forced."""
from pathlib import Path
import os, re, subprocess, tempfile
if not __debug__:raise SystemExit('Assertions required')
def solve(deck):
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'candidate.cir'
        p.write_text('E3 sensitivity\n'+deck+'\n.end\n')
        p1=subprocess.run([os.getenv('NGSPICE','ngspice'),'-n','-b',p.name],cwd=tmp,capture_output=True,text=True)
        log=p1.stdout+p1.stderr
        assert not p1.returncode and not re.search('error|failed|aborted',log,re.I),log[-850:]
        return {k:float(v) for k,v in re.findall(r'^(m_\w+)\s*=\s*([-+0-9.e]+)',log,re.M)}

def forced(edge,low,width,cap=10,det=4.5,stretch=True,remote=0,r11=261):
    # Lowest trip corner. Extra 50mV at comparator input before timing begins.
    # Delay lines have matched terminations. Analog comparator is a hard decision.
    t0=100
    fall=t0+edge
    rise=fall+width
    end=rise+edge+8000
    v3=t0+edge*.3/(3.3-low)
    long=width>10000
    # For the 1ms case solve the first 2us at full resolution. Slow timer checked separately.
    if long:end=fall+2200
    deck=f"""
Vrail rail 0 PWL(0 3.3 {t0}n 3.3 {fall}n {low} {rise}n {low} {rise+edge}n 3.3)
Vaux aux 0 5.1
Vsense pick rail {remote}
Rhi pick mon {r11*.999:.6f}
Rlo mon 0 1001
Ibias 0 mon 5u
Cin mon 0 5p
Btrip trip 0 V=(V(mon)<2.435) ? 1 : 0
Tcmp trip 0 fast 0 Z0=50 TD={det+4.7}n
Rterm fast 0 50
.model drain SW(Ron=50 Roff=1e12 Vt=.5 Vh=.01)
Rup rail en 4700
Cen en 0 {cap}p
Sfast en 0 fast 0 drain
Blow level 0 V=V(en)-0.25*V(rail)
Bdelta delta 0 V=V(en)-V(rail)
.meas tran m_low WHEN V(level)=0 FALL=1
.meas tran m_lag MAX V(delta)
.meas tran m_on WHEN V(fast)=0.5 RISE=1
.tran .2n {end}n 0 .2n"""
    if stretch:
        # A second open drain discharges 220pF through 680 ohm. Schmitt buffer drives MR
        # and an extra hold drain. 0.89 / 1.48 V are sensitivity points, not full-range specs.
        deck+="""
Rcharge aux memo 32670
Cmem memo 0 220p
Bleak 0 memo I=min(10u,max(0,(5.1-V(memo))*1m))
Rlim memo q 686.8
Ssave q 0 fast 0 drain
Vone one 0 1
Sgate one invert memo 0 hyst
.model hyst SW(Ron=1 Roff=1e12 Vt=1.185 Vh=0.295)
Rout invert 0 10k
Bhold held 0 V=(V(invert)<0.5) ? 1 : 0
Tlogic held 0 hold 0 Z0=50 TD=11.2n
Rload hold 0 50
Skeep en 0 hold 0 drain
.meas tran m_keep WHEN V(hold)=0.5 RISE=1"""
    if not long:
        deck+="""
.meas tran m_off WHEN V(fast)=0.5 FALL=1"""
        if stretch:
            deck+="""
.meas tran m_end WHEN V(hold)=0.5 FALL=1
.meas tran m_last WHEN V(level)=0 RISE=1"""
    r=solve(deck)
    margin=v3-1e9*r['m_low']
    if long:
        widthtxt='steady hold active' if r['m_keep']<end*1e-9 else 'not active'
    else:
        pulse=((r['m_end']-r['m_keep']) if stretch else (r['m_off']-r['m_on']))*1e9
        widthtxt='MR %.1fns'%pulse
        if stretch:
            overlap=(r['m_off']-r['m_keep'])*1e9
            widthtxt+=' overlap %.1fns'%overlap
            assert overlap>0 and pulse>1000 and r['m_last']>r['m_off']
        else: assert pulse<1000
    print('fall %gns low %.2fV dwell %gns EN %gpF detector %gns margin %+.3fns peak EN-rail %.3fV %s'%(edge,low,width,cap,det,margin,r['m_lag'],widthtxt))
    if remote: print('sense point +%.0fmV'%(remote*1000))
    return margin,r['m_lag']
if __name__=='__main__':
    assert forced(1000,2,999000)[0]>0
    assert forced(100,2,999900)[0]<0
    assert forced(1000,2,999000,100)[0]>0
    assert forced(1000,2,999000,10,60)[0]<0
    assert forced(1000,2.99,999000)[0]>0
    assert forced(100,2,999900,100)[1]>.3
    assert forced(1000,2,999000,10,remote=.05)[0]>0
    assert forced(1000,2,999000,100,remote=.05)[0]<0
    forced(100,2.9,500,stretch=False)
    forced(100,2.9,500)

    # Even a perfect sink (zero Ron), no R15 and no leakage cannot do this.
    from math import exp
    rem=5.1*exp(-50e-9/(680*.99*220e-12))
    assert rem>2.74
    print('50ns fast pulse, 220pF through 673.2ohm, best-case residual %.3fV. No crossing at 0.89V.'%rem)

    # Counterfactual only. No change to the reviewed drawing.
    print('Alternative R11 243ohm, local sensing unless noted. No CAD change.')
    assert forced(1000,2,999000,r11=243)[0]>0
    assert forced(1000,2,999000,100,r11=243)[0]>0
    assert forced(1000,2,999000,remote=.05,r11=243)[0]<0
    assert forced(100,2,999900,r11=243)[0]<0
    # Independent review challenges to 243ohm. Normal: falling cell voltage, 20mohm series drop.
    print('243ohm adversarial normal, Vsense minimum for a 6us load deficit')
    for c in sorted([38+i*.5 for i in range(11)]+[38.25,38.26,38.27,42.38406]):
        z=solve(f"""
Cbank cell 0 {c}u ic=3.217
Resr cell rail .02
Iload rail 0 .5
Ecopy top 0 rail 0 1
Rhi top a 243.243
Rlo a 0 999
Ibias a 0 5u
Bdelta delta 0 V=V(a)-2.515
.tran 1n 6.01u uic
.meas tran m_end find v(delta) at=6u""")
        # 6 significant digits for volts can hide a near-zero margin.
        expected=((3.207-3/c)/243.243-5e-6)/(1/243.243+1/999)
        measured=2.515+z['m_end']
        assert abs(measured-expected)<1e-7
        assert (measured>2.515)==(expected>2.515)
        print('C %.5fuF measured %.8fV exact margin %+.4fmV'%(c,measured,1000*(expected-2.515)))
    print('243ohm falling sense, deadline 221.569ns from start of ramp')
    for cp in sorted(list(range(0,61,5))+[48,49]):
        shunt=f'Cs a 0 {cp}p' if cp else ''
        m=solve(f"""
V3 rail 0 PWL(0 3.3 100n 3.3 1100n 2)
Rhi rail a 242.757
Rlo a 0 1001
Ibias 0 a 5u
{shunt}
.tran .1n 500n
.meas tran m_hit when v(a)=2.435 fall=1""")
        t=m['m_hit']*1e9-100
        slack=.3*1000/1.3-9.2-t
        assert (slack>0)==(cp<=48)
        print('Cp %dpF crossing %.3fns margin %+.3fns'%(cp,t,slack))
