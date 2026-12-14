"""Map Espressif ROM ELF into QEMU's IROM/DROM view. Never patch a ROM instruction."""
import hashlib
import struct
import sys
from pathlib import Path
from elftools.elf.elffile import ELFFile

if not __debug__ or len(sys.argv)!=4:
    raise SystemExit('rom.py ELF_FOLDER STOCK_REV3_BIN EMPTY_OUTPUT_FOLDER')
base,stock,out=map(Path,sys.argv[1:])
golden=stock.read_bytes()
sha=lambda b: hashlib.sha256(b).hexdigest()
assert sha(golden)=='0de1e65020e803bea0d7443dca149d61895e01fca3bb9c82d073234eebd73f99'
assert not out.exists() or (out.is_dir() and not any(out.iterdir()))
out.mkdir(exist_ok=True)
for rev in [3,101]:
    src=base/f'esp32c3_rev{rev}_rom.elf'
    expected={3:'19ac22e08707df926fb0cf4c54795d4067b983fae8635f396ded173a6d78fc3c',101:'9495e1453f36f7eec4112714ea1dca22d77808776adffa93dda7dda4393e8336'}
    assert sha(src.read_bytes())==expected[rev]
    with src.open('rb') as stream:
        f=ELFFile(stream)
        syms={s.name:s['st_value'] for s in f.get_section_by_name('.symtab').iter_symbols()}
        image=bytearray(0x60000)
        used=bytearray(len(image))
        def copy(offset,section):
            end=offset+section.data_size
            assert 0<=offset<end<=len(image) and not any(used[offset:end]),section.name
            image[offset:end]=section.data()
            used[offset:end]=bytes([1])*section.data_size
        for s in f.iter_sections():
            if s['sh_type']!='SHT_PROGBITS' or s.data_size==0: continue
            v=s['sh_addr']
            if 0x40000000<=v<0x40060000: copy(v-0x40000000,s)
            if 0x3ff00000<=v<0x3ff20000: copy(v-0x3ff00000+0x40000,s)
        a=syms['_rom_store_table']-0x40000000
        b=syms['_data_end']-0x40000000
        assert a<b and (b-a)%16==0
        table={}
        for start,end,lma,flags in struct.iter_unpack('<IIII',image[a:b]):
            if start==end: continue
            assert end>start and start not in table and flags==0
            table[start]=(lma,end-start)
        count=0
        for s in f.iter_sections():
            if not s.name.startswith('.data') or s.data_size==0 or s['sh_type']!='SHT_PROGBITS': continue
            if s.name=='.data_btdm':
                slot=syms['_data_start_btdm_rom']-0x40000000
                assert syms['_data_end_btdm_rom']-0x40000000==slot+4
                lma=struct.unpack_from('<I',image,slot)[0]
            else:
                lma,n=table.pop(s['sh_addr'])
                assert n==s.data_size
            assert syms['_rom_store']<=lma and lma+s.data_size<=syms['_rodata_start']+0x140000
            copy(lma-0x40000000,s)
            count+=1
        assert not table and image[:syms['_text_end']-0x40000000]==next(p.data() for p in f.iter_segments() if p['p_paddr']==0x40000000)
        print('rev',rev,'initialized sections',count,'size',len(image),'sha256',sha(image))
        if rev==3:
            assert image==golden
            print('Exact match to independently supplied rev3 image')
        else:
            assert sha(image)=='8b41b9b114e110e373a58188e6e86b044719f3b4e6da0441c6e8b68b72986651'
            (out/'esp32c3-rom.bin').write_bytes(image)
