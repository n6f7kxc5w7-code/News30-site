"""Word timestamps for the narration, with faster-whisper on the CPU.

    python words.py narration.mp3 words.json

Writes [{w, a, z, p}]: the word as heard, start, end, probability.
"""
import json, sys
from faster_whisper import WhisperModel

model = WhisperModel("small.en", device="cpu", compute_type="int8")
segments, _ = model.transcribe(sys.argv[1], word_timestamps=True, beam_size=5, condition_on_previous_text=False, vad_filter=False)
words = [dict(w=w.word.strip(), a=round(w.start, 3), z=round(w.end, 3), p=round(w.probability, 3)) for s in segments for w in s.words]
json.dump(words, open(sys.argv[2], "w")); print("[story3d] whisper heard", len(words), "words")
