# Animated explanation for the solution video of Quiz #45 (helicopter wire strike protection system). Drawn with pipeline/explain_kit.py.
import math
from explain_kit import WHITE, GOLD, GREEN, RED, BLUE, GREY, seg, lerp, ease

def heli(k, x, y, a=1.0, cutters=True, hl=0.0, sc=0.62):
    """side view, nose to the right; (x, y) = cabin floor at the nose end"""
    def P(dx, dy): return (x + dx*sc, y + dy*sc)
    body = [P(-520, -170), P(-330, -150), P(-250, -120), P(-240, -20), P(-40, 0), P(40, -30),
            P(70, -90), P(40, -150), P(-40, -175), P(-250, -180), P(-330, -175)]
    k.shape(body, fill=(78, 86, 70), a=a)
    k.shape([P(2, -150), P(40, -148), P(66, -95), P(30, -95)], fill=(20, 24, 30), a=a)
    k.shape([P(-500, -170), P(-540, -260), P(-500, -260), P(-460, -170)], fill=(78, 86, 70), a=a)
    k.line(P(-120, -180), P(-120, -215), GREY, 6, a=a)
    k.line(P(-480, -220), P(220, -225), (40, 44, 40), 6, a=a)
    k.circle(P(-160, 20), 12, fill=(30, 30, 30), a=a)
    if cutters:
        c = (int(lerp(200, 255, hl)), int(lerp(204, 200, hl)), int(lerp(210, 90, hl)))
        k.shape([P(-60, -176), P(-20, -176), P(40, -245), P(25, -250)], fill=c, a=a)
        k.shape([P(-30, -2), P(10, -8), P(80, 60), P(62, 66)], fill=c, a=a)
        k.line(P(22, -150), P(50, -95), c, 4, a=a)

def scene0(k, t, d):
    k.tag((60, 50), "WIRE STRIKE PROTECTION", GOLD, a=seg(t, 0, 0.4))
    v = seg(t, 0.2, 0.7)
    # pylons + sagging power line across the valley, helicopter flying toward it
    for px in (90, 890):
        k.line((px, 720), (px, 330), GREY, 6, a=v); k.line((px - 40, 360), (px + 40, 360), GREY, 6, a=v)
    sag = [(90 + 800*q/20, 360 + 120*math.sin(math.pi*q/20)) for q in range(21)]
    k.poly(sag, (210, 210, 215), 3, a=v*seg(t, 0.8, 1.6))
    hx = lerp(380, 640, ease(seg(t, 0.6, d)))
    heli(k, hx, 560, a=v, cutters=False)
    z = seg(t, d*0.45, d*0.45 + 0.4)
    k.text((480, 760), "ALMOST INVISIBLE FROM THE COCKPIT", 32, GOLD, a=z, anchor="ma")

def scene1(k, t, d):
    k.tag((60, 50), "GUIDED INTO THE BLADE", GOLD, a=seg(t, 0, 0.4))
    v = seg(t, 0.2, 0.7)
    heli(k, 600, 520, a=v, hl=seg(t, 1.0, 1.6), sc=1.0)
    # the wire slides up the windshield bar into the roof blade, then snaps
    p = ease(seg(t, 1.2, d*0.6))
    cut = t > d*0.6
    wx = lerp(900, 655, min(1, p*1.6)); wy = lerp(420, 285, min(1, max(0, p*1.6 - 0.6)/1.0)) if p > 0.375 else 420
    if not cut:
        k.line((wx, 60), (wx, wy - 10), (220, 220, 225), 4, a=v)
        k.line((wx, wy + 10), (wx, 760), (220, 220, 225), 4, a=v)
        k.arrow((800, 470), (680, 400), BLUE, 4, a=v*seg(t, 1.2, 1.6), head=14)
    else:
        f = ease(seg(t, d*0.6, d*0.6 + 0.6))
        k.line((655, 60), (655 + 30*f, 250 - 40*f), (220, 220, 225), 4, a=v)
        k.line((655, 760), (655 + 60*f, 320 + 60*f), (220, 220, 225), 4, a=v)
        k.text((480, 790), "SNIP - LIKE GIANT SCISSORS", 34, GREEN, a=f, anchor="ma")

def scene2(k, t, d):
    k.tag((60, 50), "US ARMY", GOLD, a=seg(t, 0, 0.4))
    v = seg(t, 0.2, 0.7)
    k.text((260, 150), "LATE 1970s", 30, WHITE, a=v, anchor="ma")
    a1 = seg(t, 0.6, 1.4)
    k.text((260, 230), "1 IN 6", 110, RED, a=a1, anchor="ma")
    k.text((260, 370), "AVIATION DEATHS", 28, WHITE, a=a1, anchor="ma", bold=False)
    k.text((260, 410), "FROM WIRE STRIKES", 28, WHITE, a=a1, anchor="ma", bold=False)
    a2 = seg(t, d*0.5, d*0.5 + 0.6)
    k.text((700, 150), "1996 - 2002", 30, WHITE, a=a2, anchor="ma")
    k.text((700, 230), "ZERO", 110, GREEN, a=a2, anchor="ma")
    k.text((700, 370), "DEADLY WIRE STRIKES", 28, WHITE, a=a2, anchor="ma", bold=False)
    k.check((700, 520), 40, GREEN, 8, a=a2, prog=seg(t, d*0.5 + 0.3, d*0.5 + 0.9))
    k.line((480, 150), (480, 560), GREY, 2, a=v)

SCENES = [scene0, scene1, scene2]
