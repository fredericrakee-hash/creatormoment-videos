# Animated explanation for the solution video of Quiz #60 (tire vent spews). Drawn with pipeline/explain_kit.py.
import math
from explain_kit import WHITE, GOLD, GREEN, RED, BLUE, GREY, seg, lerp, ease
STEEL = (150, 156, 166); HOT = (255, 120, 60); RUB = (48, 46, 44); MOLD = (118, 124, 134); HOLE = (70, 100, 140)

def mold(k, a, fill=0.0, vents=True, spew=0.0, air=0.0, t=0.0):
    """cross-section: two steel mold halves with a tread-shaped cavity, rubber filling in"""
    k.rect((140, 180, 820, 330), fill=MOLD, outline=WHITE, w=2, a=a)
    k.rect((140, 560, 820, 710), fill=MOLD, outline=WHITE, w=2, a=a)
    # cavity with tread grooves (ribs of the mold stick down)
    for i in range(5):
        k.rect((190 + i*130, 330, 230 + i*130, 380), fill=MOLD, outline=WHITE, w=2, a=a)
    if fill > 0:
        top = lerp(560, 330, fill)
        k.rect((142, top, 818, 558), fill=RUB, outline=(170, 170, 170), w=2, a=a)
        for i in range(5):
            if top < 380: k.rect((190 + i*130, max(top, 330), 230 + i*130, 380), fill=MOLD, outline=WHITE, w=2, a=a)
    if vents:
        for i in range(4):
            x = 290 + i*130
            k.rect((x - 5, 200, x + 5, 330), fill=HOLE, a=a)
            if spew > 0:
                k.rect((x - 5, lerp(330, 220, spew), x + 5, 330), fill=RUB, a=a)
            if air > 0:
                ph = (t*0.9 + i*0.23) % 1.0
                k.arrow((x, 330 - 10), (x, 330 - 10 - 120*ph), BLUE, 4, a=a*air*(1 - ph), head=12)

def scene0(k, t, d):
    k.tag((60, 50), "HOW A TIRE IS MADE", GOLD, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.6)
    mold(k, a, fill=seg(t, d*0.3, d*0.85), vents=False)
    k.text((480, 120), "HOT STEEL MOLD", 36, HOT, a=seg(t, d*0.15, d*0.25), anchor="ma")
    k.text((480, 470), "SOFT RUBBER", 30, GREY, a=seg(t, d*0.5, d*0.6), anchor="ma")
    for s in (-1, 1):
        k.arrow((480 + s*300, 800), (480 + s*300, 735), GOLD, 6, a=seg(t, d*0.4, d*0.5), head=18)
    k.text((480, 790), "HEAT + PRESSURE", 32, GOLD, a=seg(t, d*0.45, d*0.55), anchor="ma")

def scene1(k, t, d):
    k.tag((60, 50), "TINY VENT HOLES", BLUE, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.5)
    mold(k, a, fill=lerp(0.75, 1.0, seg(t, 0.2, d*0.4)), vents=True, spew=seg(t, d*0.55, d*0.85), air=seg(t, 0.3, 0.6)*(1 - seg(t, d*0.5, d*0.6)), t=t)
    k.text((480, 120), "TRAPPED AIR ESCAPES", 34, BLUE, a=seg(t, d*0.15, d*0.25)*(1 - seg(t, d*0.5, d*0.55)), anchor="ma")
    k.text((480, 120), "RUBBER SQUEEZES IN TOO", 34, GOLD, a=seg(t, d*0.55, d*0.65), anchor="ma")
    k.text((480, 790), "…AND HARDENS THERE", 32, WHITE, a=seg(t, d*0.8, d*0.9), anchor="ma")

def scene2(k, t, d):
    k.tag((60, 50), "VENT SPEWS", GREEN, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.5)
    k.clip(0.55, (60, 110, 520, 560), a=a*0.95)
    k.rect((60, 110, 520, 560), outline=WHITE, w=2, r=26, a=a)
    rows = [("GRIP", "NO EFFECT"), ("SAFETY", "NO EFFECT"), ("OVER TIME", "WEAR OFF")]
    for i, (l, v) in enumerate(rows):
        p = seg(t, d*(0.25 + i*0.15), d*(0.35 + i*0.15))
        k.text((560, 170 + i*120), l, 28, GREY, a=p)
        k.text((560, 205 + i*120), v, 40, GREEN if i == 2 else WHITE, a=p)
    k.text((480, 680), "JUST LEFTOVERS FROM THE MOLD", 34, GOLD, a=seg(t, d*0.75, d*0.85), anchor="ma")
SCENES = [scene0, scene1, scene2]
