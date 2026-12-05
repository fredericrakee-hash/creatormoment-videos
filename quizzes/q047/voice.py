import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import soundfile as sf, json
from kokoro_onnx import Kokoro
k = Kokoro("/home/claude/tts/kokoro-v1.0.int8.onnx", "/home/claude/tts/voices-v1.0.bin")
V = "am_michael"
lines = {
 "v1": (1.0, "A jumbo jet comes in to land. Its main wheels hit the runway at around two hundred and seventy kilometers an hour."),
 "v2": (1.0, "In a split second, the tires spin up from a standstill. Puff! A cloud of smoke, and a little rubber stays behind on the runway."),
 "v3": (1.0, "These tires are pumped up to about fourteen bar, roughly six times more than a car tire. And after a hard stop, the brakes inside the wheels can glow red-hot."),
 "v4": (1.0, "That's why mechanics never fill them with a normal air hose. They use a special gas, straight from these tall bottles."),
 "v6": (1.0, "So, what gas is inside airliner tires?"),
 "oA": (0.95, "A. Helium, to save weight."),
 "oB": (0.95, "B. Pure oxygen."),
 "oC": (0.95, "C. Nitrogen."),
 "oD": (0.95, "D. Carbon dioxide."),
 "v7": (1.05, "Comment your answer below! The solution comes tomorrow, so follow and don't miss it."),
}
d = {}
for key,(sp,t) in lines.items():
    s, sr = k.create(t, voice=V, speed=sp, lang="en-us")
    sf.write(f"{QDIR}/audio/{key}.wav", s, sr); d[key] = round(len(s)/sr, 2)
json.dump(d, open(f"{QDIR}/audio/durations.json","w"), indent=1); print(d)
