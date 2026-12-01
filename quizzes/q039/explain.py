# Animated explanation for the solution video of Quiz #39 (LNG carrier with Moss spherical tanks). Drawn with pipeline/explain_kit.py.
import math, random
from explain_kit import WHITE, GOLD, GREEN, RED, BLUE, GREY, seg, lerp, ease

ICE = (150, 205, 255); ALU = (175, 180, 188); HULL = (30, 40, 62); STEEL = (90, 96, 108)

def scene0(k, t, d):
    """gas -> cooled to -162 C -> liquid, 600x smaller"""
    k.tag((60, 50), "NATURAL GAS", BLUE, a=seg(t, 0, 0.4))
    v = seg(t, 0.3, 0.8)
    # big box of gas molecules on the left
    k.rect((60, 200, 460, 600), outline=WHITE, w=2, r=12, a=v)
    r = random.Random(4)
    for j in range(46):
        x = r.uniform(90, 430); y = r.uniform(230, 570); ph = r.random()*6.28
        k.circle((x + 10*math.sin(t*2 + ph), y + 10*math.cos(t*1.7 + ph)), 7, fill=ICE, a=v)
    k.text((260, 620), "GAS", 34, WHITE, a=v, anchor="ma")
    c = seg(t, 1.4, 2.2)
    k.arrow((480, 400), (600, 400), GOLD, 6, prog=c, a=c)
    k.text((540, 330), "−162 °C", 40, ICE, a=c, anchor="ma")
    w = seg(t, 2.2, 2.8)
    # tiny drop of liquid on the right
    k.rect((640, 470, 760, 600), outline=WHITE, w=2, r=10, a=w)
    k.rect((646, 540, 754, 594), fill=(60, 140, 220), r=6, a=w)
    k.text((700, 620), "LIQUID", 34, WHITE, a=w, anchor="ma")
    z = seg(t, d*0.6, d*0.6 + 0.4)
    k.rect((160, 720, 800, 830), fill=(10, 12, 18), r=14, a=0.75*z)
    k.text((480, 738), "ABOUT 600× LESS SPACE", 40, GOLD, a=z, anchor="ma")

def tankview(k, a, t):
    # cross-section: hull, sphere, skirt at the equator, dome cover
    k.shape([(80, 470), (880, 470), (880, 800), (80, 800)], fill=HULL, outline=WHITE, w=2, a=a)
    k.circle((480, 470), 250, fill=(22, 26, 34), outline=ALU, w=8, a=a)
    return

def scene1(k, t, d):
    k.tag((60, 50), "THE MOSS TANK", GOLD, a=seg(t, 0, 0.4))
    v = seg(t, 0.2, 0.8)
    k.shape([(80, 520), (880, 520), (880, 820), (80, 820)], fill=HULL, outline=WHITE, w=2, a=v)
    k.arc((480, 470), 300, 180, 360, GREY, 3, a=v)          # dome cover
    k.circle((480, 470), 240, fill=(18, 22, 30), outline=ALU, w=10, a=v)
    lv = seg(t, 0.8, 2.0)
    # liquid level inside
    for y in range(500, 700, 10):
        hw = math.sqrt(max(0, 232**2 - (y - 470)**2))
        k.line((480 - hw, y), (480 + hw, y), (60, 140, 220), 10, a=v*lv*0.9)
    k.text((480, 380), "LNG", 44, ICE, a=lv, anchor="ma")
    w = seg(t, 1.6, 2.2)
    k.arrow((150, 240), (262, 360), GOLD, 5, prog=w, a=w)
    k.text((60, 190), "THICK ALUMINIUM BALL", 30, GOLD, a=w)
    z = seg(t, d*0.55, d*0.55 + 0.5)
    # pressure arrows spread evenly around the sphere
    for j in range(12):
        an = 2*math.pi*j/12
        p = (480 + 250*math.cos(an), 470 + 250*math.sin(an)); q = (480 + 300*math.cos(an), 470 + 300*math.sin(an))
        if q[1] < 515: k.arrow(p, q, GREEN, 4, prog=z, a=z, head=14)
    k.text((900, 190), "STRESS SPREADS EVENLY", 30, GREEN, a=z, anchor="ra")

def scene2(k, t, d):
    k.tag((60, 50), "HELD BY A RING", GOLD, a=seg(t, 0, 0.4))
    v = seg(t, 0.2, 0.8)
    k.shape([(80, 560), (880, 560), (880, 840), (80, 840)], fill=HULL, outline=WHITE, w=2, a=v)
    sh = 1.0 - 0.035*ease(seg(t, 1.2, 2.6))*(0.5 + 0.5*math.sin(t*2.4))     # sphere shrinks / grows
    R = 230*sh
    k.circle((480, 400), R, fill=(18, 22, 30), outline=ALU, w=10, a=v)
    # skirt from the equator down to the hull
    s = seg(t, 0.6, 1.4)
    k.line((480 - R, 400), (480 - 230, 560), GOLD, 10, prog=s, a=s)
    k.line((480 + R, 400), (480 + 230, 560), GOLD, 10, prog=s, a=s)
    k.text((480, 600), "STEEL SKIRT AT THE EQUATOR", 30, GOLD, a=s, anchor="ma")
    w = seg(t, 1.6, 2.2)
    k.arrow((480 - R - 70, 300), (480 - R - 10, 300), ICE, 4, prog=w, a=w, head=14)
    k.arrow((480 + R + 70, 300), (480 + R + 10, 300), ICE, 4, prog=w, a=w, head=14)
    k.text((480, 120), "THE COLD BALL SHRINKS", 34, ICE, a=w, anchor="ma")
    z = seg(t, d*0.6, d*0.6 + 0.4)
    k.text((480, 690), "THE HULL STAYS SAFE", 36, GREEN, a=z, anchor="ma")
    k.check((480, 780), 30, GREEN, 7, a=z, prog=z)

SCENES = [scene0, scene1, scene2]
