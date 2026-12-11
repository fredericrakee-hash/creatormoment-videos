import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
SR = 44100; DUR = 51.0; N = int(SR*DUR)
rng = np.random.default_rng(60); mix = np.zeros((N, 2)); t = np.arange(N)/SR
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
E3 = 32.2
w3d = win(0, E3, 0.8, 0.8)
rng = np.random.default_rng(60)
# workshop room tone + distant air tool hiss, then outside: evening birds-free street wash
room = filt(noise(N), 80, 1200)*(0.7 + 0.3*np.sin(2*np.pi*0.05*t))
mix += (room*0.03*win(0, 24.3, 0.8, 0.4))[:, None]
street = filt(noise(N), 200, 3000)*(0.6 + 0.4*np.sin(2*np.pi*0.03*t + 1))
mix += (street*(0.012*win(0, 24.3, 0.5, 0.5) + 0.04*win(24.3, E3, 0.4, 0.8)))[:, None]
m = int(1.4*SR); y = np.arange(m)/SR
put(filt(noise(m), 2500, 9000)*np.clip(y/0.05, 0, 1)*np.exp(-y*2.5), 3.4, 0.05, -0.6)      # distant impact wrench burst
put(filt(noise(m), 2500, 9000)*np.clip(y/0.05, 0, 1)*np.exp(-y*2.5), 19.2, 0.02, 0.6)
# rubber rolling on concrete: soft low rumble, louder in the macro shots
roll = filt(noise(N), 60, 400)*(0.8 + 0.2*np.sin(2*np.pi*1.3*t))
mix += (roll*(0.04*win(0, 6.2, 0.5, 0.1) + 0.07*win(6.2, 24.3, 0.1, 0.1) + 0.05*win(24.3, E3, 0.1, 0.8)))[:, None]
# light tick of the tread blocks hitting the floor
tick = np.zeros(N); m = int(0.02*SR); y = np.arange(m)/SR
for k in range(int(E3*13)):
    i = int((0.03 + k/13)*SR)
    if i + m < N: tick[i:i+m] += filt(noise(m), 600, 3000)*np.exp(-y*200)
mix += (tick*0.02*win(6.2, 24.3, 0.2, 0.2))[:, None]
n = int(1.0*SR); x = np.arange(n)/SR
for at in (6.2, 14.3, 24.3):
    put(filt(noise(n), 300, 5000)*np.exp(-x*3), at, 0.16)
for k, at in enumerate((3.0, 8.5, 11.0, 17.0, 20.2, 24.9, 26.8)):
    m = int(0.25*SR); y = np.arange(m)/SR
    put(np.sin(2*np.pi*(1200 + 80*k)*y)*np.exp(-y*18), at, 0.03)
# sonar-free ominous pad (no ping: would give the answer away)
pad = (np.sin(2*np.pi*73.4*t) + np.sin(2*np.pi*110*t) + 0.6*np.sin(2*np.pi*146.8*t))*win(5.0, 32.0, 1.5, 1.0)
mix += (pad*0.016)[:, None]
m = int(1.2*SR); y = np.arange(m)/SR
put(np.sin(2*np.pi*(60 - 15*y)*y)*np.exp(-y*4) + filt(noise(m), 2000, 8000)*np.exp(-y*14)*0.3, 29.4, 0.35)
notes = [110, 130.81, 164.81, 146.83]
for k in range(int((DUR-E3)/0.5)):
    f = notes[(k//2) % 4]; m = int(0.48*SR); y = np.arange(m)/SR
    put((np.sin(2*np.pi*f*y) + 0.4*np.sin(2*np.pi*2*f*y) + 0.15*np.sin(2*np.pi*3*f*y))*np.exp(-y*4), E3 + k*0.5, 0.06)
n = int(0.9*SR); x = np.arange(n)/SR
put(filt(noise(n), 300, 5000)*(np.sin(np.pi*x/0.9)**2), E3 - 0.8, 0.12)
VO = (("v1", 0.3), ("v2", 6.3), ("v3", 14.5), ("v4", 24.5), ("v6", 32.4),
      ("oA", 34.9), ("oB", 37.3), ("oC", 39.5), ("oD", 42.0), ("v7", 44.5))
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
