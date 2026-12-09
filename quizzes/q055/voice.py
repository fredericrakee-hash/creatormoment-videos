import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import soundfile as sf, json
from kokoro_onnx import Kokoro
k = Kokoro("/home/claude/tts/kokoro-v1.0.int8.onnx", "/home/claude/tts/voices-v1.0.bin")
V = "am_michael"
lines = {
 "v1": (1.0, "Dusk in Germany. A high-speed train races along at nearly 300 kilometers per hour. And all of its power comes from one thin copper wire, hanging above the track."),
 "v2": (1.0, "But look at this mast. Way up top, there's a big wheel. And hanging from it, a heavy stack of discs."),
 "v3": (1.0, "On a hot summer day, the stack slowly sinks toward the ground."),
 "v4": (1.0, "On a freezing winter night, it climbs back up."),
 "v5": (1.0, "And you'll find stacks like this again and again along the line, roughly every one to two kilometers."),
 "v6": (1.0, "So, what are these weights for?"),
 "oA": (0.95, "A. To stop the mast from tipping over."),
 "oB": (0.95, "B. To ground lightning strikes."),
 "oC": (0.95, "C. To keep the cable taut."),
 "oD": (0.95, "D. To weigh the passing trains."),
 "v7": (1.05, "Comment your answer below! The solution comes tomorrow, so follow and don't miss it."),
}
d = {}
for key,(sp,t) in lines.items():
    s, sr = k.create(t, voice=V, speed=sp, lang="en-us")
    sf.write(f"{QDIR}/audio/{key}.wav", s, sr); d[key] = round(len(s)/sr, 2)
json.dump(d, open(f"{QDIR}/audio/durations.json","w"), indent=1); print(d)
