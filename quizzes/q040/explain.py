# Animated explanation for the solution video of Quiz #40 (one black blade on a wind turbine, Smola study). Drawn with pipeline/explain_kit.py.
import math
from explain_kit import WHITE, GOLD, GREEN, RED, BLUE, GREY, seg, lerp, ease

SKY = (40, 70, 110)

def rotor(k, c, R, ang, a=1.0, black=False, blur=0.0):
    if blur > 0:
        k.circle(c, R, fill=(235, 238, 242), a=a*blur*0.35)
    for j in range(3):
        an = ang + 2*math.pi*j/3
        tip = (c[0] + R*math.cos(an), c[1] + R*math.sin(an))
        col = (15, 15, 18) if (black and j == 0) else (235, 238, 242)
        k.line(c, tip, col, 16, a=a*(1 - 0.6*blur) if not (black and j == 0) else a)
    k.circle(c, 14, fill=WHITE, a=a)

def eagle(k, p, a=1.0, s=1.0):
    x, y = p
    k.poly([(x - 60*s, y - 10*s), (x - 25*s, y - 22*s), (x, y), (x + 25*s, y - 22*s), (x + 60*s, y - 10*s)], (230, 230, 230), 6, a=a)

def scene0(k, t, d):
    k.tag((60, 50), "MOTION SMEAR", BLUE, a=seg(t, 0, 0.4))
    v = seg(t, 0.2, 0.7)
    k.rect((60, 140, 900, 700), fill=SKY, r=18, a=0.5*v)
    blur = ease(seg(t, 0.8, 2.2))
    rotor(k, (480, 420), 230, t*5.0, a=v, blur=blur)
    k.text((480, 165), "ALL-WHITE ROTOR", 32, WHITE, a=v, anchor="ma")
    e = seg(t, d*0.45, d*0.45 + 0.5)
    ex = lerp(980, 640, seg(t, d*0.45, d*0.9))
    eagle(k, (ex, 300), a=e)
    w = seg(t, d*0.65, d*0.65 + 0.4)
    k.text((480, 740), "THE BLADES BLUR INTO A DISC", 36, GOLD, a=w, anchor="ma")
    k.text((480, 795), "EAGLES MAY NOT NOTICE IT IN TIME", 28, RED, a=w, anchor="ma", bold=False)

def scene1(k, t, d):
    k.tag((60, 50), "ONE BLACK BLADE", GOLD, a=seg(t, 0, 0.4))
    v = seg(t, 0.2, 0.7)
    k.rect((60, 140, 900, 700), fill=SKY, r=18, a=0.5*v)
    ang = t*5.0
    rotor(k, (480, 420), 230, ang, a=v, blur=0.6*ease(seg(t, 0.4, 1.2)), black=True)
    # flicker ring to show the pattern stands out
    w = seg(t, 1.2, 1.8)
    k.arc((480, 420), 250, math.degrees(ang) - 20, math.degrees(ang) + 20, GOLD, 6, a=w)
    e = seg(t, 1.4, 1.9)
    ex = lerp(700, 860, seg(t, 1.6, d*0.8)); ey = lerp(300, 180, seg(t, 1.6, d*0.8))
    eagle(k, (ex, ey), a=e)
    z = seg(t, d*0.55, d*0.55 + 0.4)
    k.text((480, 740), "THE SPINNING ROTOR STANDS OUT", 36, GREEN, a=z, anchor="ma")
    k.check((480, 820), 26, GREEN, 6, a=z, prog=z)

def scene2(k, t, d):
    k.tag((60, 50), "THE SMØLA STUDY", GOLD, a=seg(t, 0, 0.4))
    v = seg(t, 0.3, 0.8)
    base = 640; H = 380
    g1 = seg(t, 0.6, 1.6); g2 = seg(t, 1.4, 2.4)
    k.line((120, base), (840, base), WHITE, 2, a=v)
    k.rect((210, base - H*g1, 410, base), fill=(200, 205, 215), r=8, a=v)
    k.rect((550, base - H*0.28*g2, 750, base), fill=(60, 190, 110), r=8, a=v)
    k.text((310, base + 20), "WHITE BLADES", 28, WHITE, a=v, anchor="ma")
    k.text((650, base + 20), "ONE BLACK BLADE", 28, GREEN, a=v, anchor="ma")
    k.text((310, base - H*g1 - 50), "100 %", 34, WHITE, a=g1, anchor="ma")
    k.text((650, base - H*0.28*g2 - 50), "≈ 28 %", 34, GREEN, a=g2, anchor="ma")
    k.text((480, 150), "BIRD DEATHS (RELATIVE)", 30, GREY, a=v, anchor="ma", bold=False)
    z = seg(t, d*0.55, d*0.55 + 0.4)
    k.rect((180, 730, 780, 830), fill=(10, 12, 18), r=14, a=0.75*z)
    k.text((480, 752), "ABOUT 70 % FEWER DEATHS", 40, GOLD, a=z, anchor="ma")

SCENES = [scene0, scene1, scene2]
