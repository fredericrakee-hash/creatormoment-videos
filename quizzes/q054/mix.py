import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
SR = 44100; DUR = 51.4; N = int(SR*DUR)
rng = np.random.default_rng(54); mix = np.zeros((N, 2)); t = np.arange(N)/SR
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
E3 = 32.4
w3d = win(0, E3, 0.8, 0.8)
scope = (np.clip((t - 5.0)/0.2, 0, 1)*np.clip((10.9 - t)/0.2, 0, 1) + np.clip((t - 28.9)/0.2, 0, 1))*w3d
outside = w3d*(1 - scope)
# open sea: waves + wind outside; in the periscope shots: muffled hull hum, water slapping the scope
sea_ = filt(noise(N), 80, 900)*(0.7 + 0.3*np.sin(2*np.pi*0.11*t)) + filt(noise(N), 900, 5000)*0.18*(0.6 + 0.4*np.sin(2*np.pi*0.23*t + 1))
mix += (sea_*0.07*outside)[:, None]
engine = filt(noise(N), 30, 120)*1.0 + 0.5*np.sin(2*np.pi*38*t)*(0.7 + 0.3*np.sin(2*np.pi*1.6*t))
mix += (engine*0.05*outside*np.clip((t - 10.9)/0.3, 0, 1)*np.clip((28.9 - t)/0.3, 0, 1))[:, None]
inside = 0.6*np.sin(2*np.pi*55*t) + filt(noise(N), 40, 300)*0.8 + filt(noise(N), 200, 1200)*0.35*(0.5 + 0.5*np.sin(2*np.pi*0.7*t))**4
mix += (inside*0.06*scope)[:, None]
n = int(1.0*SR); x = np.arange(n)/SR
for at in (5.0, 10.9, 19.2, 28.9):
    put(filt(noise(n), 300, 5000)*np.exp(-x*3), at, 0.14)
for k, at in enumerate((2.6, 5.6, 12.4, 16.4, 19.8, 24.6, 29.4)):
    m_ = int(0.25*SR); y = np.arange(m_)/SR
    put(np.sin(2*np.pi*(1200 + 80*k)*y)*np.exp(-y*18), at, 0.03)
pad = (np.sin(2*np.pi*73.4*t) + np.sin(2*np.pi*110*t) + 0.6*np.sin(2*np.pi*146.8*t))*win(4.0, E3 - 0.2, 1.5, 1.0)
mix += (pad*0.016)[:, None]
notes = [110, 130.81, 164.81, 146.83]
for k in range(int((DUR-E3)/0.5)):
    f = notes[(k//2) % 4]; m = int(0.48*SR); y = np.arange(m)/SR
    put((np.sin(2*np.pi*f*y) + 0.4*np.sin(2*np.pi*2*f*y) + 0.15*np.sin(2*np.pi*3*f*y))*np.exp(-y*4), E3 + k*0.5, 0.06)
n = int(0.9*SR); x = np.arange(n)/SR
put(filt(noise(n), 300, 5000)*(np.sin(np.pi*x/0.9)**2), E3 - 0.8, 0.12)
VO = (("v1", 0.3), ("v2", 10.9), ("v3", 19.2), ("v4", 28.9), ("v6", 32.6),
      ("oA", 35.0), ("oB", 37.5), ("oC", 40.0), ("oD", 42.5), ("v7", 45.7))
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
