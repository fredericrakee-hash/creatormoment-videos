# Animated explanation for the solution video of Quiz #56 (aircraft de-icing). Drawn with pipeline/explain_kit.py.
import math
from explain_kit import WHITE, GOLD, GREEN, RED, BLUE, GREY, seg, lerp, ease
ORANGE = (255, 140, 40)

def airfoil(k, x, y, L, a, col=(200, 204, 210)):
    pts = []
    for i in range(41):
        u = i/40; th = 0.12*L*(1.4845*math.sqrt(u) - 0.63*u - 1.758*u*u + 1.4215*u**3 - 0.5075*u**4)
        pts.append((x + u*L, y - th - 0.03*L*math.sin(math.pi*u)))
    for i in range(40, -1, -1):
        u = i/40; th = 0.12*L*(1.4845*math.sqrt(u) - 0.63*u - 1.758*u*u + 1.4215*u**3 - 0.5075*u**4)
        pts.append((x + u*L, y + th*0.6 - 0.03*L*math.sin(math.pi*u)))
    k.shape(pts, fill=col, outline=WHITE, w=2, a=a)
    return pts[:41]

def scene0(k, t, d):
    k.tag((60, 50), "DE-ICING FLUID", ORANGE, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.6)
    top = airfoil(k, 140, 520, 680, a)
    clean = seg(t, d*0.35, d*0.9)
    for i, (px, py) in enumerate(top[2:-2]):
        if i/36 > clean: k.circle((px, py - 8), 9, fill=(235, 240, 248), a=a)
    nx = lerp(160, 800, clean)
    k.arrow((nx - 60, 250), (nx, 400), ORANGE, 6, a=a*seg(t, d*0.3, d*0.35), head=18)
    rows = [("GLYCOL + WATER", WHITE), ("DYED ORANGE", ORANGE), ("SPRAYED HOT", RED)]
    for i, (r, col) in enumerate(rows):
        p = seg(t, d*0.15 + i*d*0.15, d*0.15 + i*d*0.15 + 0.4)
        k.text((480, 650 + i*58), r, 36, col, a=p, anchor="ma")

def scene1(k, t, d):
    k.tag((60, 50), "WHY IT MATTERS", RED, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.6)
    y = 300
    k.text((80, y - 150), "CLEAN WING", 30, GREEN, a=a)
    airfoil(k, 200, y, 420, a)
    for j in range(4):
        yy = y - 60 + j*30
        k.line((80, yy), (680, yy - 10*math.sin(j)), BLUE, 3, a=a*0.8)
    k.arrow((410, y - 60), (410, y - 140), GREEN, 6, a=a, head=18)
    k.text((440, y - 150), "LIFT", 30, GREEN, a=a)
    p = seg(t, d*0.35, d*0.45)
    y2 = 640
    k.text((80, y2 - 150), "WITH FROST", 30, RED, a=p)
    top = airfoil(k, 200, y2, 420, p)
    for (px, py) in top[3:-3]: k.circle((px, py - 4), 5, fill=(235, 240, 248), a=p)
    for j in range(4):
        yy = y2 - 60 + j*30
        pts = [(80 + i*30, yy + (12*math.sin(i*1.7 + t*6 + j) if i > 6 else 0)) for i in range(21)]
        k.poly(pts, BLUE, 3, a=p*0.8)
    k.arrow((410, y2 - 60), (410, y2 - 95), RED, 6, a=p, head=14)
    k.text((440, y2 - 120), "LESS LIFT", 30, RED, a=seg(t, d*0.6, d*0.7))

def scene2(k, t, d):
    k.tag((60, 50), "THE GREEN COAT", GREEN, a=seg(t, 0, 0.4))
    a = seg(t, 0.1, 0.6)
    airfoil(k, 140, 360, 680, a)
    g = seg(t, d*0.1, d*0.4)
    k.line((180, 318), (lerp(180, 760, g), 318), (110, 230, 130), 12, a=a)
    k.text((480, 150), "THICK · CLINGS TO THE WING", 34, (110, 230, 130), a=seg(t, d*0.2, d*0.3), anchor="ma")
    # countdown clock
    c = (480, 640); p = seg(t, d*0.45, d*0.55)
    k.circle(c, 110, outline=WHITE, w=5, a=p)
    f = min(1.0, max(0.0, (t - d*0.5)/(d*0.45)))
    k.arc(c, 110, -90, -90 + 360*(1 - f), GOLD, 10, a=p)
    ang = math.radians(-90 + 360*f)
    k.line(c, (c[0] + math.cos(ang)*80, c[1] + math.sin(ang)*80), GOLD, 6, a=p)
    k.text((480, 790), "TAKE OFF BEFORE TIME RUNS OUT", 30, GOLD, a=seg(t, d*0.6, d*0.7), anchor="ma")
SCENES = [scene0, scene1, scene2]
