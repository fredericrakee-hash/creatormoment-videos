import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
SR = 44100; DUR = 51.3; N = int(SR*DUR)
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
E3 = 33.2
w3d = win(0, E3, 0.8, 0.8)
CUTS = (7.0, 13.3, 19.7, 27.4)
# close shots (B, C) louder rotor; wide shots a bit softer
near = np.where((t >= 7.0) & (t < 19.7), 1.0, 0.6)
# main rotor: 4 blades x 4.3 rev/s = ~17 Hz blade slap + turbine whine + wind
bp = 17.2; ph = (t*bp) % 1.0
slap = np.exp(-ph*18)*filt(noise(N), 60, 900)*1.6 + np.exp(-ph*10)*np.sin(2*np.pi*55*t)*0.8
mix += (slap*0.10*near*w3d)[:, None]
whine = np.sin(2*np.pi*3150*t + 0.3*np.sin(2*np.pi*0.7*t)) + 0.5*np.sin(2*np.pi*6300*t)
mix += (whine*0.010*near*w3d)[:, None]
tailr = np.exp(-((t*4.4*4) % 1.0)*25)*filt(noise(N), 400, 3000)
mix += (tailr*0.03*near*w3d)[:, None]
wind = filt(noise(N), 100, 2500)*(0.8 + 0.2*np.sin(2*np.pi*0.2*t))
mix += (wind*0.06*w3d)[:, None]
n = int(1.0*SR); x = np.arange(n)/SR
for at in CUTS:
    put(filt(noise(n), 300, 5000)*np.exp(-x*3), at, 0.16)
for k, at in enumerate((1.6, 2.4, 9.6, 13.9, 16.6, 22.0, 23.0, 24.8, 28.6, 30.6)):
    m = int(0.25*SR); y = np.arange(m)/SR
    put(np.sin(2*np.pi*(1200 + 80*(k % 4))*y)*np.exp(-y*18), at, 0.03)
pad = (np.sin(2*np.pi*73.4*t) + np.sin(2*np.pi*110*t) + 0.6*np.sin(2*np.pi*146.8*t))*win(4.0, E3-0.2, 1.5, 1.0)
mix += (pad*0.014)[:, None]
notes = [110, 130.81, 164.81, 146.83]
for k in range(int((DUR-E3)/0.5)):
    f = notes[(k//2) % 4]; m = int(0.48*SR); y = np.arange(m)/SR
    put((np.sin(2*np.pi*f*y) + 0.4*np.sin(2*np.pi*2*f*y) + 0.15*np.sin(2*np.pi*3*f*y))*np.exp(-y*4), E3 + k*0.5, 0.06)
n = int(0.9*SR); x = np.arange(n)/SR
put(filt(noise(n), 300, 5000)*(np.sin(np.pi*x/0.9)**2), E3 - 0.8, 0.12)
VO = (("v1", 0.4), ("v2", 7.2), ("v3", 13.5), ("v4", 19.9), ("v5", 27.6), ("v6", 33.5),
      ("oA", 35.9), ("oB", 38.3), ("oC", 40.5), ("oD", 42.9), ("v7", 45.3))
for n_, at in VO[6:10]:
    m = int(0.12*SR); y = np.arange(m)/SR
    put(np.sin(2*np.pi*(880 + 700*y/0.12)*y)*np.exp(-y*30), at-0.05, 0.12)
voice = np.zeros(N)
for n_, at in VO:
    v_ = load(n_); i = int(at*SR); j = min(N, i+len(v_)); voice[i:j] += v_[:j-i]
duck = 1 - 0.5*np.convolve((np.abs(voice) > 0.02).astype(float), np.ones(4410)/4410, mode="same")
mix *= duck[:, None]; mix += (voice*0.9)[:, None]
mix /= max(1.0, np.max(np.abs(mix))/0.95)
sf.write(QDIR + "/audio/mix.wav", mix, SR); print("ok")
