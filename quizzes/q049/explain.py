# Animated explanation for the solution video of Quiz #49 (tilting train). Drawn with pipeline/explain_kit.py.
import math
from explain_kit import WHITE, GOLD, GREEN, RED, BLUE, GREY, seg, lerp, ease

BODY = (52, 58, 70)
def rot(p, c, a):
    x, y = p[0] - c[0], p[1] - c[1]
    return (c[0] + x*math.cos(a) - y*math.sin(a), c[1] + x*math.sin(a) + y*math.cos(a))
def carriage(k, ang, cx=480, base=640, a=1.0, label=True):
    """carriage seen from behind, bend turning to the LEFT of the picture; ang > 0 leans it to the left (inside)"""
    piv = (cx, base - 120)
    # track + bogie (never tilt)
    k.line((cx - 260, base + 40), (cx + 260, base + 40), GREY, 4, a=a)
    k.rect((cx - 150, base - 10, cx + 150, base + 30), fill=(20, 22, 28), outline=WHITE, w=2, a=a)
    for sx in (-110, 110): k.circle((cx + sx, base + 30), 18, fill=(60, 62, 68), outline=WHITE, w=2, a=a)
    pts = [(cx - 160, base - 40), (cx + 160, base - 40), (cx + 150, base - 330), (cx + 110, base - 380), (cx - 110, base - 380), (cx - 150, base - 330)]
    pts = [rot(p, piv, -ang) for p in pts]
    k.shape(pts, fill=BODY, outline=WHITE, w=3, a=a)
    win = [(cx - 140, base - 250), (cx + 140, base - 250), (cx + 140, base - 190), (cx - 140, base - 190)]
    k.shape([rot(p, piv, -ang) for p in win], fill=(10, 14, 22), outline=None, a=a)
    if label: k.text((cx - 250, base + 60), "INSIDE OF THE BEND", 24, GREY, a=a)
    return piv

def scene0(k, t, d):
    k.tag((60, 50), "NORMAL TRAIN · IN A BEND", GOLD, a=seg(t, 0, 0.4))
    carriage(k, 0.0, a=seg(t, 0.1, 0.6))
    p = seg(t, 0.9, 1.6)
    head = (480, 360)
    k.circle(head, 26, fill=WHITE, a=p)
    k.line((480, 386), (480, 470), WHITE, 8, a=p)
    q = seg(t, d*0.3, d*0.3 + 0.7)
    k.arrow((520, 420), (520 + 230*q, 420), RED, 10, prog=1.0, a=q, head=30)
    k.text((560, 360), "PUSHED OUTWARD", 34, RED, a=q)
    r = seg(t, d*0.6, d*0.6 + 0.5)
    k.text((480, 150), "THIS LIMITS THE SPEED", 40, WHITE, a=r, anchor="ma")

def scene1(k, t, d):
    k.tag((60, 50), "TILTING TRAIN", GREEN, a=seg(t, 0, 0.4))
    ang = math.radians(8)*ease(seg(t, 0.4, 1.8))*1.6
    piv = carriage(k, ang)
    head = rot((480, 360), piv, -ang); foot = rot((480, 470), piv, -ang)
    k.circle(head, 26, fill=WHITE)
    k.line(rot((480, 386), piv, -ang), foot, WHITE, 8)
    q = 1 - 0.8*ease(seg(t, 0.4, 1.8))
    k.arrow((520, 420), (520 + 230*q, 420), RED, 10, a=0.9, head=30)
    g = seg(t, d*0.45, d*0.45 + 0.6)
    k.arrow(rot((480, 480), piv, -ang), rot((480, 600), piv, -ang), GREEN, 10, prog=g, a=g, head=30)
    k.text((480, 150), "PASSENGERS BARELY FEEL IT", 40, GREEN, a=g, anchor="ma")
    k.text((640, 470), "UP TO 8°", 36, GOLD, a=seg(t, 1.6, 2.1))

def scene2(k, t, d):
    k.tag((60, 50), "SAME OLD TRACK", GOLD, a=seg(t, 0, 0.4))
    b1 = seg(t, 0.3, 1.2); b2 = seg(t, 0.9, 2.0)
    k.text((80, 170), "NORMAL TRAIN", 32, WHITE, a=b1)
    k.rect((80, 215, 80 + 560*b1, 285), fill=(120, 126, 140), a=b1)
    k.text((80, 330), "TILTING TRAIN", 32, GREEN, a=b2)
    k.rect((80, 375, 80 + 756*b2, 445), fill=(60, 190, 110), a=b2)
    k.text((880, 320), "+35%", 44, GREEN, a=seg(t, 2.0, 2.4), anchor="ra")
    k.text((80, 470), "SPEED IN THE SAME BEND (UP TO)", 24, GREY, a=b2)
    c = seg(t, d*0.55, d*0.55 + 0.4)
    k.cross((120, 640), 30, RED, a=c)
    k.text((175, 615), "DOES NOT STOP TIPPING OVER", 34, WHITE, a=c)
    k.text((175, 665), "wheels and rails set the safety limit", 28, GREY, a=c, bold=False)
SCENES = [scene0, scene1, scene2]
