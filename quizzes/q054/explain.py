# Animated explanation for the solution video of Quiz #54 (dazzle camouflage, 1917-18). Drawn with pipeline/explain_kit.py.
import math
from explain_kit import WHITE, GOLD, GREEN, RED, BLUE, GREY, seg, lerp, ease

def ship(k, x, y, a, ang=0.0, L=220, dazzle=True):
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    def R(px, py): return (x + px*c - py*s, y + px*s + py*c)
    hull = [R(-L/2, -20), R(L/2 - 40, -20), R(L/2, 0), R(L/2 - 40, 20), R(-L/2, 20)]
    k.shape(hull, fill=(200, 204, 210), outline=WHITE, w=2, a=a)
    if dazzle:
        for i in range(int(L/25)):
            px = -L/2 + 12 + i*22
            k.shape([R(px, -20), R(px + 10, -20), R(px - 8, 20), R(px - 18, 20)], fill=(20, 24, 32), a=a)
def uboat(k, x, y, a):
    k.shape([(x - 50, y), (x - 40, y - 10), (x + 40, y - 10), (x + 52, y), (x + 40, y + 10), (x - 40, y + 10)], fill=(70, 76, 84), outline=GREY, w=2, a=a)
    k.rect((x - 10, y - 6, x + 12, y + 6), fill=(110, 116, 124), a=a)
    k.text((x, y + 24), "U-BOAT", 24, GREY, a=a, anchor="ma")
def dashed(k, p, q, col, a, prog=1.0):
    n = 16
    for i in range(n):
        f0, f1 = i/n, (i + 0.55)/n
        if f0 > prog: break
        k.line((lerp(p[0], q[0], f0), lerp(p[1], q[1], f0)), (lerp(p[0], q[0], min(f1, prog)), lerp(p[1], q[1], min(f1, prog))), col, 3, a=a)

def scene0(k, t, d):
    k.tag((60, 50), "SEEN FROM ABOVE", GOLD, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.6)
    U = (480, 760); hit = (620, 300)
    mv = seg(t, 0.4, d*0.95)
    ship(k, lerp(200, 660, mv), 300, a)
    k.arrow((lerp(200, 660, mv) + 120, 300), (lerp(200, 660, mv) + 180, 300), GOLD, 4, a=a, head=14)
    uboat(k, *U, a)
    p = seg(t, d*0.25, d*0.45)
    k.circle(hit, 16, outline=RED, w=3, a=p)
    k.text((hit[0] + 26, hit[1] - 70), "WHERE IT WILL BE", 26, RED, a=p)
    dashed(k, (U[0] + 20, U[1] - 14), hit, RED, a, prog=seg(t, d*0.45, d*0.9))
    k.text((480, 830), "GUESS SPEED + HEADING · FIRE AHEAD", 28, WHITE, a=seg(t, d*0.3, d*0.3 + 0.4), anchor="ma")

def scene1(k, t, d):
    k.tag((60, 50), "THROUGH THE PERISCOPE", GOLD, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.6)
    k.clip(0.42, box=(40, 110, 920, 640), a=a)
    labs = [("WHERE IS THE BOW?", 0.25), ("WHICH WAY IS IT HEADING?", 0.45), ("HOW FAST?", 0.65)]
    for i, (txt, f) in enumerate(labs):
        p = seg(t, d*f, d*f + 0.4)
        k.text((480, 670 + i*60), txt, 34, GOLD if i != 1 else WHITE, a=p, anchor="ma")

def scene2(k, t, d):
    k.tag((60, 50), "A FEW DEGREES OFF", RED, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.6)
    U = (480, 640)
    mv = seg(t, 0.3, d*0.5)
    ship(k, lerp(260, 600, mv), 220, a, ang=-12)
    uboat(k, *U, a)
    dashed(k, (U[0] - 10, U[1] - 14), (390, 160), RED, a, prog=seg(t, 0.8, d*0.5))
    k.text((300, 120), "MISS", 40, RED, a=seg(t, d*0.45, d*0.45 + 0.3), anchor="ma")
    rows = [("DID IT WORK? STILL DEBATED", GREY), ("CREWS FELT SAFER", GREEN), ("INSURERS LOWERED PRICES", GREEN)]
    for i, (r, col) in enumerate(rows):
        p = seg(t, d*0.55 + i*d*0.12, d*0.55 + i*d*0.12 + 0.4)
        if col == GREEN: k.check((150, 742 + i*50), 16, GREEN, a=p)
        k.text((190, 722 + i*50), r, 30, col if col != GREEN else WHITE, a=p)
SCENES = [scene0, scene1, scene2]
