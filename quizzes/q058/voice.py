import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import soundfile as sf, json
from kokoro_onnx import Kokoro
k = Kokoro("/home/claude/tts/kokoro-v1.0.int8.onnx", "/home/claude/tts/voices-v1.0.bin")
V = "am_michael"
lines = {
 "v1": (1.0, "The open ocean at sunset. An oil tanker, about 240 meters long, ploughs through the waves."),
 "v2": (1.0, "But on its deck stand two giant white towers, each 30 meters tall and 5 meters wide. And they are spinning, round and round."),
 "v3": (1.0, "It takes just a little electricity to keep them turning. And on windy days, the ship burns noticeably less fuel."),
 "v4": (1.0, "The idea is a hundred years old: back in 1926, a German ship with two such towers crossed the Atlantic."),
 "v6": (1.0, "So, what are these spinning towers for?"),
 "oA": (0.95, "A. They work like sails."),
 "oB": (0.95, "B. They clean the exhaust smoke."),
 "oC": (0.95, "C. They stop the ship from rolling."),
 "oD": (0.95, "D. They make power for the ship."),
 "v7": (1.05, "Comment your answer below! The solution comes tomorrow, so follow and don't miss it."),
}
d = {}
for key,(sp,t) in lines.items():
    s, sr = k.create(t, voice=V, speed=sp, lang="en-us")
    sf.write(f"{QDIR}/audio/{key}.wav", s, sr); d[key] = round(len(s)/sr, 2)
json.dump(d, open(f"{QDIR}/audio/durations.json","w"), indent=1); print(d)
