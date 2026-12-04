import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
SR = 44100; DUR = 54.8; N = int(SR*DUR)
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
E3 = 35.9
T_SSME, T_LIFT = 9.0, 11.4
CUTS = (8.0, 17.1, 24.4)
pad_w = win(0, 8.0, 0.8, 0.05) + win(24.4, E3, 0.05, 0.8)
# evening pad ambience: soft wind + distant birds/insects
wind = filt(noise(N), 80, 1500)*(0.7 + 0.3*np.sin(2*np.pi*0.15*t))
mix += (wind*0.05*pad_w)[:, None]
ins = filt(noise(N), 4000, 7000)*(0.5 + 0.5*np.sin(2*np.pi*7*t))**4
mix += (ins*0.012*pad_w)[:, None]
lb = win(T_SSME - 0.6, 17.1, 0.05, 0.15)
# SSME start: rising hiss/roar; SRB ignition: huge crackling rumble
ss = np.clip((t - T_SSME)/0.8, 0, 1)
mix += (filt(noise(N), 60, 4000)*ss*0.12*lb)[:, None]
sb = np.clip((t - T_LIFT)/0.25, 0, 1)
crack = filt(noise(N), 200, 6000)*(np.abs(filt(noise(N), 2, 30)) > 0.35)*1.5
rumble = filt(noise(N), 20, 200)*3.0
mix += ((rumble*0.25 + crack*0.06 + filt(noise(N), 100, 3000)*0.15)*sb*lb)[:, None]
n = int(1.2*SR); x = np.arange(n)/SR
put(filt(noise(n), 20, 400)*np.exp(-x*2.5), T_LIFT, 0.8)
# space: near silence, low hum, small thruster pops at separation
sp = win(17.1, 24.4, 0.05, 0.05)
mix += (filt(noise(N), 40, 300)*0.025*sp)[:, None]
for at in (18.4, 18.8, 19.3):
    m_ = int(0.18*SR); y = np.arange(m_)/SR
    put(filt(noise(m_), 300, 3000)*np.exp(-y*25), at, 0.18)
n = int(1.0*SR); x = np.arange(n)/SR
for at in CUTS:
    put(filt(noise(n), 300, 5000)*np.exp(-x*3), at, 0.16)
for k, at in enumerate((4.0, 5.6, 6.0, 8.8, 14.2, 21.6, 22.2, 27.2, 27.9, 30.6, 33.4)):
    m_ = int(0.25*SR); y = np.arange(m_)/SR
    put(np.sin(2*np.pi*(1200 + 80*(k % 4))*y)*np.exp(-y*18), at, 0.03)
pad = (np.sin(2*np.pi*73.4*t) + np.sin(2*np.pi*110*t) + 0.6*np.sin(2*np.pi*146.8*t))*win(2.0, E3-0.2, 1.5, 1.0)
mix += (pad*0.014)[:, None]
notes = [110, 130.81, 164.81, 146.83]
for k in range(int((DUR-E3)/0.5)):
    f = notes[(k//2) % 4]; m = int(0.48*SR); y = np.arange(m)/SR
    put((np.sin(2*np.pi*f*y) + 0.4*np.sin(2*np.pi*2*f*y) + 0.15*np.sin(2*np.pi*3*f*y))*np.exp(-y*4), E3 + k*0.5, 0.06)
n = int(0.9*SR); x = np.arange(n)/SR
put(filt(noise(n), 300, 5000)*(np.sin(np.pi*x/0.9)**2), E3 - 0.8, 0.12)
VO = (("v1", 0.4), ("v2", 8.2), ("v3", 17.3), ("v4", 24.6), ("v6", 36.2),
      ("oA", 38.9), ("oB", 41.1), ("oC", 43.5), ("oD", 46.1), ("v7", 48.8))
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
