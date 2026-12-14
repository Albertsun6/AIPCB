"""Render just the local geometric evidence. SuperPixelElectronics, CC BY-NC-SA 4.0."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageColor
import cv2
import numpy as np
import math
from rk3588_return import CROP, TICK, read_inputs, render, connected, ring, at

data,vias,signals,holes,routes=read_inputs()
step=.005
out=Image.new('RGB',(1620,1150),'#F2F5F9')
draw=ImageDraw.Draw(out)
ink='#152B41'
navy='#0D253B'
white='#FFFFFF'
colors={'DQ4':'#FFBD53','DQ5':'#9FEDFF'}
def text(x,y,t,size=23,c=ink):
    draw.text((x,y),t,font=ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc',size),fill=c)
def swatch(x,y,c,t):
    draw.rounded_rectangle((x,y+5,x+22,y+21),radius=4,fill=c)
    text(x+31,y,t,21)
text(54,31,'RK3588  |  DQ4、DQ5 换层与邻层铜区',42)
text(55,97,'同一局部，顶视图。两图均叠加 L4 走线中心线。虚线为孔心连线，不表示实际回流。',24)
x0,y0=48,41
scale=60
ground='#307B69'
dq='#356791'
pmu='#A04468'
unassigned='#627084'
def render_layer(layer):
    img,_=render(data[layer],layer,CROP,step)
    for h in holes:
        cv2.circle(img,at([u*TICK for u in h],CROP,step),round(.0118*25.4/2/step),0,-1)
    cc=connected(img)
    names={}
    for p,n in vias.items():
        if all(a+.30<u<b-.30 for u,a,b in zip(p,CROP,CROP[2:])):
            i=ring(cc,p,CROP,step)
            if i>0:names.setdefault(i,set()).add(n)
    a,b=at((x0,y0),CROP,step)
    size=round(12/step)
    area=cc[b:b+size,a:a+size][::-1]
    palette=np.full((cc.max()+1,3),ImageColor.getrgb(unassigned),np.uint8)
    palette[0]=ImageColor.getrgb(navy)
    for i,net in names.items():
        for name,col in [('GND',ground),('VDDQ_DDR',dq),('VCC1V8_PMU_DDR_S3',pmu)]:
            if net=={name}:palette[i]=ImageColor.getrgb(col)
    return Image.fromarray(palette[area]).resize((720,720),Image.Resampling.LANCZOS)

def xy(p):
    return round(left+scale*(p[0]-x0)),round(933-scale*(p[1]-y0))
for left,layer in [(55,5),(845,3)]:
    text(left,159,'L5  |  与 L2 共用的地通孔' if layer==5 else 'L3  |  紧邻 L4 的电源铜',30)
    out.paste(render_layer(layer),(left,213))
    for n,c in colors.items():
        for a,b in routes[n,4]:
            draw.line((xy(a),xy(b)),fill=c,width=5)
    for key,p in sorted(signals.items()):
        x,y=xy(p)
        c=colors[key[:3]]
        if layer==5:
            q=min((v for v,n in vias.items() if n=='GND'),key=lambda v:math.dist(p,v))
            u,v=xy(q)
            for t in np.arange(0.,1.,.105):
                draw.line([(x+(u-x)*i,y+(v-y)*i) for i in [t,t+.05]],fill=white,width=2)
            draw.ellipse((u-12,v-12,u+12,v+12),outline=white,width=3)
            tx,ty=(u+20,v-14) if key.endswith('U9') else (u+20,v-13)
            text(tx,ty,f'{math.dist(p,q):.3f}',20,white)
        draw.ellipse((x-11,y-11,x+11,y+11),fill=navy,outline=c,width=4)
        if key.endswith('U8'):text(x-125,y-13,key,20,c)
    if layer==3:
        for name,pt,offset in [('A',(52.8174,50.66),(-40,-8)),('B',(53.75,51.6164),(-7,-48)),('C',(54.60,51.6164),(10,-48))]:
            x,y=xy(pt)
            draw.ellipse((x-7,y-7,x+7,y+7),fill=white,outline=navy,width=2)
            text(x+offset[0],y+offset[1],name,24,white)
    draw.line((left+548,896,left+668,896),fill=white,width=4)
    text(left+581,860,'2 mm',20,white)
swatch(55,956,colors['DQ4'],'DQ4')
swatch(174,956,colors['DQ5'],'DQ5')
swatch(294,956,ground,'GND')
text(425,956,'白圈为地孔，距离单位 mm',21)
swatch(845,956,dq,'VDDQ_DDR')
swatch(1032,956,pmu,'VCC1V8_PMU_DDR_S3')
swatch(1347,956,unassigned,'其他铜')
text(55,1019,'A → B → C 跨过两道分隔，DQ4 在紫红色区域的投影约 1.15 mm。深色为无铜或钻孔。',24)
text(55,1080,'SuperPixelElectronics  ·  69064b64  ·  CC BY-NC-SA 4.0     |     AiPCB 本地测量图     |     X 48–60 mm，Y 41–53 mm',20,'#435A73')
out.save(Path(__file__).resolve().parents[1]/'boards'/'rk3588-return.png')
