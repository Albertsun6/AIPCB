"""Read the vendor artifacts only. No project code is run."""
from pathlib import Path
from zipfile import ZipFile
import json
root=Path(__file__).resolve().parent
def positions(z):
    ops=z.read('layouts/default/default.pcb.hl/manufacturing.ato.json').split(b'\x1e')[1:]
    parts=[json.loads(t)['object'] for t in ops if t.strip()]
    return {p['mpn']:(p['x_pm']/1e9,p['y_pm']/1e9) for p in parts if p['__type__'].endswith('PickAndPlaceOperation')}
def data(z,k):
    return json.loads(z.read(k))
with ZipFile(root/'first-build.zip') as z:
    start=positions(z)
    before=data(z,'.ato/agent/output/pcb_inspect-99aedf40.txt')['result']['value']['summary']
    print('Initial missing:',before['missing_connections'],'Initial positions mm:',start)
    assert before['missing_connections']==6 and 'tracks' not in before['operation_counts']
for name in ['routed.zip','final.zip']:
    if not (root/name).exists(): continue
    with ZipFile(root/name) as z:
        assert not z.testzip()
        end=positions(z)
        print(name,'positions mm:',end)
        assert len(end)==4 and all(end[k]!=start[k] for k in start)
        assert all(abs(x)<25 and abs(y)<16 for x,y in end.values())
        nets=data(z,'.ato/reports/default/default/default.connectivity.json')['nets']
        groups=sorted(sorted(p[0] for p in net) for net in nets)
        assert groups==[['BT1','D1'],['BT1','SW1','SW1'],['D1','R1'],['R1','SW1','SW1']]
        print('4 logical nets match reference by component groups. Pads:',nets)
        route=data(z,'.ato/agent/output/pcb_route-78161f72.txt')['result']['value']
        print('Router log:',route['connections'],route['added'],route['violations'])
        assert route['connections']==dict(requested=6,completed=6,remaining=0)
        assert all(x['routed'] for x in route['detail']['connections']) and len(route['detail']['connections'])==6
        rules=data(z,'.ato/reports/default/default.layout_rules.json')
        for item in rules['processes']+[rules[k] for k in ('design','physics','validator')]:
            print(item.get('name',next((k for k in rules if rules[k] is item),'?')),item['status'],'violations',item['violations'],'unresolved',item['unresolved'])
            for f in item['findings']: print(f['message'][:230])
        print('Native reports only. No independent full ERC or DRC.')
import csv,io
with ZipFile(root/'final.zip') as z:
    fab='manufacturing/default/default.jlcpcb/default.'
    def rows(path): return list(csv.DictReader(io.StringIO(z.read(path).decode('utf-8-sig'))))
    bom=rows(fab+'bom.csv')
    cpl=rows(fab+'cpl.csv')
    pads=rows('docs/netlist_pads.csv')
    assembly=rows('docs/assembly_placement.csv')
    assert {p['Designator'] for p in pads}=={'BT1','SW1','R1','D1'}
    for table in [bom,cpl,assembly]:
        assert len(table)==4 and set(p['Designator'] for p in table)=={'BT1','SW1','R1','D1'}
    assert len(pads)==10 and len({p['Net'] for p in pads})==4
    for c in cpl:
        a=next(p for p in assembly if p['Designator']==c['Designator'])
        assert (float(c['Mid X']),float(c['Mid Y']))==end[a['MPN']]==(float(a['Mid X (mm)']),float(a['Mid Y (mm)']))
    cam=data(z,fab+'cam_signoff.json')
    assert cam['summary']['status']=='pass' and cam['summary']['pads_checked']==10 and not any(cam['discrepancies'].values())
    print('CAM',cam['summary'])
    for name in ('gerber','odbpp'):
        with ZipFile(io.BytesIO(z.read(fab+name+'.zip'))) as sub:
            assert not sub.testzip()
            if name=='gerber':
                assert all(any(n.endswith(t['file']) for n in sub.namelist()) for t in cam['drill_files_checked']+cam['layers_checked'])
                print('Gerbers and drills',sub.namelist())
    print('PASS - 4 BOM/CPL refs, placement centres, 10 pads, CAM result and both archive integrity checks')
