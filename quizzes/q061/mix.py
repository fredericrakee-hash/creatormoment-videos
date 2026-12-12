import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
SR = 44100; DUR = 52.5; N = int(SR*DUR)
rng = np.random.default_rng(61); mix = np.zeros((N, 2)); t = np.arange(N)/SR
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
wA = win(0, 8.4, 0.4, 0.05); wB = win(8.4, 17.4, 0.05, 0.1); wC = win(17.4, 25.0, 0.1, 0.1); wD = win(25.0, 33.6, 0.1, 0.8)
# reentry roar: low rumble + rushing noise that follows the glow level, crackle on top; quieter in the far shot D
def glow(tt):
    e = lambda x: np.clip(x, 0, 1)**2*(3-2*np.clip(x, 0, 1))
    return (0.12 + 0.88*e((tt-1.0)/9.0))*(1 - 0.85*e((tt-29.6)/3.4))
g = glow(t)
roar = filt(noise(N), 30, 220, 3)
rush = filt(noise(N), 300, 3500)
for ch in range(2):
    mix[:, ch] += (roar*0.55 + rush*0.12*(0.8+0.2*np.sin(2*np.pi*0.3*t+ch)))*g*(0.5*wA + 1.0*wB + 1.15*wC + 0.45*wD)
crk = filt(noise(N), 1500, 8000)*(rng.random(N) < 0.002)*6
mix += (filt(crk, 800, 9000)*g*(0.04*wB + 0.06*wC))[:, None]
# radio: squelch + static burst when contact is lost (17.6), short double beep when it comes back (32.4)
n = int(0.7*SR); x = np.arange(n)/SR
put(filt(noise(n), 500, 4000)*np.exp(-x*5)*0.6 + np.sin(2*np.pi*1200*x)*(x < 0.08)*0.4, 17.7, 0.35)
for k_ in range(2):
    m_ = int(0.11*SR); y_ = np.arange(m_)/SR
    put(np.sin(2*np.pi*1500*y_)*np.sin(np.pi*y_/0.11), 32.45 + k_*0.18, 0.18)
n = int(1.0*SR); x = np.arange(n)/SR
for at in (8.4, 17.4, 25.0):
    put(filt(noise(n), 300, 5000)*np.exp(-x*3), at, 0.3)
pad = (np.sin(2*np.pi*98*t) + np.sin(2*np.pi*146.8*t) + 0.6*np.sin(2*np.pi*196*t))*win(8.4, 33.2, 2.0, 1.0)
mix += (pad*0.022)[:, None]
notes = [110, 130.81, 164.81, 146.83]
for k in range(int((DUR-33.6)/0.5)):
    f = notes[(k//2) % 4]; m = int(0.48*SR); y = np.arange(m)/SR
    put((np.sin(2*np.pi*f*y) + 0.4*np.sin(2*np.pi*2*f*y) + 0.15*np.sin(2*np.pi*3*f*y))*np.exp(-y*4), 33.6 + k*0.5, 0.06)
n = int(0.9*SR); x = np.arange(n)/SR
put(filt(noise(n), 300, 5000)*(np.sin(np.pi*x/0.9)**2), 32.8, 0.12)
VO = (('v1', 0.3), ('v2', 8.6), ('v3', 17.6), ('v4', 25.2), ('v6', 33.8), ('oA', 36.3), ('oB', 39.0), ('oC', 41.4), ('oD', 43.6), ('v7', 46.6))
for n_, at in VO[5:9]:
    m = int(0.12*SR); y = np.arange(m)/SR
    put(np.sin(2*np.pi*(880 + 700*y/0.12)*y)*np.exp(-y*30), at-0.05, 0.12)
voice = np.zeros(N)
for n_, at in VO:
    v = load(n_); i = int(at*SR); j = min(N, i+len(v)); voice[i:j] += v[:j-i]
duck = 1 - 0.5*np.convolve((np.abs(voice) > 0.02).astype(float), np.ones(4410)/4410, mode="same")
mix *= duck[:, None]; mix += (voice*0.9)[:, None]
mix /= max(1.0, np.max(np.abs(mix))/0.95)
sf.write(QDIR + "/audio/mix.wav", mix, SR); print("ok")
