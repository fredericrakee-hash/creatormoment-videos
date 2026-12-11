import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import soundfile as sf, json
from kokoro_onnx import Kokoro
k = Kokoro("/home/claude/tts/kokoro-v1.0.int8.onnx", "/home/claude/tts/voices-v1.0.bin")
V = "am_michael"
lines = {
 "v1": (1.0, "Evening at a tire shop. A brand-new tire rolls slowly across the workshop floor."),
 "v2": (1.0, "But look closely at the new tires. They are covered in tiny rubber hairs. Hundreds of them, on the tread and all over the sides."),
 "v3": (1.0, "Almost every new tire looks like this. After some driving, the hairs on the tread wear away. But on the sidewall, they can stay for much longer."),
 "v4": (1.0, "Some people think they help with grip. Others think they show when the tire is worn out. But only one answer is right."),
 "v6": (1.0, "So, where do these little hairs come from?"),
 "oA": (0.95, "A. They give grip on wet roads."),
 "oB": (0.95, "B. Leftovers from the mold."),
 "oC": (0.95, "C. Melted dust from the road."),
 "oD": (0.95, "D. Signs of tire wear."),
 "v7": (1.05, "Comment your answer below! The solution comes tomorrow, so follow and don't miss it."),
}
d = {}
for key,(sp,t) in lines.items():
    s, sr = k.create(t, voice=V, speed=sp, lang="en-us")
    sf.write(f"{QDIR}/audio/{key}.wav", s, sr); d[key] = round(len(s)/sr, 2)
json.dump(d, open(f"{QDIR}/audio/durations.json","w"), indent=1); print(d)
