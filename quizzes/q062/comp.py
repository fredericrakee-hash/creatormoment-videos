import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import json, math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from grade import grade

W, H, FPS = 1080, 1920, 30
NUM = 62
DUR = 54.2
CUTS = {"A": (0.0, 9.2), "B": (9.2, 17.2), "C": (17.2, 28.2), "D": (28.2, 36.0)}
END3D = 36.0
HOR = {"A": 520, "B": 420, "C": 640, "D": 1300}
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

sys.path.insert(0, "/home/claude/creatormoment-videos/pipeline")
from subs import make_subs
SUBS = make_subs(QDIR, {"v1": 0.3, "v2": 9.4, "v3": 17.3, "v4": 28.3}, {
 "v1": "Golden hour over the desert. Two F-22 Raptors fly side by side, among the most advanced fighter jets ever built.",
 "v2": "But look at the glass bubble over the pilot. It is not clear, like a car window. It shines gold, almost like a mirror.",
 "v3": "That color comes from a layer of metal so thin, the pilot can still see right through it. Many F-16s got a similar coating, in a program called Have Glass.",
 "v4": "It is not decoration, and it is not about looking cool. This thin golden film has a very serious job."})
OPTS = [("A", "To stop radar waves", 38.4), ("B", "So wingmen can spot each other", 40.6), ("C", "It shows the pilot's rank", 43.4), ("D", "It makes the glass stronger", 45.8)]
VOICE_END = 48.3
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
    return "C", int(round(CUTS["C"][0]*FPS))

_cache = {}
def _src(i):
    p = f"{BASE}/frames/f{i:04d}.png"
    if os.path.exists(p): return p
    s, i0 = shot_of(i)
    q = f"{BASE}/interp/{s}/{i-i0+1:05d}.jpg"
    if os.path.exists(q): return q
    k = i - (i % 2)
    while k >= 0 and not os.path.exists(f"{BASE}/frames/f{k:04d}.png"): k -= 1
    return f"{BASE}/frames/f{max(k,0):04d}.png"
def frame3d(i):
    i = max(0, min(i, int(END3D*FPS)-1))
    if i not in _cache:
        if len(_cache) > 4: _cache.clear()
        _cache[i] = grade(Image.open(_src(i)), i, horizon_y=HOR[shot_of(i)[0]])
    return _cache[i]

def brand(fr):
    d = ImageDraw.Draw(fr)
    d.rounded_rectangle([56, 112, 262, 166], radius=12, fill=(0, 0, 0, 120), outline=(255, 255, 255, 90), width=2)
    d.text((159, 139), f"QUIZ #{NUM}", font=F_TAG, fill=(255, 255, 255), anchor="mm")

GREEN = (110, 230, 150)
def panel(fr, x0, y0, w, h, a):
    box_ = Image.new("RGBA", (W, H), (0, 0, 0, 0)); bd = ImageDraw.Draw(box_)
    bd.rounded_rectangle([x0, y0, x0+w, y0+h], radius=18, fill=(6, 8, 12, int(150*a)), outline=(255, 255, 255, int(60*a)), width=2)
    fr.alpha_composite(box_)
def hud(fr, t):
    a = ease((t-3.6)/0.4)*(1-ease((t-8.9)/0.3))
    if a <= 0: return
    x0, y0 = 70, 250
    panel(fr, x0, y0, 560, 250, a)
    blink = 1.0 if int(t*2.5) % 2 == 0 else 0.4
    shadow_text(fr, (x0+30, y0+28), "● LOCKHEED MARTIN F-22", F_TAG, fill=BLUE, alpha=a*blink)
    shadow_text(fr, (x0+30, y0+80), "RAPTOR", F("InterDisplay-Black.otf", 80), fill=(255, 255, 255), alpha=a)
    shadow_text(fr, (x0+30, y0+180), "LENGTH 18.9 m · 2 ENGINES", F_LAB, fill=(200, 205, 215), alpha=a)
