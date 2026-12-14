"""Compare the R1 build's actual image descriptors and SDK settings to the selected C3 revision."""
from pathlib import Path
import hashlib, struct, sys

if not __debug__: raise SystemExit('enable assertions')
sdk=Path(sys.argv[1]).read_bytes()
lines=sdk.decode().splitlines()
print('sdkconfig SHA256',hashlib.sha256(sdk).hexdigest())
for setting in ['CONFIG_ESP32C3_REV_MIN_FULL=3','CONFIG_ESP32C3_REV_MAX_FULL=199',
                '# CONFIG_SPI_FLASH_ROM_IMPL is not set','CONFIG_ESP_CONSOLE_UART_DEFAULT=y',
                'CONFIG_ESP_CONSOLE_UART_NUM=0','CONFIG_ESP_CONSOLE_UART_BAUDRATE=115200']:
    key=setting.removeprefix('# ').split(' ')[0].split('=')[0]
    assert [s for s in lines if s.startswith((key+'=','# '+key+' '))]==[setting],key
    print(setting)
for name in ['bootloader','firmware']:
    data=(Path(__file__).parent/'images'/(name+'.bin')).read_bytes()
    assert data[0]==0xe9 and data[12:14]==b'\x05\x00'
    low,high=struct.unpack_from('<HH',data,15)
    assert low<=101<=high
    print(name,'min_rev_full',low,'max_rev_full',high,'SHA256',hashlib.sha256(data).hexdigest())
assert data[32:36]==bytes.fromhex('3254cdab')
version=data[144:176].split(b'\0')[0].decode()
print('App descriptor ESP-IDF',version)
assert version=='v4.4.7-dirty'
print('PASS expected R1 build metadata only. ROM, eFuse model, patches and hardware remain separate checks.')
