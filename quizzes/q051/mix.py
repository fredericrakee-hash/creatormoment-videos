import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
SR = 44100; DUR = 53.5; N = int(SR*DUR)
rng = np.random.default_rng(51); mix = np.zeros((N, 2)); t = np.arange(N)/SR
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
E3 = 34.0
w3d = win(0, E3, 0.8, 0.8)
# airfield ambience: wind, distant hum
amb = filt(noise(N), 60, 500)*0.8 + filt(noise(N), 500, 4000)*0.15*(0.7 + 0.3*np.sin(2*np.pi*0.07*t))
mix += (amb*0.04*w3d)[:, None]
# twin engines: idle whine, spool-up, afterburner roar + crackle, takeoff roll
spool = np.clip((t - 9.0)/4.0, 0, 1)
ab = np.clip((t - 13.5)/0.5, 0, 1)*(t < E3)
f_wh = 2400 + 2600*spool
ph = 2*np.pi*np.cumsum(f_wh)/SR
whine = (np.sin(ph) + 0.4*np.sin(2.01*ph))*(0.25 + 0.3*spool)
rumble = filt(noise(N), 30, 220)*(0.6 + 1.4*spool)
roar = filt(noise(N), 40, 900)*1.6 + filt(noise(N), 900, 6000)*0.5
crk = (rng.random(N) < 0.004).astype(float)*rng.standard_normal(N)*6
crk = filt(crk, 400, 6000)
dist = np.ones(N); dd = t > 29.0; dist[dd] = 1/(1 + 0.12*(t[dd] - 29.0)**2)
eng = (whine*0.05*np.clip(1 - 0.5*ab, 0.4, 1) + rumble*0.10 + roar*0.30*ab + crk*0.10*ab)*w3d*dist
mix += eng[:, None]
n = int(1.6*SR); x = np.arange(n)/SR
put(filt(noise(n), 30, 300)*np.exp(-x*2.2)*3, 13.5, 0.30)      # afterburner light-off thump
for at in (6.6, 16.6, 29.0):
    put(filt(noise(n), 300, 5000)*np.exp(-x*3), at, 0.14)
for k, at in enumerate((1.4, 2.8, 4.2, 7.6, 13.9, 19.2, 21.6, 24.2, 29.8, 31.0)):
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
VO = (("v1", 0.4), ("v2", 6.8), ("v3", 17.0), ("v4", 29.4), ("v6", 34.3),
      ("oA", 36.5), ("oB", 39.3), ("oC", 42.0), ("oD", 44.4), ("v7", 47.0))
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
