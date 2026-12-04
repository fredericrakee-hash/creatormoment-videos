# Animated explanation for the solution video of Quiz #46 (Space Shuttle external tank: bare orange foam). Drawn with pipeline/explain_kit.py.
import math
from explain_kit import WHITE, GOLD, GREEN, RED, BLUE, GREY, seg, lerp, ease

ORANGE = (214, 110, 45)
def tank(k, cx, top, bot, col, a=1.0, r=110):
    left = [(cx - r*(1 - (q/12)**1.8), top + 170 - 170*q/12) for q in range(13)]
    right = [(cx + r*(1 - (q/12)**1.8), top + 170 - 170*q/12) for q in range(11, -1, -1)]
    k.shape([(cx - r, bot)] + left + right + [(cx + r, bot)], fill=col, a=a)

def scene0(k, t, d):
    k.tag((60, 50), "SPRAY-ON FOAM INSULATION", GOLD, a=seg(t, 0, 0.4))
    v = seg(t, 0.2, 0.7)
    tank(k, 250, 110, 760, ORANGE, a=v)
    # cutaway: foam layer over aluminium wall, cold propellant inside
    k.rect((480, 260, 900, 600), fill=(30, 34, 44), r=12, a=v)
    k.rect((500, 300, 560, 560), fill=(170, 175, 185), a=v)
    k.rect((560, 300, 660, 560), fill=ORANGE, a=v)
    k.text((530, 580), "METAL WALL", 20, WHITE, a=v, anchor="ma", bold=False)
    k.text((610, 270), "FOAM", 24, GOLD, a=v, anchor="ma")
    k.text((780, 300), "-253 °C", 40, BLUE, a=seg(t, 0.8, 1.2), anchor="ma")
    k.text((780, 350), "INSIDE", 22, WHITE, a=seg(t, 0.8, 1.2), anchor="ma", bold=False)
    k.line((380, 200), (500, 320), WHITE, 2, a=v)
    z = seg(t, d*0.45, d*0.45 + 0.4)
    k.text((690, 660), "KEEPS IT COLD", 34, GREEN, a=z, anchor="ma")
    k.text((690, 710), "STOPS ICE FORMING", 28, WHITE, a=seg(t, d*0.65, d*0.65 + 0.4), anchor="ma", bold=False)

def scene1(k, t, d):
    k.tag((60, 50), "STS-1 & STS-2 · 1981", GOLD, a=seg(t, 0, 0.4))
    v = seg(t, 0.2, 0.7)
    tank(k, 300, 110, 760, (225, 225, 222), a=v)
    k.text((300, 790), "WHITE PAINT", 28, WHITE, a=v, anchor="ma")
    z = seg(t, d*0.5, d*0.5 + 0.5)
    k.text((700, 300), "+270 KG", 92, RED, a=z, anchor="ma")
    k.text((700, 410), "EXTRA WEIGHT", 30, WHITE, a=z, anchor="ma", bold=False)
    k.text((700, 470), "ON EVERY LAUNCH", 30, WHITE, a=z, anchor="ma", bold=False)

def scene2(k, t, d):
    k.tag((60, 50), "FROM FLIGHT 3 ON", GOLD, a=seg(t, 0, 0.4))
    v = seg(t, 0.2, 0.7)
    f = ease(seg(t, 0.6, 1.6))
    col = tuple(int(lerp(c0, c1, f)) for c0, c1 in zip((225, 225, 222), ORANGE))
    tank(k, 300, 110, 760, col, a=v)
    k.text((300, 790), "BARE FOAM", 28, GOLD, a=seg(t, 1.2, 1.6), anchor="ma")
    z = seg(t, d*0.45, d*0.45 + 0.5)
    k.text((700, 300), "-270 KG", 92, GREEN, a=z, anchor="ma")
    k.text((700, 410), "= MORE CARGO", 34, WHITE, a=seg(t, d*0.6, d*0.6 + 0.4), anchor="ma")
    k.text((700, 460), "INTO ORBIT", 34, WHITE, a=seg(t, d*0.6, d*0.6 + 0.4), anchor="ma")
    k.check((700, 590), 40, GREEN, 8, a=z, prog=seg(t, d*0.6, d*0.6 + 0.6))

SCENES = [scene0, scene1, scene2]
