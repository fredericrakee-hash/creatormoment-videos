# Animated explanation for the solution video of Quiz #55 (catenary tensioning weights). Drawn with pipeline/explain_kit.py.
import math
from explain_kit import WHITE, GOLD, GREEN, RED, BLUE, GREY, seg, lerp, ease

def mast(k, x, y0, y1, a):
    k.rect((x - 10, y0, x + 10, y1), fill=(120, 126, 136), a=a)
def wheel(k, c, r, a, rot=0.0):
    k.circle(c, r, outline=WHITE, w=4, a=a)
    for i in range(4):
        ang = rot + i*math.pi/2
        k.line(c, (c[0] + math.cos(ang)*r, c[1] + math.sin(ang)*r), GREY, 3, a=a)
def stack(k, x, ytop, a, col=(150, 155, 165)):
    for i in range(7):
        k.rect((x - 34, ytop + i*16, x + 34, ytop + i*16 + 12), fill=col, a=a, r=3)

def scene0(k, t, d):
    k.tag((60, 50), "HEAT MAKES IT LONGER", GOLD, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.6)
    g = seg(t, d*0.3, d*0.75)
    y1, y2 = 260, 520
    k.text((80, y1 - 70), "WINTER", 32, BLUE, a=a)
    k.line((80, y1), (700, y1), BLUE, 7, a=a)
    k.text((80, y2 - 70), "SUMMER", 32, RED, a=a)
    k.line((80, y2), (lerp(700, 840, g), y2), RED, 7, a=a)
    k.arrow((700, y2 + 40), (lerp(700, 840, g) + 1, y2 + 40), GOLD, 4, a=a*seg(t, d*0.4, d*0.5), head=14)
    k.text((480, 640), "UP TO 2 KM OF WIRE", 40, WHITE, a=seg(t, d*0.55, d*0.55 + 0.4), anchor="ma")
    k.text((480, 700), "THE DIFFERENCE ADDS UP", 30, GOLD, a=seg(t, d*0.7, d*0.7 + 0.4), anchor="ma")

def scene1(k, t, d):
    k.tag((60, 50), "THE WEIGHTS TAKE UP THE SLACK", GOLD, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.6)
    c = (300, 220); r = 50
    mast(k, 300, 150, 820, a)
    ph = math.sin(min(1.0, t/d)*2*math.pi)          # summer -> winter
    drop = 150*max(0.0, ph) - 90*max(0.0, -ph)
    wheel(k, c, r, a, rot=drop/r)
    k.line((c[0], c[1] - r), (900, c[1] - r + 30), WHITE, 4, a=a)
    k.text((640, 120), "OVERHEAD WIRE", 28, WHITE, a=a)
    ytop = 400 + drop
    k.line((c[0] - r, c[1]), (c[0] - r, ytop), WHITE, 3, a=a)
    stack(k, c[0] - r, ytop, a)
    lab, col = (("SUMMER: SINKS", RED) if ph > 0.1 else ("WINTER: RISES", BLUE) if ph < -0.1 else ("", WHITE))
    if lab: k.text((520, 520), lab, 44, col, a=a)
    k.arrow((620, 620), (620, 700) if ph > 0 else (620, 560), col if lab else GREY, 6, a=a*(1 if lab else 0), head=18)

def scene2(k, t, d):
    k.tag((60, 50), "SAME PULL, ALL YEAR", GREEN, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.6)
    k.text((480, 130), "≈ 10 kN", 90, GOLD, a=a, anchor="ma")
    # with weights: straight wire, pantograph touching
    y = 420
    k.text((80, y - 90), "WITH WEIGHTS", 30, GREEN, a=a)
    k.line((80, y), (880, y), WHITE, 5, a=a)
    p = seg(t, d*0.1, d*0.45); px = lerp(150, 760, p)
    k.line((px - 40, y + 4), (px + 40, y + 4), GREEN, 8, a=a)
    k.check((900, y - 40), 22, GREEN, a=a*seg(t, d*0.3, d*0.4))
    # without: sagging wire, gaps
    y2 = 660; q = seg(t, d*0.5, d*0.9)
    k.text((80, y2 - 110), "WITHOUT, ON A HOT DAY", 30, RED, a=seg(t, d*0.45, d*0.5))
    pts = [(80 + i*40, y2 + 50*math.sin(math.pi*((i % 10)/10.0))) for i in range(21)]
    k.poly(pts, WHITE, 5, a=seg(t, d*0.45, d*0.55))
    qx = lerp(150, 760, q)
    k.line((qx - 40, y2 + 4), (qx + 40, y2 + 4), RED, 8, a=seg(t, d*0.5, d*0.55))
    k.text((480, 800), "THE PANTOGRAPH LOSES CONTACT", 32, RED, a=seg(t, d*0.75, d*0.85), anchor="ma")
SCENES = [scene0, scene1, scene2]
