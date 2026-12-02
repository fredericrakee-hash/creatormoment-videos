# Animated explanation for the solution video of Quiz #42 (ram air turbine = emergency power). Drawn with pipeline/explain_kit.py.
import math
from explain_kit import WHITE, GOLD, GREEN, RED, BLUE, GREY, seg, lerp, ease

def prop(k, c, R, ang, a=1.0, col=(210, 214, 222)):
    for j in range(2):
        an = ang + math.pi*j
        k.line(c, (c[0] + R*math.cos(an), c[1] + R*math.sin(an)), col, 14, a=a)
    k.circle(c, 16, fill=WHITE, a=a)

def scene0(k, t, d):
    k.tag((60, 50), "RAM AIR TURBINE", GOLD, a=seg(t, 0, 0.4))
    v = seg(t, 0.2, 0.7)
    # fuselage belly + strut + propeller, airflow lines coming from the right
    k.rect((80, 150, 880, 260), fill=(70, 76, 90), r=50, a=v)
    k.text((480, 185), "ENGINES OFF", 30, RED, a=seg(t, 0.6, 1.0), anchor="ma")
    k.line((520, 258), (520, 470), (170, 175, 185), 12, a=v)
    sp = ease(seg(t, 1.0, d))
    prop(k, (520, 520), 150, t*(2 + 10*sp), a=v)
    for j, y in enumerate((380, 450, 520, 590, 660)):
        x0 = 920 - ((t*420 + j*130) % 380)
        k.arrow((x0, y), (x0 - 140, y), BLUE, 4, a=v*0.9, head=14)
    k.text((480, 720), "THE RUSHING AIR SPINS IT", 38, GOLD, a=seg(t, d*0.4, d*0.4 + 0.4), anchor="ma")
    k.text((480, 775), "LIKE A LITTLE WIND TURBINE", 30, WHITE, a=seg(t, d*0.55, d*0.55 + 0.4), anchor="ma", bold=False)

def scene1(k, t, d):
    k.tag((60, 50), "ELECTRICITY + HYDRAULICS", GOLD, a=seg(t, 0, 0.4))
    v = seg(t, 0.2, 0.7)
    prop(k, (150, 400), 90, t*12, a=v)
    k.rect((230, 360, 360, 440), fill=(60, 64, 76), r=12, a=v)
    g = seg(t, 0.8, 1.6)
    k.arrow((370, 400), (500, 260), GOLD, 6, prog=g, a=g, head=18)
    k.arrow((370, 400), (500, 560), BLUE, 6, prog=g, a=g, head=18)
    k.rect((510, 200, 900, 320), fill=(40, 44, 54), r=14, a=g)
    k.text((705, 225), "GENERATOR", 32, GOLD, a=g, anchor="ma")
    k.text((705, 270), "KEY INSTRUMENTS", 26, WHITE, a=seg(t, d*0.4, d*0.4 + 0.4), anchor="ma", bold=False)
    k.rect((510, 500, 900, 620), fill=(40, 44, 54), r=14, a=g)
    k.text((705, 525), "HYDRAULIC PUMP", 32, BLUE, a=g, anchor="ma")
    k.text((705, 570), "FLIGHT CONTROLS", 26, WHITE, a=seg(t, d*0.55, d*0.55 + 0.4), anchor="ma", bold=False)
    z = seg(t, d*0.7, d*0.7 + 0.4)
    k.text((480, 720), "THE PILOTS CAN STILL FLY", 38, GREEN, a=z, anchor="ma")
    k.check((480, 800), 24, GREEN, 6, a=z, prog=z)

def scene2(k, t, d):
    k.tag((60, 50), "AIR TRANSAT 236 · 2001", GOLD, a=seg(t, 0, 0.4))
    v = seg(t, 0.2, 0.7)
    # glide path from cruise altitude to the Azores runway
    k.line((80, 640), (900, 640), (60, 110, 160), 3, a=v)
    k.text((100, 660), "ATLANTIC", 26, BLUE, a=v, bold=False)
    p = seg(t, 1.0, d*0.75)
    x = lerp(110, 800, p); y = lerp(190, 625, p**1.3)
    k.poly([(110 + (800 - 110)*q/20, 190 + (625 - 190)*(q/20)**1.3) for q in range(0, int(20*p) + 1)], GOLD, 4, a=v, dash=(14, 10)) if p > 0.05 else None
    k.circle((x, y), 12, fill=WHITE, a=v)
    k.text((110, 150), "BOTH ENGINES OUT", 28, RED, a=v)
    k.rect((760, 628, 880, 640), fill=(200, 200, 200), r=2, a=v)
    k.text((820, 580), "AZORES", 28, WHITE, a=v, anchor="ma")
    z = seg(t, d*0.55, d*0.55 + 0.4)
    k.text((480, 720), "GLIDED ABOUT 120 KM", 40, GOLD, a=z, anchor="ma")
    w = seg(t, d*0.75, d*0.75 + 0.4)
    k.text((480, 780), "AND LANDED SAFELY", 32, GREEN, a=w, anchor="ma")

SCENES = [scene0, scene1, scene2]
