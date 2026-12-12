# Animated explanation for the solution video of Quiz #62 (gold-tinted stealth fighter canopy). Drawn with pipeline/explain_kit.py.
import math
from explain_kit import WHITE, GOLD, GREEN, RED, BLUE, GREY, seg, lerp, ease
JET = (120, 126, 136)

def canopy(k, a, film=True):
    """side cross-section: fuselage line + canopy bubble, pilot helmet and seat inside"""
    k.line((80, 560), (880, 560), JET, 6, a=a)
    k.arc((480, 560), 230, 180, 360, GOLD if film else (190, 200, 210), w=10 if film else 4, a=a)
    k.circle((470, 420), 44, fill=(90, 94, 100), outline=WHITE, w=2, a=a)          # helmet
    k.rect((380, 390, 420, 560), fill=(60, 62, 66), outline=WHITE, w=2, a=a)         # seat
    k.rect((560, 470, 650, 520), fill=(60, 62, 66), outline=WHITE, w=2, a=a)         # instruments

def scene0(k, t, d):
    k.tag((60, 50), "A SEE-THROUGH METAL FILM", GOLD, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.5)
    canopy(k, a, True)
    # light passes through
    lp = seg(t, d*0.15, d*0.4)
    for j in range(3):
        k.arrow((190 + j*40, 150), (lerp(190 + j*40, 360 + j*40, lp), lerp(150, 430, lp)), (255, 240, 200), 4, a=a*seg(t, d*0.15, d*0.2), head=14)
    k.text((210, 120), "LIGHT: PASSES", 28, (255, 240, 200), a=seg(t, d*0.2, d*0.3), anchor="ma")
    # radar bounces off
    rp = seg(t, d*0.5, d*0.7); bp = seg(t, d*0.7, d*0.85)
    k.arrow((880, 160), (lerp(880, 690, rp), lerp(160, 370, rp)), BLUE, 6, a=seg(t, d*0.5, d*0.55), head=18)
    k.arrow((690, 370), (lerp(690, 900, bp), lerp(370, 300, bp)), BLUE, 6, a=bp, head=18)
    k.text((760, 110), "RADAR: BOUNCES OFF", 28, BLUE, a=seg(t, d*0.55, d*0.65), anchor="ma")
    k.text((480, 640), "IT CONDUCTS ELECTRICITY", 32, GOLD, a=seg(t, d*0.8, d*0.9), anchor="ma")
    k.text((480, 690), "(INDIUM TIN OXIDE OR GOLD)", 26, GREY, a=seg(t, d*0.85, d*0.95), anchor="ma")

def scene1(k, t, d):
    k.tag((60, 50), "WITHOUT THE FILM", RED, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.5)
    canopy(k, a, False)
    rp = seg(t, d*0.15, d*0.4)
    k.arrow((880, 170), (lerp(880, 520, rp), lerp(170, 410, rp)), BLUE, 6, a=seg(t, d*0.15, d*0.2), head=18)
    for j, (p, q) in enumerate([((500, 410), (900, 240)), ((420, 450), (900, 300)), ((600, 480), (900, 360))]):
        bp = seg(t, d*(0.45 + j*0.08), d*(0.6 + j*0.08))
        k.arrow(p, (lerp(p[0], q[0], bp), lerp(p[1], q[1], bp)), RED, 7, a=bp, head=20)
    k.text((480, 640), "HELMET, SEAT + INSTRUMENTS", 32, WHITE, a=seg(t, d*0.5, d*0.6), anchor="ma")
    k.text((480, 690), "REFLECT RADAR LIKE A MIRROR", 32, RED, a=seg(t, d*0.6, d*0.7), anchor="ma")

def scene2(k, t, d):
    k.tag((60, 50), "PART OF THE STEALTH DESIGN", GREEN, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.5)
    k.clip(0.45, (60, 110, 900, 560), a=a*0.95)
    k.rect((60, 110, 900, 560), outline=WHITE, w=2, r=26, a=a)
    rows = [("SHAPE", "DEFLECTS RADAR"), ("GOLD CANOPY", "KEEPS IT OUT"), ("RESULT", "HARD TO SPOT")]
    for i, (l, v) in enumerate(rows):
        p = seg(t, d*(0.2 + i*0.18), d*(0.3 + i*0.18))
        k.text((100, 600 + i*85), l, 26, GREY, a=p)
        k.text((420, 596 + i*85), v, 38, GREEN if i == 2 else WHITE, a=p)
SCENES = [scene0, scene1, scene2]
