# Animated explanation for the solution video of Quiz #35 (engine chevrons). Drawn with pipeline/explain_kit.py.
import math
from explain_kit import WHITE, GOLD, GREEN, RED, BLUE, GREY, seg, lerp, ease

COWL = (205, 208, 214)

def nozzle(k, x, cy, a=1.0, teeth=False):
    """side view of the rear of an engine, exhaust leaving to the right at x"""
    k.shape([(x - 330, cy - 120), (x, cy - 95), (x, cy + 95), (x - 330, cy + 120)], fill=COWL, outline=WHITE, w=2, a=a)
    if teeth:
        for i in range(5):
            y0 = cy - 95 + i*38
            k.shape([(x - 2, y0), (x + 34, y0 + 19), (x - 2, y0 + 38)], fill=COWL, outline=WHITE, w=2, a=a)

def jet(k, x, cy, t, col, a=1.0, smooth=False, length=420):
    # fast core streaks
    for j in range(5):
        y = cy - 70 + j*35
        off = (t*420 + j*57) % 120
        for s_ in range(4):
            x0 = x + 10 + s_*120 + off - 120
            if x0 < x + 5 or x0 > x + length - 60: continue
            k.arrow((x0, y), (x0 + 60, y), col, 4, a=a, head=12)
    # shear layer: big messy eddies (rough) or many small ones (smooth)
    n, r = (3, 46) if not smooth else (7, 20)
    for side in (-1, 1):
        for i in range(n):
            cx = x + 60 + i*(length - 80)/n + (t*80 % 40)
            cyy = cy + side*(100 + (8 if smooth else 18)*math.sin(t*4 + i))
            a0 = (t*300*side + i*90)
            k.arc((cx, cyy), r, a0, a0 + 260, RED if not smooth else GREEN, 4, a=a)

def scene0(k, t, d):
    k.tag((60, 50), "FAST JET MEETS SLOW AIR", GOLD, a=seg(t, 0, 0.4))
    nozzle(k, 330, 430, seg(t, 0.1, 0.5))
    k.text((80, 260), "ENGINE", 30, GREY, a=seg(t, 0.2, 0.6))
    jet(k, 330, 430, t, WHITE, a=seg(t, 0.6, 1.2))
    k.text((560, 250), "SLOW AIR", 30, BLUE, a=seg(t, 0.9, 1.3), anchor="ma")
    k.waves(380, 900, 290, amp=4, n=6, col=BLUE, t=t, a=seg(t, 0.9, 1.3))
    v = seg(t, d*0.5, d*0.5 + 0.5)
    k.rect((150, 650, 810, 790), fill=(10, 13, 20, 210), r=18, a=v)
    k.text((480, 675), "VIOLENT CHURNING", 36, RED, a=v, anchor="ma")
    k.text((480, 730), "= A BIG PART OF THE ROAR", 30, WHITE, a=v, anchor="ma", bold=False)

def scene1(k, t, d):
    k.tag((60, 50), "THE CHEVRONS", GREEN, a=seg(t, 0, 0.4))
    nozzle(k, 330, 430, 1.0, teeth=True)
    p = seg(t, 0.2, 0.8)
    k.circle((350, 430), 150*p + 1, outline=GOLD, w=4, a=p*(1 - seg(t, 1.6, 2.0)))
    jet(k, 330, 430, t, WHITE, a=seg(t, 0.8, 1.3), smooth=True)
    v = seg(t, d*0.45, d*0.45 + 0.5)
    k.rect((150, 650, 810, 790), fill=(10, 13, 20, 210), r=18, a=v)
    k.text((480, 675), "SMALL SWIRLS", 36, GREEN, a=v, anchor="ma")
    k.text((480, 730), "fast + slow air blend more smoothly", 30, WHITE, a=v, anchor="ma", bold=False)

def scene2(k, t, d):
    k.tag((60, 50), "A SOFTER ROAR", GREEN, a=seg(t, 0, 0.4))
    k.text((480, 150), "JET NOISE", 30, GREY, a=seg(t, 0.2, 0.6), anchor="ma", bold=False)
    v = seg(t, 0.5, 1.4)
    k.text((150, 220), "SMOOTH EDGE", 28, WHITE, a=v)
    k.rect((150, 260, 150 + 660*v, 320), fill=RED, a=v)
    k.text((150, 360), "WITH CHEVRONS", 28, WHITE, a=v)
    k.rect((150, 400, 150 + 500*v, 460), fill=GREEN, a=v)
    k.text((810, 475), "DEEP RUMBLE REDUCED", 28, GREEN, a=seg(t, 1.4, 1.8), anchor="ra")
    w = seg(t, d*0.45, d*0.45 + 0.5)
    k.text((480, 600), "NASA · 1990s", 40, GOLD, a=w, anchor="ma")
    k.text((480, 670), "BOEING 787 · 747-8", 36, WHITE, a=seg(t, d*0.6, d*0.6 + 0.5), anchor="ma")

SCENES = [scene0, scene1, scene2]
