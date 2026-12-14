"""Extract candidate Linux rail identities and compare reference peaks. Never a hardware rating."""
import csv,hashlib,re,sys,subprocess
from pathlib import Path
base=Path(sys.argv[1])
def pinned(name):
    p=base/name
    if hashlib.sha256(p.read_bytes()).hexdigest()+'  '+name not in Path('inputs.sha256').read_text().splitlines():
        raise ValueError(name)
    return p

code=pinned('rk3588-rk806-dual.dtsi').read_text()
evb=pinned('rk3588-evb.dtsi').read_text()
if 'regulator-min-microvolt = <5000000>' not in evb.split('vcc5v0_sys:')[1].split('};')[0]:
    raise ValueError('EVB input changed')
table=subprocess.check_output(['pdftotext','-layout','-f','77','-l','77',str(pinned('hw.pdf')),'-']).decode()
peaks={k.lower():tuple(map(float,(v,i,p))) for k,v,i,p in re.findall(r'(VDD_\w+_S0)\s+([.\d]+)\s+([.\d]+)\s+([.\d]+)',table)}
if len(peaks)!=8:raise ValueError('peak table')
# Guide Fig 2-60, visual transcription for both branches. Do not substitute section prose.
ratings={'DCDC':[6500,5000,5000,3000]+[2500]*6,'PLDO':[500,300,300,500,300,300],'NLDO':[300,300,500,500,300]}
def feed(kind,n):
    if kind=='DCDC':return n
    if kind=='PLDO':return (11 if n<=3 else 12) if n!=6 else None
    return 13 if n<=3 else 14

out=csv.writer(sys.stdout,lineterminator='\n')
out.writerow('role,channel,rail_label,dts_min_uV,dts_max_uV,dts_feed,fig60_mA,independent_peak_mA,diff_mA,VxI_W,stated_W,flags'.split(','))
seen=set()
for role,part in zip(('master','slave'),code.split('rk806master:')[1].split('rk806slave:')):
    supplies=dict(re.findall(r'vcc(\d+)-supply = <&(\w+)>',part))
    if len(supplies)!=14:raise ValueError('supply mapping')
    for label,kind,num,body in re.findall(r'(\w+): (DCDC|PLDO|NLDO)_REG(\d+) \{(.*?)\n\t\t\t\};',part,re.S):
        if label in seen:raise ValueError(label)
        seen.add(label)
        limits=dict(re.findall(r'regulator-(min|max)-microvolt = <(\d+)>',body))
        idx=int(num)
        source=supplies.get(str(feed(kind,idx)),'CHECK_PLDO6')
        cap=ratings[kind][idx-1]
        flags=[]
        if source=='vcc5v0_sys':flags.append('FIG4V_DTS5V')
        if len(limits)!=2:flags.append('NO_DTS_LIMITS')
        if not feed(kind,idx):flags.append('CHECK_FEED')
        if 'regulator-name = "'+label+'"' not in body:flags.append('NAME_DIFF')
        compare=['']*4
        if label in peaks:
            v,i,w=peaks[label]
            actual=round(i*1000)
            compare=[actual,cap-actual,round(v*i,4),w]
            if not int(limits['min'])<=round(v*1e6)<=int(limits['max']):flags.append('OUTSIDE_DTS')
            if abs(v*i-w)>0.01:flags.append('POWER_MISMATCH')
            if cap<=actual:flags.append('NO_HEADROOM')
        out.writerow([role,kind+num,label,limits.get('min','?'),limits.get('max','?'),source,cap,*compare,'+'.join(flags)])
if len(seen)!=42 or set(peaks)-seen:raise ValueError('coverage')
