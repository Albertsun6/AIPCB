"""Run native KiCad checks on throwaway copies of the A0 UART cell, including mutations."""
import hashlib,json,re,shutil,subprocess,sys,tempfile
from pathlib import Path
from xml.etree import ElementTree as ET

src=Path(__file__).resolve().parent/'uart'
cli=sys.argv[1] if len(sys.argv)>1 else 'kicad-cli'
def digests():
    return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in src.rglob('*') if p.is_file()}
frozen=digests()
pins={'CORE_TX':'U1.5 J5.1','CORE_RX':'U1.4 J4.1','BR_TX':'U1.1 J1.1','BR_RX':'U1.8 J8.1',
      'DBG_EN':'R1.1 J6.1 U1.6','GND':'J2.1 J9.1 U1.2 C1.2 C2.2 R1.2',
      'VIO_CORE':'U1.3 J3.1 C1.1','VIO_BR':'U1.7 J7.1 C2.1'}
def logic(file):
    root=ET.parse(file)
    nets={n.get('name').lstrip('/'):sorted(k.get('ref')+'.'+k.get('pin') for k in n)
          for n in root.findall('nets/net')}
    vals={c.get('ref'):c.findtext('value') for c in root.findall('components/comp')}
    expected={'U1':'TXU0202DCUR','C1':'100n','C2':'100n','R1':'10k'}
    return (nets=={k:sorted(v.split()) for k,v in pins.items()}
            and all(vals.get(k)==v for k,v in expected.items()))
def run(*args):
    p=subprocess.run([cli,*args],cwd=folder,capture_output=True,text=True)
    if p.returncode and (args[:2]!=('pcb','drc') or not (folder/'pcb.json').exists()):raise RuntimeError((args,p.returncode,p.stdout))
    return p.returncode
def drc():
    (folder/'pcb.json').unlink(missing_ok=True)
    rc=run('pcb','drc','--refill-zones','--schematic-parity','--all-track-errors','--severity-all',
           '--exit-code-violations','--format','json','-o','pcb.json','uart.kicad_pcb')
    data=json.loads((folder/'pcb.json').read_text())
    vals=tuple(len(data[k]) for k in ('violations','unconnected_items','schematic_parity'))
    if bool(rc)!=any(vals):raise ValueError(('inconsistent DRC exit',rc,vals))
    return vals,sorted(set(v['type'] for v in data['violations']))
def full():
    result=drc()
    if result[0]!=(0,0,0):raise ValueError(result)
    if run('sch','erc','--severity-all','--exit-code-violations','-o','erc.txt','uart.kicad_sch'):raise ValueError('ERC')
    if run('sch','export','netlist','--format','kicadxml','-o','nets.xml','uart.kicad_sch'):raise ValueError('export')
    return logic(folder/'nets.xml')
print('KiCad',subprocess.check_output([cli,'version'],text=True).strip(),'| A0 UART ONLY')
with tempfile.TemporaryDirectory() as temp:
    folder=Path(temp)/'cell'
    shutil.copytree(src,folder)
    pcb=folder/'uart.kicad_pcb'
    sch=folder/'uart.kicad_sch'
    base=pcb.read_text()
    if not full():raise ValueError('baseline')
    print('BASE ERC, DRC, open, parity = 0 | 8 nets, 23 endpoints | BOM and signal roles match')
    cut,n=re.subn(r'\n\t\(segment\n\t\t\(start 118\.45 95\.75\).*?\n\t\)', '', base,flags=re.S)
    if n!=1:raise ValueError('cut fixture')
    pcb.write_text(cut)
    counts,types=drc()
    if not counts[1]:raise ValueError('missed open')
    print('REJECT cut CORE_RX: opens =',counts[1])
    added='(segment (start 116.8 96.25) (end 123.2 93.75) (width 0.20) (layer "F.Cu") (net "/VIO_CORE"))'
    pcb.write_text(base.rstrip()[:-1]+added+')\n')
    counts,types=drc()
    if not any('short' in t for t in types):raise ValueError(('missed short',counts,types))
    print('REJECT bridge VIO_CORE to VIO_BR:',types)
    pcb.write_text(base)
    sch.write_text(sch.read_text().replace('(label "CORE_RX"','(label "BR_RX"',1))
    counts,types=drc()
    if not counts[2]:raise ValueError('missed parity')
    print('REJECT schematic-only output mistake: parity violations =',counts[2])
    for file in (pcb,sch):
        data=(src/file.name).read_text().replace('BR_TX','_TEMP_').replace('CORE_TX','BR_TX').replace('_TEMP_','CORE_TX')
        file.write_text(data)
    if full():raise ValueError('missed common-mode label error')
    print('REJECT swap CORE_TX and BR_TX names on BOTH files: native checks still clean, independent endpoint map fails')
    for file in (pcb,sch):shutil.copyfile(src/file.name,file)
    if not full() or digests()!=frozen:raise ValueError('restore or original changed')
    print('RESTORE original hashes unchanged, all baseline checks pass')
