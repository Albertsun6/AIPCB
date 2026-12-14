"""Run pinned Rockchip configuration tool on a disposable copy only. No flashing."""
from pathlib import Path
from hashlib import sha256
from configparser import ConfigParser
import csv, subprocess, sys, tempfile, shutil
here = Path(__file__).resolve().parent
if not __debug__:
    raise SystemExit('assertions required')
src = Path(sys.argv[1]).resolve()
inputs = {}
with (here/'inputs.csv').open() as f:
    for r in csv.DictReader(f):
        p = src/Path(r['url']).name
        assert sha256(p.read_bytes()).hexdigest() == r['sha256'], p.name
        inputs[p.name] = p
cfg = ConfigParser()
cfg.read(src/'RK3588MINIALL.ini')
assert cfg['CHIP_NAME']['NAME']=='RK3588'
ddr = cfg['CODE471_OPTION']['Path1']
assert cfg['LOADER_OPTION']['FlashData']==ddr
for path in (ddr,cfg['LOADER_OPTION']['FlashBoot'],cfg['CODE472_OPTION']['Path1']):
    assert Path(path).name in inputs and Path(path).name in (src/'RK3588_EN.md').read_text()
print('Pinned inputs:',len(inputs),'code471 = FlashData:',ddr)
dt = (src/'rk3588-evb1-v10.dts').read_text()
assert all(k in dt for k in ('pmic@0','pmic@1','&uart2m0_xfer','&sdhci','mmc-hs400-1_8v'))
assert 'CONFIG_BAUDRATE=1500000' in (src/'evb-rk3588_defconfig').read_text()
assert 'same-as-spl' in (src/'rk3588-evb1-v10-u-boot.dtsi').read_text()
print('v2026.01 EVB1 comparator only, HS400 not approved')
def fields(p):
    return dict(s.split('=',1) for s in p.read_text().splitlines() if '=' in s and not s.startswith('/*'))
def within(m):
    return all(0 < f <= 1600 for f in m)
def path_ok(cold, rescue):
    return cold == rescue and len(cold)==4 and within(cold)
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    output = work/'probe.bin'
    shutil.copyfile(src/Path(ddr).name,output)
    def tool(*args):
        subprocess.run([sys.executable,'-IB',src/'ddrbin_tool.py','rk3588',*args,output],cwd=work,stdout=subprocess.PIPE,check=True)
    tool('-g','original.txt')
    tool(here/'settings.txt')
    tool('-g','candidate.txt')
    a,b = [fields(work/t) for t in ('original.txt','candidate.txt')]
    assert a.keys()==b.keys() and {k:v for k,v in b.items() if a[k]!=v}==fields(here/'settings.txt')
    for key,expected in [('uart id','2'),('uart iomux','0'),('uart baudrate','1500000'),('boot_fsp','0')]:
        assert a[key]==b[key]==expected
    for prefix in ['lp4','lp4x']:
        def freq(d):
            assert all(int(d[prefix+'_f%d_freq_mhz'%i])==0 for i in (4,5))
            return [int(d[prefix+k]) for k in ['_freq','_f1_freq_mhz','_f2_freq_mhz','_f3_freq_mhz']]
        orig, new = freq(a),freq(b)
        assert orig==[2112,528,1068,1560] and new==[1560,528,1068,1332]
        assert not within(orig) and path_ok(new,new)
        assert not path_ok(new,orig) and not path_ok(new,[]) and not path_ok(new,new[:-1])
        for i in range(4):
            bad=new.copy()
            bad[i]=1601
            assert not path_ok(bad,bad)
        print(prefix,'MHz',orig,'->',new,'nominal headroom MHz',[1600-v for v in new])
        print('REJECT original, stale rescue, missing/short table, any FSP at 1601 MHz')
    for tag,source in [('cold',output),('rescue',src/Path(ddr).name)]:
        (work/tag).mkdir()
        shutil.copyfile(source,work/tag/'same.bin')
    cold,rescue = [work/t/'same.bin' for t in ('cold','rescue')]
    assert cold.name == rescue.name and sha256(cold.read_bytes()).digest()!=sha256(rescue.read_bytes()).digest()
    print('REJECT actual same filename with stale bytes in second directory')
    assert path_ok(new,new) and max(new)*110 > 1600*100
    print('COUNTEREXAMPLE synthetic 1.10x -> 1716 MHz despite matched tables')
    print('Candidate SHA256 (tool inserts time):',sha256(output.read_bytes()).hexdigest())
print('UNKNOWN actual cold image, USB loader payload, training, mapping and timing. No device test.')
