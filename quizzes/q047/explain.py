# Animated explanation for the solution video of Quiz #47 (nitrogen in airliner tires). Drawn with pipeline/explain_kit.py.
import math, random
from explain_kit import WHITE, GOLD, GREEN, RED, BLUE, GREY, seg, lerp, ease

RUB = (28, 28, 30)
def tyre(k, c, r=170, a=1.0):
    k.circle(c, r, fill=RUB, outline=GREY, w=3, a=a)
    k.circle(c, r*0.55, fill=(70, 72, 78), outline=GREY, w=2, a=a)
    k.circle(c, r*0.18, fill=(120, 122, 128), a=a)
_rng = random.Random(47)
DOTS = [(_rng.uniform(0, 2*math.pi), _rng.uniform(0.62, 0.92)) for _ in range(40)]

def scene0(k, t, d):
    k.tag((60, 50), "WHAT'S INSIDE", GOLD, a=seg(t, 0, 0.4))
    L, R = (250, 420), (710, 420)
    tyre(k, L, a=seg(t, 0.1, 0.5)); tyre(k, R, a=seg(t, 0.3, 0.7))
    k.text((L[0], 180), "NORMAL AIR", 38, WHITE, a=seg(t, 0.2, 0.6), anchor="ma")
    k.text((R[0], 180), "NITROGEN", 38, GOLD, a=seg(t, 0.4, 0.8), anchor="ma")
    for j, (ang, rr) in enumerate(DOTS):
        p = seg(t, 0.8 + j*0.02, 1.0 + j*0.02)
        col = RED if j % 5 == 0 else (BLUE if j % 13 else (200, 230, 255))
        k.circle((L[0] + 170*rr*math.cos(ang + t*0.3), L[1] + 170*rr*math.sin(ang + t*0.3)), 9, fill=col, a=p)
        k.circle((R[0] + 170*rr*math.cos(ang - t*0.3), R[1] + 170*rr*math.sin(ang - t*0.3)), 9, fill=BLUE, a=p)
    w = seg(t, d*0.45, d*0.45 + 0.4)
    k.circle((150, 700), 12, fill=RED, a=w); k.text((175, 682), "OXYGEN  ~21%", 32, WHITE, a=w)
    k.circle((150, 760), 12, fill=BLUE, a=w); k.text((175, 742), "NITROGEN  ~78%", 32, WHITE, a=w)
    v = seg(t, d*0.6, d*0.6 + 0.4)
    k.text((R[0], 690), "NO OXYGEN", 38, GREEN, a=v, anchor="ma")
    k.text((R[0], 742), "NO MOISTURE", 38, GREEN, a=v, anchor="ma")

def scene1(k, t, d):
    k.tag((60, 50), "AFTER A HARD STOP", RED, a=seg(t, 0, 0.4))
    C = (300, 420)
    tyre(k, C, 190)
    glow = seg(t, 0.4, 1.6)
    k.circle(C, 190*0.5, fill=(int(lerp(70, 255, glow)), int(lerp(72, 90, glow)), int(lerp(78, 30, glow))), a=1.0)
    k.circle(C, 190*0.18, fill=(120, 122, 128))
    k.text((C[0], 650), "RED-HOT BRAKES", 34, RED, a=seg(t, 1.0, 1.4), anchor="ma")
    for j in range(5):
        p = seg(t, 1.6 + j*0.15, 2.2 + j*0.15)
        ang = math.radians(-60 + j*30)
        k.arrow((C[0] + 120*math.cos(ang), C[1] + 120*math.sin(ang)), (C[0] + 175*math.cos(ang), C[1] + 175*math.sin(ang)), GOLD, 4, prog=p, head=14)
    q = seg(t, d*0.35, d*0.35 + 0.4)
    k.text((720, 250), "HOT RUBBER", 32, WHITE, a=q, anchor="ma")
    k.text((720, 292), "GIVES OFF GASES", 32, WHITE, a=q, anchor="ma")
    r = seg(t, d*0.55, d*0.55 + 0.4)
    k.text((720, 380), "+ OXYGEN", 44, RED, a=r, anchor="ma")
    k.text((720, 440), "= FIRE / BLAST", 44, RED, a=r, anchor="ma")
    s_ = seg(t, d*0.75, d*0.75 + 0.4)
    k.check((560, 600), 28, GREEN, a=s_, prog=s_)
    k.text((605, 580), "NITROGEN:", 34, GREEN, a=s_)
    k.text((605, 622), "NOTHING TO", 30, WHITE, a=s_)
    k.text((605, 658), "BURN WITH", 30, WHITE, a=s_)

def scene2(k, t, d):
    k.tag((60, 50), "DRY GAS = STEADIER PRESSURE", GOLD, a=seg(t, 0, 0.4))
    x0, x1, y0 = 120, 860, 620
    k.line((x0, y0), (x1, y0), GREY, 3, prog=seg(t, 0.2, 0.8))
    k.text((x0, y0 + 20), "-50 °C  AT CRUISE", 30, BLUE, a=seg(t, 0.5, 0.9))
    k.text((x1, y0 + 20), "HOT RUNWAY", 30, RED, a=seg(t, 0.7, 1.1), anchor="ra")
    p = seg(t, 1.0, d*0.5)
    n = 40
    wet = [(lerp(x0, x1, j/n), 420 - 190*(j/n) + 14*math.sin(j*0.9)*(j/n)) for j in range(n + 1)]
    dry = [(lerp(x0, x1, j/n), 420 - 70*(j/n)) for j in range(n + 1)]
    k.poly(wet, RED, 4, prog=p, a=0.8)
    k.poly(dry, GREEN, 6, prog=p)
    v = seg(t, d*0.55, d*0.55 + 0.4)
    k.text((x1, 190), "AIR WITH MOISTURE", 30, RED, a=v, anchor="ra")
    k.text((x1, 400), "DRY NITROGEN", 34, GREEN, a=v, anchor="ra")
    k.text((480, 740), "TIRE PRESSURE", 36, WHITE, a=seg(t, 0.3, 0.7), anchor="ma")

SCENES = [scene0, scene1, scene2]
