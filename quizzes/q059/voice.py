import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import soundfile as sf, json
from kokoro_onnx import Kokoro
k = Kokoro("/home/claude/tts/kokoro-v1.0.int8.onnx", "/home/claude/tts/voices-v1.0.bin")
V = "am_michael"
lines = {
 "v1": (1.0, "Sunrise on a training ground. A main battle tank rumbles across the dirt."),
 "v2": (1.0, "But look closer. Its hull and turret are covered in dozens of small, flat boxes, bolted on in neat rows like tiles on a roof."),
 "v3": (1.0, "Each box weighs only about five kilograms. They are not for storage. And if one gets damaged, the crew simply swaps it for a new one."),
 "v4": (1.0, "Israeli tanks first went into battle with them in 1982. Today, you'll find them on tanks all over the world."),
 "v6": (1.0, "So, what's inside these boxes?"),
 "oA": (0.95, "A. Sand, to stop bullets."),
 "oB": (0.95, "B. Spare parts for the tracks."),
 "oC": (0.95, "C. A layer of explosive."),
 "oD": (0.95, "D. Gel that hides the heat."),
 "v7": (1.05, "Comment your answer below! The solution comes tomorrow, so follow and don't miss it."),
}
d = {}
for key,(sp,t) in lines.items():
    s, sr = k.create(t, voice=V, speed=sp, lang="en-us")
    sf.write(f"{QDIR}/audio/{key}.wav", s, sr); d[key] = round(len(s)/sr, 2)
json.dump(d, open(f"{QDIR}/audio/durations.json","w"), indent=1); print(d)
