# Animated explanation for the solution video of Quiz #37 (contrails = ice crystals). Drawn with pipeline/explain_kit.py.
import math
from explain_kit import WHITE, GOLD, GREEN, RED, BLUE, GREY, seg, lerp, ease

def engine(k, x, y, a=1.0):
    k.shape([(x, y - 55), (x + 230, y - 62), (x + 250, y - 40), (x + 250, y + 40), (x + 230, y + 62), (x, y + 55)],
            fill=(200, 204, 210), outline=WHITE, w=2, a=a)
    k.shape([(x, y - 35), (x - 60, y - 22), (x - 60, y + 22), (x, y + 35)], fill=(120, 125, 132), outline=WHITE, w=2, a=a)

def scene0(k, t, d):
    k.tag((60, 50), "BURNING FUEL MAKES WATER", GOLD, a=seg(t, 0, 0.4))
    engine(k, 620, 260, seg(t, 0.1, 0.5))
    p = seg(t, 0.5, 2.2)
    for j in range(14):
        ph = (j/14 + t*0.35) % 1.0
        x = 560 - ph*480*p; y = 260 + math.sin(j*2.3 + t*2)*40*ph
        k.circle((x, y), 7 + 6*ph, fill=BLUE, a=p*(1 - ph)*0.9)
    k.text((300, 360), "HOT, HUMID EXHAUST", 28, BLUE, a=seg(t, 0.8, 1.2), anchor="ma", bold=False)
    # bars: what burning jet fuel turns into
    bx = 160
    v = seg(t, d*0.35, d*0.35 + 1.2)
    k.text((bx, 470), "WHAT BURNING FUEL PRODUCES", 26, GREY, a=seg(t, d*0.3, d*0.3 + 0.4), bold=False)
    k.rect((bx, 520, bx + 600*0.71*v, 580), fill=GREY, a=seg(t, d*0.3, d*0.3 + 0.3))
    k.text((bx + 600*0.71*v + 20, 532), "CO₂  71 %", 30, WHITE, a=v)
    k.rect((bx, 610, bx + 600*0.28*v, 670), fill=BLUE, a=seg(t, d*0.3, d*0.3 + 0.3))
    k.text((bx + 600*0.28*v + 20, 622), "WATER VAPOR  28 %", 30, BLUE, a=v)
    k.text((480, 740), "more than a quarter is water", 30, GOLD, a=seg(t, d*0.65, d*0.65 + 0.4), anchor="ma", bold=False)

def crystal(k, c, r, a):
    for j in range(3):
        ang = j*math.pi/3
        dx, dy = r*math.cos(ang), r*math.sin(ang)
        k.line((c[0] - dx, c[1] - dy), (c[0] + dx, c[1] + dy), WHITE, 3, a=a)

def scene1(k, t, d):
    k.tag((60, 50), "IT FREEZES INSTANTLY", BLUE, a=seg(t, 0, 0.4))
    # thermometer
    ta = seg(t, 0.1, 0.5)
    k.rect((80, 150, 120, 470), outline=WHITE, w=3, r=20, a=ta)
    k.circle((100, 500), 38, fill=BLUE, a=ta)
    k.rect((88, 300 + 160*(1 - seg(t, 0.3, 1.4)), 112, 480), fill=BLUE, a=ta)
    k.text((150, 280), "−40 °C", 54, BLUE, a=seg(t, 0.8, 1.2))
    k.text((150, 350), "OR COLDER", 28, GREY, a=seg(t, 0.9, 1.3), bold=False)
    # engine -> vapour -> ice crystals, with the gap
    engine(k, 760, 640, seg(t, 0.4, 0.8))
    p = seg(t, 1.2, 2.4)
    for j in range(16):
        ph = (j/16 + t*0.3) % 1.0
        x = 700 - ph*620*p; y = 640 + math.sin(j*1.7)*50*ph
        if x > 470:
            k.circle((x, y), 6, fill=BLUE, a=p*0.9)
        else:
            crystal(k, (x, y), 12 + 4*ph, p)
    g = seg(t, d*0.55, d*0.55 + 0.5)
    k.line((700, 740), (480, 740), GOLD, 4, prog=g)
    for xx in (700, 480):
        k.line((xx, 722), (xx, 758), GOLD, 4, a=g)
    k.text((590, 770), "GAP: VAPOR STILL COOLING", 24, GOLD, a=g, anchor="ma")
    k.text((240, 770), "ICE", 30, WHITE, a=seg(t, 1.8, 2.2), anchor="ma")

def scene2(k, t, d):
    k.tag((60, 50), "HUMIDITY DECIDES", GREEN, a=seg(t, 0, 0.4))
    k.text((100, 150), "DRY AIR", 30, GREY, a=seg(t, 0.2, 0.6))
    a1 = seg(t, 0.3, 0.8)
    for j in range(10):
        x = 820 - j*65
        k.circle((x, 260), 18 + j*1.5, fill=WHITE, a=a1*max(0, 1 - j/6))
    k.text((860, 330), "GONE IN SECONDS", 26, RED, a=seg(t, 0.8, 1.2), anchor="ra")
    k.text((100, 420), "HUMID AIR", 30, GREY, a=seg(t, 1.2, 1.6))
    sp = seg(t, 1.4, d*0.6)
    k.shape([(860, 560), (120, 560 - 20 - 60*sp), (120, 560 + 20 + 60*sp)], fill=(235, 238, 245, 200), a=seg(t, 1.3, 1.7))
    k.text((860, 640), "LASTS FOR HOURS", 26, GREEN, a=seg(t, 2.0, 2.4), anchor="ra")
    w = seg(t, d*0.62, d*0.62 + 0.5)
    k.rect((120, 700, 840, 820), fill=(10, 13, 20, 210), r=18, a=w)
    k.text((480, 718), "CONTRAILS", 40, WHITE, a=w, anchor="ma")
    k.text((480, 772), "= condensation trails", 28, GOLD, a=w, anchor="ma", bold=False)

SCENES = [scene0, scene1, scene2]
