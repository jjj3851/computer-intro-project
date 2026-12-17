
# -*- coding: utf-8 -*-
"""tools/make_assets.py — 一次性资产烘焙脚本（仅开发期使用 Pillow，运行时零第三方依赖）

产出（assets/）：
  ui-bg-base.png / ui-panels.png        1x（1250x760，100% 缩放屏用）
  ui-bg-base@2x.png / ui-panels@2x.png  2x（2500x1520 高清母版，高缩放屏重采样用）

运行时图层顺序：A(底图) → 近景竹(Canvas 矢量动画) → B(面板 RGBA) → 控件(place 定位)。
重新生成：python tools/make_assets.py
"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "assets")
os.makedirs(ASSETS, exist_ok=True)

PAPER=(244,242,234); PAPER_D=(232,231,220)
INK=(30,33,30); INK_MID=(88,96,88); INK_LT=(152,158,148)
GRN=(62,95,74); GRN_D=(46,74,56)
CARD=(250,249,243)
BAM_FAR=(158,168,152); BAM_MID=(92,106,90)

def render(S):
    """按缩放系数 S 原生渲染整套资产（S=1 → 1250x760，S=2 → 2500x1520）。"""
    random.seed(4242)
    W, H = int(1250*S), int(760*S)
    m = lambda v: int(round(v*S))
    KAI  = lambda s: ImageFont.truetype(r"C:\Windows\Fonts\simkai.ttf", m(s))
    XING = lambda s: ImageFont.truetype(r"C:\Windows\Fonts\STXINGKA.TTF", m(s))

    # ============ 图层 A：静态山水 ============
    A = Image.new("RGBA",(W,H),PAPER+(255,)); d = ImageDraw.Draw(A)
    for _ in range(int(3000*S*S)):
        x,y=random.randint(0,W-1),random.randint(0,H-1)
        d.point((x,y),fill=PAPER_D+(random.randint(4,12),))

    def ridge(img, ybase, amp, color, alpha, seed, blur):
        dd = ImageDraw.Draw(img)
        pts=[(0,H)]
        for x in range(0,W+m(40),m(36)):
            y = m(ybase) + m(amp)*math.sin(x/(m(260) or 1)+seed) + m(amp)*0.45*math.sin(x/(m(88) or 1)+seed*2.3)
            pts.append((x,y))
        pts += [(W,H)]
        dd.polygon(pts, fill=color+(alpha,))
        return img.filter(ImageFilter.GaussianBlur(blur*S))
    for args in [(240,34,INK_LT,30,11,5.0),(330,42,INK_MID,34,5,3.6),
                 (430,44,INK_MID,48,21,2.4),(540,38,GRN_D,40,33,1.6)]:
        A.alpha_composite(ridge(Image.new("RGBA",(W,H),(0,0,0,0)),*args))

    moon=Image.new("RGBA",(W,H),(0,0,0,0)); dmo=ImageDraw.Draw(moon)
    dmo.ellipse([m(1030),m(14),m(1096),m(80)],fill=(253,252,246,150))
    dmo.ellipse([m(1030),m(14),m(1096),m(80)],outline=INK_LT+(48,),width=max(1,m(1)))
    A.alpha_composite(moon.filter(ImageFilter.GaussianBlur(1.0*S)))

    fog1=Image.new("RGBA",(W,H),(0,0,0,0)); dfog=ImageDraw.Draw(fog1)
    for (fy,hgt,a) in [(196,54,105),(300,44,80),(410,36,60)]:
        dfog.rectangle([0,m(fy),W,m(fy+hgt)],fill=PAPER+(a,))
    A.alpha_composite(fog1.filter(ImageFilter.GaussianBlur(9*S)))

    WIND=0.78
    def leaf(dr,px,py,theta,L,w,color,alpha,curl=0):
        dx,dy=math.cos(theta),math.sin(theta); nx,ny=-dy,dx
        tip=(px+L*dx+curl*nx*0.55, py+L*dy+curl*ny*0.55)
        m1=(px+L*0.42*dx+w*nx, py+L*0.42*dy+w*ny)
        m2=(px+L*0.42*dx-w*nx, py+L*0.42*dy-w*ny)
        dr.polygon([(px,py),m1,tip,m2],fill=color+(alpha,))
    def cluster(dr,px,py,n,wind,color,alpha,Lmin,Lmax):
        for k in range(n):
            spread=(k-(n-1)/2)*0.34+(random.random()-0.5)*0.24
            leaf(dr,px,py,wind+spread+(random.random()-0.5)*0.2,
                 random.uniform(Lmin,Lmax),random.uniform(2.0*S,3.8*S),color,alpha,
                 curl=random.uniform(-3*S,7*S))
    def bamboo(dr,bx,ytop,ybot,width,color,alpha,leaf_n,sway,leaf_scale=1.0):
        bx,ytop,ybot,width,sway = m(bx),m(ytop),m(ybot),max(1,m(width)),m(sway)
        Lmin,Lmax = m(12*leaf_scale),m(40*leaf_scale)
        segs=7; pts=[]
        for i in range(segs+1):
            t=i/segs
            pts.append((bx+math.sin(t*2.2+bx)*sway*t+sway*0.8*t*t, ytop+(ybot-ytop)*t))
        for i in range(segs):
            dr.line([pts[i],pts[i+1]],fill=color+(alpha,),width=max(1,int(width*(1-i*0.05))))
            nx,ny=pts[i+1]
            dr.line([(nx-width*0.7,ny),(nx+width*0.7,ny)],fill=color+(min(255,alpha+26),),width=max(1,m(2)))
            if i%2==0 and i>0:
                side=1 if (i+int(abs(bx)))%2==0 else -1
                ex,ey=nx+side*m(26),ny-m(10)
                dr.line([(nx,ny),(ex,ey)],fill=color+(alpha-25,),width=max(1,m(1)))
                cluster(dr,ex,ey,max(2,leaf_n//3),WIND+(0.2 if side>0 else 0.45),color,alpha-8,Lmin,int(m(32*leaf_scale)))
        cluster(dr,pts[1][0],pts[1][1],leaf_n,WIND,color,alpha,Lmin,Lmax)
        cluster(dr,pts[0][0]+m(3),pts[0][1]+m(12),max(3,leaf_n//2),WIND+0.15,color,alpha-15,Lmin,int(m(32*leaf_scale)))

    far=Image.new("RGBA",(W,H),(0,0,0,0)); dfar=ImageDraw.Draw(far)
    random.seed(51)
    for bx in [228, 640, 986]:
        bamboo(dfar,bx,150,560,2,BAM_FAR,72,leaf_n=4,sway=4,leaf_scale=0.6)
    A.alpha_composite(far.filter(ImageFilter.GaussianBlur(2.2*S)))

    mid=Image.new("RGBA",(W,H),(0,0,0,0)); dmid=ImageDraw.Draw(mid)
    random.seed(77)
    for bx in [118, 356, 898, 1132]:
        bamboo(dmid,bx,60,770,5,BAM_MID,150,leaf_n=7,sway=8,leaf_scale=0.85)
    A.alpha_composite(mid.filter(ImageFilter.GaussianBlur(0.6*S)))

    fog2=Image.new("RGBA",(W,H),(0,0,0,0)); df2=ImageDraw.Draw(fog2)
    for (fy,hgt,a) in [(560,50,66),(668,58,80)]:
        df2.rectangle([0,m(fy),W,m(fy+hgt)],fill=PAPER+(a,))
    A.alpha_composite(fog2.filter(ImageFilter.GaussianBlur(8*S)))

    dwind=ImageDraw.Draw(A)
    for (yy,x0,x1,amp) in [(150,240,860,10),(520,520,1200,8)]:
        pts=[(m(x),m(yy)+m(amp)*math.sin((x-x0)/95)) for x in range(x0,x1,6)]
        for i in range(len(pts)-1):
            t=i/len(pts); a=int(44*math.sin(math.pi*t))
            dwind.line([pts[i],pts[i+1]],fill=(255,255,255,a),width=max(1,m(2)))

    sfx = "" if S == 1 else "@{:g}x".format(S)
    A.convert("RGB").save(os.path.join(ASSETS,"ui-bg-base{}.png".format(sfx)))

    # ============ 图层 B：面板与静态文字 ============
    B = Image.new("RGBA",(W,H),(0,0,0,0))
    def panel(img,box,r,alpha=182,wash=None):
        lay=Image.new("RGBA",(W,H),(0,0,0,0)); dd=ImageDraw.Draw(lay)
        x0,y0,x1,y1=[m(v) for v in box]
        sh=Image.new("RGBA",(W,H),(0,0,0,0)); dsh=ImageDraw.Draw(sh)
        dsh.rounded_rectangle([x0+m(2),y0+m(5),x1+m(2),y1+m(5)],radius=m(r),fill=(58,64,54,50))
        lay.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5*S)))
        dd=ImageDraw.Draw(lay)
        dd.rounded_rectangle([x0,y0,x1,y1],radius=m(r),fill=CARD+(alpha,),outline=INK_MID+(110,),width=max(1,m(1)))
        dd.rounded_rectangle([x0+m(4),y0+m(4),x1-m(4),y1-m(4)],radius=max(0,m(r)-m(3)),outline=INK_LT+(44,),width=max(1,m(1)))
        if wash:
            for wb in wash:
                wx0,wy0,wx1,wy1=[m(v) for v in wb]
                dd.rounded_rectangle([wx0,wy0,wx1,wy1],radius=m(6),fill=CARD+(42,))
        img.alpha_composite(lay)

    panel(B,[0,0,1250,96],0,alpha=162)
    panel(B,[16,112,376,744],12,alpha=180,wash=[[36,470,356,726]])
    panel(B,[392,112,1234,744],12,alpha=180)
    dB=ImageDraw.Draw(B)

    dB.text((m(26),m(22)),"进位制转换步骤演示器",font=KAI(22),fill=INK+(255,))
    dB.line([(m(28),m(56)),(m(262),m(56))],fill=GRN+(180,),width=max(1,m(1)))
    sx,sy=m(296),m(20)
    random.seed(9)
    dB.rounded_rectangle([sx,sy,sx+m(40),sy+m(40)],radius=m(4),fill=GRN+(220,))
    for _ in range(20):
        ex=random.choice([sx,sx+m(40)]); ey=random.randint(sy,sy+m(40))
        dB.point((ex+random.randint(-m(1),m(1)),ey),fill=PAPER+(100,))
    for gi,ch in enumerate("逢二进一"):
        dB.text((sx+m(4)+(gi%2)*m(19), sy+m(2)+(gi//2)*m(19)), ch, font=KAI(15), fill=(248,249,244,255))
    dB.text((W-m(346),m(30)),"计算机与专业基础研讨 · 小组逢二进一",font=KAI(11),fill=INK_MID+(255,))
    dB.text((W-m(346),m(52)),"除基取余 · 按权展开 · 分步可视化",font=KAI(11),fill=INK_LT+(255,))

    cx0,cx1=m(36),m(356)
    dB.rounded_rectangle([cx0,m(129),cx0+m(7),m(136)],radius=m(2),fill=GRN+(195,))
    dB.text((cx0+m(14),m(123)),"控 制 中 心",font=KAI(15),fill=INK+(255,))
    dB.line([(cx0,m(150)),(cx1,m(150))],fill=INK_LT+(105,),width=max(1,m(1)))
    dB.text((cx0,m(160)),"输入数字",font=KAI(11),fill=INK_MID+(255,))
    dB.rounded_rectangle([cx0,m(180),cx1,m(218)],radius=m(6),fill=(255,255,250,235),outline=INK_LT+(170,),width=max(1,m(1)))
    half=(cx1-cx0-m(10))//2
    dB.text((cx0,m(232)),"源进位制",font=KAI(11),fill=INK_MID+(255,))
    dB.text((cx0+half+m(10),m(232)),"目标进位制",font=KAI(11),fill=INK_MID+(255,))
    for (bx0,bx1) in [(cx0,cx0+half),(cx0+half+m(10),cx1)]:
        dB.rounded_rectangle([bx0,m(250),bx1,m(282)],radius=m(6),fill=(255,255,250,225),outline=INK_LT+(150,),width=max(1,m(1)))
    dB.text((cx0,m(402)),"播放速度",font=KAI(11),fill=INK_MID+(255,))
    dB.rounded_rectangle([cx0,m(476),cx1,m(726)],radius=m(8),fill=(245,246,238,205),outline=INK_LT+(95,),width=max(1,m(1)))
    dB.text((cx0+m(10),m(482)),"运 行 日 志",font=KAI(10),fill=INK_LT+(200,))

    rx0,rx1=m(416),m(1210)
    dB.rounded_rectangle([rx0,m(131),rx0+m(7),m(138)],radius=m(2),fill=GRN+(195,))
    dB.text((W-m(92)-m(30),m(712)),"逢二进一 · 制",font=XING(14),fill=INK_MID+(235,))
    dB.rounded_rectangle([W-m(22)-m(20),m(714),W-m(4)-m(20),m(732)],radius=m(3),fill=GRN+(185,))
    dB.text((W-m(18)-m(20),m(716)),"墨",font=KAI(11),fill=(248,250,244,255))

    small=Image.new("L",(64,64),0); ds=ImageDraw.Draw(small)
    ds.ellipse([-14,-14,78,78],fill=255)
    mask=small.resize((W,H),Image.BILINEAR).filter(ImageFilter.GaussianBlur(18*S))
    vig=Image.new("RGBA",(W,H),(70,76,66,0)); vig.putalpha(mask.point(lambda v:int(28*(1-v/255))))
    B.alpha_composite(vig)
    B.save(os.path.join(ASSETS,"ui-panels{}.png".format(sfx)))
    print("S={}: A+B saved".format(S),
          os.path.getsize(os.path.join(ASSETS,"ui-bg-base{}.png".format(sfx))),
          os.path.getsize(os.path.join(ASSETS,"ui-panels{}.png".format(sfx))))

if __name__ == "__main__":
    scales = [float(a) for a in sys.argv[1:]] or [1, 1.25, 1.5, 1.75, 2]
    for S in scales:
        render(S)
