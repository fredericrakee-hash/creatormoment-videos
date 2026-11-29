import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import soundfile as sf, json
from kokoro_onnx import Kokoro
k = Kokoro("/home/claude/tts/kokoro-v1.0.int8.onnx", "/home/claude/tts/voices-v1.0.bin")
V = "am_michael"
lines = {
 "v1": (1.0, "This is one of Japan's fastest bullet trains, racing along at up to three hundred and twenty kilometers per hour."),
 "v2": (1.0, "Now look at its nose. It's fifteen meters long. That's longer than a city bus."),
 "v3": (1.0, "It's nine meters longer than the nose of the older train it replaced. And the engineers ran experiment after experiment before they settled on this shape."),
 "v4": (1.0, "Its route cuts straight through the mountains, and it doesn't slow down for them."),
 "v6": (1.0, "So, why does this train need such a long nose?"),
 "oA": (0.95, "A. To push snow off the tracks."),
 "oB": (0.95, "B. To stop a boom in tunnels."),
 "oC": (0.95, "C. To protect the driver in a crash."),
 "oD": (0.95, "D. To fit a bigger engine."),
 "v7": (1.05, "Comment your answer below! The solution comes tomorrow, so follow and don't miss it."),
}
d = {}
for key,(sp,t) in lines.items():
    s, sr = k.create(t, voice=V, speed=sp, lang="en-us")
    sf.write(f"{QDIR}/audio/{key}.wav", s, sr); d[key] = round(len(s)/sr, 2)
json.dump(d, open(f"{QDIR}/audio/durations.json","w"), indent=1); print(d)
