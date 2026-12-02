import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import soundfile as sf, json
from kokoro_onnx import Kokoro
k = Kokoro("/home/claude/tts/kokoro-v1.0.int8.onnx", "/home/claude/tts/voices-v1.0.bin")
V = "am_michael"
lines = {
 "v1": (1.0, "Thirty-five thousand feet above the ocean. And suddenly, both engines on this airliner go quiet."),
 "v2": (1.0, "Seconds later, a small hatch opens on its belly, and a little propeller swings out into the wind."),
 "v3": (1.0, "On the biggest airliner in the world, the Airbus A three eighty, it's only about one point six meters across."),
 "v4": (1.0, "And once it's out, the pilots can't fold it back in. Only mechanics on the ground can put it away again."),
 "v6": (1.0, "So, what is this little propeller for?"),
 "oA": (0.95, "A. It makes emergency power."),
 "oB": (0.95, "B. It pushes the plane forward."),
 "oC": (0.95, "C. It slows the plane down."),
 "oD": (0.95, "D. It measures the airspeed."),
 "v7": (1.05, "Comment your answer below! The solution comes tomorrow, so follow and don't miss it."),
}
d = {}
for key,(sp,t) in lines.items():
    s, sr = k.create(t, voice=V, speed=sp, lang="en-us")
    sf.write(f"{QDIR}/audio/{key}.wav", s, sr); d[key] = round(len(s)/sr, 2)
json.dump(d, open(f"{QDIR}/audio/durations.json","w"), indent=1); print(d)
