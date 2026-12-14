"""E2 envelopes and falsifiers. SI except where units are in the name or output."""
from pathlib import Path
import hashlib, math
if not __debug__: raise SystemExit('Assertions required')
base=Path(__file__).resolve().parent
prior=base.parent/'esp32c3-e1'
r1=base.parent/'esp32c3-r1'
for line in (r1/'SHA256SUMS').read_text().splitlines():
    digest,rel=line.split('  ',1)
    if rel in ('cad/c3.xml','bom.csv'):
        assert hashlib.sha256((r1/rel).read_bytes()).hexdigest()==digest
assert 'C2+C5 9.4187uF' in (prior/'report.txt').read_text()
assert 'R9,2k7,' in (r1/'bom.csv').read_text()
vmin=3.3*(.99-.005-.0002*.3)-.05
vmax=3.3*(1.01+.005+.0002*.3)
uv=3.135-.007*3.3
release=(3.135+.007*3.3)*1.008
print('CONDITIONAL. No substitution or R1 signoff.')
print('fall trip %.5fV, 5pct point %.5fV, 3V overdrive %.3f%%'%(uv,.95*uv,100*(1-3/uv)))
assert .95*uv<3<uv<release<vmin
load=.55
esr=.020
def hold_us(c,upper,lower,i=load):
    return ((upper-lower)/i-esr)*c
cmin=30/((uv-3)/load-esr)
print('3V floor, 550mA, extra 20mOhm step, hypothetical 30us needs %.2fuF effective'%cmin)
for c in (9.4187,110,165,220):
    hold=hold_us(c,uv,3)
    print('C %.4fuF time %.3fus, at 30us %.4fV'%(c,hold,uv-load*(esr+30/c)))
    assert (hold>30)==(c>=165)
assert 220+20.2>220
print('REJECT adding 220uF nominal on R1 output. Limit 220uF includes existing 20.2uF.')
print('20mOhm dynamic step leaves %.2fmV against maximum rising threshold, 20mV extra path loss would fail'%((vmin-release-load*esr)*1000))
assert 0<vmin-release-load*esr<.006 and vmin-.020<release
for t in (1,3,6):
    req=t/((vmin-3)/.50-esr)
    print('R1 500mA unsupported step %dus needs %.3fuF effective'%(t,req))
    assert (req<=9.4187)==(t<6)
# Neither thermal model is a board-specific guarantee.
for regulator,vlow,ground,refs in [('R1',vmin,.003,(60.1,85)),('DYD trial',3.3*.985-.002-.069*.55-.05,.00004,(60.3,92.5))]:
    watts=(5.10-vlow)*load+5.10*ground
    for theta in refs:
        tj=40+watts*theta
        print('%s %.4fW theta %.1fK/W ambient limit %.2fC Tj@40 %.2fC Imax@40 %.1fmA'%(regulator,watts,theta,125-watts*theta,tj,1000*(85/theta-5.10*ground)/(5.10-vlow)))
        assert (tj<=125)==(theta<80)
# Upstream power-fail option. Slow collapse reaches low trip first.
raw=4.75-.007*5
assert (4.75+.007*5)*1.008<4.9 and 5.25*(1-.007)*.992>5.1
held=raw-.030-.56*.140
floor=3.3*1.015+.002+.069*.55+.5
print('5V watch trip %.3fV; downstream %.4fV; DYD trial floor %.4fV, original DGN needs %.4fV'%(raw,held,floor,vmax+1.5))
assert held<vmax+1.5 and held>floor
for c in (22,47,100):
    us=hold_us(c,held,floor,.56)
    print('input %.0fuF %.2fus to floor, extra loss budget after 30us %.2fuC; 1ms 5.1V ramp adds %.1fmA'%(c,us,(us-30)*.56,c*5.1))
    assert (us>=30)==(c>22)
assert .56+100*5.1/1000>1
print('REJECT 1A source trial, 100uF with coincident 560mA. 1ms outage exceeds all three reservoirs.')
# Reverse stress if output remains charged while input discharges.
for c in (9.4187,20.2*1.265):
    tau=2.7*1.01*c
    safe=tau*math.log(vmax/.30)
    print('R9-only ideal %.3fuF: to 0.30V %.2fms, to 30mV %.2fms'%(c,safe,tau*math.log(vmax/.03)))
    assert vmax*math.exp(-1/tau)>.3
# Bridge. E1 contract, common reference and 50 mV error.
lo,hi=3.135,3.465
print('R1 absent local VBR, forced TX high: at %.3fV exceeds U3 limit by %.3fV'%(hi,hi-.5))
assert hi>.5
for skew in (1,10,20,100):
    # Both waveforms decay 3.465 to 0 linearly in 100us, TX starts later.
    diff=hi*skew/100
    print('100us equal falls skew %dus TX-VBR %.4fV'% (skew,diff))
    assert (diff>.5)==(skew>=20)
print('no extra error: max skew %.2fus, 50mV error %.2fus'%(.5*100/hi,.45*100/hi))
# Two AXC devices on an independent interface candidate. DIR tied high, local A at sender.
margins=[lo-.7-2,.8-.6,.3*lo-.1,.3*lo-.1,lo-.2-2,.8-.2,.6-.1,.6-.1]
net=min(margins)-.05
assert net>.149 and hi/46.53+.010<.100
print('bridge -> AXC -> ISO and reverse H/L raw mV',*(round(v*1000,2) for v in margins))
print('trial remaining %.1fmV; R6 plus ISO %.2fuA, <=100uA requires added load <=%.2fuA'%(net*1e3,hi*1000/46.53+10,90-hi*1000/46.53))
print('2 x AXC exact zero Ioff port sum (four ports) <=30uA. Not an off-rail current bound.')
r=47*1.01
assert .0075*r<.5<.0175*r
print('VBR=0 fixed, 7.5uA into R6 %.4fV; plus hypothetical 10uA %.4fV'%(r*.0075,r*.0175))
# Two additional 100nF capacitors at VBR if buffering the interface.
for count in (1,3):
    minimum=count*.1265*hi/(.020-.008784)
    print('VBR capacitor count',count,'minimum rise %.2fus, 100us trial %.3fmA before new IC load'%(minimum,8.784+count*.1265*hi*10))
    assert (minimum>100)==(count>1)
print('UNKNOWN rail current while floating, skew/clamps, dynamic loads, ESR, thermal path, startup and assertion time.')
# Extra falsifiers from independent review, unchanged thresholds.
assert hold_us(47,held,floor,.56)<60
for cap in (33,47):
    q=(hold_us(cap,held,floor,.56)-30)*.56
    print('60us late assertion fails; %.0fuF trial at 30us tolerates %.2fuC total extra loss'%(cap,q))
    assert (q>10)==(cap==47)
assert .0075*r*2>.5
print('Two parallel leaking ports would reach %.3fV (hypothetical, not the single driven node).'%(.0075*r*2))
print('20us skew, linear TX-VBR exceeds .5V for %.2fus. Floating rail and clamp currents UNKNOWN.'%(120-2*50/hi))
