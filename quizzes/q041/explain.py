# Animated explanation for the solution video of Quiz #41 (sparks under an F1 car = titanium skid blocks in the plank). Drawn with pipeline/explain_kit.py.
import math
from explain_kit import WHITE, GOLD, GREEN, RED, BLUE, GREY, seg, lerp, ease

ROAD = 600
WOOD = (150, 100, 55)
TI = (200, 205, 215)

def car_side(k, x0, y_off=0.0, a=1.0):
    """simple side silhouette of an F1 car, nose to the right; floor bottom at ROAD-24+y_off"""
    fb = ROAD - 24 + y_off
    k.shape([(x0 + 40, fb), (x0 + 700, fb), (x0 + 760, fb - 30), (x0 + 600, fb - 60), (x0 + 420, fb - 120),
             (x0 + 300, fb - 150), (x0 + 120, fb - 130), (x0 + 40, fb - 90)], fill=(60, 66, 78), a=a)
    k.rect((x0 + 10, fb - 190, x0 + 70, fb - 120), fill=(60, 66, 78), r=6, a=a)        # rear wing
    for wx in (x0 + 140, x0 + 600):
        k.circle((wx, ROAD - 62 + y_off*0.2), 62, fill=(25, 25, 28), a=a)
        k.circle((wx, ROAD - 62 + y_off*0.2), 34, fill=(70, 72, 80), a=a)
    return fb

def scene0(k, t, d):
    k.tag((60, 50), "UNDER THE FLOOR", GOLD, a=seg(t, 0, 0.4))
    v = seg(t, 0.2, 0.7)
    k.line((40, ROAD), (920, ROAD), GREY, 3, a=v)
    fb = car_side(k, 80, a=v)
    p = seg(t, 1.0, 2.0)
    k.rect((180, fb, lerp(180, 760, p), fb + 12), fill=WOOD, r=3, a=v)
    k.text((470, fb + 140), "WOODEN PLANK", 30, WOOD, a=seg(t, 1.6, 2.1), anchor="ma")
    s = seg(t, d*0.5, d*0.5 + 0.6)
    for x in (260, 470, 660):
        k.rect((x - 34, fb + 10, x + 34, fb + 18), fill=TI, r=2, a=s)
        k.arrow((x, fb + 120), (x, fb + 26), GOLD, 4, prog=s, a=s, head=14)
    k.text((470, 160), "SMALL TITANIUM SKID BLOCKS", 38, GOLD, a=s, anchor="ma")

def scene1(k, t, d):
    k.tag((60, 50), "DOWNFORCE", BLUE, a=seg(t, 0, 0.4))
    v = seg(t, 0.2, 0.7)
    k.line((40, ROAD), (920, ROAD), GREY, 3, a=v)
    # bump in the road travelling under the car
    press = seg(t, 0.8, 1.8)
    bob = 12*press + 4*math.sin(t*14)*press
    fb = car_side(k, 80, y_off=bob, a=v)
    for x in (260, 470, 660):
        k.rect((x - 34, fb + 10, x + 34, fb + 18), fill=TI, r=2, a=v)
    for x in (300, 470, 640):
        k.arrow((x, 150), (x, 150 + 120*press), BLUE, 6, prog=press, a=press, head=18)
    k.text((470, 120), "AIR PRESSES THE CAR DOWN", 34, BLUE, a=press, anchor="ma")
    sp = seg(t, d*0.45, d*0.45 + 0.4)
    import random
    r = random.Random(int(t*12))
    for _ in range(28):
        x = r.choice((260, 470, 660)); L = r.uniform(40, 200); ang = math.radians(r.uniform(165, 195))
        y = ROAD - 2
        k.line((x, y), (x + L*math.cos(ang), y - abs(L*math.sin(ang))*0.6 - r.uniform(0, 30)), (255, 210, 120), 3, a=sp*r.uniform(0.5, 1))
    k.text((470, 700), "TITANIUM SCRAPES THE ASPHALT", 36, GOLD, a=sp, anchor="ma")
    k.text((470, 755), "WHITE-HOT SPARKS", 30, WHITE, a=sp, anchor="ma", bold=False)

def scene2(k, t, d):
    k.tag((60, 50), "SINCE 2015", GOLD, a=seg(t, 0, 0.4))
    v = seg(t, 0.3, 0.8)
    # before / after cards
    k.rect((80, 150, 450, 560), fill=(30, 34, 44), r=16, a=v)
    k.rect((510, 150, 880, 560), fill=(30, 34, 44), r=16, a=seg(t, d*0.35, d*0.35 + 0.5))
    k.text((265, 180), "BEFORE", 30, GREY, a=v, anchor="ma")
    k.text((265, 240), "HEAVY METAL", 40, WHITE, a=v, anchor="ma")
    k.rect((200, 330, 330, 360), fill=(110, 112, 120), r=4, a=v)
    c = seg(t, 1.2, 1.8)
    k.text((265, 420), "COULD BREAK OFF", 30, RED, a=c, anchor="ma")
    k.text((265, 465), "AND HIT SOMEONE", 30, RED, a=c, anchor="ma")
    k.cross((265, 520), 22, RED, 6, a=c)
    w = seg(t, d*0.35, d*0.35 + 0.5)
    k.text((695, 180), "NOW", 30, GREY, a=w, anchor="ma")
    k.text((695, 240), "TITANIUM", 40, GOLD, a=w, anchor="ma")
    k.rect((630, 330, 760, 360), fill=TI, r=4, a=w)
    z = seg(t, d*0.55, d*0.55 + 0.5)
    k.text((695, 420), "LIGHTER, SAFER", 30, GREEN, a=z, anchor="ma")
    k.text((695, 465), "MORE SPARKS", 30, GOLD, a=z, anchor="ma")
    k.check((695, 520), 22, GREEN, 6, a=z, prog=z)

SCENES = [scene0, scene1, scene2]
