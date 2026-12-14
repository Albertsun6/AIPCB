"""Cross-check reference topology. Never set target voltage or authorize energizing."""
from pathlib import Path
from xml.etree import ElementTree
import re,csv,sys,hashlib,subprocess
here=Path(__file__).resolve().parent
src=Path(sys.argv[1])
archive=here.parent/'rk3588-a0'
def require(ok,reason):
    if not ok:raise ValueError(reason)
def fixed(folder,manifest,inputs):
    for line in (folder/manifest).read_text().splitlines():
        digest,name=line.split('  ')
        if not inputs or name in inputs:
            require(hashlib.sha256(((folder if inputs else src)/name).read_bytes()).hexdigest()==digest,name)
fixed(here,'inputs.sha256',[])
fixed(archive,'SHA256SUMS',['rails.csv','mux.txt'])
def words(name,num):
    args=['pdftotext','-f',str(num),'-l',str(num),'-bbox',str(src/name),'-']
    doc=ElementTree.fromstring(subprocess.check_output(args))
    return {(round(float(e.get('xMin'))),round(float(e.get('yMin')))):e.text
            for e in doc.iter() if e.tag.endswith('word')}
probe20={(42,81):'VCC5V0_SYS',(477,104):'VCC4V0_SYS',(428,117):'4.039V',(338,137):'47k1%',
         (338,178):'8.2k1%',(349,383):'47k1%',(350,424):'6.2k1%',(440,362):'5.148V'}
probe22={(373,14):'VCC4V0_SYS',(231,22):'VDD_DDR_S0',(410,37):'BUCK5',(410,43):'2.5A'}
def matches(got,ref):
    return all(got.get(point)==text for point,text in ref.items())
for file in ['rock.pdf','rock145.pdf']:
    a,b=words(file,20),words(file,22)
    require(matches(a,probe20) and matches(b,probe22),'unexpected labels')
    off=a.copy()
    off[(338,178)],off[(350,424)]=a[(350,424)],a[(338,178)]
    require(not matches(off,probe20),'divider swap')
    ext=list(words(file,23).values())
    require(all(x in ext for x in ['RK860-2','RK860-3','I2C0_SCL_M2','I2C1_SCL_M2']),'external CPU/NPU')
    print(file,'p20/22/23 labels OK | REJECT swapped feedback resistors')
def nominal(rt,rb):return .6*(1+rt/rb)
def volts(rt,rb):
    return nominal(rt*.99,rb*1.01),nominal(rt,rb),nominal(rt*1.01,rb*.99)
first=volts(47,6.2)
second=volts(47,8.2)
for points,point in [(first,(440,362)),(second,(428,117))]:
    require(abs(points[1]-float(a[point][:-1]))<.001,'divider does not match diagram')
    print('MP8759 resistor-only min/nom/max (V)',*(round(v,4) for v in points))
require(4.5 < first[0] and first[2]<5.5,'stage 2 input checks changed')
print('HOLD stage 2 | nominal input above IC minimum but below annotated board limit')
up=(src/'rk3588-rock-5b-5bp-5t.dtsi').read_text()
vendor=(src/'rk3588-rk806-single.dtsi').read_text()
require('rk3588-rock-5b.dtsi' in (src/'rk3588-rock-5b.dts').read_text() and
        'rk3588-rock-5b-5bp-5t.dtsi' in (src/'rk3588-rock-5b.dtsi').read_text(),'upstream include')
for code in (up,vendor):
    body=re.search(r'vdd_ddr_s0:\s*dcdc[-_]reg5\s*\{([^{}]+)',code,re.I)[1]
    require(all(x in body for x in ['<675000>','<900000>']),'DDR software limits')
    require('vcc5-supply = <&vcc5v0_sys>' in code and 'vdd_gpu_s0: vdd_gpu_mem_s0:' in code,'software topology')
    require('pinctrl-0 = <&spi2m2_cs0 &spi2m2_pins>' in code,'single chip select')
print('RK806-1 reference DCDC5 | both software descriptions 675000..900000 uV (not POR)')
rows={r['rail_label']:r for r in csv.DictReader((archive/'rails.csv').open())}
ddr=rows['vdd_ddr_s0']
single=int(float(b[(410,43)][:-1])*1000)
peak=int(ddr['independent_peak_mA'])
margins=[int(ddr['fig60_mA'])-peak,single-peak]
require(margins==[0,0],'compare current reserve')
print('DDR nominal difference (mA) dual DCDC10 / single DCDC5:',*margins,'| transient ability unknown')
# Same current lasts for one illustrative 1 ms bin. Different bins do not add.
for mem,target in [([1000,0],-500),([0,1000],500)]:
    gpu=rows['vdd_gpu_s0']
    profile=[int(gpu['independent_peak_mA']),0]
    cap=int(gpu['fig60_mA'])
    margin=cap-max(v+i for v,i in zip(profile,mem))
    require(cap-max(profile)==500 and int(rows['vdd_gpu_mem_s0']['fig60_mA'])>max(mem) and margin==target,'coincident load')
    print('SIMULATED shared 6.5 A branch | memory mA bins',mem,'| min difference mA',margin)
pins=(src/'rk3588s-pinctrl.dtsi').read_text()
used={r.split()[0] for r in (archive/'mux.txt').read_text().splitlines() if r.startswith('GPIO') and 'spi2_cs1_' not in r}
addresses=[]
for bus in ['i2c0','i2c1']:
    section=up.split('&'+bus+' {')[1].split('\n};')[0]
    group=bus+'m2_xfer'
    require('&'+group in section,'mux mode')
    more={'GPIO'+n+'_'+pad for n,pad in re.findall(r'<(\d+) RK_P([A-D]\d)',pins.split(group+':')[1].split('};')[0])}
    require(len(more)==2 and not more & used,'overlap')
    used.update(more)
    for name,addr,reg in re.findall(r'(\w+): regulator@(\w+) \{[^{}]*?reg = <0x(\w+)>',section):
        require(addr==reg,'address mismatch')
        addresses.append((bus,addr))
        print(name,bus,'0x'+addr,sorted(more))
require(len(used)==22 and len(set(addresses))==len(addresses)==3,'group coverage')
require(len({addr for bus,addr in addresses})<len(addresses),'counterexample not triggered')
print('22 candidate mux points | REJECT merging two 0x42 devices on one bus')
