# Animated explanation for the solution video of Quiz #59 (explosive reactive armour). Drawn with pipeline/explain_kit.py.
import math
from explain_kit import WHITE, GOLD, GREEN, RED, BLUE, GREY, seg, lerp, ease
ORANGE = (255, 140, 40)
STEEL = (150, 156, 166)

def brick_section(k, x, y, a, blast=0.0, w=360, ang=-20, th=1.0):
    """cross-section of one box: steel plate / explosive / steel plate, tilted. blast 0..1 pushes the plates apart"""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    def rot(px, py): return (x + px*ca - py*sa, y + px*sa + py*ca)
    def plate(off, th, col, outline=WHITE):
        pts = [rot(-w/2, off), rot(w/2, off), rot(w/2, off + th), rot(-w/2, off + th)]
        k.shape(pts, fill=col, outline=outline, w=2, a=a)
    sep = 150*ease(blast)
    plate((-28 - sep)*th if blast == 0 else -28*th - sep, 18*th, STEEL)
    if blast < 0.15: plate(-10*th, 20*th, ORANGE, outline=None)
    else:
        for j in range(7):
            r = 20 + 120*blast; ang2 = j*0.9
            cx, cy = rot(-w/2 + 40 + j*45, 0)
            k.circle((cx, cy), r*0.35, fill=(255, 200, 120), a=a*(1 - blast)*0.8)
    plate(10*th + sep, 18*th, STEEL)

def scene0(k, t, d):
    k.tag((60, 50), "INSIDE ONE BOX", GOLD, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.6)
    k.clip(0.5, (200, 110, 760, 420), a=a*0.95)
    k.rect((200, 110, 760, 420), outline=WHITE, w=2, r=26, a=a)
    p = seg(t, d*0.2, d*0.35)
    brick_section(k, 400, 620, p, ang=0, w=440, th=2.0)
    k.text((650, 548), "STEEL", 30, STEEL, a=seg(t, d*0.4, d*0.5))
    k.text((650, 606), "EXPLOSIVE", 30, ORANGE, a=seg(t, d*0.5, d*0.6))
    k.text((650, 664), "STEEL", 30, STEEL, a=seg(t, d*0.6, d*0.7))
    k.text((480, 760), "A THIN LAYER · ABOUT 260 G", 32, WHITE, a=seg(t, d*0.7, d*0.8), anchor="ma")

def scene1(k, t, d):
    k.tag((60, 50), "A ROCKET HITS", RED, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.5)
    # main armour at the bottom, box above it, warhead coming down from the top-left
    k.rect((120, 700, 840, 760), fill=(80, 86, 96), outline=WHITE, w=2, a=a)
    k.text((480, 790), "TANK ARMOR", 28, GREY, a=a, anchor="ma")
    blast = seg(t, d*0.55, d*0.8)
    brick_section(k, 480, 560, a, blast=blast, w=420, ang=-18)
    p = seg(t, d*0.1, d*0.45)
    tip = (lerp(230, 430, p), lerp(250, 520, p))
    k.shape([(tip[0] - 40, tip[1] - 95), (tip[0] + 22, tip[1] - 60), tip], fill=(120, 126, 110), outline=WHITE, w=2, a=a*(1 - seg(t, d*0.45, d*0.5)))
    j = seg(t, d*0.45, d*0.6)
    if j > 0:
        k.line((430, 520), (lerp(430, 470, j), lerp(520, 620, j)), GOLD, 10, a=a)
        k.text((560, 300), "METAL JET", 34, GOLD, a=seg(t, d*0.45, d*0.55))
    k.text((480, 180), "THE BOX GOES OFF", 40, ORANGE, a=seg(t, d*0.6, d*0.7), anchor="ma")
    k.text((480, 240), "PLATES FLY INTO THE JET", 32, WHITE, a=seg(t, d*0.72, d*0.82), anchor="ma")

def scene2(k, t, d):
    k.tag((60, 50), "JET BROKEN UP", GREEN, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.5)
    k.rect((120, 640, 840, 700), fill=(80, 86, 96), outline=WHITE, w=2, a=a)
    k.text((480, 730), "TANK ARMOR", 28, GREY, a=a, anchor="ma")
    sc = seg(t, d*0.1, d*0.35)
    for i in range(7):
        x0 = 380 + i*28 + math.sin(i*2.1)*60*sc; y0 = 260 + i*45 + math.cos(i*1.7)*40*sc
        k.line((x0, y0), (x0 + 10, y0 + 30), GOLD, 7, a=a*(1 - 0.5*sc))
    k.check((480, 590), 34, a=seg(t, d*0.35, d*0.45))
    k.text((480, 130), "ONLY WORKS ONCE", 40, WHITE, a=seg(t, d*0.55, d*0.65), anchor="ma")
    k.text((480, 190), "→ BOLT ON A NEW BOX", 34, GOLD, a=seg(t, d*0.7, d*0.8), anchor="ma")
SCENES = [scene0, scene1, scene2]
