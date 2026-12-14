"""A0 fault coverage, synthetic only. No hardware commands."""
import csv
from pathlib import Path

def check(r):
    if r.get('media')=='failed' or r.get('other_sources') in ('possible','present'):
        return 'BLOCK'
    for field in ('write','readback','standalone'):
        if r.get(field) in ('none','FAIL','skipped','MISMATCH'):return 'BLOCK'
    if r.get('first') in ('none','SPI','Loader') or r.get('target')=='other':return 'BLOCK'
    if (r.get('media') not in ('blank','valid-header-hang') or r.get('other_sources')!='absent'
            or r.get('write')!='OK' or r.get('readback')!='HASH_OK' or r.get('standalone')!='OK'):
        return 'UNKNOWN'
    if r.get('first') not in ('reader','MaskROM') or r.get('target') not in ('local','removed'):
        return 'UNKNOWN'
    if r.get('method')=='reader':
        return 'SERVICE_ONLY' if r['first']=='reader' and r['target']=='removed' else 'BLOCK'
    if r.get('method')!='ROM':return 'UNKNOWN'
    return 'CONDITIONAL' if r['first']=='MaskROM' and r['target']=='local' else 'BLOCK'

if __name__=='__main__':
    print('SYNTHETIC ONLY | no K-05 hardware evidence')
    with Path(__file__).with_suffix('.csv').open() as f:
        rows=list(csv.DictReader(f))
    for row in rows:
        result=check(row)
        if result!=row['expected']:raise ValueError(row)
        print(row['case'],result)
    for good in (rows[0],rows[2]):
        for field in ('media','first','other_sources','method','target','write','readback','standalone'):
            for absent in ('','unknown',None):
                if check(dict(good,**{field:absent}))!='UNKNOWN':raise ValueError(field)
    print('UNKNOWN for each of 8 missing fields x 3 missing states x 2 scenarios')
