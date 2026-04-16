"""
Apple Shooter v4 — Golden Hour Orchard Edition
pip install pygame  then  python apple_shooter.py

Controls:
  Hold LMB    -> Charge power
  Release LMB -> Fire
  1/2/3       -> Difficulty
  R           -> Restart
  ESC         -> Quit
"""

import pygame, math, sys, random

# ── Config ────────────────────────────────────────────────
W, H      = 1100, 650
FPS       = 60
TITLE     = "Apple Shooter - Golden Hour Orchard"
GY        = H - 100
AX        = 115
TX        = 855
ASPD_MIN  = 9
ASPD_MAX  = 22
CHARGE_T  = 1.3
ARR_START = 6

DIFF = {
    1: dict(wind=0.00, ys=0,  xs=0,  gcd=0,  lbl="EASY",   shd=False),
    2: dict(wind=0.05, ys=25, xs=0,  gcd=12, lbl="MEDIUM", shd=False),
    3: dict(wind=0.10, ys=45, xs=28, gcd=7,  lbl="HARD",   shd=True ),
}

# ── Colour System: Golden Hour Orchard ───────────────────
SKY_TOP   = ( 42,  36,  80)
SKY_MID   = (140,  80, 140)
SKY_HOR   = (230, 130,  60)
SKY_GLOW  = (255, 190,  80)

GR_TOP    = ( 72, 120,  48)
GR_MID    = ( 55,  95,  35)
GR_DARK   = ( 38,  65,  22)
MT_FAR    = ( 70,  60, 100)
MT_MID    = ( 55,  90,  55)
TR_DARK   = ( 28,  72,  28)
TR_MID    = ( 40, 100,  38)
TR_LIGHT  = ( 58, 132,  48)

SKIN      = (255, 213, 170)
HAIR      = ( 70,  42,  18)
SHIRT_A   = ( 52, 110, 185)
SHIRT_T   = (185,  62,  40)
PANTS     = ( 40,  52, 108)
SHOES     = ( 32,  22,  12)

APPLE_C   = (210,  38,  38)
APPLE_SH  = (255, 120, 110)
A_LEAF    = ( 42, 165,  42)
A_STEM    = ( 95,  58,  20)
GOLD_A    = (255, 195,  18)
GOLD_SH   = (255, 238,  90)
BOW_C     = (138,  88,  40)
BOW_STR   = (225, 205, 160)
AR_SHFT   = (185, 138,  72)
AR_TIP    = (190, 185, 175)
AR_FEAT   = (215,  92,  50)

# UI text / panel colours (the key improvement)
TH        = (255, 238, 180)   # heading: warm cream
TB        = (210, 225, 195)   # body:    sage-cream
TD        = (135, 155, 118)   # dim:     muted sage
TA        = (255, 195,  50)   # accent:  amber
TG        = (120, 220, 100)   # good:    fresh green
TW        = (255, 165,  50)   # warn:    orange
TR        = (230,  72,  72)   # danger:  red
SHLD      = (100, 185, 255)
GUST_C    = (255, 158,  42)


