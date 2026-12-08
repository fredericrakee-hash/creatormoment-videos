# Animated explanation for the solution video of Quiz #53 (helical strakes on a steel chimney). Drawn with pipeline/explain_kit.py.
import math
from explain_kit import WHITE, GOLD, GREEN, RED, BLUE, GREY, seg, lerp, ease

STEEL = (120, 126, 134)
def vortices(k, t, cx, cy, r, a, sync=True, n=5):
    """top view: a cylinder in a flow from the left, whirls shed alternately behind it"""
    for i in range(6):
        y = cy - 150 + i*60
        k.arrow((cx - 330, y), (cx - 200, y), BLUE, 3, a=a*0.8, head=12)
    k.circle((cx, cy), r, fill=STEEL, outline=WHITE, w=2, a=a)
    for j in range(n):
        ph = (t*0.9 + j/n) % 1.0
        x = cx + r + 20 + ph*300
        side = 1 if (j % 2 == 0) else -1
        if not sync: side *= 1 if (j % 3) else -1
        y = cy + side*(r*0.75 + ph*18)
        rr = 14 + ph*22; aa = a*(1 - ph)
        k.arc((x, y), rr, 0 if side > 0 else 60, 300 if side > 0 else 360, BLUE, 3, a=aa)
def scene0(k, t, d):
    k.tag((60, 50), "SEEN FROM ABOVE", GOLD, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.6)
    vortices(k, t, 380, 400, 70, a)
    k.text((60, 140), "AIR FLOW", 26, BLUE, a=a)
    # alternating pushes on the chimney
    p = seg(t, d*0.45, d*0.45 + 0.4)
    s = math.sin(t*5.6)
    k.arrow((380, 400 - 90), (380, 400 - 90 - 60*max(0, s)), RED, 5, a=p*max(0, s), head=16)
    k.arrow((380, 400 + 90), (380, 400 + 90 + 60*max(0, -s)), RED, 5, a=p*max(0, -s), head=16)
    k.text((480, 640), "LEFT · RIGHT · LEFT · RIGHT", 30, RED, a=p, anchor="ma")
    k.text((480, 700), "EVERY WHIRL GIVES A SMALL PUSH", 30, WHITE, a=seg(t, d*0.6, d*0.6 + 0.4), anchor="ma")

def scene1(k, t, d):
    k.tag((60, 50), "SAME RHYTHM", RED, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.6)
    grow = seg(t, 0.5, d*0.8)
    sw = math.sin(t*4.0)*lerp(4, 70, grow)
    base = (480, 790)
    top = (480 + sw, 170)
    # chimney drawn as a bent line from the base
    pts = [(base[0] + sw*((i/20)**2), base[1] - (base[1] - top[1])*i/20) for i in range(21)]
    k.poly(pts, STEEL, 34, a=a)
    k.line((300, 790), (660, 790), GREY, 3, a=a)
    k.arrow((480 - 170, 230), (480 - 100, 230), RED, 4, a=a*seg(t, 0.6, 1.0), head=14)
    k.arrow((480 + 170, 230), (480 + 100, 230), RED, 4, a=a*seg(t, 0.6, 1.0), head=14)
    k.text((480, 100), "THE SWING GROWS", 34, RED, a=seg(t, d*0.35, d*0.35 + 0.4), anchor="ma")
    k.cross((780, 700), 30, RED, a=seg(t, d*0.7, d*0.7 + 0.3))
    k.text((780, 750), "DAMAGE", 26, RED, a=seg(t, d*0.7, d*0.7 + 0.3), anchor="ma")

def scene2(k, t, d):
    k.tag((60, 50), "WITH SPIRAL FINS", GREEN, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.6)
    k.clip(0.45, box=(40, 110, 400, 820), a=a)
    k.text((220, 830), "HELICAL STRAKES", 26, GOLD, a=a, anchor="ma")
    # side diagram: the whirls break off at different points at each height -> out of step
    x0 = 520
    for i in range(6):
        y = 180 + i*100
        ph = (t*0.9 + i*0.37) % 1.0
        side = 1 if ((i + int(t*0.9 + i*0.37)) % 2) else -1
        k.circle((x0, y), 26, fill=STEEL, outline=WHITE, w=2, a=a*seg(t, 0.4 + i*0.15, 0.7 + i*0.15))
        k.arc((x0 + 60 + ph*200, y + side*18), 10 + ph*16, 0, 300, BLUE, 3, a=a*(1 - ph)*seg(t, 0.4 + i*0.15, 0.7 + i*0.15))
    p = seg(t, d*0.45, d*0.45 + 0.4)
    k.text((700, 760), "OUT OF STEP", 34, GREEN, a=p, anchor="ma")
    k.text((700, 810), "PUSHES CANCEL OUT", 26, WHITE, a=p, anchor="ma")
    k.check((880, 760), 22, GREEN, a=seg(t, d*0.6, d*0.6 + 0.3))
SCENES = [scene0, scene1, scene2]
