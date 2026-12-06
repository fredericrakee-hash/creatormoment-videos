import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import soundfile as sf, json
from kokoro_onnx import Kokoro
k = Kokoro("/home/claude/tts/kokoro-v1.0.int8.onnx", "/home/claude/tts/voices-v1.0.bin")
V = "am_michael"
lines = {
 "v1": (1.0, "A high-speed train races through the hills of Italy at over two hundred kilometers per hour. Ahead of it, the track swings into a long bend."),
 "v2": (1.0, "Then something strange happens. Every single carriage leans over to the inside, by up to eight degrees, like a motorbike rider."),
 "v3": (1.0, "And it's not the track doing this. Computers spot the bend, and hydraulic pistons push each carriage over."),
 "v4": (1.0, "This train was born in Italy. Its name, Pendolino, means little pendulum."),
 "v6": (1.0, "So, why does this train lean into the bend?"),
 "oA": (0.95, "A. To stop it from tipping over."),
 "oB": (0.95, "B. To help it brake."),
 "oC": (0.95, "C. To save electricity."),
 "oD": (0.95, "D. So it can take curves faster."),
 "v7": (1.05, "Comment your answer below! The solution comes tomorrow, so follow and don't miss it."),
}
d = {}
for key,(sp,t) in lines.items():
    s, sr = k.create(t, voice=V, speed=sp, lang="en-us")
    sf.write(f"{QDIR}/audio/{key}.wav", s, sr); d[key] = round(len(s)/sr, 2)
json.dump(d, open(f"{QDIR}/audio/durations.json","w"), indent=1); print(d)
