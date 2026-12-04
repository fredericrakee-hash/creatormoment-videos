import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import soundfile as sf, json
from kokoro_onnx import Kokoro
k = Kokoro("/home/claude/tts/kokoro-v1.0.int8.onnx", "/home/claude/tts/voices-v1.0.bin")
V = "am_michael"
lines = {
 "v1": (1.0, "Florida. The Space Shuttle waits on the pad, strapped to a giant orange tank, almost forty-seven meters tall."),
 "v2": (1.0, "It holds over two million liters of super-cold liquid hydrogen and oxygen. The engines drain it in about eight and a half minutes."),
 "v3": (1.0, "Then the tank is dropped, and breaks up over the ocean. The only big part of the shuttle that never flew twice."),
 "v4": (1.0, "But here's the strange part: on the first two flights, this tank was white. After that, it stayed orange, and every launch got about two hundred seventy kilograms lighter."),
 "v6": (1.0, "So, why is this giant tank orange?"),
 "oA": (0.95, "A. It's simply not painted."),
 "oB": (0.95, "B. So cameras can track it."),
 "oC": (0.95, "C. Orange keeps the fuel cold."),
 "oD": (0.95, "D. To warn ships where it falls."),
 "v7": (1.05, "Comment your answer below! The solution comes tomorrow, so follow and don't miss it."),
}
d = {}
for key,(sp,t) in lines.items():
    s, sr = k.create(t, voice=V, speed=sp, lang="en-us")
    sf.write(f"{QDIR}/audio/{key}.wav", s, sr); d[key] = round(len(s)/sr, 2)
json.dump(d, open(f"{QDIR}/audio/durations.json","w"), indent=1); print(d)
