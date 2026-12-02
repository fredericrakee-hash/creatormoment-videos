import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
SR = 44100; DUR = 50.6; N = int(SR*DUR)
rng = np.random.default_rng(41); mix = np.zeros((N, 2)); t = np.arange(N)/SR
A = QDIR + "/audio/"
def load(n):
    a, sr = sf.read(A+n+".wav"); a = a.mean(1) if a.ndim > 1 else a
    a = resample_poly(a, SR, sr); return a/np.max(np.abs(a))
def put(sig, at, g=1.0, pan=0.0):
    i = int(at*SR); j = min(N, i+len(sig)); s = sig[:j-i]*g
    mix[i:j, 0] += s*(1-max(0, pan)); mix[i:j, 1] += s*(1+min(0, pan))
def filt(sig, lo=None, hi=None, o=2):
    sos = butter(o, [lo, hi], btype="band", fs=SR, output="sos") if lo and hi else (butter(o, lo, btype="high", fs=SR, output="sos") if lo else butter(o, hi, btype="low", fs=SR, output="sos"))
    return sosfilt(sos, sig)
def win(a, b, fi=0.5, fo=0.5): return np.clip((t-a)/fi, 0, 1)*np.clip((b-t)/fo, 0, 1)
noise = lambda n: rng.standard_normal(n)
E3 = 31.6
w3d = win(0, E3, 0.8, 0.8)
# F1 engine: ~11,500 rpm V6 -> ~575 Hz firing frequency, rough harmonics, rising a little with speed
f0 = 560 + 25*np.clip(t/8.0, 0, 1) + 8*np.sin(2*np.pi*0.7*t)
ph = 2*np.pi*np.cumsum(f0)/SR
eng = sum((1.0/(h**0.9))*np.sin(h*ph + h*0.3) for h in range(1, 9))
eng = eng + 0.25*filt(noise(N), 800, 6000)
eng = np.tanh(eng*1.5)
# level per shot: front tracking (A) loud, behind (B) loud + exhaust, side (C) loud, wide (D) receding
lvl = 0.10*win(0, 8.2, 0.6, 0.05) + 0.12*win(8.2, 15.8, 0.05, 0.05) + 0.11*win(15.8, 23.8, 0.05, 0.05) + 0.06*win(23.8, E3, 0.05, 0.8)
mix += (filt(eng, 80, 9000)*lvl)[:, None]
road = filt(noise(N), 60, 1200)
mix += (road*0.10*w3d)[:, None]
wind = filt(noise(N), 600, 7000)
mix += (wind*0.04*w3d)[:, None]
# spark crackle: grainy bursts while the car bottoms out
BURSTS = [(3.2, 4.4, 1.0), (5.6, 6.3, 0.6), (9.0, 11.2, 1.0), (12.4, 13.6, 0.8), (14.4, 15.2, 0.5),
          (17.0, 18.6, 1.0), (20.2, 21.6, 0.8), (25.0, 26.6, 1.0), (28.0, 29.6, 0.9)]
bm = np.zeros(N)
for a_, b_, k_ in BURSTS: bm = np.maximum(bm, k_*win(a_, b_, 0.1, 0.1))
crk = filt(noise(N), 2500, 12000)*(rng.random(N) < 0.02)*6.0 + filt(noise(N), 1500, 9000)*0.5
mix += (crk*bm*0.10*np.where(t < 23.8, 1.0, 0.5))[:, None]
n = int(1.0*SR); x = np.arange(n)/SR
for at in (8.2, 15.8, 23.8):
    put(filt(noise(n), 300, 5000)*np.exp(-x*3), at, 0.18)
for k, at in enumerate((1.4, 3.0, 10.8, 19.6, 20.8, 26.6)):
    m = int(0.25*SR); y = np.arange(m)/SR
    put(np.sin(2*np.pi*(1200 + 80*k)*y)*np.exp(-y*18), at, 0.03)
m = int(1.2*SR); y = np.arange(m)/SR
put(np.sin(2*np.pi*(60 - 15*y)*y)*np.exp(-y*4) + filt(noise(m), 2000, 8000)*np.exp(-y*14)*0.3, 29.0, 0.35)
notes = [110, 130.81, 164.81, 146.83]
for k in range(int((DUR-E3)/0.5)):
    f = notes[(k//2) % 4]; m = int(0.48*SR); y = np.arange(m)/SR
    put((np.sin(2*np.pi*f*y) + 0.4*np.sin(2*np.pi*2*f*y) + 0.15*np.sin(2*np.pi*3*f*y))*np.exp(-y*4), E3 + k*0.5, 0.06)
n = int(0.9*SR); x = np.arange(n)/SR
put(filt(noise(n), 300, 5000)*(np.sin(np.pi*x/0.9)**2), E3 - 0.8, 0.12)
VO = (("v1", 0.4), ("v2", 8.4), ("v3", 16.0), ("v4", 24.2), ("v6", 31.9),
      ("oA", 34.4), ("oB", 36.6), ("oC", 39.0), ("oD", 41.4), ("v7", 44.3))
for n_, at in VO[5:9]:
    m = int(0.12*SR); y = np.arange(m)/SR
    put(np.sin(2*np.pi*(880 + 700*y/0.12)*y)*np.exp(-y*30), at-0.05, 0.12)
voice = np.zeros(N)
for n_, at in VO:
    v_ = load(n_); i = int(at*SR); j = min(N, i+len(v_)); voice[i:j] += v_[:j-i]
duck = 1 - 0.5*np.convolve((np.abs(voice) > 0.02).astype(float), np.ones(4410)/4410, mode="same")
mix *= duck[:, None]; mix += (voice*0.9)[:, None]
mix /= max(1.0, np.max(np.abs(mix))/0.95)
sf.write(QDIR + "/audio/mix.wav", mix, SR); print("ok")
