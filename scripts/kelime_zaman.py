#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["faster-whisper", "numpy"]
# ///
"""Anlatım WAV'ından kelime zamanları: faster-whisper -> {"duration", "words": [{"word","start","end"}]}.

Kullanım: kelime_zaman.py <anlatim.wav> <çıktı.json> [--dil en] [--model large-v3] [--cuda] [--terimler "Otis, Crystal Palace"]
Varsayılan CPU (int8); --cuda NVIDIA GPU ister (CUDA 12 + cuDNN 9 kütüphaneleri kurulu olmalı).
"""
import argparse
import json
import subprocess
from pathlib import Path

import numpy as np

from faster_whisper import WhisperModel

ap = argparse.ArgumentParser()
ap.add_argument("wav")
ap.add_argument("cikti")
ap.add_argument("--dil", default="en")
ap.add_argument("--model", default="large-v3")
ap.add_argument("--cuda", action="store_true")
ap.add_argument("--terimler", default="", help="özel adlar (whisper'a ipucu)")
a = ap.parse_args()

model = WhisperModel(a.model, device="cuda" if a.cuda else "cpu", compute_type="float16" if a.cuda else "int8")
# ses ffmpeg ile çözülür (PyAV sürüm uyumsuzluklarından bağımsız)
ses = np.frombuffer(subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", a.wav, "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                                 capture_output=True, check=True).stdout, np.float32)
parcalar, bilgi = model.transcribe(ses, language=a.dil, word_timestamps=True,
                                   initial_prompt=a.terimler or None, condition_on_previous_text=False)
kelimeler = [{"word": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)}
             for p in parcalar for w in (p.words or []) if w.word.strip()]
cikti = Path(a.cikti)
cikti.parent.mkdir(parents=True, exist_ok=True)
cikti.write_text(json.dumps({"duration": round(bilgi.duration, 3), "words": kelimeler}, ensure_ascii=False, indent=1))
print(f"{len(kelimeler)} kelime -> {cikti}")