def canopy_tag(fr, m, t):
    a = ease((t-11.6)/0.4)*(1-ease((t-16.9)/0.3))
    if a <= 0 or not m: return
    fx, fy, fz = m["canopy"]
    if fz <= 0: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    pr = ease((t-11.6)/0.6)
    d.ellipse([fx-250, fy-105, fx+230, fy+105], outline=GOLD+(int(255*a),), width=4)
    d.line([(fx, fy-105), (fx, fy-105-160*pr)], fill=GOLD+(int(230*a),), width=4)
    fr.alpha_composite(lay)
    shadow_text(fr, (fx, fy-105-160*pr-70), "GOLD-TINTED GLASS", F_SMALL, fill=GOLD, anchor="ma", alpha=a*ease((t-12.0)/0.3))
def film(fr, t):
    a = ease((t-18.6)/0.4)*(1-ease((t-27.9)/0.3))
    if a <= 0: return
    shadow_text(fr, (W//2, 260), "A SEE-THROUGH", F("InterDisplay-Black.otf", 92), anchor="ma", alpha=a*(1-ease((t-23.6)/0.3)))
    shadow_text(fr, (W//2, 370), "METAL FILM", F("InterDisplay-Black.otf", 92), fill=GOLD, anchor="ma", alpha=a*(1-ease((t-23.6)/0.3)))
    if t > 23.8:
        b = ease((t-23.8)/0.4)
        shadow_text(fr, (W//2, 260), "F-16 PROGRAM", F("InterDisplay-Black.otf", 72), anchor="ma", alpha=a*b)
        shadow_text(fr, (W//2, 360), "\u201cHAVE GLASS\u201d", F("InterDisplay-Black.otf", 100), fill=GOLD, anchor="ma", alpha=a*b)
def job(fr, t):
    a = ease((t-29.0)/0.4)*(1-ease((t-35.7)/0.3))
    if a <= 0: return
    shadow_text(fr, (W//2, 280), "NOT DECORATION.", F("InterDisplay-Black.otf", 92), anchor="ma", alpha=a)
    if t > 32.6:
        shadow_text(fr, (W//2, 390), "A VERY SERIOUS JOB.", F("InterDisplay-Black.otf", 70), fill=GOLD, anchor="ma", alpha=a*ease((t-32.6)/0.4))
def clamp01(x): return max(0.0, min(1.0, x))

_DG = None
def _dgrad():
    """dark gradients top + bottom so text stays readable against the bright sun shot"""
    global _DG
    if _DG is None:
        import numpy as np
        y = np.arange(H, dtype=np.float32)
        a = np.maximum(np.clip((700 - y)/700, 0, 1), np.clip((y - 1250)/450, 0, 1))*170
        al = np.repeat(a[:, None], W, axis=1).astype(np.uint8)
        _DG = Image.merge("RGBA", [Image.new("L", (W, H), 0)]*3 + [Image.fromarray(al)])
    return _DG

def scene_frame(i):
    t = i/FPS
    fr = frame3d(i).convert("RGBA")
    m = META.get(min(i, int(END3D*FPS)-1))
    brand(fr)
    if t < 3.3:
        a = ease((t-0.3)/0.4)*(1-ease((t-3.0)/0.3))
        shadow_text(fr, (60, 300), "TWO RAPTORS.", F_TITLE, alpha=a)
        shadow_text(fr, (60, 400), "GOLDEN HOUR.", F_TITLE, alpha=a*ease((t-0.9)/0.4))
        shadow_text(fr, (60, 500), "LOOK AT THE GLASS.", F_TITLE, fill=GOLD, alpha=a*ease((t-1.7)/0.4))
    for c in (9.2, 17.2, 28.2):
        if c <= t < c+0.15:
            fr.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(110*(1-(t-c)/0.15)))))
    fr.alpha_composite(_dgrad())
    hud(fr, t); canopy_tag(fr, m, t); film(fr, t); job(fr, t)
    for a_, b_, txt in SUBS:
        if a_ <= t < b_:
            d = ImageDraw.Draw(fr)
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
    shadow_text(fr, (W//2, 360), "WHY IS THIS", F_Q, anchor="ma", alpha=qa)
    shadow_text(fr, (W//2, 455), "CANOPY GOLD?", F_Q, fill=GOLD, anchor="ma", alpha=qa)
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
