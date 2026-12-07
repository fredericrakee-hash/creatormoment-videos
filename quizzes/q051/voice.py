import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import soundfile as sf, json
from kokoro_onnx import Kokoro
k = Kokoro("/home/claude/tts/kokoro-v1.0.int8.onnx", "/home/claude/tts/voices-v1.0.bin")
V = "am_michael"
lines = {
 "v1": (1.0, "Dusk at an air base. A fighter jet lines up on the runway, engines idling."),
 "v2": (1.0, "Then the pilot pushes the throttles all the way forward. Extra fuel is sprayed in behind the engines, and two long flames burst out."),
 "v3": (1.0, "But look inside the flames: a row of bright, glowing rings, evenly spaced. They don't drift away with the flame, even though the gas races through them faster than sound."),
 "v4": (1.0, "Big rocket engines show the very same pattern."),
 "v6": (1.0, "So, what are these glowing rings?"),
 "oA": (0.95, "A. Pulses of fuel being injected."),
 "oB": (0.95, "B. Reflections of the runway lights."),
 "oC": (0.95, "C. Shock waves in the exhaust."),
 "oD": (0.95, "D. Sparks from the turbine blades."),
 "v7": (1.05, "Comment your answer below! The solution comes tomorrow, so follow and don't miss it."),
}
d = {}
for key,(sp,t) in lines.items():
    s, sr = k.create(t, voice=V, speed=sp, lang="en-us")
    sf.write(f"{QDIR}/audio/{key}.wav", s, sr); d[key] = round(len(s)/sr, 2)
json.dump(d, open(f"{QDIR}/audio/durations.json","w"), indent=1); print(d)
