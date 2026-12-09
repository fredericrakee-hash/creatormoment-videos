import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
SR = 44100; DUR = 52.6; N = int(SR*DUR)
rng = np.random.default_rng(55); mix = np.zeros((N, 2)); t = np.arange(N)/SR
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
def band(a, b, fi=0.2, fo=0.2): return np.clip((t-a)/fi, 0, 1)*np.clip((b-t)/fo, 0, 1)
# open countryside: soft wind everywhere
wind = filt(noise(N), 150, 1200)*(0.6 + 0.4*np.sin(2*np.pi*0.13*t)) + filt(noise(N), 1500, 6000)*0.15
mix += (wind*0.05*w3d)[:, None]
# A: the train approaches (rising rumble + hiss), B: rolling at speed with the wire swish
appr = np.clip((t - 1.0)/5.3, 0, 1)**2
rumble = filt(noise(N), 40, 300)*1.0 + filt(noise(N), 1500, 7000)*0.5
mix += (rumble*0.22*appr*band(0, 6.3, 0.5, 0.1))[:, None]
roll = filt(noise(N), 60, 500)*0.8 + filt(noise(N), 2500, 9000)*0.35*(0.7 + 0.3*np.sin(2*np.pi*7*t)) + 0.3*np.sin(2*np.pi*95*t)
mix += (roll*0.16*band(6.3, 12.6, 0.05, 0.2))[:, None]
# C: quiet; a soft metal creak from the wheel
for at in (14.6, 17.2):
    m_ = int(0.6*SR); y = np.arange(m_)/SR
    put(filt(noise(m_), 600, 2500)*np.sin(np.pi*y/0.6)*(0.5 + 0.5*np.sin(2*np.pi*18*y)), at, 0.06)
# D: summer heat - cicadas; E: winter - cold whistling wind
cic = filt(noise(N), 4000, 7000)*(0.5 + 0.5*np.sin(2*np.pi*28*t))**2
mix += (cic*0.05*band(19.2, 23.4))[:, None]
cold = filt(noise(N), 500, 2500)*(0.5 + 0.5*np.sin(2*np.pi*0.6*t))
mix += (cold*0.08*band(23.4, 27.0))[:, None]
# time-lapse ticks while the stack moves
for at in np.arange(19.6, 26.8, 0.35):
    m_ = int(0.05*SR); y = np.arange(m_)/SR
    put(np.sin(2*np.pi*2600*y)*np.exp(-y*90), at, 0.02)
# F: distant train
mix += (filt(noise(N), 60, 600)*0.08*band(27.0, E3, 0.4, 0.6))[:, None]
n = int(1.0*SR); x = np.arange(n)/SR
for at in (6.3, 12.6, 19.2, 23.4, 27.0):
    put(filt(noise(n), 300, 5000)*np.exp(-x*3), at, 0.12)
for k, at in enumerate((3.0, 7.6, 14.4, 16.4, 20.2, 24.6, 28.6, 30.0, 30.8)):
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
VO = (("v1", 0.3), ("v2", 12.6), ("v3", 19.2), ("v4", 23.4), ("v5", 27.0), ("v6", 33.8),
      ("oA", 36.0), ("oB", 38.9), ("oC", 41.3), ("oD", 43.4), ("v7", 46.0))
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
