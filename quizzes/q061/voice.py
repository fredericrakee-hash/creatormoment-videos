import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import soundfile as sf, json
from kokoro_onnx import Kokoro
k = Kokoro("/home/claude/tts/kokoro-v1.0.int8.onnx", "/home/claude/tts/voices-v1.0.bin")
V = "am_michael"
lines = {
 "v1": (1.0, "A space capsule is coming home from the Moon. It slams into the atmosphere at almost forty thousand kilometers an hour."),
 "v2": (1.0, "The air in front of it is squeezed and heated, until the capsule is wrapped in fire, at up to two thousand seven hundred degrees Celsius."),
 "v3": (1.0, "And right then, mission control loses all contact with the crew. For about six minutes, there's only silence."),
 "v4": (1.0, "The radios on board work fine, and the astronauts are okay. Still, not one word gets through, until the fire fades."),
 "v6": (1.0, "So, why does the radio go silent?"),
 "oA": (0.95, "A. The crew switches the radio off."),
 "oB": (0.95, "B. The antennas burn away."),
 "oC": (0.95, "C. It's too far from Earth."),
 "oD": (0.95, "D. Charged gas blocks the signal."),
 "v7": (1.05, "Comment your answer below! The solution comes tomorrow, so follow and don't miss it."),
}
d = {}
for key,(sp,t) in lines.items():
    s, sr = k.create(t, voice=V, speed=sp, lang="en-us")
    sf.write(f"{QDIR}/audio/{key}.wav", s, sr); d[key] = round(len(s)/sr, 2)
json.dump(d, open(f"{QDIR}/audio/durations.json","w"), indent=1); print(d)
