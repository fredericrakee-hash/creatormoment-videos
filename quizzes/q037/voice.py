import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import soundfile as sf, json
from kokoro_onnx import Kokoro
k = Kokoro("/home/claude/tts/kokoro-v1.0.int8.onnx", "/home/claude/tts/voices-v1.0.bin")
V = "am_michael"
lines = {
 "v1": (1.0, "Eleven kilometers above your head, an airliner is cruising along at around nine hundred kilometers per hour."),
 "v2": (1.0, "Behind its engines, two long white lines appear. But look closely: they don't start right at the engine. There's a gap first."),
 "v3": (1.0, "On some days, these lines vanish within seconds. On others, they stay for hours, and slowly spread out across the sky."),
 "v4": (1.0, "And when the very same plane flies low on a warm day, it leaves no white line at all."),
 "v6": (1.0, "So, what are these white lines made of?"),
 "oA": (0.95, "A. Smoke from the burning fuel."),
 "oB": (0.95, "B. Fuel leaking from the wings."),
 "oC": (0.95, "C. Used air from the cabin."),
 "oD": (0.95, "D. Tiny ice crystals."),
 "v7": (1.05, "Comment your answer below! The solution comes tomorrow, so follow and don't miss it."),
}
d = {}
for key,(sp,t) in lines.items():
    s, sr = k.create(t, voice=V, speed=sp, lang="en-us")
    sf.write(f"{QDIR}/audio/{key}.wav", s, sr); d[key] = round(len(s)/sr, 2)
json.dump(d, open(f"{QDIR}/audio/durations.json","w"), indent=1); print(d)
