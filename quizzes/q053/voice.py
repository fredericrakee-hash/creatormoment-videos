import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import soundfile as sf, json
from kokoro_onnx import Kokoro
k = Kokoro("/home/claude/tts/kokoro-v1.0.int8.onnx", "/home/claude/tts/voices-v1.0.bin")
V = "am_michael"
lines = {
 "v1": (1.0, "An industrial plant at sunset. Between the halls and tanks stands a tall, thin chimney made of steel, about as high as a twenty-story building."),
 "v2": (1.0, "But look at the top of it. Three metal fins wind around the chimney, like the thread of a giant screw. They cover only the upper third. Further down, the steel is perfectly smooth."),
 "v3": (1.0, "This shape was invented in Britain in the 1950s. Today you can find it on steel chimneys all over the world."),
 "v4": (1.0, "And yet the huge concrete chimney right next to it doesn't need any fins at all."),
 "v6": (1.0, "So, what are these spiral fins for?"),
 "oA": (0.95, "A. A ladder for repair crews."),
 "oB": (0.95, "B. They cool down the hot smoke."),
 "oC": (0.95, "C. They make the smoke rise higher."),
 "oD": (0.95, "D. They stop it from swaying."),
 "v7": (1.05, "Comment your answer below! The solution comes tomorrow, so follow and don't miss it."),
}
d = {}
for key,(sp,t) in lines.items():
    s, sr = k.create(t, voice=V, speed=sp, lang="en-us")
    sf.write(f"{QDIR}/audio/{key}.wav", s, sr); d[key] = round(len(s)/sr, 2)
json.dump(d, open(f"{QDIR}/audio/durations.json","w"), indent=1); print(d)
