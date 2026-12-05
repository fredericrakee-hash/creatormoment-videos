import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
SR = 44100; DUR = 54.6; N = int(SR*DUR)
rng = np.random.default_rng(28); mix = np.zeros((N, 2)); t = np.arange(N)/SR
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
E3 = 37.0
T_TD = 11.9
w_air = win(0, 17.0, 0.8, 0.1)
w_park = win(17.0, E3, 0.1, 0.8)
wind = filt(noise(N), 200, 3000)*(0.6 + 0.4*np.sin(2*np.pi*0.06*t))
mix += (wind*0.04*(w_air + w_park))[:, None]
# jet approach: roar/whine, loud in the chase shot B, distant in A and C
g = np.where(t < 8.2, 0.35 + 0.4*t/8.2, np.where(t < 11.2, 1.3, np.clip(1.0 - (t - 11.2)/4.0, 0.25, 1.0)))
roar = filt(noise(N), 60, 900)*1.3 + filt(noise(N), 900, 7000)*0.5
whine = np.sin(2*np.pi*2350*t)*0.12 + np.sin(2*np.pi*3120*t)*0.05
mix += ((roar + whine)*0.07*g*w_air)[:, None]
# rushing air in the chase shot
mix += (filt(noise(N), 300, 6000)*0.08*win(8.2, 11.2, 0.05, 0.05))[:, None]
# touchdown: tyre chirps (short squeals) + thump, then reverse thrust roar
for k, dt in enumerate((0.0, 0.05, 0.11, 0.16)):
    n = int(0.35*SR); y = np.arange(n)/SR
    sq = filt(noise(n), 1400, 4200)*np.exp(-y*9)*(1 + 0.5*np.sin(2*np.pi*35*y))
    put(sq, T_TD + dt, 0.32)
n = int(0.8*SR); y = np.arange(n)/SR
put(filt(noise(n), 30, 250)*np.exp(-y*6), T_TD, 0.7)
rev = filt(noise(N), 50, 800)*win(T_TD + 1.2, 17.0, 1.2, 0.1)
mix += (rev*0.12)[:, None]
# parked: hot brakes ticking + faint ground power unit hum
mix += (np.sin(2*np.pi*120*t)*0.01*w_park)[:, None]
rt = np.random.default_rng(7)
for at in np.sort(rt.uniform(23.6, 28.6, 14)):
    n = int(0.05*SR); y = np.arange(n)/SR
    put(filt(noise(n), 2500, 8000)*np.exp(-y*120), at, 0.08*rt.uniform(0.5, 1.0))
# gas valve hiss in shot E
mix += (filt(noise(N), 3000, 9000)*0.03*win(31.5, 36.4, 0.3, 0.6))[:, None]
n = int(1.0*SR); x = np.arange(n)/SR
for at in (8.2, 11.2, 17.0, 28.8):
    put(filt(noise(n), 300, 5000)*np.exp(-x*3), at, 0.16)
for k, at in enumerate((3.0, 12.2, 15.2, 18.6, 21.0, 25.0, 31.6)):
    m_ = int(0.25*SR); y = np.arange(m_)/SR
    put(np.sin(2*np.pi*(1200 + 80*k)*y)*np.exp(-y*18), at, 0.03)
pad = (np.sin(2*np.pi*98*t) + np.sin(2*np.pi*146.8*t) + 0.6*np.sin(2*np.pi*196*t))*win(3.0, E3 - 0.2, 1.5, 1.0)
mix += (pad*0.015)[:, None]
notes = [110, 130.81, 164.81, 146.83]
for k in range(int((DUR-E3)/0.5)):
    f = notes[(k//2) % 4]; m = int(0.48*SR); y = np.arange(m)/SR
    put((np.sin(2*np.pi*f*y) + 0.4*np.sin(2*np.pi*2*f*y) + 0.15*np.sin(2*np.pi*3*f*y))*np.exp(-y*4), E3 + k*0.5, 0.06)
n = int(0.9*SR); x = np.arange(n)/SR
put(filt(noise(n), 300, 5000)*(np.sin(np.pi*x/0.9)**2), E3 - 0.8, 0.12)
VO = (("v1", 0.4), ("v2", 8.4), ("v3", 17.2), ("v4", 29.0), ("v6", 37.3),
      ("oA", 40.2), ("oB", 42.4), ("oC", 44.4), ("oD", 46.2), ("v7", 48.6))
for n_, at in VO[5:9]:
    m = int(0.12*SR); y = np.arange(m)/SR
    put(np.sin(2*np.pi*(880 + 700*y/0.12)*y)*np.exp(-y*30), at-0.05, 0.12)
voice = np.zeros(N)
for n_, at in VO:
    v_ = load(n_); i = int(at*SR); j = min(N, i+len(v_)); voice[i:j] += v_[:j-i]
duck = 1 - 0.55*np.convolve((np.abs(voice) > 0.02).astype(float), np.ones(4410)/4410, mode="same")
mix *= duck[:, None]; mix += (voice*0.9)[:, None]
mix /= max(1.0, np.max(np.abs(mix))/0.95)
sf.write(QDIR + "/audio/mix.wav", mix, SR); print("ok")
