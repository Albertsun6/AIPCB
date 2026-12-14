"""Read-only preflight for pinned public references, no target-board electrical verdict."""
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from check_rk3588_byte import hashes

# Page, x coordinate of ball numbers in these two PDFs, independently read assignments.
groups = [
    (11,311,"XIN_24M XOUT_24M","R34 T34"),
    (11,583,"NPOR_u SDMMC_DET PMUIO1_1V8","M31 P31 N28"),
    (11,457,"UART2_TX_M0 UART2_RX_M0 PMUIO2_1V8 PMUIO2","P29 R29 R27 P28"),
    (13,300,"EMMC_D0 EMMC_D1 EMMC_D2 EMMC_D3 EMMC_D4 EMMC_D5 EMMC_D6 EMMC_D7","Y33 W33 V32 AA33 Y32 AA32 W32 V33"),
    (13,300,"EMMC_CMD EMMC_CLKOUT EMMC_DATA_STROBE EMMC_RSTN EMMCIO_1V8","W34 V34 Y34 AA34 V26"),
    (14,634,"TYPEC0_USB20_OTG_DP TYPEC0_USB20_OTG_DM TYPEC0_USB20_OTG_ID TYPEC0_USB20_VBUSDET","AL12 AM12 AL14 AM14"),
    (14,634,"USB20_DVDD_0V75 USB20_AVDD_1V8 USB20_AVDD_3V3","AH10 AG11 AJ10"),
    (15,579,"SARADC_IN0_BOOT SARADC_IN1 SARADC_AVDD_1V8","AM16 AL16 AH18"),
]
rails = dict(PMUIO1_1V8="VCC1V8_PMU_DDR_S3", PMUIO2_1V8="VCC1V8_PMU_DDR_S3",PMUIO2="VCC_3V3_S3",
             EMMCIO_1V8="VCC_1V8_S3",USB20_DVDD_0V75="VDDA_0V75_S0",USB20_AVDD_1V8="VCCA_1V8_S0",
             USB20_AVDD_3V3="VCCA_3V3_S0",SARADC_AVDD_1V8="VCCA_1V8_S0")
pins={n:b for _,_,names,balls in groups for n,b in zip(names.split(),balls.split())}


def drawing(raw):
    xml=subprocess.check_output(["pdftotext","-bbox","-f","11","-l","15","-","-"],input=raw)
    pages=list(ET.fromstring(xml).iterfind(".//{*}page"))
    found,supplies={},{}
    for page,xpin,names,_ in groups:
        words=[(float(w.get("xMin")),float(w.get("yMin")),w.text) for w in pages[page-11].iterfind(".//{*}word")]
        for name in names.split():
            y,=[b for a,b,t in words if t==name and (a<xpin or name.startswith("X"))
                and (name!="PMUIO2" or a>400)]
            found[name],=[t for a,b,t in words if abs(a-xpin)<1 and -5<b-y<-2 and re.fullmatch("[A-Z]{1,2}[0-9]{1,2}",t)]
            if name in rails:
                supplies[name],=[t for a,b,t in words if a>xpin and -2<b-y<1 and t.startswith(("VCC","VDD"))]
    return found,supplies


def verify(name,condition):
    if not condition:raise ValueError(name)
    print("PASS",name)


def timing(last_stable_us,release_us,valid_cycles,min_wait=1000,min_cycles=100):
    # Only two partial requirements. No assumed ADC sample edge.
    if (last_stable_us is not None and release_us is not None and release_us-last_stable_us<min_wait
        or valid_cycles is not None and valid_cycles<min_cycles):return "REJECT"
    return "UNKNOWN" if None in (last_stable_us,release_us,valid_cycles) else "TWO_LIMITS_ONLY"


def selection(change,required_stable_interval):
    # Single simulated transition only, no measured or inferred sampling window.
    if required_stable_interval is None:return "UNKNOWN"
    start,end=required_stable_interval
    if start>end:raise ValueError("reversed window")
    return "REJECT" if start<=change<=end else "OUTSIDE_TEST_WINDOW"


if __name__=="__main__":
    if len(sys.argv)!=5:sys.exit("expected ROCK5B 1.423.pdf 1.45.pdf rk3588s-pinctrl.dtsi rk3588.c")
    digests=hashes+["31d8f0526c55286ad5ae13017bb3b51522b1500b044021b3d54835154fe649f2",
                    "c7491bec90088fe1c48a8cee771c33ec0656b45000bd43453a93e781f6ac4dc8"]
    raw=[Path(p).read_bytes() for p in sys.argv[1:]]
    verify("4 pinned inputs",[sha256(d).hexdigest() for d in raw]==digests)
    for data,rev in zip(raw[:2],["1.423","1.45"]):
        f,s=drawing(data)
        verify(f"ROCK 5B {rev} {len(pins)} balls and {len(rails)} rail labels",f==pins and s==rails)
        for a,b in [("SARADC_IN0_BOOT","SARADC_IN1"),("UART2_TX_M0","UART2_RX_M0"),
                    ("TYPEC0_USB20_OTG_DP","TYPEC0_USB20_OTG_DM"),("EMMC_CMD","EMMC_CLKOUT")]:
            bad={**f,a:f[b],b:f[a]}
            verify("reject swap "+a+" "+b,{k for k in pins if bad.get(k)!=pins[k]}=={a,b})
        verify("reject PMUIO2 misidentified as 1V8",{**s,"PMUIO2":s["PMUIO2_1V8"]}!=rails)
    mux=raw[2].decode()
    fields={f"emmc_d{i}":f"2 RK_PD{i} 1" for i in range(8)}
    fields.update({n:f"2 RK_PA{i} 1" for i,n in enumerate(["emmc_cmd","emmc_clkout","emmc_data_strobe","emmc_rstn"])})
    fields.update(uart2_tx_m0="0 RK_PB5 10",uart2_rx_m0="0 RK_PB6 10")
    verify("14 Rockchip kernel mux fields", all(re.search(r"/\* "+k+r" \*/\s*<"+v+" ",mux) for k,v in fields.items()))
    verify("UART2 M0 U-Boot TX/RX",all(re.search(r"GPIO0B"+n+r"_UART2_"+d+r"_M0\s*=\s*10,",raw[3].decode())
                                          for n,d in [("5","TX"),("6","RX")]))
    print("LEVEL3 ideal V",round(float(Fraction(18,10)*51/151),5),"not an approved voltage band")
    print("100 nominal cycles us",str(Fraction(100,24)),"at 24 MHz")
    for cond,out in [((0,1000,100),"TWO_LIMITS_ONLY"),((100,1099,2000),"REJECT"),
                     ((0,2000,4*24),"REJECT"),((0,1500,None),"UNKNOWN"),((None,1500,120),"UNKNOWN")]:
        verify(str(cond)+" "+out,timing(*cond)==out)
    verify("synthetic review: reset limits met + selection UNKNOWN at release",
           timing(0,20,7,20,7)=="TWO_LIMITS_ONLY" and selection(20,None)=="UNKNOWN")
    verify("synthetic known window rejects transition",selection(20,(18,22))=="REJECT")
    verify("cold reset boundary does not establish selection",timing(0,1000,100)=="TWO_LIMITS_ONLY"
           and selection(1000,None)=="UNKNOWN")
    verify("known fault despite missing cycles",timing(0,999,None)=="REJECT")
