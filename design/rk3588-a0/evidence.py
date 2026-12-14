"""Completeness/contradiction check only. No approval or instrument control."""
import csv,hashlib,math,re,sys,tempfile
from pathlib import Path
template=Path(__file__).with_name('bench.csv')

def load(p):
    with p.open() as f:return list(csv.DictReader(f))
def key(r):return (r['item'],r['scope'],r['unit'])
needed={key(r) for r in load(template)}
if len(needed)!=18 or {k[0] for k in needed}!={f'K-{i:02}' for i in range(10)}:raise ValueError('template altered')
def inspect(rows,folder):
    bad=set()
    gap=set()
    if {key(r) for r in rows}!=needed:gap.add('coverage')
    for field in ('core_rev','base_rev','serial','firmware_sha256'):
        if len({r[field] for r in rows if r[field]})>1:bad.add('mixed build')
    for r in rows:
        if None in r or None in r.values():raise ValueError('malformed row')
        if any(not v.strip() for k,v in r.items() if k not in ('lo','hi')):gap.add('fields')
        if not re.fullmatch(r'[0-9a-f]{64}',r['firmware_sha256']):gap.add('firmware')
        part=r['value'].strip()
        if r['unit']=='part':
            if part and part!='RK3588':bad.add('model')
        elif r['unit']=='review':
            if part=='FAIL':bad.add('observation')
            if part!='CONFORMS':gap.add('review')
        else:
            lo,hi,v=[float(r[k]) if r[k] else None for k in ('lo','hi','value')]
            if any(x is not None and not math.isfinite(x) for x in (lo,hi,v)):bad.add('nonfinite')
            if lo is None or hi is None or v is None:gap.add('numeric')
            if lo is not None and hi is not None and lo>hi:bad.add('limits')
            if v is not None and ((lo is not None and v<lo) or (hi is not None and v>hi)):bad.add('limit')
            if r['unit']=='count' and v is not None and v!=0:bad.add('nonzero errors')
        if r['repeat_plan'] and r['repeat_done']:
            if int(r['repeat_plan'])<=0 or int(r['repeat_done'])<int(r['repeat_plan']):gap.add('repeat')
        if r['evidence']:
            p=(folder/r['evidence']).resolve()
            if folder.resolve() not in p.parents or not p.is_file():bad.add('missing or external')
            elif p.stat().st_size==0 or hashlib.sha256(p.read_bytes()).hexdigest()!=r['sha256']:bad.add('hash')
    return ('REJECT' if bad else 'UNKNOWN' if gap else 'REVIEW_ONLY',sorted(bad|gap))

if __name__=='__main__':
    p=Path(sys.argv[1]) if len(sys.argv)>1 else template
    state=inspect(load(p),p.parent)
    print('RECORDS',state,'| no automatic release')
    if len(sys.argv)>1:sys.exit({'REJECT':2,'UNKNOWN':3,'REVIEW_ONLY':0}[state[0]])
    if state[0]!='UNKNOWN':raise ValueError('empty form accepted')
    with tempfile.TemporaryDirectory() as name:
        d=Path(name)
        f=d/'fixture.txt'
        f.write_text('synthetic only')
        rows=load(template)
        for row in rows:
            row.update(core_rev='SIM',base_rev='SIM',serial='SIM',firmware_sha256='0'*64,
                       conditions='SIM',limit_ref='fixture',lo='0',hi='1',repeat_plan='2',repeat_done='2',
                       value={'part':'RK3588','review':'CONFORMS'}.get(row['unit'],'0'),
                       evidence=f.name,sha256=hashlib.sha256(f.read_bytes()).hexdigest())
        if inspect(rows,d)[0]!='REVIEW_ONLY':raise ValueError('control')
        print('SIMULATED complete metadata never exceeds REVIEW_ONLY')
        for ix,changes,why in [(0,{'value':'RK3588S'},'model'),(1,{'core_rev':'B'},'mixed build'),
            (1,{'value':'2','lo':''},'limit'),(2,{'value':'nan'},'nonfinite'),(4,{'value':'FAIL'},'observation'),
            (5,{'evidence':'../outside'},'missing or external'),(8,{'sha256':'f'*64},'hash'),
            (9,{'repeat_done':'1'},'repeat'),(16,{'value':'1'},'nonzero errors')]:
            altered=[r.copy() for r in rows]
            altered[ix].update(changes)
            result,issues=inspect(altered,d)
            if why not in issues or result!=('UNKNOWN' if why=='repeat' else 'REJECT'):raise ValueError(why)
            print('SIMULATED',result,why)
        if inspect(rows[:-1],d)!=('UNKNOWN',['coverage']):raise ValueError('missing case')
        print('SIMULATED UNKNOWN missing K-09 manufacturing row')
