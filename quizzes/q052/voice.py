import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import soundfile as sf, json
from kokoro_onnx import Kokoro
k = Kokoro("/home/claude/tts/kokoro-v1.0.int8.onnx", "/home/claude/tts/voices-v1.0.bin")
V = "am_michael"
lines = {
 "v1": (1.0, "A big truck rolls down a country road at sunset. Count the wheels on its trailer: three axles."),
 "v2": (1.0, "But look closely at the first set. These wheels aren't touching the road at all. They hang in the air, just above the asphalt, and while all the others spin, they stand perfectly still."),
 "v3": (1.0, "Above them, big rubber air bags hold them up. Then, at the flip of a switch in the cab, air shifts between the bags, and the wheels drop back down onto the road."),
 "v4": (1.0, "Trucks all over the world drive around like this every single day."),
 "v6": (1.0, "So, why do these wheels hang in the air?"),
 "oA": (0.95, "A. They're spare wheels for a flat."),
 "oB": (0.95, "B. They're only needed with a heavy load."),
 "oC": (0.95, "C. They're extra brakes for steep hills."),
 "oD": (0.95, "D. For more grip on snow and ice."),
 "v7": (1.05, "Comment your answer below! The solution comes tomorrow, so follow and don't miss it."),
}
d = {}
for key,(sp,t) in lines.items():
    s, sr = k.create(t, voice=V, speed=sp, lang="en-us")
    sf.write(f"{QDIR}/audio/{key}.wav", s, sr); d[key] = round(len(s)/sr, 2)
json.dump(d, open(f"{QDIR}/audio/durations.json","w"), indent=1); print(d)
