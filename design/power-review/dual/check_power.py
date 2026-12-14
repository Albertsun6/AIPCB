"""Local engineering review, no schematic pin library, writes only to a new result directory."""
import csv, hashlib, math, re, sys
from collections import Counter
from pathlib import Path

here = Path(__file__).resolve().parent
a0 = here.parents[1]/'rk3588-a0'
root = a0.parents[1]
src,out = map(Path,sys.argv[1:])

def require(ok,msg):
    if not ok: raise ValueError(msg)

def pinned(p,manifest):
    data = p.read_bytes()
    require(hashlib.sha256(data).hexdigest()+'  '+p.name in manifest.read_text().splitlines(),p.name)
    return data.decode()

def csvout(name,header,rows):
    with (out/name).open('x',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(header.split())
        w.writerows(rows)

def channel(key):
    return key.replace('DCDC','B').replace('PLDO','P').replace('NLDO','N')

def unique(rows):
    d = {}
    for key,value in rows:
        require(key not in d,'duplicate '+key)
        d[key] = value
    return d

def external(name):
    return pinned(src/name,a0/'inputs.sha256')

dtsi = external('rk3588-rk806-dual.dtsi')
evb = external('rk3588-evb.dtsi')
v10 = external('rk3588-evb1-lp4-v10.dts')
driver = pinned(src/'rk806-regulator.c',here/'driver.sha256')
feeds = unique((channel(k.replace('_REG','')),s) for k,s in
               re.findall(r'RK806_REGULATOR\("(\w+)", "(\w+)"',driver))
require(len(feeds)==21 and feeds['P6']=='vcca','supply bindings')
rails = unique((r['role'][0].upper()+'-'+channel(r['channel']),r) for r in
               csv.DictReader(pinned(a0/'rails.csv',a0/'SHA256SUMS').splitlines()))
order = {key:int(r['order']) for r in csv.DictReader(pinned(a0/'sequence.csv',a0/'SHA256SUMS').splitlines())
         for key in r['labels'].split()}
guide = {key:order.get(r['rail_label']) for key,r in rails.items()}
unmatched = {key for key,slot in guide.items() if slot is None}
require(unmatched=={'S-P1','S-P5','S-N4','S-P6','M-P6'},'sequence delta')
guide['M-P6'] = order['vcc_1v8_s3']  # Figs 2-60,61,62: master PLDO6 only
parents,mem = {},{}
for role,part in zip('MS',dtsi.split('rk806master:')[1].split('rk806slave:')):
    supplies = dict(re.findall(r'(vcc\w+)-supply = <&(\w+)>',part))
    for name,reg,body in re.findall(r'(\w+): (\w+_REG\d+) \{(.*?)\n\t\t\t\};',part,re.S):
        c = channel(reg.replace('_REG',''))
        key = role+'-'+c
        rail = rails[key]
        require(name==rail['rail_label'],'channel mismatch')
        parent = supplies[feeds[c]]
        require(parent==rail['dts_feed'] or (c=='P6' and parent=='vcc5v0_sys'),'parent mismatch')
        parents[key] = parent
        flags = re.findall(r'regulator-(on|off)-in-suspend;',body)
        mem[key] = flags[0] if len(flags)==1 else '?'
require(len(parents)==42,'42 supplies')
bylabel = {r['rail_label']:k for k,r in rails.items()}
overrides = {bylabel[n] for n,body in re.findall(r'&(\w+) \{(.*?)\n\};',v10,re.S)
             if 'regulator-on-in-suspend;' in body}
require(overrides=={'M-B3','S-B4','S-B7'} and all(mem[k]=='off' for k in overrides),'overlay review')
out.mkdir(exist_ok=False)
require(all(parents[k]=='vcc5v0_sys' for k in ('M-P6','S-P6')),'VCCA')
print('Master and slave P6 use VCCA in driver, both vcc5v0_sys in DTS. Not a board voltage.')
print('42 channels: exact sequence 37, master P6 alias -> 4, S-P1/S-P5/S-N4 default OFF, S-P6 unknown.')
print('EVB1 mem ON additions vs base OFF',sorted(overrides),'effective DTB unknown')
print('DTS SARADC vref vs schematic AVCC:',re.search(r'&saradc \{.*?vref-supply = <&(\w+)>',evb,re.S)[1])
print('Six memory supply labels',sorted(set(re.findall(r'mem-supply = <&(\w+)>',evb))))
ball_path = root/'boards/rk3588-balls.csv'
require(hashlib.sha256(ball_path.read_bytes()).hexdigest()+'  boards/rk3588-balls.csv' in
        (root/'research/rk3588-balls.sha256').read_text().splitlines(),'ball revision')
balls = unique((r['位置'],r['首上电候选组']) for r in csv.DictReader(ball_path.open()) if r['首上电候选组'])
domains = unique((r['域'],r) for r in csv.DictReader((here/'domains.csv').open()))
require(len(balls)==122 and len(domains)==44 and set(balls.values())==domains.keys(),'scope')
allocation = {b:domains[g]['输出'] for b,g in balls.items()}
count = Counter(allocation.values())
# Independent channel grouping from figures 2-41,45,46,53,54,60,61 and EVB regulator consumers.
anchors = {'M-P6':'N28 R27','M-P4':'P28','M-N1':'P27','M-N4':'AD3 AH10','M-P1':'AH18 AG11 AG14',
           'M-N5':'AH14 AJ14','S-B4':'AJ10','M-P5':'Y7','S-B7':'AA7 V26','S-N1':'V20',
           'S-P3':'U18','S-P2':'M12 K16','S-N2':'N12 L15','M-B9':'N8 H13',
           'S-B9':'M10 N10 P10 R10 T10 L10 K11 K12 K13 K14 K15 M13',
           'S-B10':'P12 R12 T12 U11 N13 P13 L11 L12 L13 L14 L17 L18'}
intent = unique((b,k) for k,v in anchors.items() for b in v.split())
for b,g in balls.items():
    if b not in intent:
        label = ('vdd_log' if g=='VDD_LOGIC' else g.lower())+'_s0'
        if g.endswith('_MEM'): require('mem-supply = <&'+label+'>' in evb,'memory supply')
        intent[b] = bylabel[label]
# Guide fig 2-61 mV. OFF outputs have no valid output set point here.
mv = {}
for role,vals in [('M',[750,750,750,750,750,750,2000,750,1100,1100,1800,1800,1800,3300,3300,1800,750,900,750,750,850]),
                  ('S',[750,750,750,3300,750,750,1800,750,600,850,0,1800,1800,3300,0,None,750,850,850,0,1200])]:
    keys = [role+'-'+t+str(i+1) for t,n in [('B',10),('P',6),('N',5)] for i in range(n)]
    mv.update(zip(keys,vals))
for g,r in domains.items():
    k = r['输出']
    require(mv[k]==int(r['图示默认mV']) and guide[k]!=None,'voltage/slot '+k)
    rail = rails[k]
    if rail['dts_min_uV']!='?':
        require(int(rail['dts_min_uV'])<=mv[k]*1000<=int(rail['dts_max_uV']),'DTS envelope '+k)
require(len(count)==29 and allocation==intent,'assignment drift')
print('122 balls, 44 domains, 29 direct outputs. OSC N27 -> S-P3 separate. No full power signoff.')
print('DDR DCDC9 feedback/limits and target OTP unknown. M-P1 300 vs 500 mA, M-P3 500 vs 300 mA in figs 61 vs 60.')
print('M-N3 HDMI figure 750 vs software 837.5 mV. Not allocated here.')
csvout('connections.csv','球位 域 候选通道 DTS标识 图示默认mV 图示次序组 DTS上游 DTS待机 候选分支 依据 待核',
       ([b,g,k,rails[k]['rail_label'],mv[k],guide[k],parents[k],mem[k] if k not in overrides else 'off/on冲突',
         domains[g]['候选分支'],domains[g]['依据'],domains[g]['待核']] for b,g in balls.items() for k in [allocation[b]]))
csvout('topology.csv','通道 DTS标识 驱动上游引脚 DTS供电 指南默认mV 参考组 DTS基础待机 EVB1附加on 直接球数',
       ([k,r['rail_label'],feeds[k[2:]],parents[k],mv[k] if mv[k] is not None else '未知',
         guide[k] if guide[k]!=None else '默认关闭' if mv[k]==0 else '未知',mem[k],'是' if k in overrides else '',count[k]]
        for k,r in rails.items()))

# Inspect a neutral connectivity proposal, not valid voltage levels or actual power-good.
def observed(v):
    return type(v) in (int,float) and math.isfinite(v)

def audit(rows,events,retained):
    counts = Counter(b for b,_ in rows)
    wires = dict(rows)
    if counts!=Counter(intent.keys()): return 'COVERAGE'
    if wires!=intent: return 'ENDPOINT'
    live = set(wires.values())|{'M-P2'}  # assumed LPDDR4X VDD1
    upstream = {k:bylabel[n] for k,n in parents.items() if n in bylabel}
    live |= {upstream[k] for k in live if k in upstream}
    if any(not observed(events.get(k)) for k in live|{'reset'}): return 'UNKNOWN'
    edges = [(upstream[k],k) for k in live if k in upstream]
    edges += [(k,'reset') for k in live]
    # Group order only. Intra-group requirements are separately unresolved below.
    edges += [('M-N4','M-P1'),('M-P1','S-B4'),('M-N5','M-P1'),('M-B3','M-P1'),
              ('S-B10','M-B9'),('M-B9','S-B9')]
    if any(events[a]>=events[b] for a,b in edges): return 'ORDER'
    for key in ('M-N1','M-P6','M-P4','M-B9','M-P2'):
        if key not in retained: return 'RETENTION'
    if any(k in retained and parent not in retained for k,parent in upstream.items()): return 'LOST_PARENT'
    return 'SUBSET_ONLY'

def scenario(enabled,group,external=None,isolated=None):
    needed = {'cold':{'M-B3','M-N1','M-P6','M-P4','M-P1','M-N4','M-P5','S-B7','S-P3','S-N1'},
              'rom':{'M-N4','M-N5','M-P1','S-B4','M-P6','M-B3','S-P3'},
              'wake_usb':{'M-N4','M-N5','M-P1','S-B4','M-B3'}}[group]
    required = needed|{bylabel[parents[k]] for k in needed if parents[k] in bylabel}
    if required-enabled: return 'MISSING'
    if type(external) is not bool: return 'UNKNOWN'
    if external and 'S-B7' not in enabled:
        if isolated is not True: return 'DOMAIN_REVIEW'
    return 'SUBSET_ONLY'

def shutdown(reset_low,first_drop):
    if not all(map(observed,(reset_low,first_drop))): return 'UNKNOWN'
    return 'ORDER_ONLY' if reset_low<first_drop else 'ORDER'

rows = list(allocation.items())
events = dict(guide,reset=order['reset'])
keep = {k for k,v in mem.items() if v=='on'}
all_on = {k for k in guide if guide[k]!=None}
def test(title,actual,want):
    require(actual==want,(title,actual,want))
    print(title,'->',actual)

test('initial partial topology',audit(rows,events,keep),'SUBSET_ONLY')
for i in range(len(rows)):
    require(audit(rows[:i]+rows[i+1:],events,keep)=='COVERAGE','missed removal')
    require(audit(rows[:i]+rows[i+1:]+[rows[i-1]],events,keep)=='COVERAGE','duplicate hid missing')
print('REJECT 122 single deletions + 122 same-count substitutions')
for ball,wrong in [('N8','S-B9'),('AA12','M-B1'),('R27','S-B7'),('AD3','M-N1'),('V26','M-P6'),('AH18','S-B7')]:
    test('wrong candidate '+ball+' to '+wrong,audit(list({**allocation,ball:wrong}.items()),events,keep),'ENDPOINT')
for title,change,want in [('early reset',{'reset':10},'ORDER'),('invalid event',{'M-P6':math.nan},'UNKNOWN'),('early USB 3V3',{'S-B4':4},'ORDER'),
                          ('CKE late',{'M-B9':7},'ORDER'),('absent master P6',{'M-P6':None},'UNKNOWN'),
                          ('cross-chip parent late',{'M-B7':5},'ORDER')]:
    test(title,audit(rows,{**events,**change},keep),want)
for k in ['M-B9','M-P6','M-P2','M-B10','M-B7']:
    test('suspend loses '+k,audit(rows,events,keep-{k}),'LOST_PARENT' if k in ('M-B10','M-B7') else 'RETENTION')
test('ROM only USB2, missing combo PHY0',scenario(all_on-{'M-N5'},'rom',False),'MISSING')
test('cold start without oscillator supply',scenario(all_on-{'S-P3'},'cold',False),'MISSING')
test('base sleep not USB wake',scenario(keep,'wake_usb',False),'MISSING')
test('EVB1 added ON alone not USB wake',scenario(keep|overrides,'wake_usb',False),'MISSING')
test('cross-chip IO supply removed, external live',scenario(all_on-{'S-B7'},'rom',True,None),'DOMAIN_REVIEW')
test('same synthetic case with proven isolation',scenario(all_on-{'S-B7'},'rom',True,True),'SUBSET_ONLY')
test('external unobserved',scenario(all_on,'rom'),'UNKNOWN')
test('invalid reset',shutdown(math.nan,2),'UNKNOWN')
test('reset first',shutdown(1,2),'ORDER_ONLY')
test('power falls before reset',shutdown(3,2),'ORDER')
test('unrecorded reset',shutdown(None,2),'UNKNOWN')
print('UNKNOWN: same-slot PMU/PLL to LOGIC, LOGIC to OTP, cores to MEM. OSC N27 outside 122.')
print('UNKNOWN: VCCA edges, ball electrical limits, AM16 sample, actual DDR retention, simultaneous loads and rise/fall times.')
