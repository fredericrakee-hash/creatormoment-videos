import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import soundfile as sf, json
from kokoro_onnx import Kokoro
k = Kokoro("/home/claude/tts/kokoro-v1.0.int8.onnx", "/home/claude/tts/voices-v1.0.bin")
V = "am_michael"
lines = {
 "v1": (1.0, "This helicopter races through a valley, just above the treetops, to stay hidden from enemy radar."),
 "v2": (1.0, "But look at its nose. A jagged metal blade sticks up from the roof, right above the windshield."),
 "v3": (1.0, "Another one hangs underneath the cockpit. And a thin metal bar runs straight down the middle of the glass."),
 "v4": (1.0, "In nineteen seventy-nine, Canadian engineers tested it on a wrecked helicopter, bolted onto a speeding truck."),
 "v5": (1.0, "By nineteen ninety-two, every small and medium US Army helicopter had one."),
 "v6": (1.0, "So, what are these blades for?"),
 "oA": (0.95, "A. They're radio antennas."),
 "oB": (0.95, "B. They're lightning rods."),
 "oC": (0.95, "C. They stop bird strikes."),
 "oD": (0.95, "D. They cut through wires."),
 "v7": (1.05, "Comment your answer below! The solution comes tomorrow, so follow and don't miss it."),
}
d = {}
for key,(sp,t) in lines.items():
    s, sr = k.create(t, voice=V, speed=sp, lang="en-us")
    sf.write(f"{QDIR}/audio/{key}.wav", s, sr); d[key] = round(len(s)/sr, 2)
json.dump(d, open(f"{QDIR}/audio/durations.json","w"), indent=1); print(d)
