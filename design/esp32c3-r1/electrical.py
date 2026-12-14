"""R1 operating envelope. Assumptions and ranges are defined in evidence.md."""
from pathlib import Path
import re, csv, math, os, subprocess
if not __debug__:raise SystemExit('enable assertions')
r={row['Ref']:row['Value'] for row in csv.DictReader(open('bom.csv'))}
assert [r['R'+str(i)] for i in range(1,10)]==['10k','1k','10k','100','499','47k','10k','10k','2k7']
assert [r['C'+str(i)] for i in range(1,8)]==['100n','10u','1u','10u','10u','100n','100n']
assert r['U2']=='TLV76733DGNR' and r['U3']=='ISO6721RBDR'
vmin,vmax=3.3*.99,3.3*1.01
# Add specified incremental line/load costs even where they overlap accuracy.
dcmin=vmin-3.3*(.005+.0002*.3)-.05
dcmax=vmax+3.3*(.005+.0002*.3)
load=.55
extra=.0067+3.6/(2700*.99)+3.6/990+4*3.6/9900
assert load-extra>=.5 and dcmin>3 and dcmax<3.6 and dcmin/(2700*1.01)>.001
head=4.9-.03-vmax-1.5
assert head>0 and 4.75-.03-vmax-1.5<0
pd=(5.1-dcmin)*load+5.1*.003
tj=40+pd*60.1
assert tj<125 and 40+pd*85>125
print('CONDITIONAL rail %.4f..%.4fV, high/low guard %.4f/%.4f V, 1A headroom screen +%.1fmV; reserve for M1 %.1fmA'%(dcmin,dcmax,3.6-dcmax,dcmin-3,head*1000,(load-extra)*1000))
print('CONDITIONAL LDO loss %.4fW JEDEC estimate %.2fC margin %.2fC max effective thetaJA %.2f K/W'%(pd,tj,125-tj,85/pd))
print('REJECT 4.75V input or 85 K/W. UNKNOWN application thermal impedance, worst IGND and VDO at 550mA.')
def step(t,c,esr):return dcmin-.5*(t/c+esr)
assert step(1e-6,10e-6,.02)>3 and step(6e-6,10e-6,.02)<3
print('CONDITIONAL 0.5 A uncompensated load step at assumed 10uF/20mohm: 1us %.3fV; REJECT 6us %.3fV'%(step(1e-6,10e-6,.02),step(6e-6,10e-6,.02)))
assert vmax>0+.3
print('REJECT forced VIN collapse with output charged; UNKNOWN effective C, ESR, inrush, reverse transient and closed-loop dynamics.')
# Worst early release with initial residual <= 30mV and assumed EN injection <= 5uA.
tau_min=9900*.5e-6
tau_max=10100*1.2e-6
hi=dcmax+10100*5e-6
early=tau_min*math.log((hi-.03)/(hi-.25*dcmin))
lo=dcmin-10100*5e-6
late=-tau_max*math.log(1-.75*dcmax/lo)
assert early>.00105 and late+.003<.1
vkey=hi*101.1/(9900+101.1)
down=101.1*1.2e-6*math.log((hi-vkey)/(.25*dcmin-vkey))
assert vkey<.25*dcmin and down+.00005<.05 and dcmax/99<.05
print('CONDITIONAL EN earliest low boundary %.3fms stable-time margin %.3fms; latest high %.3fms BOOT hold margin %.2fms; discharge to low %.3fms'%(early*1000,(early-.00105)*1000,late*1000,(.097-late)*1000,down*1000))
spice=subprocess.run([os.environ.get('NGSPICE','ngspice'),'-n','-b','reset.cir'],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=True).stdout
assert not re.search('error|failed',spice,re.I)
m={name:float(v) for name,v in re.findall(r'^(\w+_\w+)\s*=\s*([0-9.e+-]+)',spice,re.M)}
for label in ['cold_low','cold_high','manual_low','manual_high','slow_high','dip_min']: print('ngspice',label,'%.7f'%m[label], 'V' if label=='dip_min' else 's')
# Independent analytic solution for post-ramp RC.
for frac,name in [(.25,'cold_low'),(.75,'cold_high')]:
    T=.001
    t=T+tau_min*math.log(tau_min/T*(1-math.exp(-T/tau_min))/(1-frac))
    assert abs(t-m[name])<2e-6
assert m['cold_low']>.00105 and m['manual_low']<.13-.00005 and m['manual_high']<.13+.097
assert m['slow_high']<.03 and m['dip_min']>2+.3
print('REJECT slow 30ms ramp and 1ms dip; linear unclamped circuit cannot predict clamp current.')
vstrap=dcmin-50e-9*10100
assert vstrap>.75*dcmax and .1*dcmax*(1/9900+1/45000)<.25*dcmin
assert dcmin/10100>.0001 and dcmax/9900<.001
def mode(io2,io8,io9):
    if not io2:return 'policy fail'
    if io9:return 'SPI'
    return 'joint' if io8 else 'invalid'
assert mode(1,1,1)=='SPI' and mode(1,1,0)=='joint' and mode(1,0,0)=='invalid'
assert 10100*100e-12*math.log(4)<early
print('PASS nominal straps SPI=111 joint=110; REJECT 100 and old 1mA minimum switch; 100pF assumed.')
# DC screens. Core rails track within board budget; bridge pins share VBR.
tx=.8*dcmin-.7*dcmax-499*1.01*10e-6
rx=dcmin-.2-.75*dcmax
tx0=.3*dcmin-.1*dcmax-499*1.01*10e-6
rx0=.25*dcmin-.2
br_in=(.8-.7)*3.135
br_out=.25*3.135-.2
assert min(tx,rx,tx0,rx0,br_in,br_out)>0
bit=1/115200
lag=18e-9+2.2*499*1.01*15e-12
assert lag<bit*.1 and 3.3-.5>0
print('CONDITIONAL UART TX high/low %.3f/%.3fV RX %.3f/%.3fV; bridge high in/out %.3f/%.3fV; RC+prop %.1fns vs bit %.1fns'%(tx,tx0,rx,rx0,br_in,br_out,lag*1e9,bit*1e9))
print('REJECT VBR=0 with TX=3.3V, 2.8V over absolute input ceiling. UNKNOWN transition currents, actual bridge levels, off leakage and line loading.')
