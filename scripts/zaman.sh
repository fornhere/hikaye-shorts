#!/usr/bin/env bash
# Anlatımın kelime zamanları: <iş>/anlatim.wav -> <iş>/zaman/anlatim.json
# Yerel faster-whisper (scripts/kelime_zaman.py; varsayılan CPU, --cuda ile NVIDIA GPU).
# Kullanım: zaman.sh <iş klasörü> [--terimler "Otis, Crystal Palace"] [--cuda] [--model large-v3]
set -euo pipefail
IS="$(cd "${1:?iş klasörü ver}" && pwd)"; shift
WAV="$IS/anlatim.wav"
[ -f "$WAV" ] || { echo "anlatım yok: $WAV" >&2; exit 1; }
SK="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
uv run --script "$SK/scripts/kelime_zaman.py" "$WAV" "$IS/zaman/anlatim.json" --dil en "$@"
python3 - "$IS/zaman/anlatim.json" <<'PY'
import json, sys, pathlib
d = json.loads(pathlib.Path(sys.argv[1]).read_text())
w = d.get("words", [])
sure = d.get("duration") or (w[-1]["end"] if w else 0)
print(f"kelime {len(w)} · süre {sure:.2f} sn · {len(w)/max(sure,1e-6):.2f} kelime/sn "
      f"(hedef 213–235 kelime, 59–67 sn, 3,3–3,8 k/sn)")
bos = [(a["end"], b["start"]) for a, b in zip(w, w[1:]) if b["start"] - a["end"] > 0.5]
for a, b in bos:
    print(f"  duraklama {a:.2f}-{b:.2f} ({b-a:.2f} sn)")
PY
