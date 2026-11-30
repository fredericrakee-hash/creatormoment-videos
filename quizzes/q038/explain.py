# Animated explanation for the solution video of Quiz #38 (Orion launch abort system). Drawn with pipeline/explain_kit.py.
import math
from explain_kit import WHITE, GOLD, GREEN, RED, BLUE, GREY, seg, lerp, ease

ORANGE = (200, 110, 40)

def stack(k, x, y, a=1.0, sep=0.0, with_rocket=True):
    """side view: rocket body below y, capsule + tower on top (moved up by sep px)"""
    if with_rocket:
        k.rect((x - 40, y, x + 40, y + 500), fill=ORANGE, a=a)
        k.shape([(x - 40, y), (x - 26, y - 30), (x + 26, y - 30), (x + 40, y)], fill=(225, 228, 232), a=a)
    cy = y - 30 - sep
    k.shape([(x - 26, cy), (x - 12, cy - 45), (x + 12, cy - 45), (x + 26, cy)], fill=(225, 228, 232), outline=WHITE, w=2, a=a)
    k.rect((x - 5, cy - 135, x + 5, cy - 45), fill=(225, 228, 232), a=a)
    k.shape([(x - 5, cy - 135), (x, cy - 158), (x + 5, cy - 135)], fill=(225, 228, 232), a=a)
    return cy

def scene0(k, t, d):
    k.tag((60, 50), "LAUNCH ABORT SYSTEM", GOLD, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.5)
    stack(k, 300, 330, a)
    # warning on the rocket
    w = seg(t, d*0.35, d*0.35 + 0.4)
    blink = 1.0 if int(t*3) % 2 == 0 else 0.5
    k.circle((300, 650), 46, fill=RED, a=w*blink)
    k.text((300, 622), "!", 52, WHITE, a=w*blink, anchor="ma")
    k.text((380, 630), "SOMETHING GOES WRONG", 30, RED, a=w)
    v = seg(t, d*0.6, d*0.6 + 0.4)
    k.rect((480, 220, 900, 380), fill=(10, 13, 20, 210), r=18, a=v)
    k.text((690, 240), "FIRES WITHIN", 30, WHITE, a=v, anchor="ma", bold=False)
    k.text((690, 290), "MILLISECONDS", 48, GOLD, a=v, anchor="ma")

def scene1(k, t, d):
    k.tag((60, 50), "IT PULLS THE CAPSULE AWAY", GREEN, a=seg(t, 0, 0.4))
    p = seg(t, 0.5, 2.4)
    sep = 220*p
    cy = stack(k, 300, 560, 1.0, sep=sep)
    # abort plumes from the top of the tower, angled down and out
    fl = seg(t, 0.4, 0.6)*(0.8 + 0.2*math.sin(t*30))
    for s in (-1, 1):
        k.shape([(300 + s*5, cy - 120), (300 + s*60, cy - 40), (300 + s*30, cy - 30)], fill=(255, 190, 90), a=fl)
    k.arrow((150, 620), (150, 260), GOLD, 6, prog=seg(t, 0.6, 1.6))
    v = seg(t, 1.0, 1.4)
    k.text((520, 260), "0 → 500 mph", 56, GOLD, a=v)
    k.text((520, 335), "(about 800 km/h)", 28, GREY, a=v, bold=False)
    k.text((520, 400), "IN ABOUT 2 SECONDS", 34, WHITE, a=seg(t, 1.5, 1.9))
    k.text((520, 500), "400,000 lb OF THRUST", 30, GREY, a=seg(t, d*0.6, d*0.6 + 0.4), bold=False)

def scene2(k, t, d):
    k.tag((60, 50), "ON A NORMAL FLIGHT", BLUE, a=seg(t, 0, 0.4))
    # left: abort path -> steer + parachutes
    a = seg(t, 0.2, 0.6)
    k.text((230, 140), "ABORT", 32, RED, a=a, anchor="ma")
    k.text((230, 190), "steer clear,", 28, WHITE, a=seg(t, 0.4, 0.8), anchor="ma", bold=False)
    k.text((230, 230), "then parachutes", 28, WHITE, a=seg(t, 0.6, 1.0), anchor="ma", bold=False)
    pc = seg(t, 0.8, 1.6)
    k.arc((230, 420), 90, 180, 360, WHITE, 5, a=pc)
    for dx in (-80, 0, 80):
        k.line((230 + dx, 420), (230, 540), GREY, 2, a=pc)
    k.shape([(205, 540), (255, 540), (245, 575), (215, 575)], fill=(225, 228, 232), a=pc)
    # right: normal launch -> tower thrown away
    k.text((700, 140), "NORMAL LAUNCH", 32, GREEN, a=seg(t, d*0.4, d*0.4 + 0.4), anchor="ma")
    b = seg(t, d*0.45, d*0.45 + 0.4)
    j = seg(t, d*0.55, d*0.55 + 1.2)
    k.rect((680, 420, 720, 720), fill=ORANGE, a=b)
    k.shape([(680, 420), (690, 390), (710, 390), (720, 420)], fill=(225, 228, 232), a=b)
    x2, y2 = 700 + 90*j, 390 - 160*j
    k.shape([(x2 - 12, y2), (x2 - 5, y2 - 30), (x2 + 5, y2 - 30), (x2 + 12, y2)], fill=(225, 228, 232), outline=WHITE, w=2, a=b)
    k.rect((x2 - 3, y2 - 100, x2 + 3, y2 - 30), fill=(225, 228, 232), a=b)
    k.text((700, 760), "ONLY THE SMALL MOTOR FIRES:", 24, GREY, a=seg(t, d*0.6, d*0.6 + 0.4), anchor="ma", bold=False)
    k.text((700, 800), "TOWER THROWN AWAY", 30, GOLD, a=seg(t, d*0.65, d*0.65 + 0.4), anchor="ma")

SCENES = [scene0, scene1, scene2]
