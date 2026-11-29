import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import soundfile as sf, json
from kokoro_onnx import Kokoro
k = Kokoro("/home/claude/tts/kokoro-v1.0.int8.onnx", "/home/claude/tts/voices-v1.0.bin")
V = "am_michael"
lines = {
 "v1": (1.0, "Look at the back of this airliner's jet engine."),
 "v2": (1.0, "The edge isn't smooth. It's cut into a row of pointed teeth, like the blade of a saw."),
 "v3": (1.0, "You'll find them on planes like the Boeing 787. And NASA spent years in the nineteen-nineties testing different shapes of these teeth."),
 "v4": (1.0, "Here's the strange part: they even cost the engine a tiny bit of thrust. Boeing put them on anyway."),
 "v6": (1.0, "So, why does the engine have a sawtooth edge?"),
 "oA": (0.95, "A. To make it lighter."),
 "oB": (0.95, "B. To cool the engine down."),
 "oC": (0.95, "C. To make it quieter."),
 "oD": (0.95, "D. To stop ice from forming."),
 "v7": (1.05, "Comment your answer below! The solution comes tomorrow, so follow and don't miss it."),
}
d = {}
for key,(sp,t) in lines.items():
    s, sr = k.create(t, voice=V, speed=sp, lang="en-us")
    sf.write(f"{QDIR}/audio/{key}.wav", s, sr); d[key] = round(len(s)/sr, 2)
json.dump(d, open(f"{QDIR}/audio/durations.json","w"), indent=1); print(d)
