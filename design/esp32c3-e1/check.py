"""E1 conditional engineering screens. A clean replay does not release a board."""
import csv
import hashlib
import itertools
import math
from pathlib import Path
import xml.etree.ElementTree as ET

if not __debug__:
    raise SystemExit('Assertions required')
here = Path(__file__).resolve().parent
board = here.parent/'esp32c3-r1'
for p, digest in [
    (board/'SHA256SUMS','f32e80a9a4f73fb78211690d1f10c6df70f622d95d9158941a8e5fe86cf1297c'),
    (board/'cad/c3.xml','14df35afd65bc6bca6b07a3f7c5a3c85918ea2e9c6e8cd7eabf2a8e10405b838'),
    (board/'bom.csv','eb0812dbbcc80fbe335c9ad9a5f79697282315dbdc5520471ecd316c4a290a54'),
    (here/'caps.csv','d01c6fd9446c8e40d09900908518b51da0b5a3899b80879c4f6fb492701ea53d')]:
    assert hashlib.sha256(p.read_bytes()).hexdigest() == digest, p.name
bom = {row['Ref']:row['Part'] for row in csv.DictReader((board/'bom.csv').open())}
nets = {n.get('name'):{p.get('ref')+'.'+p.get('pin') for p in n}
        for n in ET.parse(board/'cad/c3.xml').findall('nets/net')}
spec = {'C1':'V33','C2':'V33','C3':'EN','C4':'VIN5','C5':'V33','C6':'V33','C7':'VBR'}
parts = ['GRM188R71H104KA93D','GRM21BR61C106KE15L','GRM188R71C105KA12D']
def linked(b,n):
    return (all(b[r]==parts[k] and r+'.1' in n['/'+rail] and r+'.2' in n['/GND']
                for (r,rail),k in zip(spec.items(),[0,1,2,1,1,0,0]))
            and n['/EN']=={'C3.1','M1.8','R3.1','R4.1'}
            and n['/VBR']=={'C7.1','J2.1','R6.1','U3.8'}
            and n['/BR_TX']=={'J2.3','R6.2','U3.6'} and n['/BR_RX']=={'J2.2','U3.7'}
            and {'J2.4','U3.4','U3.5'}<=n['/GND'] and {'M1.3','R3.2','U3.1'}<=n['/V33'])
assert linked(bom,nets)
assert not linked(dict(bom,C5=parts[2]),nets)
assert not linked(bom,{**nets,'/BR_TX':{'J2.2','R6.2','U3.6'}})
print('R1 inputs pinned. REJECT changed C5 and reversed J2 TX contact.')

# Screen only. DC curves are not guaranteed limits. Do not mix the two voltages.
caps = {r.pop('part'):r for r in csv.DictReader((here/'caps.csv').open())}
assert set(caps)==set(parts)
def c_est(r, nominal, key, guard=0):
    return nominal*(1+(float(caps[bom[r]][key])-guard)/100)
sample = {}
for r,nom in zip(spec,[.1,10,1,10,10,.1,.1]):
    key = {'C4':'bias_5V10_pct','C7':'bias_3V465_pct'}.get(r,'bias_3V35_pct')
    typ = c_est(r,nom,key)
    trial = c_est(r,nom,key,3)*.9*.85
    sample[r] = trial
    print(f'{r} {spec[r]} typical={typ:.5f}uF sensitivity={trial:.5f}uF')
bulk = sample['C2']+sample['C5']
assert .5 < sample['C5'] < bulk < 10
for f in ['100k','1M']:
    single = float(caps[bom['C5']]['R_'+f+'_mohm'])
    pair = single/2
    print(f'{f}Hz 0V ESR mOhm C5={single:.3f} ideal pair={pair:.3f} sensitivity={pair/1.35:.3f}..{pair*1.35:.3f}')
    assert (pair>=2)==(f=='100k')
    assert pair/1.35<2
vmin = 3.3*(.99-.005-.0002*.3)-.05
vmax = 3.3*(1.01+.005+.0002*.3)
step = lambda us: vmin-.5*(.020+us/bulk)
assert step(1)>3>step(6)
print('CONDITIONAL 0.5A 20mOhm C2+C5 %.4fuF rail 1us %.4fV 6us %.4fV time to 3V %.3fus' %
      (bulk,step(1),step(6),bulk*((vmin-3)/.5-.020)))
hi = vmax+.0505
lo = vmin-.0505
cmin = 1050/(9900*math.log((hi-.03)/(hi-.25*vmin)))
cmax = 97000/(-10100*math.log(1-.75*vmax/lo))
assert cmin<.5<sample['C3']<1.2<1.1*1.15<cmax
print(f'CONDITIONAL EN constant C window {cmin:.4f}..{cmax:.4f}uF. Zero-bias 1.265uF trial exceeds old 1.2uF; UNKNOWN C(V,T,time) and leakage.')

