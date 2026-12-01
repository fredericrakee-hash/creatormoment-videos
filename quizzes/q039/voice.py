import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import soundfile as sf, json
from kokoro_onnx import Kokoro
k = Kokoro("/home/claude/tts/kokoro-v1.0.int8.onnx", "/home/claude/tts/voices-v1.0.bin")
V = "am_michael"
lines = {
 "v1": (1.0, "A giant tanker crosses the ocean at sunset. It's almost three hundred meters long."),
 "v2": (1.0, "But look at its deck. There are no containers and no cranes, just four enormous domes, each one about forty meters wide."),
 "v3": (1.0, "Under every dome hides a giant metal ball. And whatever is inside it is colder than the coldest night ever measured in Antarctica."),
 "v4": (1.0, "Each ball is held only by a steel ring around its middle, so it can shrink without cracking the ship. The design comes from Norway."),
 "v6": (1.0, "So, what is inside these giant balls?"),
 "oA": (0.95, "A. Air, to keep the ship afloat."),
 "oB": (0.95, "B. Drinking water for islands."),
 "oC": (0.95, "C. Natural gas, chilled to a liquid."),
 "oD": (0.95, "D. Grain for animal feed."),
 "v7": (1.05, "Comment your answer below! The solution comes tomorrow, so follow and don't miss it."),
}
d = {}
for key,(sp,t) in lines.items():
    s, sr = k.create(t, voice=V, speed=sp, lang="en-us")
    sf.write(f"{QDIR}/audio/{key}.wav", s, sr); d[key] = round(len(s)/sr, 2)
json.dump(d, open(f"{QDIR}/audio/durations.json","w"), indent=1); print(d)
