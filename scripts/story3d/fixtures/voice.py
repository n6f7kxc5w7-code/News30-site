"""The stand-in voice for test renders: Kokoro (Apache 2.0), offline and free.

    python voice.py say   lines.json dir model.onnx voices.bin    one take per line
    python voice.py times lines.json dir                          when each word is said
"""
import json, os, re, sys, wave
import numpy as np
what, lines, out = sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3]
def write(f, x, rate):
    with wave.open(f, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
if what == "say":
    from kokoro_onnx import Kokoro
    k = Kokoro(sys.argv[4], sys.argv[5])
    for i, l in enumerate(lines): x, rate = k.create(l["say"], voice="am_michael", speed=l["speed"], lang="en-us"); write(os.path.join(out, "%d.wav" % i), x, rate)
else:
    from pocketsphinx import AudioFile, Decoder
    all_ = []
    for i, l in enumerate(lines):
        with wave.open(os.path.join(out, "%d-16k.wav" % i)) as w: pcm = w.readframes(w.getnframes())
        want = [q for q in (re.sub(r"[^a-z' ]", " ", l["say"].lower()).split()) if q]; got = []
        try:
            d = Decoder(samprate=16000, lm=None); d.set_align_text(" ".join(want)); d.start_utt(); d.process_raw(pcm, full_utt=True); d.end_utt()
            got = [dict(w=re.sub(r"\(\d+\)", "", s.word), a=s.start_frame / 100, z=(s.end_frame + 1) / 100) for s in d.seg() if not s.word.startswith(("<", "(", "["))]
        except Exception as e: print("line", i + 1, "not aligned:", e)
        all_.append(got)
    json.dump(all_, open(os.path.join(out, "times.json"), "w"))
