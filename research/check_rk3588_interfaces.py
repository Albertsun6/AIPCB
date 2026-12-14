"""Check proposed functional roles only. No electrical sign-off or hardware access."""
import csv
from pathlib import Path
import sys
from hashlib import sha256

matrix=Path(__file__).with_name("rk3588-interfaces.csv")
scenarios=("独立冷启","进入下载","串口调试","核心失电","外设失电")
pairs=dict(VIN="SUPPLY",GND="GND",PWR_REQ="POWER_KEY",RESET_REQ="RESET_KEY",
           ROM_REQ="ROM_KEY",OTG0_DP="USB_DP",OTG0_DM="USB_DM",HOST_PRESENT="VBUS_SENSE",
           UART_TX="BRIDGE_RX",UART_RX="BRIDGE_TX",BOOT_OBS="OBS_IN")


def expected(pin,mode):
    if pin=="GND":return "G/G"
    if mode=="核心失电":return "Z/Z"
    if pin=="VIN":return "I/O"
    if pin in ("PWR_REQ","RESET_REQ"):return "I/Z" if mode=="外设失电" else "I/O"
    if pin=="ROM_REQ":return "I/O" if mode=="进入下载" else "I/Z"
    if pin in ("OTG0_DP","OTG0_DM"):return "B/B" if mode=="进入下载" else "Z/Z"
    if pin=="HOST_PRESENT":return "I/O" if mode=="进入下载" else "Z/Z"
    if pin=="UART_RX":return "I/O" if mode=="串口调试" else "I/Z"
    if pin=="UART_TX":return "O/I" if mode=="串口调试" else "O/Z"
    if pin=="BOOT_OBS":return "O/Z" if mode=="外设失电" else "O/I"
    raise ValueError(pin)


def errors(rows,required=scenarios):
    problems=[]
    if any(not set(required).issubset(r) for r in rows):return ["工况缺失"]
    for column in ("核心板端","测试底板端"):
        names=[r[column] for r in rows]
        if len(set(names))!=len(names):problems.append("重复端点")
    if {r["核心板端"] for r in rows}!=set(pairs):problems.append("接口缺项")
    for r in rows:
        pin=r["核心板端"]
        if None in r or not (r["未定约束"] or "").strip():problems.append("未定约束缺失或列错位")
        if pairs.get(pin)!=r["测试底板端"]:
            problems.append("端点配对")
            continue
        for mode in scenarios:
            if r[mode]=="O/O":problems.append("双驱动")
            if r[mode]!=expected(pin,mode):problems.append(pin+" "+mode)
    return problems


baseline=matrix.read_bytes()
rows=list(csv.DictReader(baseline.decode().splitlines()))
if errors(rows):raise ValueError(errors(rows))
print("PROPOSAL",sha256(baseline).hexdigest(),len(rows),"roles x",len(scenarios),"states")
cases=[
    ("GND",None,None,"接口缺项"),("BOOT_OBS",None,None,"接口缺项"),
    ("ROM_REQ","测试底板端","RECOVERY_KEY","端点配对"),
    ("OTG0_DP","测试底板端","USB_DM","重复端点"),
    ("OTG0_DM","进入下载","Z/Z","OTG0_DM 进入下载"),
    ("RESET_REQ","进入下载","O/O","双驱动"),
    ("UART_TX","串口调试","O/O","双驱动"),
    ("UART_RX","核心失电","Z/O","UART_RX 核心失电"),
    ("ROM_REQ","独立冷启","I/O","ROM_REQ 独立冷启"),
    ("HOST_PRESENT","外设失电","I/O","HOST_PRESENT 外设失电"),
    ("OTG0_DM","未定约束",None,"未定约束缺失或列错位"),
]
for pin,field,value,reason in cases:
    bad=[r.copy() for r in rows]
    row=next(r for r in bad if r["核心板端"]==pin)
    if field:row[field]=value
    else:bad.remove(row)
    if reason not in errors(bad):raise ValueError(("missed",pin,reason))
    print("REJECT",pin,field or "delete",reason)
swapped=[r.copy() for r in rows]
for r in swapped:
    if r["核心板端"] in ("OTG0_DM","OTG0_DP"):
        r["测试底板端"]="USB_DP" if r["核心板端"]=="OTG0_DM" else "USB_DM"
if errors(swapped)!=["端点配对","端点配对"]:raise ValueError("polarity swap")
print("REJECT USB DP/DM swap with unique endpoints")
if errors(rows,scenarios+("虚构休眠",))!=["工况缺失"]:raise ValueError("missing required mode")
print("REJECT synthetic requirement for absent sleep state")
if matrix.read_bytes()!=baseline or errors(list(csv.DictReader(matrix.read_text().splitlines()))):
    raise ValueError("baseline changed")
print("RELOAD unchanged role checks after",len(cases)+2,"cases | pending:",sum(bool(r["未定约束"]) for r in rows))
if len(sys.argv)>1:
    from bs4 import BeautifulSoup
    source=BeautifulSoup(Path(sys.argv[1]).read_bytes(),"html.parser")
    rows={}
    for table in source.select("table"):
        header=[c.get_text(" ",strip=True) for c in table.find("tr").select("td,th")]
        if not header or header[0]!="Pin NUM" or "SOC pin" not in header:continue
        for tr in table.select("tr")[1:]:
            items=[c.get_text(" ",strip=True) for c in tr.select("td")]
            i=int(items[0])
            if i in rows:raise ValueError("duplicate reference pin")
            rows[i]=items[1:]
    sample={67:("RESET_L","M31","1V8"),77:("UART2_TX_M0","P29","3V3"),
            79:("UART2_RX_M0","R29","3V3"),193:("SARADC_VIN1_KEY/RECOVERY","AL16","1V8"),
            199:("PWRON_L","from RK806",""),233:("TYPEC0_USB20_VBUSDET","AM14",""),
            241:("TYPEC0_OTG_DM","AM12",""),243:("TYPEC0_OTG_DP","AL12","")}
    for i,ref in sample.items():
        if tuple(rows[i][:3])!=ref:raise ValueError(("reference changed",i))
    print("Toybrick explicit numbers",len(rows),"unlisted",sorted(set(range(1,315))-set(rows)))
    for i in (67,77,79,193,199,233,241,243,307,308):print(i," ".join(rows[i][:3]).strip())
    print("AM16 SOC column",sorted(i for i,row in rows.items() if row[1]=="AM16"))
