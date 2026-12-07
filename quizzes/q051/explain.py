# Animated explanation for the solution video of Quiz #51 (shock diamonds in an afterburner flame). Drawn with pipeline/explain_kit.py.
import math
from explain_kit import WHITE, GOLD, GREEN, RED, BLUE, GREY, seg, lerp, ease

ORANGE = (255, 150, 70)
CY = 470; X0 = 200; R0 = 66; P = 180
def boundary(x):
    u = (x - X0)/P
    return R0 - 9*(1 - math.cos(2*math.pi*u))
def nozzle(k, a):
    k.shape([(60, CY - 92), (150, CY - 74), (X0, CY - R0 - 6), (X0, CY - R0), (150, CY - 66), (60, CY - 80)], fill=(90, 92, 98), outline=WHITE, w=2, a=a)
    k.shape([(60, CY + 92), (150, CY + 74), (X0, CY + R0 + 6), (X0, CY + R0), (150, CY + 66), (60, CY + 80)], fill=(90, 92, 98), outline=WHITE, w=2, a=a)
    k.text((110, CY + 120), "NOZZLE", 26, GREY, a=a, anchor="ma")
def plume(k, a, xmax=920, col=ORANGE, w=3):
    up = [(x, CY - boundary(x)) for x in range(X0, xmax, 6)]
    dn = [(x, CY + boundary(x)) for x in range(X0, xmax, 6)]
    k.poly(up, col, w, a=a); k.poly(dn, col, w, a=a)
def shocks(k, t, t0, dt, a, col=WHITE):
    for j in range(4):
        p = seg(t, t0 + j*dt, t0 + j*dt + 0.5)
        xa, xm, xb = X0 + j*P, X0 + j*P + P/2, X0 + (j + 1)*P
        if xb > 940: break
        ra, rb = boundary(xa) - 4, boundary(xb) - 4
        for s in (-1, 1):
            k.line((xa, CY + s*ra), (xm, CY), col, 3, prog=p, a=a*p)
            k.line((xm, CY), (xb, CY + s*rb), col, 3, prog=p, a=a*p)

def scene0(k, t, d):
    k.tag((60, 50), "BEHIND THE ENGINE", GOLD, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.6)
    nozzle(k, a)
    g = seg(t, 0.6, 1.4)
    k.rect((X0, CY - R0 + 4, lerp(X0, 900, g), CY + R0 - 4), fill=(255, 140, 60, 70), a=g)
    k.arrow((X0 + 30, CY), (lerp(X0 + 30, 880, g), CY), ORANGE, 5, prog=g, a=g)
    k.text((540, CY - 56), "HOT GAS", 34, ORANGE, a=g, anchor="ma")
    q = seg(t, d*0.35, d*0.35 + 0.5)
    for x in (320, 520, 720):
        k.arrow((x, CY - 230), (x, CY - 100), BLUE, 4, prog=q, a=q)
        k.arrow((x, CY + 230), (x, CY + 100), BLUE, 4, prog=q, a=q)
    k.text((520, CY - 300), "OUTSIDE AIR PRESSURE", 32, BLUE, a=q, anchor="ma")
    r = seg(t, d*0.6, d*0.6 + 0.5)
    k.rect((300, CY + 270, 740, CY + 360), fill=(0, 0, 0, 150), outline=GOLD, w=2, r=20, a=r)
    k.text((520, CY + 292), "PRESSURES DON'T MATCH", 34, GOLD, a=r, anchor="ma")

def scene1(k, t, d):
    k.tag((60, 50), "SQUEEZE · SPRING BACK · REPEAT", GOLD, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.5)
    nozzle(k, a)
    g = seg(t, 0.3, 1.6)
    plume(k, a*g, xmax=int(lerp(X0 + 10, 930, g)))
    for j, x in enumerate((X0 + P/2, X0 + 1.5*P, X0 + 2.5*P)):
        q = seg(t, 1.0 + j*0.4, 1.4 + j*0.4)
        k.arrow((x, CY - 170), (x, CY - boundary(x) - 12), BLUE, 4, prog=q, a=q)
        k.arrow((x, CY + 170), (x, CY + boundary(x) + 12), BLUE, 4, prog=q, a=q)
    shocks(k, t, d*0.45, 0.35, 1.0)
    s_ = seg(t, d*0.45, d*0.45 + 0.4)
    k.text((520, CY + 200), "SHOCK WAVES", 40, WHITE, a=s_, anchor="ma")
    k.text((520, CY + 255), "THAT STAND STILL IN THE FLAME", 30, GREY, a=seg(t, d*0.6, d*0.6 + 0.4), anchor="ma")

def scene2(k, t, d):
    k.tag((60, 50), "WHERE IT GLOWS", GOLD, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.5)
    nozzle(k, a); plume(k, a, col=(255, 150, 70, 160)); shocks(k, t, -5, 0.0, 0.5, col=GREY)
    for j in range(4):
        x = X0 + j*P + P/2
        if x > 940: break
        p = seg(t, 0.6 + j*0.35, 1.0 + j*0.35)
        fl = 1 + 0.06*math.sin(t*9 + j)
        k.circle((x, CY), 40*p*fl, fill=(255, 190, 110, 90), a=p)
        k.circle((x, CY), 22*p*fl, fill=(255, 225, 170), a=p)
    k.text((520, CY - 190), "SQUEEZED + HEATED", 36, ORANGE, a=seg(t, 0.8, 1.2), anchor="ma")
    k.text((520, CY - 140), "LEFTOVER FUEL GLOWS", 30, WHITE, a=seg(t, 1.6, 2.0), anchor="ma")
    r = seg(t, d*0.55, d*0.55 + 0.5)
    k.rect((210, CY + 170, 830, CY + 320), fill=(0, 0, 0, 160), outline=GREEN, w=3, r=24, a=r)
    k.text((520, CY + 190), "SHOCK DIAMONDS", 54, GREEN, a=r, anchor="ma")
    k.text((520, CY + 262), "also called MACH DIAMONDS", 30, WHITE, a=seg(t, d*0.7, d*0.7 + 0.4), anchor="ma")
SCENES = [scene0, scene1, scene2]
