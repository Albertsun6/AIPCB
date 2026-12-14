"""Native XML round-trip of the passive study. Only writes to isolated copies."""
import csv
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

here=Path(__file__).resolve().parent
cli=sys.argv[1] if len(sys.argv)>1 else 'kicad-cli'
balls='AH10 AG11 AJ10 AJ14 AH14 AG14 AH18 AD3 N27'.split()
targets={r['球位']:r['DTS标识'].upper() for r in csv.DictReader((here/'connections.csv').open())}
targets['N27']='VDD_1V8_PLL_S0'
values={'J'+str(i):b for i,b in enumerate(balls,1)}
expected={'GND':set()}
for i,b in enumerate(balls+['AG14'],1):
    ref='C'+str(i)
    values[ref]='1u' if i in (4,6) else '100n'
    expected['GND'].add(ref+'.2')
    net=expected.setdefault(targets[b],set())
    net.add(ref+'.1')
    if i<=9: net.add('J'+str(i)+'.1')

def run(*args):
    subprocess.run([cli,'sch',*args,'phy.kicad_sch'],cwd=d,capture_output=True,check=True)

def verify(data):
    sch.write_text(data)
    run('erc','--severity-all','--exit-code-violations','-o','report.txt')
    run('export','netlist','--format','kicadxml','-o','net.xml')
    xml=ET.parse(d/'net.xml')
    comps=xml.findall('components/comp')
    nets=xml.findall('nets/net')
    if len(comps)!=19 or len(nets)!=6:return False
    if any(not {'exclude_from_board','exclude_from_bom'}<={p.get('name') for p in c.findall('property')} for c in comps):
        return False
    actual={net.get('name').lstrip('/'):{n.get('ref')+'.'+n.get('pin') for n in net} for net in nets}
    return (actual==expected and sum(map(len,nets))==29 and
            {c.get('ref'):c.findtext('value') for c in comps}==values)

with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)/'phy'
    shutil.copytree(here/'phy',d)
    sch=d/'phy.kicad_sch'
    base=sch.read_text()
    print('KiCad',subprocess.check_output([cli,'version'],text=True).strip())
    if not verify(base):raise ValueError('baseline')
    print('ERC 0 | 9 ports | 10 capacitors | 6 nets | 29 endpoints | excluded from BOM and PCB')
    for label,old,new in [('OTP special pin','"AD3"','"AD4"'),
                          ('bypass value','"1u"','"100n"'),
                          ('same voltage wrong source','(label "AVCC_1V8_S0"','(label "VDD_1V8_PLL_S0"')]:
        if verify(base.replace(old,new,1)):raise ValueError('missed '+label)
        print('REJECT',label,'by XML check, native ERC still clean')
    if not verify(base):raise ValueError('restore')
    print('RESTORE clean. No coverage of package, supply presence, PI, SI or assembly.')
