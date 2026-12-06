# Animated explanation for the solution video of Quiz #50 (why manhole covers are round). Drawn with pipeline/explain_kit.py.
import math
from explain_kit import WHITE, GOLD, GREEN, RED, BLUE, GREY, seg, lerp, ease

IRON = (70, 72, 78)
def rot(p, c, a):
    x, y = p[0] - c[0], p[1] - c[1]
    return (c[0] + x*math.cos(a) - y*math.sin(a), c[1] + x*math.sin(a) + y*math.cos(a))

def scene0(k, t, d):
    k.tag((60, 50), "CUT THROUGH THE STREET", GOLD, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.6)
    # road surface + frame with a ledge, shaft below
    k.rect((40, 300, 260, 340), fill=(40, 40, 44), outline=WHITE, w=2, a=a)
    k.rect((700, 300, 920, 340), fill=(40, 40, 44), outline=WHITE, w=2, a=a)
    k.shape([(260, 300), (300, 300), (300, 330), (330, 330), (330, 360), (260, 360)], fill=(90, 90, 96), outline=WHITE, w=2, a=a)
    k.shape([(700, 300), (660, 300), (660, 330), (630, 330), (630, 360), (700, 360)], fill=(90, 90, 96), outline=WHITE, w=2, a=a)
    k.rect((330, 360, 630, 760), fill=(6, 7, 10), outline=GREY, w=2, a=a)
    k.text((480, 700), "SHAFT", 30, GREY, a=a, anchor="ma")
    l = seg(t, 0.6, 1.3); dy = lerp(-120, 0, ease(l))
    k.rect((302, 304 + dy, 658, 328 + dy), fill=IRON, outline=WHITE, w=2, a=l)
    k.text((480, 220), "LID", 34, WHITE, a=l, anchor="ma")
    g = seg(t, d*0.4, d*0.4 + 0.5)
    k.arrow((200, 470), (300, 340), GOLD, 5, prog=g, a=g)
    k.text((60, 480), "LEDGE", 32, GOLD, a=g)
    h = seg(t, d*0.62, d*0.62 + 0.5)
    k.line((330, 400), (630, 400), BLUE, 4, a=h); k.line((302, 270), (658, 270), GREEN, 4, a=h)
    k.text((480, 410), "OPENING", 28, BLUE, a=h, anchor="ma")
    k.text((690, 245), "LID: A BIT WIDER", 28, GREEN, a=h)

def scene1(k, t, d):
    k.tag((60, 50), "SEEN FROM ABOVE", GOLD, a=seg(t, 0, 0.4))
    # left: square lid turns diagonal and slips through
    a = seg(t, 0.1, 0.6)
    c1 = (250, 420); s_ = 120
    k.rect((c1[0] - s_ + 14, c1[1] - s_ + 14, c1[0] + s_ - 14, c1[1] + s_ - 14), fill=(6, 7, 10), outline=GREY, w=2, a=a)
    r = seg(t, 0.8, d*0.45)
    ang = math.radians(45)*ease(r)
    sink = seg(t, d*0.45, d*0.45 + 0.8)
    sc = 1 - 0.55*ease(sink)
    pts = [rot((c1[0] + x*s_*0.98*sc*0.72, c1[1] + y*s_*0.98*sc*0.72*(1 - 0.0)), c1, 0) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    # lid drawn as a thin plate seen edge-on when diagonal: squash one axis
    sq = 1 - 0.8*ease(r)
    plate = [rot((c1[0] + x*s_*sc, c1[1] + y*s_*sc*sq), c1, ang) for x, y in ((-1, -0.1), (1, -0.1), (1, 0.1), (-1, 0.1))] if r > 0.02 else \
            [(c1[0] - s_, c1[1] - s_), (c1[0] + s_, c1[1] - s_), (c1[0] + s_, c1[1] + s_), (c1[0] - s_, c1[1] + s_)]
    if r <= 0.02:
        k.shape(plate, fill=IRON, outline=WHITE, w=2, a=a)
    else:
        k.line(rot((c1[0] - s_*1.41*sc, c1[1]), c1, 0), rot((c1[0] + s_*1.41*sc, c1[1]), c1, 0), WHITE, int(10 + 30*(1 - ease(r))), a=a*(1 - 0.6*ease(sink)))
    k.text((c1[0], 600), "SQUARE", 32, WHITE, a=a, anchor="ma")
    k.text((c1[0], 650), "TURNED DIAGONAL:", 26, GREY, a=seg(t, 1.0, 1.4), anchor="ma")
    k.text((c1[0], 690), "SLIPS THROUGH", 30, RED, a=seg(t, d*0.45, d*0.45 + 0.4), anchor="ma")
    k.cross((c1[0], 780), 30, RED, a=seg(t, d*0.5, d*0.5 + 0.3))
    # right: circle turns, never fits through
    c2 = (700, 420)
    k.circle(c2, 106, fill=(6, 7, 10), outline=GREY, w=2, a=a)
    k.circle(c2, 120, fill=IRON, outline=WHITE, w=2, a=a)
    ang2 = t*1.5
    k.line(rot((c2[0] - 120, c2[1]), c2, ang2), rot((c2[0] + 120, c2[1]), c2, ang2), GOLD, 4, a=seg(t, d*0.55, d*0.55 + 0.4))
    k.text((c2[0], 600), "ROUND", 32, WHITE, a=a, anchor="ma")
    k.text((c2[0], 650), "SAME WIDTH", 26, GREY, a=seg(t, d*0.55, d*0.55 + 0.4), anchor="ma")
    k.text((c2[0], 690), "IN EVERY DIRECTION", 26, GREY, a=seg(t, d*0.55, d*0.55 + 0.4), anchor="ma")
    k.check((c2[0], 780), 30, GREEN, a=seg(t, d*0.7, d*0.7 + 0.3))

def scene2(k, t, d):
    k.tag((60, 50), "BONUS", GREEN, a=seg(t, 0, 0.4))
    a = seg(t, 0.2, 0.7)
    c = (lerp(200, 520, ease(seg(t, d*0.5, d*0.95))), 330)
    k.line((80, 330 + 90), (880, 330 + 90), GREY, 3, a=a)
    rr = seg(t, d*0.5, d*0.95)*3.2
    k.circle(c, 90, fill=IRON, outline=WHITE, w=2, a=a)
    k.line(rot((c[0] - 90, c[1]), c, rr), rot((c[0] + 90, c[1]), c, rr), GOLD, 4, a=a)
    k.text((480, 470), "IT ROLLS INSTEAD OF BEING CARRIED", 32, WHITE, a=seg(t, d*0.5, d*0.5 + 0.4), anchor="ma")
    q = seg(t, 0.3, 0.8)
    k.circle((480, 670), 84, fill=(6, 7, 10), outline=GREY, w=2, a=q)
    k.circle((480, 670), 78, fill=IRON, outline=WHITE, w=2, a=q)
    k.line(rot((402, 670), (480, 670), t*2.0), rot((558, 670), (480, 670), t*2.0), GOLD, 4, a=q)
    k.text((480, 780), "FITS BACK IN ANY WAY ROUND", 32, GREEN, a=q, anchor="ma")
SCENES = [scene0, scene1, scene2]
