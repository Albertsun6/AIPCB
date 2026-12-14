"""Extract sparse typical values from the cited Murata plots. No PDF is redistributed."""
import hashlib
import io
import statistics
import subprocess
import sys
from pathlib import Path
from PIL import Image

if not __debug__:
    raise SystemExit('Run without -O')
folder = Path(sys.argv[1])
# Scale pages to 2300 px height, pixel origin upper left. Each rectangle gives
# left, right, top, bottom and the values at each endpoint. ESR axes use log10.
parts = [
    ('GRM21BR61C106KE15L', 'cbff15f882492b271b56fdd0d5db0c078c37f51006c38dc79092709062c5b6cc',
     (159,718,1279,1621,0,16,20,-100), (159,718,440,782,-60,100,40,-100), (967,1526,626,968,2,10,1,-3)),
    ('GRM188R71C105KA12D', '1996f0056211c611e5b55c6349836863c4cbd42a475de4243bdf141f744896d5',
     (222,745,1156,1431,0,16,20,-100), (222,745,373,647,-80,160,40,-100), (1010,1533,636,911,2,10,2,-3)),
    ('GRM188R71H104KA93D', '55e47836e62f2b06400ad3670516239e56b9bc2a3ba75965097047f3231fd92a',
     (166,718,1266,1559,0,50,20,-100), (166,718,427,720,-80,160,40,-100), (974,1526,613,906,2,10,2,-2))]

def render(pdf,page):
    result = subprocess.run(['pdftoppm','-singlefile','-scale-to','2300','-f',str(page),'-png',str(pdf)],
                            capture_output=True,check=True)
    for warning in result.stderr.decode().splitlines():
        if 'Bad block header in flate stream' not in warning:
            raise ValueError(warning)
    im=Image.open(io.BytesIO(result.stdout)).convert('RGB')
    assert im.size==(1778,2300)
    return im

def ordinate(im,limits,value):
    left,right,top,bottom,x0,x1,y0,y1=limits
    x=round(left+(right-left)*(value-x0)/(x1-x0))
    assert left<=x<=right
    hits=[]
    for i in range(x-2,x+3):
        for j in range(top,bottom+1):
            r,g,b=im.getpixel((i,j))
            if b-max(r,g)>50 and b>110:
                hits.append(j)
    assert len(hits)>=4 and max(hits)-min(hits)<=24
    return y0+(statistics.median(hits)-top)*(y1-y0)/(bottom-top)

print('part,bias_3V35_pct,bias_3V465_pct,bias_5V10_pct,temp_m40_pct,temp_25_pct,temp_85_pct,R_100k_mohm,R_1M_mohm')
for part,digest,dc,temp,esr in parts:
    f=folder/(part+'.pdf')
    assert hashlib.sha256(f.read_bytes()).hexdigest()==digest,part
    a,b=render(f,3),render(f,4)
    values=[ordinate(a,dc,x) for x in (3.35,3.465,5.1)]
    values.extend(ordinate(b,temp,t) for t in (-40,25,85))
    assert abs(values[4])<2
    values.extend(1000*10**ordinate(a,esr,x) for x in (5,6))
    print(part,*['%.2f'%v for v in values],sep=',')
