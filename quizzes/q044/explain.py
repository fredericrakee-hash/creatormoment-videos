# Animated explanation for the solution video of Quiz #44 (jet blast deflector). Drawn with pipeline/explain_kit.py.
import math
from explain_kit import WHITE, GOLD, GREEN, RED, BLUE, GREY, seg, lerp, ease

DECKY = 600
def jet(k, x, a=1.0):
    # simple side silhouette, nose to the right
    k.shape([(x, DECKY-70), (x+60, DECKY-95), (x+250, DECKY-95), (x+330, DECKY-75), (x+250, DECKY-55), (x+10, DECKY-55)], fill=(120, 126, 138), a=a)
    k.shape([(x+20, DECKY-95), (x+50, DECKY-170), (x+95, DECKY-170), (x+90, DECKY-95)], fill=(120, 126, 138), a=a)
    k.line((x+80, DECKY-55), (x+80, DECKY-8), GREY, 4, a=a); k.line((x+260, DECKY-55), (x+260, DECKY-8), GREY, 4, a=a)
def panel(k, ang, a=1.0, hot=0.0):
    hx = 330; L = 170
    tip = (hx - L*math.cos(ang), DECKY - L*math.sin(ang))
    col = (int(lerp(150, 255, hot)), int(lerp(155, 120, hot)), int(lerp(165, 70, hot)))
    k.line((hx, DECKY), tip, col, 14, a=a)
    return tip

def scene0(k, t, d):
    k.tag((60, 50), "JET BLAST DEFLECTOR", GOLD, a=seg(t, 0, 0.4))
    v = seg(t, 0.2, 0.7)
    k.line((40, DECKY), (920, DECKY), WHITE, 4, a=v)
    jet(k, 380, a=v)
    p = seg(t, 0.8, 1.6)
    for j, dy in enumerate((-80, -70, -60)):
        k.arrow((380, DECKY + dy), (380 - 300*p, DECKY + dy), (255, 140, 60), 6, prog=1, a=v*p, head=18)
    n = int(1200*ease(seg(t, 1.0, d*0.6)))
    k.text((480, 200), f"{n:,} °C", 100, (255, 140, 60), a=seg(t, 0.8, 1.2), anchor="ma")
    k.text((480, 330), "FIGHTER EXHAUST AT FULL POWER", 30, WHITE, a=seg(t, 1.2, 1.6), anchor="ma", bold=False)

def scene1(k, t, d):
    k.tag((60, 50), "PROTECTS EVERYONE BEHIND", GOLD, a=seg(t, 0, 0.4))
    v = seg(t, 0.2, 0.7)
    k.line((40, DECKY), (920, DECKY), WHITE, 4, a=v)
    jet(k, 420, a=v)
    # crew + jet waiting behind
    for x in (90, 130):
        k.circle((x, DECKY - 70), 10, fill=GREEN, a=v); k.line((x, DECKY - 60), (x, DECKY - 20), GREEN, 6, a=v)
    up = ease(seg(t, d*0.35, d*0.35 + 0.8))
    tip = panel(k, math.radians(52)*up, a=v)
    if up < 0.5:
        hit = seg(t, 0.6, 1.2)
        k.arrow((410, DECKY - 70), (160, DECKY - 70), RED, 6, prog=hit, a=v*hit*(1-up*2), head=18)
        k.cross((110, DECKY - 140), 28, RED, 7, a=v*hit*(1-up*2))
    else:
        f = seg(t, d*0.35 + 0.8, d*0.35 + 1.4)
        k.line((410, DECKY - 70), (330, DECKY - 70), (255, 140, 60), 6, a=v*f)
        k.arrow((330, DECKY - 70), (200, DECKY - 330), (255, 140, 60), 6, prog=f, a=v*f, head=18)
        k.check((110, DECKY - 140), 28, GREEN, 7, a=v*f, prog=f)
        k.text((480, 720), "THE BLAST GOES UP, NOT BACK", 34, GREEN, a=f, anchor="ma")

def scene2(k, t, d):
    k.tag((60, 50), "COOLED BY SEAWATER", GOLD, a=seg(t, 0, 0.4))
    v = seg(t, 0.2, 0.7)
    # panel face with cooling pipes, water flowing through
    k.rect((180, 170, 780, 560), fill=(60, 64, 72), r=16, a=v)
    for j in range(7):
        y = 210 + j*50
        k.line((210, y), (750, y), (110, 115, 125), 10, a=v)
        x0 = 210 + ((t*300 + j*70) % 520)
        k.arrow((x0, y), (x0 + 30, y), BLUE, 5, a=v*seg(t, 0.8, 1.3), head=10)
    k.text((480, 600), "SEAWATER FROM THE FIRE MAIN", 32, BLUE, a=seg(t, 0.8, 1.3), anchor="ma")
    z = seg(t, d*0.55, d*0.55 + 0.4)
    k.text((480, 690), "NEWER CARRIERS:", 30, WHITE, a=z, anchor="ma", bold=False)
    k.text((480, 740), "CERAMIC HEAT TILES", 42, GOLD, a=z, anchor="ma")

SCENES = [scene0, scene1, scene2]
