# Animated explanation for the solution video of Quiz #36 (Shinkansen long nose / tunnel boom). Drawn with pipeline/explain_kit.py.
import math
from explain_kit import WHITE, GOLD, GREEN, RED, BLUE, GREY, seg, lerp, ease

ROCK = (70, 62, 52)
TRAINC = (225, 228, 232)

def tunnel(k, x0, x1, cy, a=1.0):
    k.rect((x0, cy - 150, x1, cy - 70), fill=ROCK, a=a)
    k.rect((x0, cy + 70, x1, cy + 150), fill=ROCK, a=a)
    k.line((x0, cy - 70), (x1, cy - 70), GREY, 2, a=a)
    k.line((x0, cy + 70), (x1, cy + 70), GREY, 2, a=a)

def train(k, xtip, cy, nose, a=1.0, length=420):
    """side view, moving right; nose length in px"""
    k.shape([(xtip - length, cy - 50), (xtip - nose, cy - 50), (xtip, cy + 30), (xtip, cy + 50), (xtip - length, cy + 50)],
            fill=TRAINC, outline=WHITE, w=2, a=a)

def wave(k, x, cy, strength, col, a=1.0):
    for j in range(3):
        xx = x - j*22
        k.arc((xx - 40, cy), 62, -60, 60, col, int(3 + 4*strength), a=a*(1 - j*0.3))

def scene0(k, t, d):
    k.tag((60, 50), "THE TRAIN PUSHES THE AIR", GOLD, a=seg(t, 0, 0.4))
    tunnel(k, 360, 940, 430, seg(t, 0.1, 0.5))
    k.text((650, 230), "TUNNEL", 28, GREY, a=seg(t, 0.2, 0.6), anchor="ma")
    p = seg(t, 0.5, d*0.8)
    xt = lerp(200, 560, p)
    train(k, xt, 430, 60, seg(t, 0.3, 0.6))
    # compressed air ahead of the nose
    v = seg(t, 1.0, 1.5)
    for j in range(6):
        k.arrow((xt + 20 + j*14, 430 - 30 + j*12), (xt + 70 + j*14, 430 - 30 + j*12), BLUE, 3, a=v*0.8, head=10)
    w = seg(t, d*0.5, d*0.5 + 0.5)
    k.rect((150, 660, 810, 790), fill=(10, 13, 20, 210), r=18, a=w)
    k.text((480, 685), "LIKE A PISTON", 36, WHITE, a=w, anchor="ma")
    k.text((480, 740), "→ a pressure wave builds up", 30, GOLD, a=w, anchor="ma", bold=False)

def scene1(k, t, d):
    k.tag((60, 50), "THE BOOM", RED, a=seg(t, 0, 0.4))
    tunnel(k, 60, 640, 400)
    p = seg(t, 0.2, 1.8)
    wave(k, lerp(200, 650, p), 400, 1.0, RED, a=seg(t, 0.2, 0.4))
    k.text((350, 560), "SPEED OF SOUND", 28, GREY, a=seg(t, 0.4, 0.8), anchor="ma", bold=False)
    b = seg(t, 1.8, 2.1)
    for j in range(8):
        ang = -math.pi/2 + j*math.pi/7
        r0, r1 = 50, 50 + 90*b
        k.line((680 + r0*math.cos(ang), 400 + r0*math.sin(ang)), (680 + r1*math.cos(ang), 400 + r1*math.sin(ang)), RED, 6, a=b)
    k.text((820, 300), "BOOM", 52, RED, a=b, anchor="ma")
    w = seg(t, d*0.55, d*0.55 + 0.5)
    k.rect((150, 660, 810, 790), fill=(10, 13, 20, 210), r=18, a=w)
    k.text((480, 685), "HEARD UP TO 400 m AWAY", 36, WHITE, a=w, anchor="ma")

def scene2(k, t, d):
    k.tag((60, 50), "A LONG, SLENDER NOSE", GREEN, a=seg(t, 0, 0.4))
    k.text((100, 150), "SHORT NOSE", 28, GREY, a=seg(t, 0.2, 0.6))
    train(k, 520, 240, 60, seg(t, 0.2, 0.6), length=380)
    k.rect((560, 205, 560 + 300*seg(t, 0.6, 1.0), 260), fill=RED, a=seg(t, 0.6, 1.0))
    k.text((870, 280), "STEEP PRESSURE JUMP", 24, RED, a=seg(t, 0.8, 1.2), anchor="ra")
    k.text((100, 380), "LONG NOSE", 28, GREY, a=seg(t, 1.0, 1.4))
    train(k, 520, 470, 260, seg(t, 1.0, 1.4), length=380)
    v = seg(t, 1.4, 1.9)
    k.shape([(560, 500), (560 + 300*v, 500), (560 + 300*v, 470 - 25*v)], fill=GREEN, a=v)
    k.text((870, 520), "GENTLE RISE", 24, GREEN, a=seg(t, 1.7, 2.1), anchor="ra")
    w = seg(t, d*0.5, d*0.5 + 0.5)
    k.text((480, 640), "MUCH WEAKER BOOM", 40, GREEN, a=w, anchor="ma")
    k.text((480, 710), "15 m NOSE", 36, GOLD, a=seg(t, d*0.65, d*0.65 + 0.4), anchor="ma")

SCENES = [scene0, scene1, scene2]
