# Animated explanation for the solution video of Quiz #58 (rotor sails / Magnus effect). Drawn with pipeline/explain_kit.py.
import math
from explain_kit import WHITE, GOLD, GREEN, RED, BLUE, GREY, seg, lerp, ease

def rotor_top(k, c, r, t, a, spin=1.0):
    """top view of the spinning cylinder with a rotating marker"""
    k.circle(c, r, fill=(205, 208, 214), outline=WHITE, w=3, a=a)
    ang = t*2.2*spin
    k.line(c, (c[0] + math.cos(ang)*r*0.85, c[1] + math.sin(ang)*r*0.85), (20, 40, 90), 8, a=a)
    k.arc(c, r + 26, -150, -40, GOLD, 5, a=a)
    ex, ey = c[0] + math.cos(math.radians(-40))*(r + 26), c[1] + math.sin(math.radians(-40))*(r + 26)
    k.arrow((ex - 14, ey - 16), (ex + 4, ey + 6), GOLD, 5, a=a, head=16)

def streamlines(k, c, r, t, a, fast_top=True):
    for j, dy in enumerate((-190, -130, 130, 190)):
        top = dy < 0
        sp = 2.2 if top == fast_top else 0.9
        pts = []
        for i in range(41):
            x = 80 + i*20; dx = (x - c[0])/(r*1.8)
            bump = math.exp(-dx*dx)*(r*0.55)*(1 if top else -1)
            pts.append((x, c[1] + dy - bump*(1 if abs(dy) < 150 else 0.6)))
        col = BLUE if top == fast_top else (90, 120, 160)
        k.poly(pts, col, 4 if top == fast_top else 3, a=a)
        ph = (t*0.35*sp + j*0.17) % 1.0
        for q in (ph, (ph + 0.5) % 1.0):
            i = int(q*39); p0, p1 = pts[i], pts[i + 1]
            k.arrow(p0, (p0[0] + (p1[0] - p0[0])*1.6, p0[1] + (p1[1] - p0[1])*1.6), col, 4, a=a, head=14)

def scene0(k, t, d):
    k.tag((60, 50), "ROTOR SAIL · SEEN FROM ABOVE", GOLD, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.6); c = (480, 470); r = 85
    k.text((80, 160), "WIND →", 34, WHITE, a=seg(t, 0.3, 0.8))
    streamlines(k, c, r, t, a*seg(t, d*0.25, d*0.4))
    rotor_top(k, c, r, t, a)
    k.text((480, 210), "FASTER AIR", 32, BLUE, a=seg(t, d*0.55, d*0.65), anchor="ma")
    k.text((480, 740), "SLOWER AIR", 32, (140, 165, 200), a=seg(t, d*0.65, d*0.75), anchor="ma")

def scene1(k, t, d):
    k.tag((60, 50), "MAGNUS EFFECT", GOLD, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.5); c = (480, 470); r = 85
    streamlines(k, c, r, t, a*0.6)
    rotor_top(k, c, r, t, a)
    k.text((640, 260), "LOW PRESSURE", 30, BLUE, a=seg(t, d*0.1, d*0.2))
    k.text((640, 680), "HIGH PRESSURE", 30, RED, a=seg(t, d*0.2, d*0.3))
    p = seg(t, d*0.35, d*0.55)
    k.arrow((c[0], c[1] - r - 10), (c[0], c[1] - r - 10 - 190*p), GREEN, 12, a=a*seg(t, d*0.35, d*0.4), head=30)
    k.text((c[0] + 30, 150), "PUSH", 40, GREEN, a=seg(t, d*0.5, d*0.6))
    k.text((480, 820), "WIND FROM THE SIDE → SHIP PUSHED FORWARD", 28, WHITE, a=seg(t, d*0.65, d*0.75), anchor="ma")

def scene2(k, t, d):
    k.tag((60, 50), "SMALL MOTOR, BIG PUSH", GREEN, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.5)
    k.text((100, 190), "ELECTRICITY IN", 30, GREY, a=a)
    k.rect((100, 240, 140, 560), outline=WHITE, w=2, a=a)
    h1 = 40*seg(t, d*0.1, d*0.3)
    k.rect((104, 556 - h1, 136, 556), fill=GOLD, a=a)
    k.text((420, 190), "PUSH FROM THE WIND", 30, GREY, a=seg(t, d*0.2, d*0.3))
    k.rect((420, 240, 460, 560), outline=WHITE, w=2, a=seg(t, d*0.2, d*0.3))
    h2 = 312*seg(t, d*0.3, d*0.55)
    k.rect((424, 556 - h2, 456, 556), fill=GREEN, a=seg(t, d*0.2, d*0.3))
    p = seg(t, d*0.65, d*0.75)
    k.text((480, 640), "MAERSK PELICAN · 2 ROTORS", 32, WHITE, a=p, anchor="ma")
    k.text((480, 700), "FUEL  −8%", 64, GREEN, a=seg(t, d*0.72, d*0.82), anchor="ma")
SCENES = [scene0, scene1, scene2]
