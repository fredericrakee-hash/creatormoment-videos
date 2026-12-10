# Animated explanation for the solution video of Quiz #57 (rocket hold-down clamps). Drawn with pipeline/explain_kit.py.
import math
from explain_kit import WHITE, GOLD, GREEN, RED, BLUE, GREY, seg, lerp, ease
ORANGE = (255, 140, 40)

def rocket(k, x, y, a, lift=0.0, flame=1.0):
    """simple side view: body, engines, flame. (x, y) = engine exit centre"""
    y = y - lift
    k.rect((x - 40, y - 330, x + 40, y - 20), fill=(215, 218, 224), outline=WHITE, w=2, a=a)
    k.shape([(x - 40, y - 330), (x, y - 390), (x + 40, y - 330)], fill=(215, 218, 224), outline=WHITE, w=2, a=a)
    k.rect((x - 40, y - 190, x + 40, y - 165), fill=(30, 32, 38), a=a)
    k.rect((x - 38, y - 20, x + 38, y), fill=(70, 60, 55), a=a)
    if flame > 0:
        f = 1 + 0.08*math.sin(lift*0.3 + flame*20)
        k.shape([(x - 34, y), (x + 34, y), (x, y + 150*flame*f)], fill=(255, 170, 70), a=a*min(1, flame*2))
        k.shape([(x - 18, y), (x + 18, y), (x, y + 80*flame*f)], fill=(255, 240, 200), a=a*min(1, flame*2))

def clamps(k, x, y, a, open_=0.0):
    for s in (-1, 1):
        k.rect((x + s*70 - 22, y - 70, x + s*70 + 22, y + 30), fill=(60, 64, 72), outline=WHITE, w=2, a=a)
        ang = math.radians(100*open_)
        px, py = x + s*90, y - 70
        ex, ey = px - s*math.cos(ang)*55, py - math.sin(ang)*55
        k.line((px, py), (ex, ey), GOLD, 12, a=a)
    k.rect((x - 150, y + 30, x + 150, y + 60), fill=(45, 48, 54), a=a)

def scene0(k, t, d):
    k.tag((60, 50), "ENGINE CHECK", GOLD, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.6)
    rocket(k, 250, 720, a, flame=seg(t, 0.3, 0.9))
    clamps(k, 250, 720, a)
    # 9 engine status lights turning green one by one + thrust bar
    p = seg(t, d*0.2, d*0.3)
    k.text((640, 200), "9 ENGINES", 34, WHITE, a=p, anchor="ma")
    for i in range(9):
        cx, cy = 560 + (i % 3)*80, 280 + (i//3)*80
        ok = t > d*0.3 + i*d*0.04
        k.circle((cx, cy), 26, fill=GREEN if ok else (70, 74, 82), outline=WHITE, w=2, a=p)
    q = seg(t, d*0.55, d*0.62)
    k.text((640, 560), "THRUST", 30, GREY, a=q, anchor="ma")
    k.rect((500, 600, 780, 640), outline=WHITE, w=2, a=q)
    fill = seg(t, d*0.6, d*0.92)
    k.rect((504, 604, 504 + 272*fill, 636), fill=GOLD, a=q)
    k.text((640, 670), "FULL & STEADY?", 34, GOLD, a=seg(t, d*0.8, d*0.9), anchor="ma")

def scene1(k, t, d):
    k.tag((60, 50), "ALL GOOD → RELEASE", GREEN, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.5)
    op = seg(t, d*0.15, d*0.3)
    lift = 150*seg(t, d*0.3, d*0.6)**2
    clamps(k, 250, 720, a, open_=op)
    rocket(k, 250, 720, a, lift=lift)
    k.check((640, 260), 60, GREEN, 10, a=seg(t, d*0.1, d*0.2), prog=seg(t, d*0.1, d*0.25))
    k.text((640, 360), "CLAMPS OPEN", 36, GREEN, a=seg(t, d*0.15, d*0.25), anchor="ma")
    p = seg(t, d*0.6, d*0.7)
    k.text((640, 470), "IN THE AIR:", 30, GREY, a=p, anchor="ma")
    k.text((640, 515), "NO WAY BACK", 38, RED, a=p, anchor="ma")
    q = seg(t, d*0.78, d*0.88)
    k.text((640, 620), "ON THE PAD:", 30, GREY, a=q, anchor="ma")
    k.text((640, 665), "SAFE SHUTDOWN", 38, GREEN, a=q, anchor="ma")

def scene2(k, t, d):
    k.tag((60, 50), "LAUNCH ABORTS", RED, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.5)
    fl = 1.0 - seg(t, d*0.45, d*0.6)
    clamps(k, 250, 720, a)
    rocket(k, 250, 720, a, flame=fl*seg(t, 0.2, 0.6))
    for i, (yr, why) in enumerate((("2013", "THRUST ROSE TOO SLOWLY"), ("2020", "ODD ENGINE DATA"))):
        p = seg(t, d*0.12 + i*d*0.15, d*0.22 + i*d*0.15)
        y = 220 + i*170
        k.text((470, y), yr, 44, GOLD, a=p)
        k.text((470, y + 56), why, 28, WHITE, a=p)
    k.cross((620, 600), 44, RED, 9, a=seg(t, d*0.5, d*0.6))
    k.text((620, 680), "ENGINES OFF", 34, RED, a=seg(t, d*0.55, d*0.65), anchor="ma")
    k.text((620, 730), "ROCKET STAYS DOWN", 30, WHITE, a=seg(t, d*0.7, d*0.8), anchor="ma")
SCENES = [scene0, scene1, scene2]
