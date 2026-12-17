
# -*- coding: utf-8 -*-
"""tools/make_assets.py — 一次性资产烘焙脚本（仅开发期使用 Pillow，运行时零第三方依赖）

产出两张 PNG（tk.PhotoImage 原生支持，含 alpha）：
  assets/ui-bg-base.png  图层A：宣纸肌理 + 四重远山 + 淡月 + 远/中竹 + 雾带 + 风痕（不透明）
  assets/ui-panels.png   图层B：面板投影 + 半透明宣纸面板 + 双线发丝边 + Header + 全部静态文字/印章/落款 + 暗角（RGBA）

运行时图层顺序：A(底图) → 近景竹与飘叶(Canvas 矢量动画) → B(面板覆盖) → 控件(place 定位)。
重新生成：python tools/make_assets.py
"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math, os, random

random.seed(4242)
W, H = 1250, 760
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "assets")
os.makedirs(ASSETS, exist_ok=True)

PAPER=(244,242,234); PAPER_D=(232,231,220)
INK=(30,33,30); INK_MID=(88,96,88); INK_LT=(152,158,148)
GRN=(62,95,74); GRN_D=(46,74,56); GRN_LT=(232,238,228)
CARD=(250,249,243)
BAM_FAR=(158,168,152); BAM_MID=(92,106,90); BAM_NEAR=(36,48,36)

KAI  = lambda s: ImageFont.truetype(r"C:\Windows\Fonts\simkai.ttf", s)
XING = lambda s: ImageFont.truetype(r"C:\Windows\Fonts\STXINGKA.TTF", s)

# ============================================================ 图层 A：静态山水底图
A = Image.new("RGBA",(W,H),PAPER+(255,)); d = ImageDraw.Draw(A)
for _ in range(3000):
    x,y=random.randint(0,W-1),random.randint(0,H-1)
    d.point((x,y),fill=PAPER_D+(random.randint(4,12),))

def ridge(img, ybase, amp, color, alpha, seed, blur):
    dd = ImageDraw.Draw(img)
    pts=[(0,H)]
    for x in range(0,W+40,36):
        y = ybase + amp*math.sin(x/260+seed) + amp*0.45*math.sin(x/88+seed*2.3)
        pts.append((x,y))
    pts += [(W,H)]
    dd.polygon(pts, fill=color+(alpha,))
    return img.filter(ImageFilter.GaussianBlur(blur))
for args in [(240,34,INK_LT,30,11,5.0),(330,42,INK_MID,34,5,3.6),
             (430,44,INK_MID,48,21,2.4),(540,38,GRN_D,40,33,1.6)]:
    A.alpha_composite(ridge(Image.new("RGBA",(W,H),(0,0,0,0)),*args))

moon=Image.new("RGBA",(W,H),(0,0,0,0)); dmo=ImageDraw.Draw(moon)
dmo.ellipse([1030,14,1096,80],fill=(253,252,246,150))
dmo.ellipse([1030,14,1096,80],outline=INK_LT+(48,),width=1)
A.alpha_composite(moon.filter(ImageFilter.GaussianBlur(1.0)))

fog1=Image.new("RGBA",(W,H),(0,0,0,0)); dfog=ImageDraw.Draw(fog1)
for (fy,hgt,a) in [(196,54,105),(300,44,80),(410,36,60)]:
    dfog.rectangle([0,fy,W,fy+hgt],fill=PAPER+(a,))
A.alpha_composite(fog1.filter(ImageFilter.GaussianBlur(9)))

WIND=0.78
def leaf(dr,px,py,theta,L,w,color,alpha,curl=0):
    dx,dy=math.cos(theta),math.sin(theta); nx,ny=-dy,dx
    tip=(px+L*dx+curl*nx*0.55, py+L*dy+curl*ny*0.55)
    m1=(px+L*0.42*dx+w*nx, py+L*0.42*dy+w*ny)
    m2=(px+L*0.42*dx-w*nx, py+L*0.42*dy-w*ny)
    dr.polygon([(px,py),m1,tip,m2],fill=color+(alpha,))
def cluster(dr,px,py,n,wind,color,alpha,Lmin=14,Lmax=38):
    for k in range(n):
        spread=(k-(n-1)/2)*0.34+(random.random()-0.5)*0.24
        leaf(dr,px,py,wind+spread+(random.random()-0.5)*0.2,
             random.uniform(Lmin,Lmax),random.uniform(2.0,3.8),color,alpha,curl=random.uniform(-3,7))
def bamboo(dr,bx,ytop,ybot,width,color,alpha,leaf_n,sway,leaf_scale=1.0):
    segs=7; pts=[]
    for i in range(segs+1):
        t=i/segs
        pts.append((bx+math.sin(t*2.2+bx)*sway*t+sway*0.8*t*t, ytop+(ybot-ytop)*t))
    for i in range(segs):
        dr.line([pts[i],pts[i+1]],fill=color+(alpha,),width=max(1,int(width*(1-i*0.05))))
        nx,ny=pts[i+1]
        dr.line([(nx-width*0.7,ny),(nx+width*0.7,ny)],fill=color+(min(255,alpha+26),),width=2)
        if i%2==0 and i>0:
            side=1 if (i+int(abs(bx)))%2==0 else -1
            ex,ey=nx+side*26,ny-10
            dr.line([(nx,ny),(ex,ey)],fill=color+(alpha-25,),width=1)
            cluster(dr,ex,ey,max(2,leaf_n//3),WIND+(0.2 if side>0 else 0.45),color,alpha-8,
                    Lmin=int(12*leaf_scale),Lmax=int(32*leaf_scale))
    cluster(dr,pts[1][0],pts[1][1],leaf_n,WIND,color,alpha,Lmin=int(13*leaf_scale),Lmax=int(40*leaf_scale))
    cluster(dr,pts[0][0]+3,pts[0][1]+12,max(3,leaf_n//2),WIND+0.15,color,alpha-15,
            Lmin=int(11*leaf_scale),Lmax=int(32*leaf_scale))

far=Image.new("RGBA",(W,H),(0,0,0,0)); dfar=ImageDraw.Draw(far)
random.seed(51)
for bx in [228, 640, 986]:
    bamboo(dfar,bx,150,560,2,BAM_FAR,72,leaf_n=4,sway=4,leaf_scale=0.6)
A.alpha_composite(far.filter(ImageFilter.GaussianBlur(2.2)))

mid=Image.new("RGBA",(W,H),(0,0,0,0)); dmid=ImageDraw.Draw(mid)
random.seed(77)
for bx in [118, 356, 898, 1132]:
    bamboo(dmid,bx,60,H+10,5,BAM_MID,150,leaf_n=7,sway=8,leaf_scale=0.85)
A.alpha_composite(mid.filter(ImageFilter.GaussianBlur(0.6)))

fog2=Image.new("RGBA",(W,H),(0,0,0,0)); df2=ImageDraw.Draw(fog2)
for (fy,hgt,a) in [(560,50,66),(668,58,80)]:
    df2.rectangle([0,fy,W,fy+hgt],fill=PAPER+(a,))
A.alpha_composite(fog2.filter(ImageFilter.GaussianBlur(8)))

dwind=ImageDraw.Draw(A)
for (yy,x0,x1,amp) in [(150,240,860,10),(520,520,1200,8)]:
    pts=[(x,yy+amp*math.sin((x-x0)/95)) for x in range(x0,x1,6)]
    for i in range(len(pts)-1):
        t=i/len(pts); a=int(44*math.sin(math.pi*t))
        dwind.line([pts[i],pts[i+1]],fill=(255,255,255,a),width=2)

A.convert("RGB").save(os.path.join(ASSETS,"ui-bg-base.png"))
print("A saved:", os.path.getsize(os.path.join(ASSETS,"ui-bg-base.png")))

# ============================================================ 图层 B：面板与静态文字（RGBA）
B = Image.new("RGBA",(W,H),(0,0,0,0))
def panel(img,box,r,alpha=182,wash=None):
    lay=Image.new("RGBA",(W,H),(0,0,0,0)); dd=ImageDraw.Draw(lay)
    x0,y0,x1,y1=box
    sh=Image.new("RGBA",(W,H),(0,0,0,0)); dsh=ImageDraw.Draw(sh)
    dsh.rounded_rectangle([x0+2,y0+5,x1+2,y1+5],radius=r,fill=(58,64,54,50))
    lay.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)))
    dd=ImageDraw.Draw(lay)
    dd.rounded_rectangle(box,radius=r,fill=CARD+(alpha,),outline=INK_MID+(110,),width=1)
    dd.rounded_rectangle([x0+4,y0+4,x1-4,y1-4],radius=max(0,r-3),outline=INK_LT+(44,),width=1)
    if wash:
        for wb in wash: dd.rounded_rectangle(wb,radius=6,fill=CARD+(42,))
    img.alpha_composite(lay)

panel(B,[0,0,W,96],0,alpha=162)
panel(B,[16,112,376,744],12,alpha=180,wash=[[36,470,356,726]])
panel(B,[392,112,1234,744],12,alpha=180)
dB=ImageDraw.Draw(B)

# Header 静态元素
dB.text((26,22),"进位制转换步骤演示器",font=KAI(22),fill=INK+(255,))
dB.line([(28,56),(262,56)],fill=GRN+(180,),width=1)
sx,sy=296,20
random.seed(9)
dB.rounded_rectangle([sx,sy,sx+40,sy+40],radius=4,fill=GRN+(220,))
for _ in range(20):
    ex=random.choice([sx,sx+40]); ey=random.randint(sy,sy+40)
    dB.point((ex+random.randint(-1,1),ey),fill=PAPER+(100,))
for gi,ch in enumerate("逢二进一"):
    dB.text((sx+4+(gi%2)*19, sy+2+(gi//2)*19), ch, font=KAI(15), fill=(248,249,244,255))
dB.text((W-346,30),"计算机与专业基础研讨 · 小组逢二进一",font=KAI(11),fill=INK_MID+(255,))
dB.text((W-346,52),"除基取余 · 按权展开 · 分步可视化",font=KAI(11),fill=INK_LT+(255,))

# 左栏静态元素
p=20; cx0,cx1=16+p,376-p
dB.rounded_rectangle([cx0,129,cx0+7,136],radius=2,fill=GRN+(195,))
dB.text((cx0+14,123),"控 制 中 心",font=KAI(15),fill=INK+(255,))
dB.line([(cx0,150),(cx1,150)],fill=INK_LT+(105,),width=1)
dB.text((cx0,160),"输入数字",font=KAI(11),fill=INK_MID+(255,))
dB.rounded_rectangle([cx0,180,cx1,218],6,fill=(255,255,250,235),outline=INK_LT+(170,),width=1)
half=(cx1-cx0-10)//2
dB.text((cx0,232),"源进位制",font=KAI(11),fill=INK_MID+(255,))
dB.text((cx0+half+10,232),"目标进位制",font=KAI(11),fill=INK_MID+(255,))
for (bx0,bx1) in [(cx0,cx0+half),(cx0+half+10,cx1)]:
    dB.rounded_rectangle([bx0,250,bx1,282],6,fill=(255,255,250,225),outline=INK_LT+(150,),width=1)
dB.text((cx0,402),"播放速度",font=KAI(11),fill=INK_MID+(255,))
dB.rounded_rectangle([cx0,476,cx1,726],8,fill=(245,246,238,205),outline=INK_LT+(95,),width=1)
dB.text((cx0+10,482),"运 行 日 志",font=KAI(10),fill=INK_LT+(200,))

# 右栏静态元素
q=24; rx0=392+q; rx1=1234-q
dB.rounded_rectangle([rx0,131,rx0+7,138],radius=2,fill=GRN+(195,))
dB.text((rx1-92,712),"逢二进一 · 制",font=XING(14),fill=INK_MID+(235,))
dB.rounded_rectangle([rx1-22,714,rx1-4,732],radius=3,fill=GRN+(185,))
dB.text((rx1-18,716),"墨",font=KAI(11),fill=(248,250,244,255))

# 暗角
small=Image.new("L",(64,64),0); ds=ImageDraw.Draw(small)
ds.ellipse([-14,-14,78,78],fill=255)
mask=small.resize((W,H),Image.BILINEAR).filter(ImageFilter.GaussianBlur(18))
vig=Image.new("RGBA",(W,H),(70,76,66,0)); vig.putalpha(mask.point(lambda v:int(28*(1-v/255))))
B.alpha_composite(vig)

B.save(os.path.join(ASSETS,"ui-panels.png"))
print("B saved:", os.path.getsize(os.path.join(ASSETS,"ui-panels.png")))
