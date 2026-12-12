import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import soundfile as sf, json
from kokoro_onnx import Kokoro
k = Kokoro("/home/claude/tts/kokoro-v1.0.int8.onnx", "/home/claude/tts/voices-v1.0.bin")
V = "am_michael"
lines = {
 "v1": (1.0, "Golden hour over the desert. Two F-22 Raptors fly side by side, among the most advanced fighter jets ever built."),
 "v2": (1.0, "But look at the glass bubble over the pilot. It is not clear, like a car window. It shines gold, almost like a mirror."),
 "v3": (1.0, "That color comes from a layer of metal so thin, the pilot can still see right through it. Many F-16s got a similar coating, in a program called Have Glass."),
 "v4": (1.0, "It is not decoration, and it is not about looking cool. This thin golden film has a very serious job."),
 "v6": (1.0, "So, why is this canopy gold?"),
 "oA": (0.95, "A. To stop radar waves."),
 "oB": (0.95, "B. So wingmen can spot each other."),
 "oC": (0.95, "C. It shows the pilot's rank."),
 "oD": (0.95, "D. It makes the glass stronger."),
 "v7": (1.05, "Comment your answer below! The solution comes tomorrow, so follow and don't miss it."),
}
d = {}
for key,(sp,t) in lines.items():
    s, sr = k.create(t, voice=V, speed=sp, lang="en-us")
    sf.write(f"{QDIR}/audio/{key}.wav", s, sr); d[key] = round(len(s)/sr, 2)
json.dump(d, open(f"{QDIR}/audio/durations.json","w"), indent=1); print(d)
