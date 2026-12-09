import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import json, math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from grade import grade

W, H, FPS = 1080, 1920, 30
NUM = 56
DUR = 53.1
CUTS = {"A": (0.0, 5.7), "B": (5.7, 11.6), "C": (11.6, 19.4), "D": (19.4, 26.8), "E": (26.8, 34.1)}
END3D = 34.1
BASE = QDIR
META = {int(k): v for k, v in json.load(open(f"{BASE}/meta.json")).items()}
FD = "/usr/share/fonts/opentype/inter/"
def F(n, s): return ImageFont.truetype(FD+n, s)
F_TITLE = F("InterDisplay-Black.otf", 92)
F_SUB = F("Inter-SemiBold.otf", 52)
F_TAG = F("Inter-SemiBold.otf", 30)
F_LAB = F("Inter-SemiBold.otf", 34)
F_Q = F("InterDisplay-Black.otf", 80)
F_OPT = F("InterDisplay-Black.otf", 58)
F_LET = F("InterDisplay-Black.otf", 60)
F_SMALL = F("Inter-SemiBold.otf", 38)
GOLD = (255, 200, 90)
BLUE = (140, 200, 255)

def ease(x):
    x = max(0, min(1, x)); return x*x*(3-2*x)

import sys as _s; _s.path.insert(0, "/home/claude/creatormoment-videos/pipeline")
try:
    from subs import make_subs
    _L = {}; exec(open(f"{QDIR}/voice.py").read().split("d = {}")[0].split('V = "am_michael"')[1], {}, _L)
    SUBS = make_subs(QDIR, {"v1": 0.3, "v2": 11.6, "v3": 19.4, "v4": 26.8}, {k: v[1] for k, v in _L["lines"].items()})
except Exception:
    SUBS = json.load(open(f"{QDIR}/subs.json"))
OPTS = [("A", "To wash off salt and dirt", 36.9), ("B", "To melt the ice", 39.4), ("C", "To protect the paint from the cold", 41.5), ("D", "To cool down the brakes", 44.2)]
VOICE_END = 46.5
def _fit():
    d = ImageDraw.Draw(Image.new("RGB", (8, 8))); sz = 58
    while sz > 34 and max(d.textlength(o[1], font=F("InterDisplay-Black.otf", sz)) for o in OPTS) > W-180-200: sz -= 2
    return F("InterDisplay-Black.otf", sz)
RED = (255, 110, 80)

