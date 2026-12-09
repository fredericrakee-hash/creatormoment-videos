import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import soundfile as sf, json
from kokoro_onnx import Kokoro
k = Kokoro("/home/claude/tts/kokoro-v1.0.int8.onnx", "/home/claude/tts/voices-v1.0.bin")
V = "am_michael"
lines = {
 "v1": (1.0, "A cold winter morning at the airport. The passengers are on board, the doors are closed. But before this jumbo jet can take off, it has to make one more stop."),
 "v2": (1.0, "Two trucks pull up, raise their long arms high above the wings, and spray the whole plane with a bright orange liquid."),
 "v3": (1.0, "It comes out hot, up to 80 degrees Celsius. And a big jet can need almost 4,000 liters of it."),
 "v4": (1.0, "Sometimes a second, green liquid follows. And from then on, the pilots only have a few minutes to take off."),
 "v6": (1.0, "So, what is this orange liquid for?"),
 "oA": (0.95, "A. To wash off salt and dirt."),
 "oB": (0.95, "B. To melt the ice."),
 "oC": (0.95, "C. To protect the paint from the cold."),
 "oD": (0.95, "D. To cool down the brakes."),
 "v7": (1.05, "Comment your answer below! The solution comes tomorrow, so follow and don't miss it."),
}
d = {}
for key,(sp,t) in lines.items():
    s, sr = k.create(t, voice=V, speed=sp, lang="en-us")
    sf.write(f"{QDIR}/audio/{key}.wav", s, sr); d[key] = round(len(s)/sr, 2)
json.dump(d, open(f"{QDIR}/audio/durations.json","w"), indent=1); print(d)
