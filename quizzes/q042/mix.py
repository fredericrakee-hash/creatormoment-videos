import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
SR = 44100; DUR = 49.0; N = int(SR*DUR)
rng = np.random.default_rng(42); mix = np.zeros((N, 2)); t = np.arange(N)/SR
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
E3 = 30.0
w3d = win(0, E3, 0.8, 0.8)
# cruise-altitude wind roar around the fuselage (stays), engine whine that spools down after ~1 s
roar = filt(noise(N), 80, 3000)*(0.8 + 0.2*np.sin(2*np.pi*0.13*t))
mix += (roar*0.09*w3d)[:, None]
spool = np.clip(1 - (t - 1.0)/4.0, 0, 1)**1.5
fw = 2600*(0.25 + 0.75*spool)
ph = 2*np.pi*np.cumsum(fw)/SR
whine = (np.sin(ph) + 0.4*np.sin(2*ph))*spool
mix += (whine*0.05*w3d)[:, None]
hiss = filt(noise(N), 3000, 9000)*0.5
mix += (hiss*0.03*w3d)[:, None]
# hatch clunk + strut lock + RAT whirr spinning up (close shots louder)
n = int(0.5*SR); x = np.arange(n)/SR
put(filt(noise(n), 60, 900)*np.exp(-x*12), 8.6, 0.35)
put(filt(noise(n), 100, 2000)*np.exp(-x*18) + np.sin(2*np.pi*140*x)*np.exp(-x*20), 10.5, 0.45)
fr_ = np.clip((t - 10.3)/2.2, 0, 1); fr_ = fr_*fr_*(3 - 2*fr_)
ph2 = 2*np.pi*np.cumsum(30 + 140*fr_)/SR
whirr = (filt(noise(N), 300, 4000)*(0.5 + 0.5*np.sin(ph2)**2))*fr_
mix += (whirr*(0.10*win(10.3, 22.6, 0.3, 0.1) + 0.04*win(22.6, E3, 0.05, 0.8)))[:, None]
n = int(1.0*SR); x = np.arange(n)/SR
for at in (7.6, 14.4, 22.6):
    put(filt(noise(n), 300, 5000)*np.exp(-x*3), at, 0.16)
for k, at in enumerate((1.2, 3.2, 4.2, 18.0, 19.2, 24.6, 27.2)):
    m = int(0.25*SR); y = np.arange(m)/SR
    put(np.sin(2*np.pi*(1200 + 80*k)*y)*np.exp(-y*18), at, 0.03)
# master caution chime when the engines go quiet
for k in range(3):
    m = int(0.35*SR); y = np.arange(m)/SR
    put((np.sin(2*np.pi*988*y) + 0.5*np.sin(2*np.pi*1976*y))*np.exp(-y*7), 4.2 + k*0.45, 0.05)
pad = (np.sin(2*np.pi*73.4*t) + np.sin(2*np.pi*110*t) + 0.6*np.sin(2*np.pi*146.8*t))*win(4.0, 29.8, 1.5, 1.0)
mix += (pad*0.014)[:, None]
notes = [110, 130.81, 164.81, 146.83]
for k in range(int((DUR-E3)/0.5)):
    f = notes[(k//2) % 4]; m = int(0.48*SR); y = np.arange(m)/SR
    put((np.sin(2*np.pi*f*y) + 0.4*np.sin(2*np.pi*2*f*y) + 0.15*np.sin(2*np.pi*3*f*y))*np.exp(-y*4), E3 + k*0.5, 0.06)
n = int(0.9*SR); x = np.arange(n)/SR
put(filt(noise(n), 300, 5000)*(np.sin(np.pi*x/0.9)**2), E3 - 0.8, 0.12)
VO = (("v1", 0.4), ("v2", 7.8), ("v3", 14.6), ("v4", 22.9), ("v6", 30.3),
      ("oA", 32.9), ("oB", 35.3), ("oC", 37.8), ("oD", 40.2), ("v7", 42.7))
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
