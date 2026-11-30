import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import soundfile as sf, json
from kokoro_onnx import Kokoro
k = Kokoro("/home/claude/tts/kokoro-v1.0.int8.onnx", "/home/claude/tts/voices-v1.0.bin")
V = "am_michael"
lines = {
 "v1": (1.0, "This is NASA's giant Moon rocket, waiting on the launch pad in Florida. It stands nearly a hundred meters tall."),
 "v2": (1.0, "Now look at the very top. Above the capsule where the astronauts sit, there's a strange, pointed tower, about thirteen meters tall."),
 "v3": (1.0, "Hidden inside it is a rocket motor with four hundred thousand pounds of thrust. But on a normal launch, that motor never fires."),
 "v4": (1.0, "Once the rocket is high enough, the whole tower is simply thrown away. And still, NASA would never launch astronauts without it."),
 "v6": (1.0, "So, what is this tower for?"),
 "oA": (0.95, "A. To pull the crew to safety."),
 "oB": (0.95, "B. To steer the rocket."),
 "oC": (0.95, "C. To protect it from lightning."),
 "oD": (0.95, "D. An antenna for the Moon."),
 "v7": (1.05, "Comment your answer below! The solution comes tomorrow, so follow and don't miss it."),
}
d = {}
for key,(sp,t) in lines.items():
    s, sr = k.create(t, voice=V, speed=sp, lang="en-us")
    sf.write(f"{QDIR}/audio/{key}.wav", s, sr); d[key] = round(len(s)/sr, 2)
json.dump(d, open(f"{QDIR}/audio/durations.json","w"), indent=1); print(d)
