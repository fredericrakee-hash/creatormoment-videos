# Animated explanation for the solution video of Quiz #43 (morning glory spillway). Drawn with pipeline/explain_kit.py.
import math
from explain_kit import WHITE, GOLD, GREEN, RED, BLUE, GREY, seg, lerp, ease

def section(k, a, level, flow, t):
    """cross-section: lake on the left, bell-mouth funnel, vertical shaft"""
    # ground / hillside
    k.shape([(60, 760), (900, 760), (900, 300), (700, 300), (700, 760)], fill=(52, 44, 34), a=a*0.0)
    # lake water body
    k.shape([(60, level), (lerp(360, 420, (600-level)/220), level), (360, 600), (60, 600)], fill=(30, 70, 110), a=a*0.85)
    k.waves(80, 340, level - 6, amp=4, n=6, col=BLUE, t=t, a=a)
    # funnel walls (left + right) and shaft
    L = [(360, 600), (380, 470), (400, 400), (420, 380)]
    R = [(640, 380), (660, 400), (680, 470), (700, 600)]
    k.poly([(420, 380), (455, 420), (480, 470), (490, 560), (490, 800)], (200, 196, 186), 6, a=a)
    k.poly([(640, 380), (605, 420), (580, 470), (570, 560), (570, 800)], (200, 196, 186), 6, a=a)
    k.line((420, 380), (360, 380), (200, 196, 186), 6, a=a)
    k.line((640, 380), (900, 380), (200, 196, 186), 6, a=a)
    if flow > 0:
        # water sheet over the lip and down the shaft
        for j in range(5):
            y0 = 400 + ((t*260 + j*90) % 400)
            k.arrow((520, y0), (520, y0 + 50), WHITE, 4, a=a*flow*0.9, head=12)
        k.arrow((330, level + 8), (450, 410), BLUE, 6, a=a*flow, head=16)

def scene0(k, t, d):
    k.tag((60, 50), "MORNING GLORY SPILLWAY", GOLD, a=seg(t, 0, 0.4))
    v = seg(t, 0.2, 0.7)
    fill = ease(seg(t, 0.8, d*0.45))
    level = lerp(470, 368, fill)
    section(k, v, level, ease(seg(t, d*0.45, d*0.55)), t)
    k.line((70, 380), (340, 380), RED, 3, a=v*0.9)
    k.text((80, 300), "LIP = FULL LEVEL", 26, RED, a=v)
    k.text((480, 690), "OVER THE LIP", 38, GOLD, a=seg(t, d*0.5, d*0.5 + 0.4), anchor="ma")
    k.text((480, 745), "AND STRAIGHT DOWN", 30, WHITE, a=seg(t, d*0.62, d*0.62 + 0.4), anchor="ma", bold=False)

def scene1(k, t, d):
    k.tag((60, 50), "THROUGH THE HILL", GOLD, a=seg(t, 0, 0.4))
    v = seg(t, 0.2, 0.7)
    # side view: lake, dam, creek downstream; tunnel runs under the hill past the dam
    k.shape([(60, 330), (430, 330), (430, 520), (60, 520)], fill=(30, 70, 110), a=v*0.85)
    k.text((90, 470), "LAKE", 28, BLUE, a=v)
    k.shape([(430, 300), (470, 300), (520, 640), (430, 640)], fill=(150, 146, 138), a=v)
    k.text((475, 270), "DAM", 26, WHITE, a=v, anchor="ma")
    k.shape([(520, 600), (900, 600), (900, 640), (520, 640)], fill=(30, 70, 110), a=v*0.85)
    k.text((880, 560), "PUTAH CREEK", 26, BLUE, a=v, anchor="ra")
    p = seg(t, 0.9, d*0.55)
    k.poly([(300, 330), (300, 560), (420, 700), (700, 700), (760, 610)], GOLD, 7, prog=p, a=v)
    if p > 0.98:
        for j in range(3):
            x0 = 600 + ((t*200 + j*90) % 260)
            k.arrow((x0, 620), (x0 + 40, 620), WHITE, 3, a=v, head=10)
    z = seg(t, d*0.6, d*0.6 + 0.4)
    k.text((480, 760), "IT NEVER SPILLS OVER THE DAM", 34, GREEN, a=z, anchor="ma")
    k.check((480, 830), 22, GREEN, 6, a=z, prog=z)

def scene2(k, t, d):
    k.tag((60, 50), "AT FULL FLOW", GOLD, a=seg(t, 0, 0.4))
    v = seg(t, 0.2, 0.7)
    n = int(1370*ease(seg(t, 0.5, d*0.45)))
    k.text((480, 180), f"{n:,} m³", 110, GOLD, a=v, anchor="ma")
    k.text((480, 320), "OF WATER EVERY SECOND", 32, WHITE, a=v, anchor="ma", bold=False)
    # olympic pool draining
    z = seg(t, d*0.5, d*0.5 + 0.4)
    k.rect((230, 450, 730, 640), outline=WHITE, w=4, r=8, a=z)
    lvl = ease(seg(t, d*0.55, d*0.85))
    k.rect((234, 454 + 182*lvl, 726, 636), fill=(40, 110, 170), r=6, a=z)
    k.text((480, 680), "OLYMPIC POOL: GONE IN", 32, WHITE, a=z, anchor="ma", bold=False)
    k.text((480, 730), "UNDER 2 SECONDS", 44, GREEN, a=seg(t, d*0.7, d*0.7 + 0.4), anchor="ma")

SCENES = [scene0, scene1, scene2]
