"""Offline checks by default. --spice needs ngspice 47, --cad needs KiCad CLI 10."""
from pathlib import Path
import tempfile,sys,subprocess,os,re,hashlib
if not __debug__: raise SystemExit('Enable assertions')
d=Path(__file__).resolve().parent
if set(sys.argv[1:])-{'--spice','--cad'}:raise SystemExit(__doc__)
def run(args,rc=0):
    p=subprocess.run(args,capture_output=True,text=True)
    assert p.returncode==rc,(args[0],p.returncode,p.stdout[-250:],p.stderr[-450:])
    return p
def python(name,*args,rc=0):
    return run([sys.executable,'-IB',str(d/name),*map(str,args)],rc)
def compare(file,p):
    assert (d/file).read_text()==p.stdout,(file,p.stdout[-350:])
def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()
for line in (d/'inputs.sha256').read_text().splitlines():
    h,name=line.split('  ',1)
    assert sha(d/name)==h,name
assert 'Errors 0  Warnings 0' in (d/'cad/erc.rpt').read_text()
compare('pins.txt',python('verify_sheet.py'))
compare('budget.txt',python('budget.py'))
for name,items in {
    'before':['-29.925us','21.934mA','0.6930V'],
    'fast':['+41.254ns','-5.679ns','-3.842ns','0.352V','584.0ns','2245.2ns','+1.165ns','-30.746ns','-0.0129mV','+0.0035mV','-0.074ns'],
    'rail':['292.837us','110.742us','-253.9679ms','-5.9572ms','412.377ms'],
    'port':['1.1772mA','390.06ns/V','3.813mA','0.693V','2.084us']}.items():
    for item in items: assert item in (d/(name+'.txt')).read_text(),(name,item)
print('Snapshot hashes, 164 terminals, %d mutations and shared budget verified.'%(d/'pins.txt').read_text().count('REJECT'))
if '--spice' in sys.argv:
    p=python('old.py','--expect-safe',rc=1)
    assert 'EN still high when V33 falls below 3 V' in p.stderr
    compare('before.txt',p)
    for s in ('fast','rail','port'):
        compare(s+'.txt',python(s+'.py'))
    print('ngspice replay matched old failure and three new traces.')
if '--cad' in sys.argv:
    cli=os.getenv('KICAD_CLI','kicad-cli')
    with tempfile.TemporaryDirectory() as folder:
        target=Path(folder)/'fresh'
        python('sheet.py',target)
        for f in ('control.kicad_sch','Control.kicad_sym','sym-lib-table','control.kicad_pro'):
            assert sha(target/f)==sha(d/'cad'/f),f
        compare('pins.txt',python('verify_sheet.py',target/'control.xml'))
        # Remove only the adapter pull-up in a new directory. XML comparison and ERC must disagree with baseline.
        mutant=Path(folder)/'missing.py'
        src=(d/'sheet.py').read_text()
        assert src.count("rc('RA1',")==1
        mutant.write_text(src.replace("rc('RA1',","#rc('RA1',"))
        bad=Path(folder)/'missing'
        python(mutant,bad,rc=1)
        erc=(bad/'erc.rpt').read_text()
        assert '[pin_not_driven]' in erc and 'J2' in erc
        assert 'AssertionError' in python('verify_sheet.py',bad/'control.xml',rc=1).stderr
        print(run([cli,'version']).stdout.strip(),'native ERC and rebuilt nets matched, missing RA1 rejected by both checks.')
print('Partial E3 only. Known failures retained. No R2 release.')
