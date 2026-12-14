"""Offline evidence validation, not board qualification."""
from pathlib import Path
import re,sys,hashlib,json
from urllib.parse import unquote
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from dashboard.serve import read_board
if not __debug__:
    raise SystemExit('Enable assertions')
board=read_board((root/'看板.md').read_text())
assert board==json.loads((root/'state.json').read_text())
assert board['title'].startswith('ESP32-C3-MINI-1 ')
for p in root.rglob('*.md'):
    if '.git' in p.parts: continue
    for link in re.findall(r'\]\(([^)]+)\)',p.read_text()):
        if link.startswith(('https://','http://','#')):continue
        target=(p.parent/unquote(link.split('#')[0])).resolve()
        assert (target==root or root in target.parents) and target.exists(),(p,link)
for row in (root/'SHA256SUMS').read_text().splitlines():
    digest,file=row.split('  ',1)
    assert hashlib.sha256((root/file).read_bytes()).hexdigest()==digest,file
print('Public file hashes, local links, task order, acceptance and focus verified.')
for l in board['loops']:
    tasks=[x for s in l['steps'] for p in s['tasks'] for x in p['children'] or [p]]
    print(l['name'],sum(t['status']=='已完成' for t in tasks),'/',len(tasks))
print('No electrical sign-off or authorization to fabricate.')