# ── Helpers ───────────────────────────────────────────────
def lc(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def clamp(v, lo, hi):
    return max(lo, min(hi, v))

def dtxt(surf, txt, font, col, x, y, anchor="topleft"):
    img = font.render(txt, True, col)
    r   = img.get_rect(**{anchor: (x, y)})
    surf.blit(img, r)

def dsh(surf, txt, font, col, x, y, anchor="topleft", sc=(0,0,0), so=2):
    s = font.render(txt, True, sc)
    r = s.get_rect(**{anchor: (x+so, y+so)})
    surf.blit(s, r)
    dtxt(surf, txt, font, col, x, y, anchor)

def draw_panel(surf, x, y, w, h, fill=(18,40,18,210), border=(90,160,60,180), r=10, bw=2):
    ps = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(ps, fill,   (0,0,w,h), border_radius=r)
    pygame.draw.rect(ps, border, (0,0,w,h), bw, border_radius=r)
    surf.blit(ps, (x, y))


# ── Particle ──────────────────────────────────────────────
class Particle:
    def __init__(self, x, y, col, sz=(3,7), sp=(2,6)):
        self.x, self.y = float(x), float(y)
        a = random.uniform(0, 2*math.pi)
        s = random.uniform(*sp)
        self.vx   = math.cos(a)*s
        self.vy   = math.sin(a)*s - 2.2
        self.col  = col
        self.life = random.uniform(0.45, 0.95)
        self.maxl = self.life
        self.r    = random.randint(*sz)

    @property
    def alive(self): return self.life > 0

    def update(self, dt):
        self.x += self.vx; self.y += self.vy
        self.vy += 0.20; self.life -= dt

    def draw(self, s):
        t = max(0, self.life/self.maxl)
        r = max(1, int(self.r*t))
        pygame.draw.circle(s, lc((160,160,160), self.col, t), (int(self.x), int(self.y)), r)


class Popup:
    def __init__(self, x, y, txt, col, font):
        self.x, self.y = float(x), float(y)
        self.txt=txt; self.col=col; self.font=font
        self.life=1.4; self.maxl=1.4

    @property
    def alive(self): return self.life > 0

    def update(self, dt): self.y -= 1.5; self.life -= dt

    def draw(self, s):
        t   = max(0, self.life/self.maxl)
        img = self.font.render(self.txt, True, self.col)
        sh2 = self.font.render(self.txt, True, (0,0,0))
        sh2.set_alpha(int(200*t)); img.set_alpha(int(255*t))
        r = img.get_rect(center=(int(self.x), int(self.y)))
        s.blit(sh2, (r.x+2, r.y+2)); s.blit(img, r)


# ── Arrow ─────────────────────────────────────────────────
class Arrow:
    LEN = 54
    def __init__(self, x, y, ang, spd, get_wind):
        self.x, self.y = float(x), float(y)
        self.vx = math.cos(ang)*spd; self.vy = math.sin(ang)*spd
        self.get_wind = get_wind; self.ang = ang; self.alive = True

    def update(self):
        w = self.get_wind()
        self.vx += w; self.vy += 0.18
        self.x  += self.vx; self.y += self.vy
        self.ang = math.atan2(self.vy, self.vx)
        if self.x > W+30 or self.x < -30 or self.y > H+30:
            self.alive = False

    def tip(self):
        return (self.x + math.cos(self.ang)*self.LEN*0.5,
                self.y + math.sin(self.ang)*self.LEN*0.5)

    def tail(self):
        return (self.x - math.cos(self.ang)*self.LEN*0.5,
                self.y - math.sin(self.ang)*self.LEN*0.5)

    def draw(self, s):
        tx,ty = self.tip(); bx,by = self.tail()
        pygame.draw.line(s,(80,55,20),(int(bx+1),int(by+1)),(int(tx+1),int(ty+1)),4)
        pygame.draw.line(s, AR_SHFT, (int(bx),int(by)),(int(tx),int(ty)),4)
        pr  = self.ang+math.pi/2
        pts = [(tx,ty),
               (tx-math.cos(self.ang)*14+math.cos(pr)*5,
                ty-math.sin(self.ang)*14+math.sin(pr)*5),
               (tx-math.cos(self.ang)*14-math.cos(pr)*5,
                ty-math.sin(self.ang)*14-math.sin(pr)*5)]
        pygame.draw.polygon(s, AR_TIP, [(int(a),int(b)) for a,b in pts])
        for sg in (1,-1):
            fx = bx+math.cos(self.ang+sg*0.6)*(-16)
            fy = by+math.sin(self.ang+sg*0.6)*(-16)
            pygame.draw.line(s, AR_FEAT,(int(bx),int(by)),(int(fx),int(fy)),3)


# ── Archer ────────────────────────────────────────────────
class Archer:
    def __init__(self):
        self.x, self.y = AX, GY; self.ang = -0.3

    def bow_origin(self):
        return (self.x+20, self.y-97)

    def update_aim(self, mx, my):
        bx,by = self.bow_origin(); self.ang = math.atan2(my-by, mx-bx)

    def draw(self, s, mx, my, charging=False, power=0.0):
        self.update_aim(mx, my)
        x,y = self.x,self.y; ang = self.ang
        pygame.draw.ellipse(s,(32,68,18),(x-24,y-7,48,13))
        pygame.draw.line(s,PANTS,(x,y-57),(x-11,y),8)
        pygame.draw.line(s,PANTS,(x,y-57),(x+11,y),8)
        pygame.draw.ellipse(s,SHOES,(x-19,y-9,19,11))
        pygame.draw.ellipse(s,SHOES,(x+2, y-9,19,11))
        pygame.draw.line(s,SHIRT_A,(x,y-57),(x,y-112),10)
        bx,by = self.bow_origin()
        pygame.draw.line(s,SKIN,(x,y-102),(int(bx),int(by)),6)
        self._bow(s,bx,by,ang,power)
        pa = ang+math.pi; pd = 28+int(power*20)
        px2 = bx+math.cos(pa)*pd; py2 = by+math.sin(pa)*pd
        pygame.draw.line(s,SKIN,(x,y-102),(int(px2),int(py2)),6)
        pygame.draw.circle(s,SKIN,(x,y-127),21)
        pygame.draw.circle(s,HAIR,(x,y-143),15)
        pygame.draw.circle(s,(20,20,20),(x+11,y-127),4)
        pygame.draw.circle(s,(255,255,255),(x+12,y-128),1)
        if charging: self._pwrmeter(s,power)

    def _bow(self,s,bx,by,ang,power):
        pr=ang+math.pi/2; bh=38
        p1=(bx+math.cos(pr)*bh, by+math.sin(pr)*bh)
        p2=(bx-math.cos(pr)*bh, by-math.sin(pr)*bh)
        cd=11+int(power*15); pts=[]
        for i in range(15):
            t=i/14
            px2=p1[0]+(p2[0]-p1[0])*t; py2=p1[1]+(p2[1]-p1[1])*t
            b=math.sin(t*math.pi)*cd
            px2+=math.cos(ang+math.pi)*b; py2+=math.sin(ang+math.pi)*b
            pts.append((int(px2),int(py2)))
        if len(pts)>1: pygame.draw.lines(s,BOW_C,False,pts,5)
        pb=ang+math.pi; pd=power*16
        mx2=int((p1[0]+p2[0])/2+math.cos(pb)*pd)
        my2=int((p1[1]+p2[1])/2+math.sin(pb)*pd)
        pygame.draw.line(s,BOW_STR,(int(p1[0]),int(p1[1])),(mx2,my2),2)
        pygame.draw.line(s,BOW_STR,(int(p2[0]),int(p2[1])),(mx2,my2),2)

    def _pwrmeter(self,s,p):
        bx2,by2,bw,bh = 20,GY-145,18,105
        ps=pygame.Surface((bw+6,bh+6),pygame.SRCALPHA)
        pygame.draw.rect(ps,(10,28,10,220),(0,0,bw+6,bh+6),border_radius=8)
        pygame.draw.rect(ps,(70,130,50,180),(0,0,bw+6,bh+6),2,border_radius=8)
        s.blit(ps,(bx2-3,by2-3))
        fh=int(bh*p)
        if fh>0:
            col=lc(TG,TA,p*2) if p<0.5 else lc(TA,TR,(p-0.5)*2)
            fs=pygame.Surface((bw,fh),pygame.SRCALPHA)
            pygame.draw.rect(fs,(*col,230),(0,0,bw,fh),border_radius=5)
            s.blit(fs,(bx2,by2+bh-fh))
        for i in range(1,4):
            ty3=by2+bh-int(bh*i/4)
            pygame.draw.line(s,(180,200,160),(bx2,ty3),(bx2+bw,ty3),1)
        f=pygame.font.SysFont("Consolas",11,bold=True)
        s.blit(f.render("PWR",True,TB),(bx2-1,by2+bh+6))


# ── Target ────────────────────────────────────────────────
class Target:
    CH=132; AR=15
    def __init__(self,diff,gold=False,ox=0):
        self.bx=TX+ox; self.by=GY
        self.x=float(self.bx); self.y=float(self.by)
        self.diff=diff; self.gold=gold
        d=DIFF[diff]; self.ys=d['ys']; self.xs=d['xs']
        self.t=random.uniform(0,6.28)
        self.shd_en=d['shd'] and not gold
        self.shielded=False; self.shd_t=0.0
        self.shd_dur=1.8; self.shd_cd=random.uniform(3,7); self.shd_cdt=0.0

    def head_top(self): return (int(self.x), int(self.y)-self.CH-2)

    def apple_c(self):
        hx,hy=self.head_top(); return (hx, hy-self.AR)

    def body_rect(self):
        return pygame.Rect(int(self.x)-19, int(self.y)-self.CH, 38, self.CH)

    def update(self,dt):
        self.t+=dt*1.5
        self.y=self.by+math.sin(self.t)*self.ys
        self.x=self.bx+math.cos(self.t*0.65)*self.xs
        if self.shd_en:
            if self.shielded:
                self.shd_t+=dt
                if self.shd_t>=self.shd_dur:
                    self.shielded=False; self.shd_t=0; self.shd_cdt=0
            else:
                self.shd_cdt+=dt
                if self.shd_cdt>=self.shd_cd:
                    self.shielded=True; self.shd_t=0; self.shd_cd=random.uniform(3,7)

    def draw(self,s):
        x,y=int(self.x),int(self.y)
        pygame.draw.ellipse(s,(32,68,18),(x-24,y-7,48,13))
        pygame.draw.line(s,PANTS,(x,y-57),(x-13,y),8)
        pygame.draw.line(s,PANTS,(x,y-57),(x+13,y),8)
        pygame.draw.ellipse(s,SHOES,(x-23,y-9,20,11))
        pygame.draw.ellipse(s,SHOES,(x+5, y-9,20,11))
        pygame.draw.line(s,SHIRT_T,(x,y-57),(x,y-112),10)
        pygame.draw.line(s,SKIN,(x,y-102),(x-32,y-88),7)
        pygame.draw.line(s,SKIN,(x,y-102),(x+32,y-88),7)
        pygame.draw.circle(s,SKIN,(x,y-127),21)
        pygame.draw.arc(s,HAIR,(x-21,y-151,42,32),0,math.pi,7)
        for ex in (x-8,x+8):
            pygame.draw.circle(s,(20,20,20),(ex,y-128),4)
            pygame.draw.circle(s,(255,255,255),(ex+1,y-129),1)
        for ex,da in ((x-8,-3),(x+8,3)):
            pygame.draw.line(s,HAIR,(ex-4,y-137),(ex+4,y-137+da),3)
        pygame.draw.ellipse(s,(30,10,10),(x-6,y-116,12,10))
        # apple
        ax,ay=self.apple_c()
        ac=GOLD_A if self.gold else APPLE_C
        sh=GOLD_SH if self.gold else APPLE_SH
        lf=(58,178,58) if self.gold else A_LEAF
        pygame.draw.line(s,A_STEM,(ax,ay-self.AR+3),(ax+5,ay-self.AR-8),3)
        pygame.draw.polygon(s,lf,[(ax+5,ay-self.AR-8),(ax+15,ay-self.AR-11),(ax+9,ay-self.AR-2)])
        pygame.draw.circle(s,ac,(ax,ay),self.AR)
        pygame.draw.circle(s,sh,(ax-5,ay-5),6)
        if self.gold:
            gs=pygame.Surface((70,70),pygame.SRCALPHA)
            pygame.draw.circle(gs,(255,215,40,50),(35,35),32)
            s.blit(gs,(ax-35,ay-35))
        if self.shielded:
            rs=60; pulse=0.5+0.5*math.sin(self.shd_t*9); al=int(50+55*pulse)
            ss2=pygame.Surface((rs*2+6,rs*2+6),pygame.SRCALPHA)
            pygame.draw.circle(ss2,(*SHLD,al),(rs+3,rs+3),rs,5)
            pygame.draw.circle(ss2,(255,255,255,int(al*0.35)),(rs+3,rs+3),rs-7,2)
            s.blit(ss2,(x-rs-3,y-165-rs+62))
            f2=pygame.font.SysFont("Consolas",13,bold=True)
            lbl=f2.render("SHIELD",True,(150,205,255))
            dsh(s,"SHIELD",f2,(150,205,255),x-lbl.get_width()//2,y-230)


# ── Wind ──────────────────────────────────────────────────
class Wind:
    def __init__(self,base,gust_cd):
        self.base=base; self.cur=base; self.gcd=gust_cd
        self.gtimer=0.0; self.gactive=False
        self.gval=0.0; self.gdur=0.0; self.gelapse=0.0

    def update(self,dt):
        if self.gcd==0: return
        if self.gactive:
            self.gelapse+=dt
            if self.gelapse>=self.gdur:
                self.gactive=False; self.gelapse=0; self.gtimer=0
        else:
            self.gtimer+=dt
            if self.gtimer>=self.gcd:
                self.gactive=True; self.gelapse=0
                self.gdur=random.uniform(0.7,1.8)
                sg=random.choice([-1,1])
                self.gval=sg*random.uniform(abs(self.base)*1.5,abs(self.base)*3)
        self.cur=self.base+(self.gval if self.gactive else 0)

    def get(self): return self.cur/FPS

    def reset(self,base,gust_cd):
        self.base=base; self.cur=base; self.gcd=gust_cd
        self.gtimer=0; self.gactive=False


# ── Background ────────────────────────────────────────────
def make_bg():
    surf=pygame.Surface((W,H))
    rng=random.Random(99)

    # sky gradient
    for y in range(H):
        t=y/H
        if t<0.35:   col=lc(SKY_TOP, SKY_MID, t/0.35)
        elif t<0.65: col=lc(SKY_MID, SKY_HOR, (t-0.35)/0.30)
        else:        col=lc(SKY_HOR, SKY_GLOW,(t-0.65)/0.35)
        pygame.draw.line(surf,col,(0,y),(W,y))

    # stars
    for _ in range(60):
        sx=rng.randint(0,W); sy=rng.randint(0,int(H*0.30))
        br=rng.randint(140,230)
        pygame.draw.circle(surf,(br,br,min(255,br+20)),(sx,sy),1)

    # sun halo + disc
    sux,suy=180,115
    for r2,a2 in [(90,20),(72,38),(58,60)]:
        gs2=pygame.Surface((r2*2,r2*2),pygame.SRCALPHA)
        pygame.draw.circle(gs2,(255,215,80,a2),(r2,r2),r2)
        surf.blit(gs2,(sux-r2,suy-r2))
    pygame.draw.circle(surf,(255,240,130),(sux,suy),46)
    pygame.draw.circle(surf,(255,252,200),(sux,suy),36)
    for i in range(14):
        a2=i*(math.pi*2/14); r1,r2=50,68
        pygame.draw.line(surf,(255,230,100),
            (int(sux+math.cos(a2)*r1),int(suy+math.sin(a2)*r1)),
            (int(sux+math.cos(a2)*r2),int(suy+math.sin(a2)*r2)),2)

    # clouds
    for grp in [[(310,78,30),(340,68,40),(370,78,30)],
                [(710,62,26),(742,52,36),(774,62,26)],
                [(530,108,22),(555,100,28),(580,108,22)]]:
        for cx,cy,cr in grp:
            pygame.draw.circle(surf,(255,235,195),(cx,cy),cr)
            pygame.draw.circle(surf,(255,245,215),(cx-4,cy-4),max(1,cr-5))

    # mountains
    mf=[(0,GY-70),(70,GY-200),(155,GY-135),(260,GY-255),(380,GY-175),
        (475,GY-225),(555,GY-145),(640,GY-185),(710,GY-95),(W,GY-70),(W,H),(0,H)]
    pygame.draw.polygon(surf,MT_FAR,mf)
    mm=[(0,GY-38),(110,GY-125),(230,GY-75),(340,GY-155),(445,GY-95),
        (525,GY-138),(625,GY-78),(705,GY-48),(W,GY-28),(W,H),(0,H)]
    pygame.draw.polygon(surf,MT_MID,mm)

    # ground
    pygame.draw.rect(surf,GR_TOP, (0,GY-4,W,8))
    pygame.draw.rect(surf,GR_MID, (0,GY,  W,H-GY))
    pygame.draw.rect(surf,GR_DARK,(0,GY+68,W,H-GY-68))

    # grass tufts
    for gx in range(0,W,13):
        hh=rng.randint(5,13); splay=rng.uniform(-0.4,0.4)
        col=rng.choice([(78,195,55),(62,170,44),(90,200,60)])
        pygame.draw.line(surf,col,(gx,GY),(int(gx+splay*hh),GY-hh),2)
        pygame.draw.line(surf,(52,148,36),(gx+5,GY),(int(gx+5+splay*hh),GY-hh+2),2)

    def apple_tree(tx,th,lr,n=5):
        tw=max(10,lr//4)
        pygame.draw.rect(surf,(110,72,32),(tx-tw//2,GY-th,tw,th))
        for i in range(3):
            ky=GY-int(th*(0.25*i+0.15))
            pygame.draw.line(surf,(80,50,20),(tx-tw//2,ky),(tx+tw//2,ky),1)
        base_y=GY-th-lr//2+10
        for ox2,oy2,cr2,cc2 in [(0,0,lr,TR_DARK),
                                  (-lr//3,-lr//2+4,lr-5,TR_MID),
                                  ( lr//3,-lr//2+8,lr-3,TR_MID),
                                  (0,-lr+4,lr-8,TR_LIGHT)]:
            pygame.draw.circle(surf,cc2,(tx+ox2,base_y+oy2),cr2)
        for _ in range(n):
            aox2=rng.randint(-lr+8,lr-8); aoy2=rng.randint(-8,lr-12)
            ac2=rng.choice([APPLE_C,(195,50,30),(225,175,20)])
            ax2=tx+aox2; ay2=base_y+aoy2
            pygame.draw.circle(surf,ac2,(ax2,ay2),7)
            pygame.draw.circle(surf,(255,120,110),(ax2-2,ay2-2),3)
            pygame.draw.line(surf,A_STEM,(ax2,ay2-7),(ax2+2,ay2-12),2)

    for bx3,bh3,blr3,bna3 in [(205,72,28,4),(252,68,25,3),(420,80,32,4),
                                (468,74,28,3),(598,66,26,3),(952,76,30,4),
                                (1005,72,27,3),(1060,68,25,3)]:
        apple_tree(bx3,bh3,blr3,bna3)

    # fence
    fy=GY-38
    for fx in range(198,985,52):
        pygame.draw.rect(surf,(155,98,48),(fx,fy,9,38))
        pygame.draw.rect(surf,(130,80,38),(fx+2,fy,5,38))
        pygame.draw.rect(surf,(175,115,55),(fx-1,fy-4,11,5))
    pygame.draw.rect(surf,(178,112,58),(198,fy+5, 788,7))
    pygame.draw.rect(surf,(155, 98,48),(198,fy+18,788,7))

    # big flanking trees
    apple_tree(192,135,55,8)
    apple_tree(958,130,52,8)

    # fallen apples
    for _ in range(14):
        fx2=rng.randint(195,965); fy2=GY+rng.randint(6,32)
        ac3=rng.choice([APPLE_C,(195,50,30),(225,80,20)])
        pygame.draw.circle(surf,ac3,(fx2,fy2),5)
        pygame.draw.circle(surf,(255,120,110),(fx2-1,fy2-1),2)

    # dirt path
    pygame.draw.ellipse(surf,(105,152,62),(AX-55,GY-3,110,14))
    return surf


# ── Game ──────────────────────────────────────────────────
class Game:
    def __init__(self):
        pygame.init()
        self.screen=pygame.display.set_mode((W,H))
        pygame.display.set_caption(TITLE)
        self.clock=pygame.time.Clock()
        self.fXL=pygame.font.SysFont("Impact",  66)
        self.fLG=pygame.font.SysFont("Impact",  38)
        self.fMD=pygame.font.SysFont("Consolas",22,bold=True)
        self.fSM=pygame.font.SysFont("Consolas",16)
        self.fXS=pygame.font.SysFont("Consolas",13,bold=True)
        self.diff=1; self.hi_score=0
        self.state="menu"; self.bg=make_bg()
        self._reset()

    def _reset(self):
        self.archer=Archer(); self.targets=[]; self.arrow=None
        self.parts=[]; self.popups=[]
        self.score=0; self.shots=0; self.arrows=ARR_START
        self.combo=0; self.maxcombo=0
        self.msg=""; self.msgt=0.0
        self.charging=False; self.charge_t=0.0
        d=DIFF[self.diff]; sg=random.choice([-1,1])
        bw=sg*random.uniform(0,d['wind'])
        self.wind=Wind(bw,d['gcd'])
        self._new_round()

    def _new_round(self):
        self.arrow=None; self.targets=[Target(self.diff)]
        if self.score>=3 and random.random()<0.38:
            ox=random.choice([-105,105])
            self.targets.append(Target(self.diff,gold=True,ox=ox))
        d=DIFF[self.diff]; sg=random.choice([-1,1])
        bw=sg*random.uniform(0,d['wind'])
        self.wind.reset(bw,d['gcd'])

    def _setmsg(self,txt,dur=1.5): self.msg=txt; self.msgt=dur

    def handle_events(self):
        for ev in pygame.event.get():
            if ev.type==pygame.QUIT: pygame.quit(); sys.exit()
            elif ev.type==pygame.KEYDOWN:
                k=ev.key
                if k==pygame.K_ESCAPE: pygame.quit(); sys.exit()
                if k==pygame.K_r: self._reset(); self.state="playing"
                if k==pygame.K_1: self.diff=1
                if k==pygame.K_2: self.diff=2
                if k==pygame.K_3: self.diff=3
                if k in(pygame.K_RETURN,pygame.K_SPACE):
                    if self.state!="playing": self._reset(); self.state="playing"
            elif ev.type==pygame.MOUSEBUTTONDOWN and ev.button==1:
                if self.state!="playing":
                    self._reset(); self.state="playing"
                elif (self.arrow is None or not self.arrow.alive) and self.arrows>0:
                    self.charging=True; self.charge_t=0.0
            elif ev.type==pygame.MOUSEBUTTONUP and ev.button==1:
                if self.state=="playing" and self.charging:
                    self.charging=False
                    self._fire(clamp(self.charge_t/CHARGE_T,0.05,1.0))

    def _fire(self,power):
        if self.arrows<=0: return
        if self.arrow is not None and self.arrow.alive: return
        mx,my=pygame.mouse.get_pos()
        bx,by=self.archer.bow_origin()
        ang=math.atan2(my-by,mx-bx)
        spd=ASPD_MIN+power*(ASPD_MAX-ASPD_MIN)
        self.arrow=Arrow(bx,by,ang,spd,self.wind.get)
        self.shots+=1; self.arrows-=1

    def update(self,dt):
        if self.state!="playing": return
        if self.charging: self.charge_t=min(self.charge_t+dt,CHARGE_T)
        self.wind.update(dt)
        for t in self.targets: t.update(dt)
        self.parts =[p for p in self.parts  if p.alive]
        self.popups=[p for p in self.popups if p.alive]
        for p in self.parts:  p.update(dt)
        for p in self.popups: p.update(dt)
        if self.msgt>0: self.msgt-=dt
        if self.arrow is not None:
            if self.arrow.alive:
                self.arrow.update(); self._collide()
            else:
                self.arrow=None; self._check_empty()

    def _check_empty(self):
        if self.arrows<=0 and(self.arrow is None or not self.arrow.alive):
            self.state="outofarrows"

    def _collide(self):
        if self.arrow is None or not self.arrow.alive: return
        tx2,ty2=self.arrow.tip()
        for tgt in list(self.targets):
            ax,ay=tgt.apple_c()
            if math.hypot(tx2-ax,ty2-ay)<tgt.AR+5:
                if tgt.shielded:
                    self.arrow.alive=False; self.arrow=None
                    for _ in range(14): self.parts.append(Particle(tx2,ty2,SHLD,(2,5),(1,4)))
                    self._setmsg("SHIELD BLOCKED!",1.0); self.combo=0
                    self._check_empty(); return
                self.arrow.alive=False; self.arrow=None
                self.combo+=1; self.maxcombo=max(self.maxcombo,self.combo)
                pts=(2 if tgt.gold else 1)*min(self.combo,5)
                self.score+=pts
                if self.score>self.hi_score: self.hi_score=self.score
                if self.score%2==0: self.arrows+=1
                ac=GOLD_A if tgt.gold else APPLE_C
                lc2=(58,178,58) if tgt.gold else A_LEAF
                for _ in range(26): self.parts.append(Particle(ax,ay,ac))
                for _ in range(12): self.parts.append(Particle(ax,ay,lc2))
                sl="GOLDEN! " if tgt.gold else ""
                cl=f"x{min(self.combo,5)} COMBO! " if self.combo>1 else ""
                pc=TA if tgt.gold else(TW if self.combo>1 else TG)
                self.popups.append(Popup(ax,ay-30,f"{sl}{cl}+{pts}",pc,self.fMD))
                self.targets.remove(tgt)
                if not self.targets: self._new_round()
                return
            if tgt.body_rect().collidepoint(int(tx2),int(ty2)):
                self.arrow.alive=False; self.arrow=None
                for _ in range(24): self.parts.append(Particle(tx2,ty2,TR))
                self.state="gameover"; return

    def draw(self):
        self.screen.blit(self.bg,(0,0))
        if self.state=="menu":
            self._draw_menu(); pygame.display.flip(); return
        mx,my=pygame.mouse.get_pos()
        self._draw_guide(mx,my)
        pwr=clamp(self.charge_t/CHARGE_T,0,1) if self.charging else 0.0
        self.archer.draw(self.screen,mx,my,self.charging,pwr)
        for t in self.targets: t.draw(self.screen)
        if self.arrow and self.arrow.alive: self.arrow.draw(self.screen)
        for p in self.parts:  p.draw(self.screen)
        for p in self.popups: p.draw(self.screen)
        self._draw_wind_hud()
        self._draw_hud()
        if self.msgt>0:
            fade=clamp(self.msgt,0,1)
            c=lc(TD,TH,fade)
            dsh(self.screen,self.msg,self.fLG,c,W//2,140,anchor="center")
        self._crosshair(mx,my,pwr if self.charging else 0)
        if self.state=="gameover":
            self._endscreen("GAME  OVER",TR,"You shot the person!","(x_x)")
        elif self.state=="outofarrows":
            self._endscreen("OUT OF ARROWS",TW,"You ran out of arrows.",f"Final score: {self.score}")
        pygame.display.flip()

    def _draw_guide(self,mx,my):
        if self.arrow and self.arrow.alive: return
        bx,by=self.archer.bow_origin()
        ang=math.atan2(my-by,mx-bx)
        pwr=clamp(self.charge_t/CHARGE_T,0,1) if self.charging else 0.5
        spd=ASPD_MIN+pwr*(ASPD_MAX-ASPD_MIN)
        vx=math.cos(ang)*spd; vy=math.sin(ang)*spd
        px,py=float(bx),float(by)
        gs=pygame.Surface((W,H),pygame.SRCALPHA); w=self.wind.get()
        for i in range(80):
            vx+=w; vy+=0.18; px+=vx; py+=vy
            if i%3==0:
                al=max(0,115-i*2)
                pygame.draw.circle(gs,(255,210,100,al),(int(px),int(py)),2)
            if px>W or py>H+10: break
        self.screen.blit(gs,(0,0))

    def _draw_wind_hud(self):
        pw,ph=210,56; px2=W//2-pw//2; py2=8
        draw_panel(self.screen,px2,py2,pw,ph,
                   fill=(12,30,12,200),border=(70,130,48,180),r=10)
        dtxt(self.screen,"WIND",self.fXS,TD,W//2-14,py2+8)
        cx,cy=W//2+22,py2+22; w=self.wind.cur; bl=int(w*440)
        col=GUST_C if self.wind.gactive else((80,155,230) if w<0 else(230,105,58))
        pygame.draw.line(self.screen,TD,(cx-58,cy),(cx+58,cy),2)
        if abs(bl)>1:
            pygame.draw.line(self.screen,col,(cx,cy),(cx+bl,cy),4)
            tip=cx+bl; sg=1 if bl>0 else -1
            pygame.draw.polygon(self.screen,col,[(tip,cy),(tip-sg*8,cy-5),(tip-sg*8,cy+5)])
        else:
            lb=self.fXS.render("CALM",True,TG); self.screen.blit(lb,(cx-lb.get_width()//2,cy-8))
        if self.wind.gactive:
            dtxt(self.screen,"GUST!",self.fXS,GUST_C,W//2-20,py2+38)

    def _draw_hud(self):
        # Left panel — score
        draw_panel(self.screen,8,8,190,155,
                   fill=(10,26,10,208),border=(65,125,45,178),r=10)
        dsh(self.screen,f"{self.score}",self.fXL,TA,18,10,sc=(70,44,0),so=3)
        dtxt(self.screen,"SCORE",self.fXS,TD,18,78)
        if self.combo>1:
            cc=TW if self.combo<4 else TR
            dsh(self.screen,f"x{min(self.combo,5)} COMBO",self.fMD,cc,18,94)
        else:
            dtxt(self.screen,"no combo yet",self.fXS,TD,18,97)
        if self.shots>0:
            acc=self.score*100//self.shots
            dtxt(self.screen,f"Shots {self.shots}  Acc {acc}%",self.fXS,TB,18,123)
        else:
            dtxt(self.screen,f"Shots {self.shots}",self.fXS,TB,18,123)
        pygame.draw.line(self.screen,(65,125,45),(18,143),(188,143),1)
        dtxt(self.screen,f"Best: {self.hi_score}",self.fXS,TD,18,148)

        # Right panel — arrows + difficulty
        draw_panel(self.screen,W-202,8,194,125,
                   fill=(10,20,35,208),border=(55,110,172,178),r=10)
        dc={1:TG,2:TA,3:TR}
        dsh(self.screen,DIFF[self.diff]['lbl'],self.fLG,dc[self.diff],W-197,10)
        ac=TG if self.arrows>3 else(TA if self.arrows>1 else TR)
        dsh(self.screen,f"{self.arrows}",self.fXL,ac,W-197,44,sc=(0,0,0),so=2)
        dtxt(self.screen,"ARROWS LEFT",self.fXS,TD,W-197,112)
        # pip icons
        for i in range(min(self.arrows,10)):
            xi=W-197+i*17; yi=113
            pygame.draw.line(self.screen,AR_SHFT,(xi,yi+14),(xi,yi+4),2)
            pygame.draw.polygon(self.screen,AR_TIP,[(xi,yi),(xi-3,yi+6),(xi+3,yi+6)])
        if self.arrows>10:
            dtxt(self.screen,f"+{self.arrows-10}",self.fXS,TW,W-197+170,113)
        if self.maxcombo>1:
            dtxt(self.screen,f"best x{min(self.maxcombo,5)}",self.fXS,TD,W-197,94)

        # Bottom hint bar
        draw_panel(self.screen,W//2-330,H-32,660,26,
                   fill=(10,24,10,188),border=(55,105,40,152),r=8)
        dtxt(self.screen,
             "Hold to charge power  *  Release to fire  *  1/2/3 Difficulty  *  R Restart",
             self.fXS,TD,W//2,H-24,anchor="center")

    def _crosshair(self,mx,my,pwr):
        sz=int(13+pwr*8); gp=5
        if pwr<0.5: col=lc((200,220,180),TA,pwr*2)
        else:        col=lc(TA,TR,(pwr-0.5)*2)
        for x1,y1,x2,y2 in [(mx-sz,my,mx-gp,my),(mx+gp,my,mx+sz,my),
                              (mx,my-sz,mx,my-gp),(mx,my+gp,mx,my+sz)]:
            pygame.draw.line(self.screen,col,(x1,y1),(x2,y2),2)
        pygame.draw.circle(self.screen,col,(mx,my),3,1)

    def _draw_menu(self):
        self.archer.draw(self.screen,TX,GY-200)
        Target(self.diff).draw(self.screen)
        cw,ch=625,452; cx2=W//2-cw//2; cy2=H//2-ch//2
        draw_panel(self.screen,cx2,cy2,cw,ch,
                   fill=(12,32,12,218),border=(85,162,55,205),r=14,bw=2)
        dsh(self.screen,"APPLE SHOOTER",self.fXL,APPLE_C,W//2,cy2+16,
            anchor="center",sc=(80,0,0),so=3)
        dsh(self.screen,"Golden Hour Orchard",self.fMD,TA,W//2,cy2+84,
            anchor="center",sc=(80,50,0))
        pygame.draw.line(self.screen,(75,148,52),(cx2+30,cy2+116),(cx2+cw-30,cy2+116),1)
        rows=[
            ("o","Hold mouse button to CHARGE, release to FIRE",TB),
            ("@","Hit the red apple    ->  score + combo points",APPLE_C),
            ("*","Hit golden apple   ->  double points!",         TA),
            ("x","Hit the person     ->  GAME OVER",             TR),
            ("!","Run out of arrows  ->  game ends",             TW),
            ("+","Every 2 hits earns +1 bonus arrow",            TG),
        ]
        for i,(icon,txt,col) in enumerate(rows):
            ry=cy2+130+i*30
            fi=pygame.font.SysFont("Consolas",14,bold=True)
            dtxt(self.screen,icon,fi,col,cx2+26,ry)
            dtxt(self.screen,txt, self.fSM,TB,cx2+52,ry)
        pygame.draw.line(self.screen,(75,148,52),(cx2+30,cy2+318),(cx2+cw-30,cy2+318),1)
        # difficulty selector
        diff_y=cy2+328
        for dk,dlbl,dcol in [(1,"1 = Easy",TG),(2,"2 = Medium",TA),(3,"3 = Hard",TR)]:
            dxi=cx2+42+(dk-1)*182
            if dk==self.diff:
                ps3=pygame.Surface((158,30),pygame.SRCALPHA)
                pygame.draw.rect(ps3,(*dcol,55),(0,0,158,30),border_radius=6)
                pygame.draw.rect(ps3,(*dcol,145),(0,0,158,30),2,border_radius=6)
                self.screen.blit(ps3,(dxi-8,diff_y-4))
            dtxt(self.screen,dlbl,self.fSM,dcol if dk==self.diff else TD,dxi,diff_y)
        dsh(self.screen,"CLICK or ENTER to start",self.fMD,TG,W//2,cy2+374,anchor="center")
        if self.hi_score>0:
            dsh(self.screen,f"High Score:  {self.hi_score}",self.fSM,TA,W//2,cy2+410,anchor="center")

    def _endscreen(self,title,tcol,sub,extra):
        ov=pygame.Surface((W,H),pygame.SRCALPHA); ov.fill((8,4,4,198))
        self.screen.blit(ov,(0,0))
        cw,ch=585,322; cx2=W//2-cw//2; cy2=H//2-ch//2
        draw_panel(self.screen,cx2,cy2,cw,ch,
                   fill=(22,8,8,222),border=(*tcol,185),r=14,bw=2)
        dsh(self.screen,title,self.fXL,tcol,W//2,cy2+18,
            anchor="center",sc=(0,0,0),so=3)
        pygame.draw.line(self.screen,(*tcol,155),(cx2+30,cy2+88),(cx2+cw-30,cy2+88),1)
        dsh(self.screen,sub,  self.fMD,TH,W//2,cy2+100,anchor="center")
        dsh(self.screen,extra,self.fSM,TD,W//2,cy2+128,anchor="center")
        # stats grid
        stats=[(f"Score",str(self.score),TA),(f"Shots",str(self.shots),TB),
               (f"Combo",f"x{min(self.maxcombo,5)}",TW),(f"Best",str(self.hi_score),TG)]
        cw4=cw//4
        for i,(lbl,val,vc) in enumerate(stats):
            sx=cx2+cw4*i+cw4//2
            dtxt(self.screen,lbl,self.fXS,TD,sx,cy2+162,anchor="center")
            dsh(self.screen, val,self.fLG, vc,sx,cy2+180,anchor="center")
        pygame.draw.line(self.screen,(70,28,28),(cx2+30,cy2+232),(cx2+cw-30,cy2+232),1)
        dsh(self.screen,"Click or Enter to play again",self.fMD,TG,W//2,cy2+244,anchor="center")
        dsh(self.screen,"R = full reset   *   1 / 2 / 3 = difficulty",
            self.fXS,TD,W//2,cy2+282,anchor="center")

    def run(self):
        while True:
            dt=self.clock.tick(FPS)/1000.0
            self.handle_events()
            self.update(dt)
            self.draw()


if __name__=="__main__":
    game=Game(); game.run()