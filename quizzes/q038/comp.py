import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import json, math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from grade import grade

W, H, FPS = 1080, 1920, 30
NUM = 38
DUR = 53.3
CUTS = {"A": (0.0, 8.2), "B": (8.2, 17.4), "C": (17.4, 26.4), "D": (26.4, 35.2)}
END3D = 35.2
HOR = {"A": 1430, "B": 2400, "C": 1100, "D": 2300}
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
SUBS = make_subs(QDIR, {"v1": 0.3, "v2": 8.4, "v3": 17.6, "v4": 26.6}, {
 "v1": "This is NASA's giant Moon rocket, waiting on the launch pad in Florida. It stands nearly a hundred meters tall.",
 "v2": "Now look at the very top. Above the capsule where the astronauts sit, there's a strange, pointed tower, about thirteen meters tall.",
 "v3": "Hidden inside it is a rocket motor with 400,000 pounds of thrust. But on a normal launch, that motor never fires.",
 "v4": "Once the rocket is high enough, the whole tower is simply thrown away. And still, NASA would never launch astronauts without it."})
OPTS = [("A", "To pull the crew to safety", 37.5), ("B", "To steer the rocket", 39.9), ("C", "To protect it from lightning", 41.9), ("D", "An antenna for the Moon", 44.3)]
VOICE_END = 46.8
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

def callout(fr, pt, label, a, lx=120, ly=1180, col=GOLD):
    if a <= 0 or pt is None: return
    fx, fy, fz = pt
    if fz <= 0: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.line([(lx+200, ly+50), (fx, fy)], fill=col+(int(230*a),), width=4)
    d.ellipse([fx-14, fy-14, fx+14, fy+14], outline=col+(int(255*a),), width=4)
    fr.alpha_composite(lay)
    shadow_text(fr, (lx, ly), label, F_SMALL, fill=col, alpha=a)

def hud(fr, m, t):
    a = ease((t-3.6)/0.4)*(1-ease((t-7.8)/0.4))
    if a <= 0: return
    x0, y0 = 70, 250
    box_ = Image.new("RGBA", (W, H), (0, 0, 0, 0)); bd = ImageDraw.Draw(box_)
    bd.rounded_rectangle([x0, y0, x0+540, y0+170], radius=18, fill=(6, 8, 12, int(150*a)), outline=(255, 255, 255, int(60*a)), width=2)
    fr.alpha_composite(box_)
    blink = 1.0 if int(t*2.5) % 2 == 0 else 0.4
    shadow_text(fr, (x0+30, y0+28), "● LAUNCH PAD · FLORIDA", F_TAG, fill=BLUE, alpha=a*blink)
    shadow_text(fr, (x0+30, y0+80), "HEIGHT ~98 m", F("InterDisplay-Black.otf", 64), fill=(255, 255, 255), alpha=a)

def tower(fr, m, t):
    a = ease((t-13.0)/0.4)*(1-ease((t-17.1)/0.3))
    if a <= 0 or not m: return
    p, q = m["top"], m["lasb"]
    if p[2] <= 0 or q[2] <= 0: return
    x = max(p[0], q[0]) + 120
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    col = GOLD+(int(255*a),)
    pr = ease((t-13.0)/0.8)
    y1 = q[1] + (p[1]-q[1])*pr
    d.line([(x, q[1]), (x, y1)], fill=col, width=5)
    for yy in (q[1], y1):
        d.line([(x-22, yy), (x+22, yy)], fill=col, width=5)
    fr.alpha_composite(lay)
    shadow_text(fr, (x+40, (p[1]+q[1])/2 - 40), "13 m", F("InterDisplay-Black.otf", 76), fill=GOLD, alpha=a*ease((t-13.6)/0.3))

def stat(fr, t):
    a = ease((t-18.6)/0.4)*(1-ease((t-26.0)/0.4))
    if a <= 0: return
    shadow_text(fr, (W//2, 280), "400,000 lb", F("InterDisplay-Black.otf", 120), fill=GOLD, anchor="ma", alpha=a)
    shadow_text(fr, (W//2, 420), "OF THRUST", F_LAB, anchor="ma", alpha=a)
    if t > 22.6:
        shadow_text(fr, (W//2, 490), "NORMAL LAUNCH: NEVER FIRES", F_LAB, fill=(200, 205, 215), anchor="ma", alpha=a*ease((t-22.6)/0.4))

def lowtag(fr, t):
    a = ease((t-27.4)/0.4)*(1-ease((t-34.8)/0.3))
    if a <= 0: return
    shadow_text(fr, (W//2, 300), "THROWN AWAY", F("InterDisplay-Black.otf", 92), anchor="ma", alpha=a)
    shadow_text(fr, (W//2, 400), "ON EVERY FLIGHT", F("InterDisplay-Black.otf", 60), fill=(200, 205, 215), anchor="ma", alpha=a*ease((t-27.9)/0.4))
    if t > 31.4:
        shadow_text(fr, (W//2, 480), "BUT ALWAYS ON BOARD", F("InterDisplay-Black.otf", 60), fill=GOLD, anchor="ma", alpha=a*ease((t-31.4)/0.4))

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
    if t < 3.4:
        a = ease((t-0.3)/0.4)*(1-ease((t-3.1)/0.3))
        shadow_text(fr, (60, 300), "MOON ROCKET.", F_TITLE, alpha=a)
        shadow_text(fr, (60, 400), "READY ON THE PAD.", F_TITLE, alpha=a*ease((t-1.0)/0.4))
        shadow_text(fr, (60, 500), "LOOK AT THE TOP.", F_TITLE, fill=GOLD, alpha=a*ease((t-1.8)/0.4))
    for c in (8.2, 17.4, 26.4):
        if c <= t < c+0.15:
            fr.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(110*(1-(t-c)/0.15)))))
    if t >= 26.4:
        fr.alpha_composite(_dgrad())
    tower(fr, m, t)
    if m:
        hud(fr, m, t)
    stat(fr, t)
    lowtag(fr, t)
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
    shadow_text(fr, (W//2, 360), "WHAT IS THIS", F_Q, anchor="ma", alpha=qa)
    shadow_text(fr, (W//2, 455), "TOWER FOR?", F_Q, fill=GOLD, anchor="ma", alpha=qa)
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
