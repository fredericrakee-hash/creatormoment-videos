import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import soundfile as sf, json
from kokoro_onnx import Kokoro
k = Kokoro("/home/claude/tts/kokoro-v1.0.int8.onnx", "/home/claude/tts/voices-v1.0.bin")
V = "am_michael"
lines = {
 "v1": (1.0, "Smurla, an island off the coast of Norway. Sixty-eight giant wind turbines turn here in the sea breeze."),
 "v2": (1.0, "But four of them look different. On each one, a single blade has been painted black."),
 "v3": (1.0, "Researchers watched these turbines for years, and compared them with the white ones right next to them."),
 "v4": (1.0, "The result was so striking that wind farms in other countries have started testing painted blades too."),
 "v6": (1.0, "So, why is one blade painted black?"),
 "oA": (0.95, "A. To melt ice and snow."),
 "oB": (0.95, "B. So birds can see it."),
 "oC": (0.95, "C. It's a replacement blade."),
 "oD": (0.95, "D. To balance the rotor."),
 "v7": (1.05, "Comment your answer below! The solution comes tomorrow, so follow and don't miss it."),
}
d = {}
for key,(sp,t) in lines.items():
    s, sr = k.create(t, voice=V, speed=sp, lang="en-us")
    sf.write(f"{QDIR}/audio/{key}.wav", s, sr); d[key] = round(len(s)/sr, 2)
json.dump(d, open(f"{QDIR}/audio/durations.json","w"), indent=1); print(d)
