#!/usr/bin/env -S uv run --script
# /// script
# dependencies = ["numpy"]
# ///
"""Anlatımı hedef süreye yaklaştırır: whisper kelime aralarındaki uzun duraklamaları kısaltır + hafif atempo.
Kullanım: duraklama_kisalt.py <girdi.wav> <zaman/anlatim.json> <çıktı.wav> [--esik 0.35] [--kalan 0.3] [--tempo 1.06]
Sonra zaman.sh'i yeniden çalıştır (kelime zamanları değişir). Tempo 1.08'i geçmesin (ses yapaylaşır)."""
import argparse, json, subprocess
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("wav"); ap.add_argument("zaman"); ap.add_argument("cikti")
ap.add_argument("--esik", type=float, default=0.35); ap.add_argument("--kalan", type=float, default=0.3)
ap.add_argument("--tempo", type=float, default=1.06); a = ap.parse_args()
W = json.load(open(a.zaman))["words"]; SR = 48000
x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", a.wav, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                                 capture_output=True, check=True).stdout, np.float32).reshape(-1, 2)
parca, cur, kazanc, h = [], 0.0, 0.0, a.kalan / 2
for p, q in zip(W, W[1:]):
    if q["start"] - p["end"] > a.esik:
        c0, c1 = p["end"] + h, q["start"] - h
        parca.append(x[int(cur * SR):int(c0 * SR)]); cur = c1; kazanc += c1 - c0
parca.append(x[int(cur * SR):])
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", f"atempo={a.tempo}",
                "-c:a", "pcm_s24le", a.cikti], input=np.concatenate(parca).tobytes(), check=True)
print(f"kısaltılan sessizlik {kazanc:.2f} sn, tempo {a.tempo}")
