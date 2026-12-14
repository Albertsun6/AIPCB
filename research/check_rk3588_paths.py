"""ROCK 5B drawing labels and synthetic evidence tests. No hardware access."""
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import sys
from check_rk3588_byte import hashes

# Reference page groups, not pin assignments for the new board.
labels = {
    "K-04": {(13,25): ["EMMC_CLKOUT","EMMC_CMD","EMMC_RSTN","EMMC_DATA_STROBE"]+
                        ["EMMC_D"+str(i) for i in range(8)]},
    "K-05": {(14,29): ["TYPEC0_OTG_DP","TYPEC0_OTG_DM"], (15,): ["BOOT_SARADC_IN0","USB (MASKROM MODE)"]},
    "K-06": {(5,11): ["UART2_TX_M0","UART2_RX_M0"]},
}


def check_labels(pages, key):
    return [(i,label) for group,words in labels[key].items() for i in group for label in words
            if not re.search(r"(?<!\w)"+re.escape(label)+r"(?!\w)",pages[i-1])]


def compare(expected, observed):
    # Exercise a proposed record format only. Unreported facts are not positive evidence.
    if any(k in observed and observed[k]!=v for k,v in expected.items()):return "REJECT"
    if not expected.keys()<=observed.keys():return "UNKNOWN"
    return "MATCH"


def verify(key,expected,negatives):
    if compare(expected,expected)!="MATCH":raise ValueError(key)
    for k,v in negatives.items():
        if compare(expected,{**expected,k:v})!="REJECT":raise ValueError((key,k))
    for k in expected:
        if compare(expected,{i:v for i,v in expected.items() if i!=k})!="UNKNOWN":
            raise ValueError(("missing",key,k))
    print(key,"synthetic only | REJECT",",".join(negatives),"| single omissions",len(expected),"| no measurements:",compare(expected,{}))


if __name__=="__main__":
    if len(sys.argv)!=3:sys.exit("Usage: check_rk3588_paths.py v1423.pdf v1450.pdf")
    for path,digest,version in zip(sys.argv[1:],hashes,["1.423","1.45"]):
        raw=Path(path).read_bytes()
        if sha256(raw).hexdigest()!=digest:raise ValueError("wrong revision")
        doc=subprocess.check_output(["pdftotext","-layout","-","-"],input=raw).decode()
        pages=[" ".join(p.upper().split()) for p in doc.split("\f")]
        for key,spec in labels.items():
            missing=check_labels(pages,key)
            if missing:raise ValueError((version,key,missing))
            group,words=next(iter(spec.items()))
            i=group[-1]
            bad=pages.copy()
            bad[i-1]=bad[i-1].replace(words[0],"REMOVED")
            if check_labels(bad,key)!=[(i,words[0])]:raise ValueError("missed label")
            print(version,key,"drawing labels matched | REJECT deleted",words[0],"page",i)
    verify("K-04",dict(source="local",power="cold",external="absent",prompt="reply"),
           dict(source="carrier",power="warm",external="host",prompt="first-line"))
    verify("K-05",dict(first="maskrom",write="written",readback="match",reboot="independent"),
           dict(first="loader",write="enumerated-only",readback="mismatch",reboot="host-attached"))
    verify("K-06",dict(tx="log",rx="target-reply",unplugged="cold-boot",power="independent"),
           dict(tx="garbled",rx="echo-only",unplugged="fails",power="adapter"))
