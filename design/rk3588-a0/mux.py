"""Check only the listed concurrent pin groups from Rockchip EVB1 Linux sources."""
import re,sys,hashlib
from pathlib import Path
base=Path(sys.argv[1])
def read(name):
    data=(base/name).read_bytes()
    if hashlib.sha256(data).hexdigest()+'  '+name not in Path('inputs.sha256').read_text().splitlines():
        raise ValueError(name)
    return data.decode()

evb=read('rk3588-evb1-lp4-v10.dts')
lp4=read('rk3588-evb1-lp4.dtsi')
pmic=read('rk3588-rk806-dual.dtsi')
if '"rockchip,rk3588"' not in evb or 'rk3588-evb1-lp4.dtsi' not in evb or 'rk3588-rk806-dual.dtsi' not in lp4:
    raise ValueError('board inclusion chain')
if '&spi2 {' not in pmic or 'num-cs = <2>' not in pmic:raise ValueError('PMIC SPI2')
spi=read('rk3588s.dtsi').split('spi2: spi@')[1].split('};')[0]
pmic_groups=re.findall('&(spi2m[0-9]_\\w+)',spi)
pins=read('rk3588s-pinctrl.dtsi')
def groups(names):
    signals={}
    for name in names:
        body=pins.split(name+': ')[1].split('};')[0]
        rows=re.findall(r'/\*\s*(\w+)\s*\*/\s*<(\d+) RK_P([A-D]\d) (\d+)',body)
        if len(rows)!=body.count('RK_P'):raise ValueError(name)
        for sig,bank,pin,fn in rows:
            pad=bank+'_'+pin
            if pad in signals:raise ValueError(('double assignment',pad))
            signals[pad]=(sig,fn)
    return signals
active=groups(['emmc_bus8','emmc_cmd','emmc_clk','emmc_rstnout','emmc_data_strobe','uart2m0_xfer']+pmic_groups)
if len(active)!=19:raise ValueError(('incomplete',active))
print('A0 19 unique mux pins only | no ball or electrical release')
for pad,v in sorted(active.items()):print('GPIO'+pad,*v)
for new,n in [('fspim0_pins',6),('jtagm2_pins',2),('i2c1m0_xfer',2),('i2c1m1_xfer',2)]:
    others=groups([new])
    overlap=sorted(set(others)&set(active))
    if len(overlap)!=n:raise ValueError((new,overlap))
    print('CONFLICT',new,*(k+':'+active[k][0]+'/'+others[k][0] for k in overlap))
