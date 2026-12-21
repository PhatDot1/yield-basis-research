"""Run from the repository root with Pillow and Windows Segoe UI fonts."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
from math import sqrt
import json
out=Path('docs')
out.mkdir(exist_ok=True)
bg='#091927'; fg='#F4F7F9'; dim='#AFC2D2'; sea='#54E1C0'; gold='#FFB46B'; grid='#284053'
def label(x,y,t,size=25,c=fg,b=False,a='lm'):
    font=ImageFont.truetype('segoeui'+('b' if b else '')+'.ttf',size*2)
    d.text((x*2,y*2),t,font=font,fill=c,anchor=a)
def line(x,y,u,v,c=grid,w=1):
    d.line((2*x,2*y,2*u,2*v),fill=c,width=2*w)
def start(n,title,desc):
    global im,d
    im=Image.new('RGB',(3200,2000),bg)
    d=ImageDraw.Draw(im)
    label(64,53,'ELLIPTIC   /   RESEARCH',23,sea,True)
    label(1536,53,'YIELD BASIS     •     '+n,22,dim,True,'rm')
    line(64,92,1536,92)
    label(64,152,title,54,fg,True)
    label(66,219,desc,28,dim)
def save(name,foot):
    line(64,898,1536,898)
    label(64,947,foot,23,dim)
    label(1536,947,'ellipticdefi.com',23,sea,True,'rm')
    im.resize((1600,1000),Image.Resampling.LANCZOS).save(out/(name+'.png'))
start('01','Why 2× leverage still leaves a tracking gap','One interval between resets. All three positions start with $1 of equity.')
X=lambda r:130+805*(r-.5)
Y=lambda v:827-(v-.4)*410
for i in range(4,17,2):
    y=Y(i/10)
    line(130,y,935,y)
    label(112,y,f'{i/10:.1f}',23,dim,False,'rm')
for i in range(5,16):
    x=X(i/10)
    line(x,Y(.4),x,Y(1.6))
    label(x,853,f'{i/10:.1f}',21,dim,False,'mm')
label(130,296,'Ending equity ($)',23,dim)
label(935,880,'Asset price ratio r',21,dim,False,'rm')
r=[.5+i/800 for i in range(801)]
curves=[(lambda x:x,fg,'Asset'),(sqrt,gold,'LP'),(lambda x:2*sqrt(x)-1,sea,'2× LP')]
points=lambda f:[(X(x)*2,Y(f(x))*2) for x in r]
d.polygon(points(curves[0][0])+points(curves[2][0])[::-1],fill='#26645F')
for j,(f,c,name) in enumerate(curves):
    d.line(points(f),fill=c,width=8)
    x=530+135*j
    line(x,296,x+30,296,c,4)
    label(x+40,296,name,22,c,True)
line(994,284,994,856)
label(1044,313,'TRACKING SHORTFALL',23,sea,True)
label(1044,390,'(√r − 1)²',60,fg,True)
label(1044,453,'As a share of starting equity',24,dim)
for i,row in enumerate([('Asset','2× LP','Gap'),('−36%','−40%','4%'),('−19%','−20%','1%'),('0%','0%','0%'),('+21%','+20%','1%'),('+44%','+40%','4%')]):
    y=540+i*56
    line(1044,y+29,1536,y+29)
    for j,t in enumerate(row):
        label([1160,1350,1520][j],y,t,25 if i else 22,dim if not i else (sea if j==2 else fg),True,'rm')
save('tracking-gap','Constant-product illustration without fees or financing. The shaded gap compares the asset with the 2× LP.')
start('02','How closely did the BTC figures reproduce?','BTCUSDT  •  964,720 one-minute candles  •  January 2023 to October 2024')
data=json.load(open('data/results/figures.json'))
ref=json.load(open('data/paper_readoff.json'))
label(64,307,'ANNUALISED VALUES',23,dim,True)
for j,(text,c) in enumerate([('Paper chart reading',gold),('Recomputed',sea)]):
    x=900+j*350
    line(x,307,x+34,307,c,10)
    label(x+50,307,text,24,c,True)
for i,(title,sub,a,b) in enumerate([('Growth in √(xy)','Fig. 3   /   0.3% fee',ref['fig3']['0.003'],data['fig3']['0.003']),('Tracking loss','Fig. 7b   /   0.5% fee, averaged oracle',ref['fig7b']['0.005'],data['fig7b']['ema600']['0.005']['loss'])]):
    y=440+200*i
    label(64,y-18,title,32,fg,True)
    label(64,y+30,sub,23,dim)
    for j,(v,c) in enumerate([(a,gold),(b,sea)]):
        h=y-26+52*j
        line(520,h,520+v*14500,h,c,26)
        label(545+v*14500,h,f'{v:.4f}',26,c,True)
for i in range(7):
    x=520+145*i
    line(x,752,x,766)
    label(x,793,f'{i/100:.2f}',21,dim,False,'mm')
line(520,752,1390,752)
label(64,856,'Figure 7a reproduced only on the plateau. Wide thresholds produced too few resets for comparison.',25,fg)
save('btc-comparison','Source: Egorov (2025), figures 3 and 7b, and Elliptic Research calculations from Binance candles.')
