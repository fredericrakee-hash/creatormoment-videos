import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import soundfile as sf, json
from kokoro_onnx import Kokoro
k = Kokoro("/home/claude/tts/kokoro-v1.0.int8.onnx", "/home/claude/tts/voices-v1.0.bin")
V = "am_michael"
lines = {
 "v1": (1.0, "A giant ferry arrives in port. It's about two hundred meters long, and there's no tugboat anywhere."),
 "v2": (1.0, "Then something strange happens. The front of the ship starts sliding sideways, straight toward the quay, while the ship barely moves forward."),
 "v3": (1.0, "Look at the water right next to the front. It's churning like crazy, but nothing is pulling on the ship, and no rope is attached."),
 "v4": (1.0, "Big ferries and cruise ships do this every day. They can turn almost on the spot, and park at the dock all by themselves."),
 "v6": (1.0, "So, what pushes the ship sideways?"),
 "oA": (0.95, "A. The rudder, turned all the way."),
 "oB": (0.95, "B. A propeller in a sideways tunnel."),
 "oC": (0.95, "C. Water pumped out of its tanks."),
 "oD": (0.95, "D. Magnets in the quay wall."),
 "v7": (1.05, "Comment your answer below! The solution comes tomorrow, so follow and don't miss it."),
}
d = {}
for key,(sp,t) in lines.items():
    s, sr = k.create(t, voice=V, speed=sp, lang="en-us")
    sf.write(f"{QDIR}/audio/{key}.wav", s, sr); d[key] = round(len(s)/sr, 2)
json.dump(d, open(f"{QDIR}/audio/durations.json","w"), indent=1); print(d)
