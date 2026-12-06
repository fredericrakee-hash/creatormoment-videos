import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
SR = 44100; DUR = 52.6; N = int(SR*DUR)
rng = np.random.default_rng(39); mix = np.zeros((N, 2)); t = np.arange(N)/SR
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
E3 = 33.6
w3d = win(0, E3, 0.8, 0.8)
# countryside: wind, birds, then the train: rumble + rail joints + whoosh, loudest when close (B, C)
wind = filt(noise(N), 300, 4000)*(0.6 + 0.4*np.sin(2*np.pi*0.07*t + 1))
mix += (wind*0.03*w3d)[:, None]
rg = np.random.default_rng(5)
for at in (0.8, 1.9, 4.2, 28.5, 31.0):
    m_ = int(0.18*SR); y = np.arange(m_)/SR
    put(np.sin(2*np.pi*(3200 + 900*np.sin(np.pi*y/0.18))*y)*np.exp(-((y - 0.08)/0.05)**2), at, 0.02, pan=rg.uniform(-0.6, 0.6))
near = np.interp(t, [0, 9.8, 10.2, 19.6, 27.4, 33.6], [0.35, 0.8, 0.9, 1.0, 0.45, 0.4])
roar = filt(noise(N), 40, 300)*1.3 + filt(noise(N), 800, 6000)*0.5*(0.7 + 0.3*np.sin(2*np.pi*0.5*t))
mix += (roar*0.07*near*w3d)[:, None]
hum = np.sin(2*np.pi*233*t)*0.3 + np.sin(2*np.pi*466*t)*0.1
mix += (hum*0.01*near*w3d)[:, None]
# wheel clicks over rail joints: pairs of clicks (bogie axles), louder in the close tracking shot
clk = np.zeros(N); per = 0.43
for k in range(int(E3/per)):
    for dd in (0.0, 0.045):
        i0 = int((k*per + dd)*SR); m_ = int(0.03*SR)
        if i0 + m_ < N: clk[i0:i0+m_] += filt(noise(m_), 1500, 7000)*np.exp(-np.arange(m_)/SR*160)
g_clk = np.where((t > 19.6) & (t < 27.4), 1.0, 0.25)
mix += (clk*0.10*g_clk*w3d)[:, None]
n = int(1.0*SR); x = np.arange(n)/SR
for at in (10.2, 19.6, 27.4):
    put(filt(noise(n), 300, 5000)*np.exp(-x*3), at, 0.16)
for k, at in enumerate((3.0, 7.0, 12.6, 13.2, 20.4, 22.4, 24.2, 29.6)):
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
VO = (("v1", 0.4), ("v2", 10.4), ("v3", 19.8), ("v4", 27.8), ("v6", 33.9),
      ("oA", 36.6), ("oB", 39.1), ("oC", 41.0), ("oD", 43.2), ("v7", 46.1))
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
