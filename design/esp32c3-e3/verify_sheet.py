"""Independent numbered terminals from the vendor tables. No CAD generator import."""
import sys, xml.etree.ElementTree as ET
from pathlib import Path
if not __debug__: raise SystemExit('Do not disable assertions')
d=Path(__file__).resolve().parent
def check(path):
    root=ET.parse(path)
    net={}
    for n in root.findall('.//net'):
        for node in n.findall('node'):
            k=node.attrib['ref']+'.'+node.attrib['pin']
            assert k not in net
            label=n.attrib['name'].lstrip('/')
            net[k]='-' if label.startswith('unconnected-') else label
    comp={n.attrib['ref']:n.findtext('value') for n in root.findall('.//comp')}
    types={n.get('ref')+'.'+n.get('pin'):n.get('pintype') for n in root.findall('.//net/node')}
    for ref in ('U4','U7','U9','U10','U12'):
        assert types[ref+'.4']=='open_collector'
    for ref in ('X1','RA1'):
        assert root.find(f'.//comp[@ref="{ref}"]/property[@name="exclude_from_board"]') is not None
    pins={
      'R5':('499','U_TX TX_F'),'R17':('47k','V33 TX_F'),
      'RA1':('2k2','BR_VIO BR_RX'),
      'U2':('TPS7A8300ARGRR','V33 V33 FB - - GND - GND - GND GND - SOFT HOLD HOLD HOLD HOLD GND V33 V33'),
      'U4':('TPS3703A5500DSER','VIN5 HOLD DELAY EN GND EXT_OK'),
      'U5':('REF3425IDBVR','GND GND HOLD HOLD REF REF'),
      'U6':('TLV3601DBVR','FAST_OK GND SCALED REF HOLD'),
      'U7':('SN74LVC1G07DBVR','- FAST_OK GND EN V33'),
      'U8':('SN74LVC1G97DBVR','V33 GND BR_TX U_RX V33 BR_VIO'),
      'U9':('SN74LVC1G07DBVR','- TX_F GND BR_RX V33'),
      'U10':('SN74LVC1G07DBVR','- FAST_OK GND DIS V33'),
      'U11':('SN74LVC1G17DBVR','- MEM GND EXT_OK HOLD'),
      'U12':('SN74LVC1G07DBVR','- EXT_OK GND EN V33'),
      'R15':('33k','HOLD MEM'),'R16':('680','MEM DIS'),
      'C24':('220p','MEM GND'),'C25':('100n','HOLD GND'),'C26':('100n','V33 GND'),
      'J1':('5V IN','VIN5 GND'),'J2':('UART 3V3','BR_VIO BR_RX BR_TX GND'),
      'X1':('C3 interface','V33 GND EN U_RX U_TX'),'D2':('STPS2L25U','HOLD VIN5'),
      'SW1':('RESET','GND GND KEY KEY'),
      'R3':('4k7','V33 EN'),'R4':('100','EN KEY'),'R9':('560','V33 GND'),
      'R10':('130','VIN5 GND'),'R11':('261','V33 SCALED'),'R12':('1k','SCALED GND'),
      'R13':('33k','BR_VIO GND'),'R14':('33k','BR_TX GND')}
    for i in range(1,23):
        if i<=3: a,b='10u','HOLD'
        elif i==4:a,b='330u','HOLD'
        elif i<=10:a,b='10u','V33'
        elif i==11:a,b='100n','SOFT'
        elif i==12:a,b='1u','REF'
        elif i<=14:a,b='100n','DELAY'
        elif i<=17:a,b='100n','HOLD'
        else:a,b='100n','V33'
        pins['C'+str(i)]=(a,b+' GND')
    pins['C23']=('10n','FB V33')
    expected={f'{ref}.{i}':n for ref,(val,nets) in pins.items() for i,n in enumerate(nets.split(),1)}
    expected['U2.EP']='GND'
    def match(values,actual):
        assert values=={k:v[0] for k,v in pins.items()},'part'
        assert actual==expected,('pin',sorted(set(expected.items())^set(actual.items()))[:8])
    match(comp,net)
    print(len(comp),'symbols',len(net),'terminals including NC, endpoint match')
    for k,v in [('R5.2','U_TX'),('R17.1','BR_VIO'),('RA1.1','V33'),('RA1.2','-'),('D2.1','VIN5'),('U2.6','-'),('U2.11','-'),('U4.1','HOLD'),('U6.3','REF'),('U7.4','FAST_OK'),('J2.1','HOLD'),('U8.1','BR_TX'),('U9.4','U_TX'),('C13.1','EN'),('U11.2','DIS'),('U12.4','MEM'),('U2.EP','-'),('R13.2','V33')]:
        try: match(comp,{**net,k:v})
        except AssertionError as e: assert e.args[0][0]=='pin'
        else: raise AssertionError(k)
        print('REJECT',k,v)
    try:match({**comp,'U2':'TPS7A8301ARGRR'},net)
    except AssertionError as e:assert str(e)=='part'
    else:raise AssertionError('accepted wrong voltage family')
    print('REJECT 8301A package function substitution')
    return comp,net
if __name__=='__main__': check(sys.argv[1] if len(sys.argv)>1 else d/'cad/control.xml')