# mA. Include an additional 2mA output allowance on each side of U3.
aux = 6.7+2+3600/(2700*.99)+3600/990+4*3600/9900
charge = 20.2*1.1*1.15*3.35   # uC, zero-bias envelope trial
assert 550-aux>500>550-aux-charge
print(f'CONDITIONAL J1 side V33 M1 DC budget {550-aux:.3f}mA, 1ms charge {charge:.3f}mA; simultaneous 500mA trial short by {500+aux+charge-550:.3f}mA')
# C4 is charged by J1 outside U2. No guarantee that the two slopes coincide.
i4 = 10*1.1*1.15*5.1
print(f'CONDITIONAL J1 at 550mA + 3mA IGND, 1ms VIN ramp C4 adds {i4:.3f}mA. Source trial {553+i4:.3f}mA.')
head = 4.9-.03-vmax-1.5
loss = (5.1-vmin)*.55+5.1*.003
assert head>0>head-.15 and 40+60.1*loss<125<min(85+60.1*loss,40+85*loss)
print('CONDITIONAL headroom %.1fmV; loss %.4fW; theta limit %.2fK/W; Tj(40C/60.1,85C/60.1,40C/85) %.2f %.2f %.2fC' %
      (head*1000,loss,85/loss,40+60.1*loss,85+60.1*loss,40+85*loss))
assert vmin>0+.3
print('REJECT VIN forced to zero with charged output. UNKNOWN reverse current, dropout, thermal and loop response.')

# CP2102N TX -> U3 input. U3 output -> CP2102N RX. Volts measured locally.
rails = (3.135,3.465)
def margins(cp,br):
    return cp-.7-.7*br, .3*br-.6, br-.2-(cp-.6), .6-.2
margin = [min(m) for m in zip(*(margins(v,v) for v in rails))]
assert min(margin)>.05 and min(margin)<.30
assert min(margins(*rails))<.05 and min(margins(*reversed(rails)))<.1
assert 3.1<rails[0] and 3.6>rails[1] and all(v-.7<.8*v and .6>.1*v for v in rails)
print('CONDITIONAL paired TX H/L, RX H/L mV '+' '.join('%.1f'%(v*1000) for v in margin))
print('REJECT 300mV noise, split rails with 50mV error (TX H %.1fmV before error), internal LDO as VBR guarantee' %
      (margins(*rails)[0]*1000))
itx = 3465/(47000*.99)+.010
irx = .030+.0011
assert itx<6.5 and .010<4.75 and irx<2
draw = 6.7+2+itx
dvdt = (20-draw)/(.1*1.1*1.15) # V/ms
ramp = lambda us: draw+1000*.1*1.1*1.15*3.465/us
assert ramp(100)<20<ramp(20)<ramp(10)
assert 20*2.2/3.465>10 and 10*2.2/3.465<10
print(f'CONDITIONAL TX sink {itx*1000:.2f}uA RX load trial {irx*1000:.2f}uA; J2 net 20mA steady trial {draw:.3f}mA spare {20-draw:.3f}mA')
print('C7 slew limit %.2fV/ms; total 100/20/10us %.3f/%.3f/%.3fmA. REJECT 20us even though tRMP to 2.2V exceeds 10us.' %
      (dvdt,ramp(100),ramp(20),ramp(10)))
def output(vi,vo):
    if vo==0: return 'X'
    if not 2.97<=vo<=3.63: return '?'
    if vi==0: return 'H'
    return 'DATA' if 2.97<=vi<=3.63 else '?'
def pair(a,b):
    return output(b,a),output(a,b)
for a,b in itertools.product((0,3.3),repeat=2):
    print('V33/VBR %.1f/%.1f M1_RX/BR_RX %s/%s'%((a,b)+pair(a,b)))
assert pair(0,3.3)==('X','H') and pair(3.3,0)==('H','X')
assert pair(3.3,3.3)==('DATA','DATA') and pair(0,0)==('X','X')
for order in [(0,1),(1,0)]:
    for off in [(0,1),(1,0)]:
        state = [0,0]
        for index in order+off:
            end = 3.3-state[index]
            for v in (1.4,2.0):
                state[index]=v
                assert '?' in pair(*state) and 'DATA' not in pair(*state)
            state[index]=end
        assert state==[0,0]
# VBUS connection: even an ideal fixed divider cannot enforce both limits at all times.
assert (3.465-.6)/4.75>2.5/5.25
assert 20-9.5-6.7>0 and 20-9.5-ramp(100)<0
print('REJECT treating 20mA gross including 9.5mA typical bridge as 20mA net, even at 100us.')
print('USB 4.75..5.25V divider ideal ratio for VIH >=%.4f vs absolute-off <=%.4f; supplier current-limit caveat required.' %
      ((3.465-.6)/4.75,2.5/5.25))
for tx,vcc,r in [(3.3,0,46530),(3.3,0,499*.99)]:
    assert tx>vcc+.5
    print('REJECT if U3 input held %.1fV with its supply %.1fV; excess %.2fV; separate resistor-only trial %.3fmA at R=%.2fohm' %
          (tx,vcc,tx-vcc-.5,1000*tx/r,r))
print('4 sequence pairs screened. UNKNOWN actual timing, injection, USB suspend and non-static loads.')
