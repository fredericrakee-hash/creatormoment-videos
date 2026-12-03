import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import soundfile as sf, json
from kokoro_onnx import Kokoro
k = Kokoro("/home/claude/tts/kokoro-v1.0.int8.onnx", "/home/claude/tts/voices-v1.0.bin")
V = "am_michael"
lines = {
 "v1": (1.0, "The middle of the ocean. A fighter jet rolls forward and locks onto the catapult of an aircraft carrier."),
 "v2": (1.0, "The moment its tail rolls past, a huge steel panel tilts up out of the flat deck, right behind it."),
 "v3": (1.0, "Then the pilot goes to full power, and the jet is flung off the bow, from zero to over two hundred fifty kilometers per hour in about two seconds."),
 "v4": (1.0, "Seconds later, the panel sinks back down, flat into the deck. And inside it, seawater is pumped through pipes, the whole time."),
 "v6": (1.0, "So, what is this panel for?"),
 "oA": (0.95, "A. It helps push the jet off."),
 "oB": (0.95, "B. It deflects the scorching blast."),
 "oC": (0.95, "C. It stops jets from rolling back."),
 "oD": (0.95, "D. It hides the jet from radar."),
 "v7": (1.05, "Comment your answer below! The solution comes tomorrow, so follow and don't miss it."),
}
d = {}
for key,(sp,t) in lines.items():
    s, sr = k.create(t, voice=V, speed=sp, lang="en-us")
    sf.write(f"{QDIR}/audio/{key}.wav", s, sr); d[key] = round(len(s)/sr, 2)
json.dump(d, open(f"{QDIR}/audio/durations.json","w"), indent=1); print(d)
