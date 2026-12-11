import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
SR = 44100; DUR = 52.0; N = int(SR*DUR)
rng = np.random.default_rng(59); mix = np.zeros((N, 2)); t = np.arange(N)/SR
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
E3 = 33.4
w3d = win(0, E3, 0.8, 0.8)
rng = np.random.default_rng(59)
wind = filt(noise(N), 300, 4000)*(0.6 + 0.4*np.sin(2*np.pi*0.07*t + 1))
mix += (wind*0.03*w3d)[:, None]
# diesel engine: low harmonic rumble with firing-rate wobble
eng = (np.sin(2*np.pi*38*t) + 0.6*np.sin(2*np.pi*76*t + 0.4) + 0.35*np.sin(2*np.pi*114*t))*(0.8 + 0.2*np.sin(2*np.pi*6.3*t)) + filt(noise(N), 30, 160)*1.2
lvl = 0.05*win(0, 5.6, 0.5, 0.1) + 0.09*win(5.6, 15.0, 0.1, 0.1) + 0.07*win(15.0, 24.5, 0.1, 0.1) + 0.06*win(24.5, E3, 0.1, 0.8)
mix += (eng*lvl)[:, None]
# track clatter: periodic metallic clanks (track link rate ~ speed / pitch)
clk = np.zeros(N); m = int(0.05*SR); y = np.arange(m)/SR
for k in range(int(E3*7.5)):
    at = 0.02 + k/7.5 + rng.uniform(-0.01, 0.01); i = int(at*SR)
    if i + m < N: clk[i:i+m] += (filt(noise(m), 1500, 6000)*np.exp(-y*90))*rng.uniform(0.5, 1.0)
mix += (clk*(0.05*win(0, 5.6, 0.5, 0.1) + 0.09*win(5.6, 24.5, 0.1, 0.1) + 0.05*win(24.5, E3, 0.1, 0.8)))[:, None]
grit = filt(noise(N), 800, 5000)*0.5
mix += (grit*0.02*w3d)[:, None]
n = int(1.0*SR); x = np.arange(n)/SR
for at in (5.6, 15.0, 24.5):
    put(filt(noise(n), 300, 5000)*np.exp(-x*3), at, 0.16)
for k, at in enumerate((2.4, 8.8, 11.6, 15.3, 17.8, 20.2, 27.2, 29.0)):
    m = int(0.25*SR); y = np.arange(m)/SR
    put(np.sin(2*np.pi*(1200 + 80*k)*y)*np.exp(-y*18), at, 0.03)
# sonar-free ominous pad (no ping: would give the answer away)
pad = (np.sin(2*np.pi*73.4*t) + np.sin(2*np.pi*110*t) + 0.6*np.sin(2*np.pi*146.8*t))*win(5.0, 33.2, 1.5, 1.0)
mix += (pad*0.016)[:, None]
m = int(1.2*SR); y = np.arange(m)/SR
put(np.sin(2*np.pi*(60 - 15*y)*y)*np.exp(-y*4) + filt(noise(m), 2000, 8000)*np.exp(-y*14)*0.3, 27.2, 0.35)
notes = [110, 130.81, 164.81, 146.83]
for k in range(int((DUR-E3)/0.5)):
    f = notes[(k//2) % 4]; m = int(0.48*SR); y = np.arange(m)/SR
    put((np.sin(2*np.pi*f*y) + 0.4*np.sin(2*np.pi*2*f*y) + 0.15*np.sin(2*np.pi*3*f*y))*np.exp(-y*4), E3 + k*0.5, 0.06)
n = int(0.9*SR); x = np.arange(n)/SR
put(filt(noise(n), 300, 5000)*(np.sin(np.pi*x/0.9)**2), E3 - 0.8, 0.12)
VO = (("v1", 0.3), ("v2", 5.7), ("v3", 15.2), ("v4", 24.7), ("v6", 33.6),
      ("oA", 36.0), ("oB", 38.3), ("oC", 40.7), ("oD", 43.1), ("v7", 45.5))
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
