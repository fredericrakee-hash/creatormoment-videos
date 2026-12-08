import os as _os; QDIR = _os.environ.get("QDIR", _os.path.dirname(_os.path.abspath(__file__)))
import soundfile as sf, json
from kokoro_onnx import Kokoro
k = Kokoro("/home/claude/tts/kokoro-v1.0.int8.onnx", "/home/claude/tts/voices-v1.0.bin")
V = "am_michael"
lines = {
 "v1": (1.0, "The Atlantic, 1918. A cargo ship steams through the waves. And below the surface, a German U-boat is watching it through a periscope."),
 "v2": (1.0, "But look at this ship. Its whole hull is covered in wild black, white and blue stripes. And no two ships were painted alike."),
 "v3": (1.0, "A British painter came up with the idea in 1917. By the end of the war, more than four thousand British ships looked like this."),
 "v4": (1.0, "And yet, this paint doesn't hide the ship at all."),
 "v6": (1.0, "So, why were ships painted like this?"),
 "oA": (0.95, "A. To confuse the enemy's aim."),
 "oB": (0.95, "B. To scare enemy sailors."),
 "oC": (0.95, "C. To cover up rust and dirt."),
 "oD": (0.95, "D. So their own planes could spot them."),
 "v7": (1.05, "Comment your answer below! The solution comes tomorrow, so follow and don't miss it."),
}
d = {}
for key,(sp,t) in lines.items():
    s, sr = k.create(t, voice=V, speed=sp, lang="en-us")
    sf.write(f"{QDIR}/audio/{key}.wav", s, sr); d[key] = round(len(s)/sr, 2)
json.dump(d, open(f"{QDIR}/audio/durations.json","w"), indent=1); print(d)
