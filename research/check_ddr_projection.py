"""Isolated connectivity only, not rules or sign-off. Source stays inside ZIP."""
from pathlib import Path
from zipfile import ZipFile
import sys,hashlib,subprocess,tempfile,json,re,collections
z=Path(__file__).resolve().parents[1]/'boards/original/barebones-90c73e0c.zip'
with ZipFile(z) as pack:raw=pack.read('hardware/motherboard/barebones.kicad_pcb')
if hashlib.sha256(raw).hexdigest()!='09acc1aa1c3031145ea5b7a178ddc1eb31b8bceef17bc82a4717b16ffe739d4e':raise ValueError('revision')
all_text=raw.decode()
wanted=['/DDR_CH0_'+s for s in ['DQ%d_A'%d for d in range(8)]+['DQS0_A_P','DQS0_A_N','DM0_A','CK_A_P','CK_A_N']]
# Non-target nets anonymized to no net so report caps do not mask this byte. Keep geometry.
view=re.sub(r'\(net "([^"\n]*)"\)',lambda m:m[0] if m[1] in wanted else '(net "")',all_text)
def check(text):
    (d/'view.kicad_pcb').write_text(text)
    subprocess.run([cli,'pcb','drc','--severity-error','--format','json','-o','r.json','view.kicad_pcb'],cwd=d,capture_output=True,check=True)
    out=json.loads((d/'r.json').read_text())
    opens=out['unconnected_items']
    if len(opens)>=499:raise ValueError('possible report truncation')
    counts=collections.Counter()
    for row in opens:
        hits=[name for name in wanted if name in str(row)]
        if len(hits)!=1:raise ValueError(row)
        counts.update(hits)
    return counts
with tempfile.TemporaryDirectory() as temp:
    d=Path(temp);cli=sys.argv[1] if len(sys.argv)>1 else 'kicad-cli'
    print('KiCad',subprocess.check_output([cli,'version'],text=True).strip(),'Barebones 90c73e0c isolated CH0 A | NOT full-board DRC')
    base=check(view)
    for net in wanted:
        marker='(net "'+net+'")'
        if all_text.count(marker)!=view.count(marker) or view.count(marker)<2:raise ValueError(net)
        print(net,'open markers',base[net])
    bad,n=re.subn(r'\n\t\(segment\n(?:(?!\n\t\)).)*?\(net "/DDR_CH0_DQ0_A"\).*?\n\t\)','',view,flags=re.S)
    if n<1 or base[wanted[0]]:raise ValueError('DQ0 control')
    fault=check(bad)
    if fault[wanted[0]]<1 or any(base[k]!=fault[k] for k in wanted[1:]):raise ValueError('unexpected control')
    print('REJECT removed',n,'DQ0 tracks, other 12 unchanged')
