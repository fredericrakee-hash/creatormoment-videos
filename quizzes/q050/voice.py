import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import soundfile as sf, json
from kokoro_onnx import Kokoro
k = Kokoro("/home/claude/tts/kokoro-v1.0.int8.onnx", "/home/claude/tts/voices-v1.0.bin")
V = "am_michael"
lines = {
 "v1": (1.0, "Under every big city lies a hidden world of sewers, pipes and tunnels. And the way down is always the same: a heavy lid of cast iron."),
 "v2": (1.0, "A lid like this can weigh as much as a grown man, or even more. And every day, buses and trucks thunder right over it."),
 "v3": (1.0, "Now look at the shape. In cities like New York or Tokyo, you'll find round ones on almost every street."),
 "v4": (1.0, "It's such a famous puzzle that Microsoft once used it in job interviews."),
 "v6": (1.0, "So, why are these lids round?"),
 "oA": (0.95, "A. So it can't fall into the hole."),
 "oB": (0.95, "B. So tires don't skid on it."),
 "oC": (0.95, "C. So rainwater drains away."),
 "oD": (0.95, "D. Because it's easier to paint."),
 "v7": (1.05, "Comment your answer below! The solution comes tomorrow, so follow and don't miss it."),
}
d = {}
for key,(sp,t) in lines.items():
    s, sr = k.create(t, voice=V, speed=sp, lang="en-us")
    sf.write(f"{QDIR}/audio/{key}.wav", s, sr); d[key] = round(len(s)/sr, 2)
json.dump(d, open(f"{QDIR}/audio/durations.json","w"), indent=1); print(d)
