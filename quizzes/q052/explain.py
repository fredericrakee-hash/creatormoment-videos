# Animated explanation for the solution video of Quiz #52 (lift axle on a semi-trailer). Drawn with pipeline/explain_kit.py.
import math
from explain_kit import WHITE, GOLD, GREEN, RED, BLUE, GREY, seg, lerp, ease

BODY = (200, 202, 206); TIRE = (30, 30, 34)
def trailer(k, x0, y0, lift, a, cargo=0.0):
    # side view: box 600 wide, axles at the back
    k.rect((x0, y0, x0 + 600, y0 + 150), fill=(60, 64, 72), outline=WHITE, w=2, r=6, a=a)
    if cargo > 0:
        for i in range(5):
            k.rect((x0 + 30 + i*112, y0 + 150 - 120*cargo, x0 + 130 + i*112, y0 + 145), fill=(150, 110, 60), outline=(220, 180, 120), w=2, a=a*cargo)
    k.rect((x0 + 20, y0 + 150, x0 + 590, y0 + 166), fill=(40, 42, 48), a=a)
    for j, ax in enumerate((x0 + 370, x0 + 450, x0 + 530)):
        dz = -lift*30 if j == 0 else 0
        k.circle((ax, y0 + 200 + dz), 34, fill=TIRE, outline=GREY, w=2, a=a)
        k.circle((ax, y0 + 200 + dz), 14, fill=(170, 172, 178), a=a)
    k.line((x0 - 40, y0 + 235), (x0 + 660, y0 + 235), GREY, 3, a=a)
def bars(k, x0, y0, vals, a, limit=150):
    k.line((x0 - 30, y0 - limit), (x0 + 230, y0 - limit), RED, 3, a=a)
    k.text((x0 + 240, y0 - limit - 16), "LEGAL LIMIT", 24, RED, a=a)
    for i, v in enumerate(vals):
        if v <= 0: continue
        col = RED if v > limit else GREEN
        k.rect((x0 + i*80, y0 - v, x0 + i*80 + 50, y0), fill=col + (200,), a=a)

def scene0(k, t, d):
    k.tag((60, 50), "LOADED", GOLD, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.6)
    drop = seg(t, d*0.45, d*0.45 + 0.8)
    trailer(k, 180, 140, 1 - drop, a, cargo=seg(t, 0.3, 1.0))
    for x in (300, 480, 660):
        k.arrow((x, 70), (x, 125), GOLD, 4, prog=seg(t, 0.8, 1.2), a=seg(t, 0.8, 1.2))
    # weight per axle: 2 axles over the limit, 3 axles under it
    w2, w3 = 190, 127
    vals = [lerp(0, w3, drop), lerp(w2, w3, drop), lerp(w2, w3, drop)]
    bars(k, 380, 720, vals, seg(t, 1.2, 1.7))
    k.text((480, 740), "WEIGHT ON EACH AXLE", 28, WHITE, a=seg(t, 1.2, 1.7), anchor="ma")
    k.cross((800, 640), 26, RED, a=seg(t, 1.6, 1.9)*(1 - drop))
    k.check((800, 640), 26, GREEN, a=drop)
    k.text((480, 790), "WHEELS DOWN: WEIGHT SPREAD OUT", 30, GREEN, a=seg(t, d*0.6, d*0.6 + 0.4), anchor="ma")

def scene1(k, t, d):
    k.tag((60, 50), "LIGHT OR EMPTY", GOLD, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.6)
    up = seg(t, 0.6, 1.4)
    trailer(k, 180, 140, up, a)
    k.arrow((550, 450), (550, 400), GOLD, 4, prog=up, a=up)
    k.text((550, 465), "RAISED", 28, GOLD, a=up, anchor="ma")
    rows = ["LESS TIRE WEAR", "LESS ROLLING RESISTANCE", "SAVES A LITTLE FUEL"]
    for i, r in enumerate(rows):
        p = seg(t, d*0.3 + i*d*0.18, d*0.3 + i*d*0.18 + 0.4)
        k.check((250, 585 + i*80), 20, GREEN, a=p)
        k.text((300, 568 + i*80), r, 34, WHITE, a=p)

def scene2(k, t, d):
    k.tag((60, 50), "SEEN FROM ABOVE", GOLD, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.6)
    turn = 0.25*math.sin(min(t, d)*0.8)
    def top(cx, cy, lifted, lab, col, a_):
        ang = turn
        def R(px, py):
            return (cx + px*math.cos(ang) - py*math.sin(ang), cy + px*math.sin(ang) + py*math.cos(ang))
        k.shape([R(-60, -260), R(60, -260), R(60, 200), R(-60, 200)], fill=(60, 64, 72), outline=WHITE, w=2, a=a_)
        for j, ay in enumerate((70, 115, 160)):
            on = not (lifted and j == 0)
            for s in (-1, 1):
                c = R(s*72, ay)
                k.shape([(c[0] - 12, c[1] - 18), (c[0] + 12, c[1] - 18), (c[0] + 12, c[1] + 18), (c[0] - 12, c[1] + 18)],
                        fill=TIRE if on else (70, 70, 76), outline=GREY if on else (90, 90, 96), w=2, a=a_)
                if on and j == 0 and not lifted:
                    p = seg(t, 1.0, 1.4)
                    k.arrow((c[0] + s*20, c[1]), (c[0] + s*70, c[1]), RED, 4, prog=p, a=a_*p, head=14)
        k.text((cx, cy + 250), lab, 28, col, a=a_, anchor="ma")
    top(280, 400, False, "3 AXLES DOWN", RED, a)
    k.text((280, 700), "TIRES SCRUB SIDEWAYS", 24, GREY, a=seg(t, 1.2, 1.6), anchor="ma")
    top(680, 400, True, "1 AXLE RAISED", GREEN, seg(t, d*0.4, d*0.4 + 0.5))
    k.text((680, 700), "TURNS MORE EASILY", 24, GREY, a=seg(t, d*0.5, d*0.5 + 0.4), anchor="ma")
    k.check((680, 790), 26, GREEN, a=seg(t, d*0.65, d*0.65 + 0.3))
SCENES = [scene0, scene1, scene2]
