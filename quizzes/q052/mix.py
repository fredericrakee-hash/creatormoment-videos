import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
SR = 44100; DUR = 54.8; N = int(SR*DUR)
rng = np.random.default_rng(52); mix = np.zeros((N, 2)); t = np.arange(N)/SR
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
E3 = 35.8
w3d = win(0, E3, 0.8, 0.8)
# countryside: wind, birds far away
amb = filt(noise(N), 80, 600)*0.7 + filt(noise(N), 600, 4000)*0.12*(0.7 + 0.3*np.sin(2*np.pi*0.09*t))
mix += (amb*0.05*w3d)[:, None]
# the truck: diesel drone + tyre roar; louder in the close tracking shots
close = np.clip((t - 7.2)/0.3, 0, 1)*np.clip((31.0 - t)/0.3, 0, 1)
far = np.where(t < 7.2, np.clip(0.35 + 0.65*np.exp(-((t - 6.2)/2.0)**2), 0, 1), 0) + np.where(t > 31.0, 0.35, 0)
lvl = (far + close)*w3d
diesel = filt(noise(N), 30, 140)*1.3 + 0.6*np.sin(2*np.pi*42*t + 2*np.sin(2*np.pi*7*t)) + filt(noise(N), 400, 2500)*0.25
tyres = filt(noise(N), 200, 1800)*0.9 + filt(noise(N), 1800, 6000)*0.25
mix += ((diesel*0.12 + tyres*0.10)*lvl)[:, None]
n = int(1.0*SR); x = np.arange(n)/SR
for at in (7.2, 13.2, 19.6, 31.0):
    put(filt(noise(n), 300, 5000)*np.exp(-x*3), at, 0.14)
# air hiss when the switch is flipped + thump when the tyres touch down
n2 = int(1.4*SR); x2 = np.arange(n2)/SR
put(filt(noise(n2), 2500, 9000)*np.exp(-x2*1.6), 27.5, 0.12)
put(filt(noise(n), 30, 250)*np.exp(-x*6)*3, 28.55, 0.25)
for k, at in enumerate((1.2, 5.0, 9.8, 14.2, 16.8, 21.2, 26.4, 27.6, 28.9, 31.8, 32.6)):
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
VO = (("v1", 0.3), ("v2", 7.3), ("v3", 19.9), ("v4", 31.2), ("v6", 36.0),
      ("oA", 38.3), ("oB", 40.6), ("oC", 43.3), ("oD", 46.1), ("v7", 48.8))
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
