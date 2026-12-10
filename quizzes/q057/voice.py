import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import soundfile as sf, json
from kokoro_onnx import Kokoro
k = Kokoro("/home/claude/tts/kokoro-v1.0.int8.onnx", "/home/claude/tts/voices-v1.0.bin")
V = "am_michael"
lines = {
 "v1": (1.0, "Florida, at dawn. A rocket stands on the launch pad, fully fueled. The countdown is in its final seconds."),
 "v2": (1.0, "Three seconds before liftoff, all nine engines roar to life. Fire and steam blast out from under it. But the rocket doesn't move."),
 "v3": (1.0, "Giant steel clamps at its base hold it tight, while the engines push with more than a million pounds of thrust."),
 "v4": (1.0, "Only then do the clamps swing open, and the rocket climbs into the sky. But sometimes, they never open at all, and the rocket stays right where it is."),
 "v6": (1.0, "So, why is the rocket held down after its engines light?"),
 "oA": (0.95, "A. So the wind can't tip it over."),
 "oB": (0.95, "B. To burn off some extra weight."),
 "oC": (0.95, "C. To let the tower swing away."),
 "oD": (0.95, "D. To make sure everything works."),
 "v7": (1.05, "Comment your answer below! The solution comes tomorrow, so follow and don't miss it."),
}
d = {}
for key,(sp,t) in lines.items():
    s, sr = k.create(t, voice=V, speed=sp, lang="en-us")
    sf.write(f"{QDIR}/audio/{key}.wav", s, sr); d[key] = round(len(s)/sr, 2)
json.dump(d, open(f"{QDIR}/audio/durations.json","w"), indent=1); print(d)
