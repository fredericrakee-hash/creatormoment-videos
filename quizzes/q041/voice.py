import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import soundfile as sf, json
from kokoro_onnx import Kokoro
k = Kokoro("/home/claude/tts/kokoro-v1.0.int8.onnx", "/home/claude/tts/voices-v1.0.bin")
V = "am_michael"
lines = {
 "v1": (1.0, "More than three hundred kilometers per hour. A Formula One car flies down the straight, as the sun goes down."),
 "v2": (1.0, "Then, out of nowhere, a shower of bright sparks bursts out from underneath it, and sprays across the asphalt."),
 "v3": (1.0, "It happens most at top speed, right on the straights. And it's not a fault: almost every car on the grid does it."),
 "v4": (1.0, "In fact, if the part that makes these sparks wears down by more than one millimeter, the car gets disqualified."),
 "v6": (1.0, "So, where do these sparks come from?"),
 "oA": (0.95, "A. The brakes overheating."),
 "oB": (0.95, "B. Burning oil from the engine."),
 "oC": (0.95, "C. The exhaust spitting fire."),
 "oD": (0.95, "D. Metal blocks hitting the track."),
 "v7": (1.05, "Comment your answer below! The solution comes tomorrow, so follow and don't miss it."),
}
d = {}
for key,(sp,t) in lines.items():
    s, sr = k.create(t, voice=V, speed=sp, lang="en-us")
    sf.write(f"{QDIR}/audio/{key}.wav", s, sr); d[key] = round(len(s)/sr, 2)
json.dump(d, open(f"{QDIR}/audio/durations.json","w"), indent=1); print(d)
