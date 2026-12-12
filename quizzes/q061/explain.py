# Animated explanation for the solution video of Quiz #61 (reentry radio blackout). Drawn with pipeline/explain_kit.py.
import math
from explain_kit import WHITE, GOLD, GREEN, RED, BLUE, GREY, seg, lerp, ease
HOT = (255, 120, 60); PL = (255, 150, 90); CAPC = (190, 195, 205)

def capsule(k, cx, cy, s, a):
    """side view: heat shield on the left (flying left), cone to the right"""
    k.shape([(cx - 30*s, cy - 70*s), (cx + 70*s, cy - 28*s), (cx + 70*s, cy + 28*s), (cx - 30*s, cy + 70*s)], fill=CAPC, outline=WHITE, w=2, a=a)
    k.arc((cx + 60*s, cy), 105*s, 138, 222, (120, 80, 60), w=int(14*s), a=a)

def shell(k, cx, cy, s, a, t=0.0):
    for j in range(3):
        r = (120 + j*16)*s + 3*math.sin(t*9 + j)
        k.arc((cx + 50*s, cy), r, 120, 240, HOT if j == 0 else PL, w=10 - j*3, a=a*(1 - j*0.25))
    for j in range(2):
        y = cy + (j*2 - 1)*(110*s)
        k.line((cx + 20*s, y), (cx + 330*s, y + (j*2 - 1)*40*s), PL, 8, a=a*0.6)

def scene0(k, t, d):
    k.tag((60, 50), "WHAT THE FIRE REALLY IS", GOLD, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.5); cx, cy = 560, 430
    capsule(k, cx, cy, 1.0, a)
    k.arrow((cx - 40, 760), (cx - 260, 760), WHITE, 5, a=a, head=18)
    k.text((cx - 150, 785), "~40,000 KM/H", 28, WHITE, a=a, anchor="ma")
    # air particles streaming in and piling up in front of the shield
    sq = seg(t, d*0.15, d*0.45)
    for i in range(14):
        y = 230 + i*30
        x = lerp(60 + (i*53) % 160, cx - 120 - (i % 3)*14, sq)
        k.circle((x, y), 8, fill=BLUE, a=a*(1 - seg(t, d*0.5, d*0.62)))
    k.text((240, 150), "AIR SQUEEZED + HEATED", 32, HOT, a=seg(t, d*0.2, d*0.3)*(1 - seg(t, d*0.5, d*0.58)), anchor="ma")
    # atoms split: + ions and - electrons
    sp = seg(t, d*0.55, d*0.7)
    for i in range(14):
        y = 230 + i*30; x = cx - 120 - (i % 3)*14
        k.text((x - 26, y), "+", 34, HOT, a=sp, anchor="mm")
        k.text((x - 70 - 14*math.sin(t*6 + i), y + 6*math.cos(t*5 + i)), "−", 34, BLUE, a=sp, anchor="mm")
    k.text((240, 150), "ATOMS TORN APART", 32, GOLD, a=sp, anchor="ma")
    k.text((480, 830), "ELECTRICALLY CHARGED GAS = PLASMA", 30, GOLD, a=seg(t, d*0.8, d*0.9), anchor="ma")

def scene1(k, t, d):
    k.tag((60, 50), "RADIO WAVES CAN'T GET THROUGH", RED, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.5); cx, cy = 430, 330
    capsule(k, cx, cy, 0.9, a); shell(k, cx, cy, 0.9, a, t)
    # ground station
    k.line((140, 790), (820, 790), GREY, 3, a=a)
    k.shape([(700, 790), (760, 790), (730, 700)], outline=WHITE, w=3, a=a)
    k.arc((730, 690), 40, 200, 340, WHITE, w=4, a=a)
    k.text((730, 810), "MISSION CONTROL", 24, GREY, a=a, anchor="ma")
    # waves from the ground bounce off the plasma shell
    for j in range(4):
        ph = (t*0.7 + j*0.25) % 1.0
        p0 = (720, 650); p1 = (lerp(720, 520, ph), lerp(650, 470, ph))
        k.circle(p1, 10, outline=BLUE, w=4, a=a*seg(t, d*0.2, d*0.3)*(1 - ph))
    k.cross((540, 490), 34, RED, 8, a=seg(t, d*0.45, d*0.55))
    k.text((60, 660), "PLASMA REFLECTS AND", 30, WHITE, a=seg(t, d*0.5, d*0.6))
    k.text((60, 702), "SWALLOWS RADIO WAVES", 30, WHITE, a=seg(t, d*0.5, d*0.6))

def scene2(k, t, d):
    k.tag((60, 50), "PLANNED BLACKOUT", GREEN, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.5)
    k.clip(0.6, (60, 110, 900, 470), a=a*0.95)
    k.rect((60, 110, 900, 470), outline=WHITE, w=2, r=26, a=a)
    # timeline
    y = 640; x0, x1, xb0, xb1 = 80, 880, 300, 640
    p = seg(t, d*0.15, d*0.8)
    k.line((x0, y), (lerp(x0, x1, p), y), GREY, 6, a=a)
    if p*(x1 - x0) + x0 > xb0:
        k.line((xb0, y), (min(xb1, lerp(x0, x1, p)), y), RED, 14, a=a)
    k.text((190, 590), "CONTACT", 24, GREEN, a=a, anchor="ma")
    k.text(((xb0 + xb1)/2, 590), "PLASMA · ~6 MIN", 24, RED, a=seg(t, d*0.3, d*0.4), anchor="ma")
    k.text((760, 590), "CONTACT", 24, GREEN, a=seg(t, d*0.7, d*0.8), anchor="ma")
    k.check((760, 720), 30, GREEN, 7, a=seg(t, d*0.75, d*0.85), prog=seg(t, d*0.75, d*0.9))
    k.text((480, 800), "SLOWER + COOLER = VOICES BACK", 32, GOLD, a=seg(t, d*0.8, d*0.9), anchor="ma")
SCENES = [scene0, scene1, scene2]
