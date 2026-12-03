import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import soundfile as sf, json
from kokoro_onnx import Kokoro
k = Kokoro("/home/claude/tts/kokoro-v1.0.int8.onnx", "/home/claude/tts/voices-v1.0.bin")
V = "am_michael"
lines = {
 "v1": (1.0, "Northern California. In the middle of this lake, not far from a huge concrete dam, there's a giant hole."),
 "v2": (1.0, "It's twenty-two meters wide at the top. Big enough to swallow a whole house."),
 "v3": (1.0, "In some winters, water pours into it nonstop, plunging down into the dark, and comes out again far below the dam."),
 "v4": (1.0, "But in dry years, it just sits there, empty, for years at a time. And swimming anywhere near it is strictly forbidden."),
 "v6": (1.0, "So, what is this giant hole in the lake?"),
 "oA": (0.95, "A. An old sunken mine shaft."),
 "oB": (0.95, "B. A crack from an earthquake."),
 "oC": (0.95, "C. A safety outlet for floods."),
 "oD": (0.95, "D. The intake of a power plant."),
 "v7": (1.05, "Comment your answer below! The solution comes tomorrow, so follow and don't miss it."),
}
d = {}
for key,(sp,t) in lines.items():
    s, sr = k.create(t, voice=V, speed=sp, lang="en-us")
    sf.write(f"{QDIR}/audio/{key}.wav", s, sr); d[key] = round(len(s)/sr, 2)
json.dump(d, open(f"{QDIR}/audio/durations.json","w"), indent=1); print(d)