F_OPT_FIT = None
def shadow_text(base, xy, txt, font, fill=(255, 255, 255), blur=6, sh=170, anchor="la", alpha=1.0):
    lay = Image.new("RGBA", base.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.text((xy[0]+2, xy[1]+3), txt, font=font, fill=(0, 0, 0, sh), anchor=anchor)
    lay = lay.filter(ImageFilter.GaussianBlur(blur))
    ImageDraw.Draw(lay).text(xy, txt, font=font, fill=fill, anchor=anchor)
    if alpha < 1: lay.putalpha(lay.split()[3].point(lambda v: int(v*alpha)))
    base.alpha_composite(lay)

def wrap(d, txt, font, maxw):
    out, cur = [], ""
    for w_ in txt.split():
        t_ = (cur+" "+w_).strip()
        if d.textlength(t_, font=font) > maxw and cur: out.append(cur); cur = w_
        else: cur = t_
    return out + [cur]

def shot_of(i):
    t = i/FPS
    for k, (a, b) in CUTS.items():
        if a <= t < b: return k, int(round(a*FPS))
    return "E", int(round(CUTS["E"][0]*FPS))

_cache = {}
HZ = {}
import numpy as _np
_TOP = _np.clip(0.62 + 0.38*(_np.arange(1920)/760.0), 0, 1)[:, None, None]
def _src(i):
    p = f"{BASE}/frames/f{i:04d}.png"
    if os.path.exists(p): return p
    s, i0 = shot_of(i)
    q = f"{BASE}/interp/{s}/{i-i0+1:05d}.jpg"
    if os.path.exists(q): return q
    k = i
    while k >= 0 and not os.path.exists(f"{BASE}/frames/f{k:04d}.png"): k -= 1
    return f"{BASE}/frames/f{max(k,0):04d}.png"
def frame3d(i):
    i = max(0, min(i, int(END3D*FPS)-1))
    if i not in _cache:
        if len(_cache) > 4: _cache.clear()
        _im = Image.open(_src(i)).convert("RGB")
        if False:
            _a = _np.asarray(_im, _np.float32)/255.0
            _im = Image.fromarray((_np.clip(_a, 0, 1)**0.62*255).astype(_np.uint8))
        g_ = grade(_im, i, horizon_y=HZ.get(shot_of(i)[0], 5000))
        if False:
            g_ = Image.fromarray((_np.asarray(g_, _np.float32)*_TOP).astype(_np.uint8))
        _cache[i] = g_
    return _cache[i]

def brand(fr):
    d = ImageDraw.Draw(fr)
    d.rounded_rectangle([56, 112, 262, 166], radius=12, fill=(0, 0, 0, 120), outline=(255, 255, 255, 90), width=2)
    d.text((159, 139), f"QUIZ #{NUM}", font=F_TAG, fill=(255, 255, 255), anchor="mm")

def callout(fr, pt, label, a, lx=120, ly=1180, col=GOLD):
    if a <= 0 or pt is None: return
    fx, fy, fz = pt
    if fz <= 0: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    tw = d.textlength(label, font=F_SMALL)
    d.line([(lx+tw+14, ly+22), (fx, fy)], fill=col+(int(230*a),), width=4)
    d.ellipse([fx-14, fy-14, fx+14, fy+14], outline=col+(int(255*a),), width=4)
    fr.alpha_composite(lay)
    shadow_text(fr, (lx, ly), label, F_SMALL, fill=col, alpha=a)

def P(m, k):
    v = m.get(k); return v if v and v[2] > 0 else None

def dashed(d, p, q, col, w=4, dash=18, gap=14):
    import math as _m
    L = _m.hypot(q[0]-p[0], q[1]-p[1]); n = int(L/(dash+gap)) + 1
    for k in range(n):
        a0 = k*(dash+gap)/L; a1 = min(1, (k*(dash+gap)+dash)/L)
        if a0 >= 1: break
        d.line([(p[0]+(q[0]-p[0])*a0, p[1]+(q[1]-p[1])*a0), (p[0]+(q[0]-p[0])*a1, p[1]+(q[1]-p[1])*a1)], fill=col, width=w)

def tag(fr, txt, t0, t1, t, x=70, y=250, col=(255, 120, 100)):
    a = ease((t-t0)/0.4)*(1-ease((t-t1)/0.3))
    if a > 0: shadow_text(fr, (x, y), txt, F_TAG, fill=col, alpha=a*(1.0 if int(t*2.5) % 2 == 0 else 0.45))

def hud(fr, t, rows, a, x=70, y=320):
    """cab-display style readout: rows = [(label, value, colour)]"""
    if a <= 0: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    h = 30 + 66*len(rows)
    d.rounded_rectangle([x, y, x + 560, y + h], radius=16, fill=(6, 10, 14, int(150*a)), outline=(255, 255, 255, int(70*a)), width=2)
    fr.alpha_composite(lay)
    for k, (lab, val, col) in enumerate(rows):
        shadow_text(fr, (x + 26, y + 22 + k*66), lab, F_TAG, fill=(190, 198, 210), alpha=a)
        shadow_text(fr, (x + 534, y + 14 + k*66), val, F("InterDisplay-Black.otf", 44), fill=col, anchor="ra", alpha=a)

def periscope(fr, t, a=1.0):
    """U-boat periscope view: dark round mask, reticle with ticks, bearing readout"""
    if a <= 0: return
    cx, cy, R = W//2, 860, 470
    mask = Image.new("L", (W, H), 255); md = ImageDraw.Draw(mask)
    md.ellipse([cx-R, cy-R, cx+R, cy+R], fill=0)
    mask = mask.filter(ImageFilter.GaussianBlur(14))
    dark = Image.new("RGBA", (W, H), (3, 4, 6, 255)); dark.putalpha(mask.point(lambda v: int(v*a)))
    fr.alpha_composite(dark)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    col = (20, 22, 20, int(200*a))
    d.line([(cx-R+30, cy), (cx+R-30, cy)], fill=col, width=3); d.line([(cx, cy-R+30), (cx, cy+R-30)], fill=col, width=3)
    for k in range(-8, 9):
        if k == 0: continue
        x = cx + k*50; h = 26 if k % 2 == 0 else 14
        d.line([(x, cy-h), (x, cy+h)], fill=col, width=3)
        y = cy + k*50; d.line([(cx-h, y), (cx+h, y)], fill=col, width=3)
    d.ellipse([cx-R, cy-R, cx+R, cy+R], outline=(0, 0, 0, int(255*a)), width=10)
    fr.alpha_composite(lay)
    brg = 47 + 3*math.sin(t*0.4)
    shadow_text(fr, (cx, cy + R + 40), f"BRG {brg:05.1f}°", F("Inter-SemiBold.otf", 36), fill=(255, 170, 90), anchor="ma", alpha=a)
    shadow_text(fr, (cx, cy - R - 80), "U-BOAT PERISCOPE", F_TAG, fill=(200, 205, 215), anchor="ma", alpha=a)

def intro(fr, t, m):
    a = ease((t-0.3)/0.4)*(1-ease((t-5.5)/0.2))
    if a <= 0: return
    tag(fr, "● AIRPORT · WINTER MORNING", 0.2, 5.5, t, col=GOLD)
    b = ease((t-2.4)/0.4)
    shadow_text(fr, (60, 300), "JUMBO JET", F("InterDisplay-Black.otf", 92), alpha=a*b)
    shadow_text(fr, (60, 400), "READY FOR TAKEOFF?", F("InterDisplay-Black.otf", 60), fill=GOLD, alpha=a*b)

def stoppanel(fr, t, m):
    a = ease((t-5.9)/0.4)*(1-ease((t-11.4)/0.2))
    if a <= 0: return
    tag(fr, "● DOORS CLOSED", 5.8, 11.4, t)
    if m: callout(fr, P(m, "win"), "PASSENGERS ON BOARD", a*ease((t-6.4)/0.4)*(1-ease((t-8.6)/0.3)), lx=70, ly=420, col=GOLD)
    b = ease((t-8.6)/0.4)
    shadow_text(fr, (W//2, 330), "ONE MORE", F("InterDisplay-Black.otf", 96), anchor="ma", alpha=a*b)
    shadow_text(fr, (W//2, 440), "STOP", F("InterDisplay-Black.otf", 96), fill=GOLD, anchor="ma", alpha=a*b)

def spraypanel(fr, t, m):
    a = ease((t-11.8)/0.4)*(1-ease((t-19.2)/0.2))
    if a <= 0: return
    tag(fr, "● TWO TRUCKS PULL UP", 11.7, 19.2, t, col=GOLD)
    if m: callout(fr, P(m, "noz"), "LONG ARMS", a*ease((t-13.2)/0.4)*(1-ease((t-15.6)/0.3)), lx=70, ly=420, col=GOLD)
    b = ease((t-15.8)/0.4)
    shadow_text(fr, (W//2, 330), "BRIGHT", F("InterDisplay-Black.otf", 96), anchor="ma", alpha=a*b)
    shadow_text(fr, (W//2, 440), "ORANGE", F("InterDisplay-Black.otf", 110), fill=(255, 140, 40), anchor="ma", alpha=a*b)

def factpanel(fr, t, m):
    a = ease((t-19.6)/0.4)*(1-ease((t-26.6)/0.2))
    if a <= 0: return
    rows = [("TEMPERATURE", "UP TO 80 °C", RED)]
    if t > 22.6: rows.append(("PER BIG JET", "~3,800 L", GOLD))
    hud(fr, t, rows, a*ease((t-20.0)/0.4), x=(W-560)//2, y=280)

def greenpanel(fr, t, m):
    a = ease((t-27.0)/0.4)*(1-ease((t-END3D+0.3)/0.2))
    if a <= 0: return
    tag(fr, "● SOMETIMES A SECOND COAT", 26.9, END3D-0.3, t, col=(120, 230, 140))
    b = ease((t-27.6)/0.4)
    shadow_text(fr, (W//2, 330), "GREEN", F("InterDisplay-Black.otf", 110), fill=(110, 230, 130), anchor="ma", alpha=a*b)
    c = ease((t-30.4)/0.4)
    hud(fr, t, [("TAKEOFF WITHIN", "MINUTES", GOLD)], a*c, x=(W-560)//2, y=480)

def scene_frame(i):
    t = i/FPS
    fr = frame3d(i).convert("RGBA")
    m = META.get(min(i, int(END3D*FPS)-1))
    brand(fr); intro(fr, t, m); stoppanel(fr, t, m); spraypanel(fr, t, m); factpanel(fr, t, m); greenpanel(fr, t, m)
    for c in (5.7, 11.6, 19.4, 26.8):
        if c <= t < c+0.15:
            fr.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(110*(1-(t-c)/0.15)))))
    cur = [s for s in SUBS if s[0] <= t < s[1]]
    if cur:
        txt = cur[-1][2]; d = ImageDraw.Draw(fr)
        for k, ln in enumerate(wrap(d, txt, F_SUB, W-140)):
            shadow_text(fr, (W//2, 1560 + k*64), ln, F_SUB, anchor="ma")
    if t > END3D-0.6:
        fr = Image.blend(fr, quiz_bg(), ease((t-END3D+0.6)/0.6))
    return fr

_qbg = None
def quiz_bg():
    global _qbg
    if _qbg is None:
        last = frame3d(int(END3D*FPS)-2).convert("RGB")
        _qbg = Image.blend(last.filter(ImageFilter.GaussianBlur(26)), Image.new("RGB", (W, H), (6, 8, 14)), 0.62).convert("RGBA")
    return _qbg

def quiz_frame(i):
    global F_OPT_FIT
    if F_OPT_FIT is None: F_OPT_FIT = _fit()
    t = i/FPS
    fr = quiz_bg().copy(); brand(fr)
    qa = ease((t-END3D)/0.5)
    shadow_text(fr, (W//2, 360), "WHAT IS THIS", F_Q, anchor="ma", alpha=qa)
    shadow_text(fr, (W//2, 455), "ORANGE LIQUID FOR?", F_Q, fill=GOLD, anchor="ma", alpha=qa)
    for k, (L, txt, ts) in enumerate(OPTS):
        p = ease((t-ts+0.05)/0.35)
        if p <= 0: continue
        y = 680 + k*200; x0 = 90 + int((1-p)*-120); x1 = W-90 + int((1-p)*-120)
        speaking = ts <= t < ts + 2.0 and t < VOICE_END
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        ld.rounded_rectangle([x0, y, x1, y+160], radius=28, fill=(255, 255, 255, int(30*p)),
                             outline=GOLD+(int(255*p),) if speaking else (255, 255, 255, int(110*p)), width=4 if speaking else 2)
        ld.ellipse([x0+26, y+24, x0+138, y+136], fill=GOLD+(int(255*p),) if speaking else (255, 255, 255, int(235*p)))
        ld.text((x0+82, y+80), L, font=F_LET, fill=(8, 10, 16, int(255*p)), anchor="mm")
        ld.text((x0+170, y+80), txt, font=F_OPT_FIT, fill=(255, 255, 255, int(255*p)), anchor="lm")
        fr.alpha_composite(lay)
    if t > VOICE_END:
        a = ease((t-VOICE_END)/0.4)
        shadow_text(fr, (W//2, 1520), "COMMENT YOUR ANSWER ↓", F_SUB, anchor="ma", alpha=a)
        shadow_text(fr, (W//2, 1600), "Solution tomorrow · Follow so you don't miss it", F_SMALL, fill=(200, 205, 215), anchor="ma", alpha=a)
    return fr

def draw(i):
    return (scene_frame(i) if i/FPS < END3D else quiz_frame(i)).convert("RGB")

def clean_clip(out, t0, t1):
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for i in range(int(t0*FPS), int(t1*FPS)): p.stdin.write(frame3d(i).convert("RGB").tobytes())
    p.stdin.close(); p.wait()

if __name__ == "__main__":
    if sys.argv[1] == "stills":
        for tt in sys.argv[2].split(","):
            draw(int(float(tt)*FPS)//2*2).save(f"{BASE}/still_{tt}.png")
        sys.exit()
    if sys.argv[1] == "clean":
        clean_clip(sys.argv[2], float(sys.argv[3]), float(sys.argv[4])); sys.exit()
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", sys.argv[1]], stdin=subprocess.PIPE)
    for i in range(int(DUR*FPS)): p.stdin.write(draw(i).tobytes())
    p.stdin.close(); sys.exit(p.wait())
