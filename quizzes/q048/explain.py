# Animated explanation for the solution video of Quiz #48 (bow thruster). Drawn with pipeline/explain_kit.py.
import math
from explain_kit import WHITE, GOLD, GREEN, RED, BLUE, GREY, seg, lerp, ease

HULL = (34, 44, 70)
def bow_top(k, cx=480, cy=430, a=1.0, dy=0.0):
    """ship seen from above, bow pointing right"""
    pts = [(60, cy - 120 + dy), (560, cy - 120 + dy), (760, cy - 90 + dy), (880, cy + dy), (760, cy + 90 + dy), (560, cy + 120 + dy), (60, cy + 120 + dy)]
    k.shape(pts, fill=HULL, outline=WHITE, w=3, a=a)
def bow_side(k, a=1.0):
    """ship seen from the side, bow to the right, waterline at y=360"""
    pts = [(60, 200), (700, 200), (880, 190), (840, 470), (760, 560), (60, 560)]
    k.shape(pts, fill=HULL, outline=WHITE, w=3, a=a)
    k.line((20, 360), (940, 360), BLUE, 3, a=a)
    k.text((30, 322), "WATERLINE", 24, BLUE, a=a)

def scene0(k, t, d):
    k.tag((60, 50), "SEEN FROM THE SIDE", GOLD, a=seg(t, 0, 0.4))
    bow_side(k, seg(t, 0.1, 0.6))
    v = seg(t, 0.8, 1.4)
    k.circle((700, 440), 62, fill=(5, 6, 10), outline=GOLD, w=4, a=v)
    k.text((700, 600), "TUNNEL", 36, GOLD, a=v, anchor="ma")
    w = seg(t, d*0.45, d*0.45 + 0.5)
    k.tag((60, 650), "SEEN FROM ABOVE", BLUE, a=w)
    # small plan view underneath: tunnel straight across the hull
    pts = [(160, 720), (560, 720), (700, 760), (560, 800), (160, 800)]
    k.shape(pts, fill=HULL, outline=WHITE, w=2, a=w)
    k.rect((470, 718, 510, 802), fill=(5, 6, 10), outline=GOLD, w=2, a=w)
    p = seg(t, d*0.65, d*0.65 + 0.5)
    for s in (-1, 1): k.line((490, 760), (490 + s*0, 760 + s*30), GOLD, 6, a=p)
    k.line((478, 760), (502, 760), GOLD, 6, a=p)
    k.text((725, 728), "PROPELLER", 28, GOLD, a=p)
    k.text((725, 762), "INSIDE", 28, GOLD, a=p)

def scene1(k, t, d):
    k.tag((60, 50), "SEEN FROM ABOVE", GOLD, a=seg(t, 0, 0.4))
    mv = seg(t, d*0.45, d*0.95)
    dy = -70*mv
    bow_top(k, dy=dy)
    k.rect((630, 430 - 125 + dy, 690, 430 + 125 + dy), fill=(5, 6, 10), outline=GOLD, w=3)
    ang = t*14
    for j in range(3):
        a_ = ang + j*2*math.pi/3
        k.line((660, 430 + dy), (660 + 26*math.cos(a_), 430 + dy + 60*math.sin(a_)*0.5), GOLD, 7)
    q = seg(t, 0.8, 1.6)
    for j in range(3):
        y0 = 430 + 125 + dy + 10 + j*40
        k.arrow((660 - 30 + j*30, y0), (660 - 30 + j*30, y0 + 120*q), BLUE, 6, prog=q, a=0.9)
    k.text((660, 780 + dy*0), "WATER OUT", 32, BLUE, a=q, anchor="ma")
    r = seg(t, d*0.45, d*0.45 + 0.4)
    k.arrow((300, 330 + dy), (300, 170 + dy), GREEN, 10, prog=r, head=30)
    k.text((330, 200 + dy), "SHIP PUSHED", 34, GREEN, a=r)
    k.text((330, 240 + dy), "THE OTHER WAY", 34, GREEN, a=r)

def scene2(k, t, d):
    k.tag((60, 50), "BOW THRUSTER", GREEN, a=seg(t, 0, 0.4))
    # quay at the top, ship docking from below
    k.rect((40, 150, 920, 230), fill=(90, 88, 84), outline=WHITE, w=2)
    k.text((480, 172), "QUAY", 30, WHITE, anchor="ma")
    mv = seg(t, 0.4, d*0.6)
    dy = lerp(170, 0, mv)
    pts = [(80, 260 + dy), (600, 260 + dy), (760, 290 + dy), (860, 340 + dy), (760, 390 + dy), (600, 420 + dy), (80, 420 + dy)]
    k.shape(pts, fill=HULL, outline=WHITE, w=3)
    k.rect((680, 280 + dy, 712, 400 + dy), fill=(5, 6, 10), outline=GOLD, w=2)
    k.rect((110, 270 + dy, 142, 410 + dy), fill=(5, 6, 10), outline=GOLD, w=2, a=seg(t, d*0.7, d*0.7 + 0.4))
    k.text((126, 430 + dy + 10), "STERN THRUSTER", 26, GOLD, a=seg(t, d*0.7, d*0.7 + 0.4))
    k.cross((300, 720), 34, RED, a=seg(t, d*0.35, d*0.35 + 0.3))
    k.text((350, 700), "NO TUGBOAT NEEDED", 36, WHITE, a=seg(t, d*0.35, d*0.35 + 0.3))
    k.text((480, 790), "WORKS BEST AT LOW SPEED", 32, GREY, a=seg(t, d*0.5, d*0.5 + 0.4), anchor="ma")

SCENES = [scene0, scene1, scene2]
