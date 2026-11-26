#!/usr/bin/env python3
"""Çekim planını anlatımın kelime zamanlarına oturtur.

Girdi:  <iş>/montaj/cekim-plan.json   (cekimler.json gibi, ama bas/son yerine "soz": çekimin başladığı söz)
        <iş>/zaman/anlatim.json       (zaman.sh çıktısı; whisper kelimeleri)
Çıktı:  <iş>/montaj/cekimler.json     (bas/son dolu; ayar.sure = anlatım sonu + kuyruk)
        <iş>/montaj/ses/plan.json     (plan'daki "ses" bölümü; sfx "cekim"+"t" -> mutlak t)

"soz" metindeki sırayla aranır (aynı söz iki kez geçerse sıradaki eşleşme alınır). Eşleşme difflib ile
normalleştirilmiş kelimelerle yapılır; whisper'ın sayı/noktalama farkları tolere edilir.
Çekim, sözün ilk kelimesinden `on_pay` (varsayılan 0,08 sn) önce başlar; ilk çekim 0'dan başlar.
Kullanım: zamanla.py <iş klasörü> [--kuyruk 0.6]
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from pathlib import Path


def norm(w: str) -> str:
    return re.sub(r"[^a-z0-9]", "", w.lower())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("is_klasoru")
    ap.add_argument("--kuyruk", type=float, default=0.6, help="son kelimeden sonra video süresi payı")
    a = ap.parse_args()
    IS = Path(a.is_klasoru).expanduser().resolve()
    plan = json.loads((IS / "montaj" / "cekim-plan.json").read_text())
    W = json.loads((IS / "zaman" / "anlatim.json").read_text())["words"]
    wn = [norm(w["word"]) for w in W]
    on_pay = float(plan.get("on_pay", 0.08))

    imlec = 0
    cekimler = []
    for c in plan["cekimler"]:
        soz = [norm(x) for x in c["soz"].split() if norm(x)]
        pencere = wn[imlec:]
        sm = difflib.SequenceMatcher(None, pencere, soz, autojunk=False)
        m = sm.find_longest_match(0, len(pencere), 0, len(soz))
        if m.size == 0 or m.size < min(2, len(soz)):
            sys.exit(f"çekim {c['no']}: söz bulunamadı: {c['soz']!r} (imleç {imlec}: {' '.join(wn[imlec:imlec+8])})")
        i = imlec + m.a - m.b  # sözün ilk kelimesinin whisper indeksi
        i = max(i, imlec)
        t = 0.0 if not cekimler else max(W[i]["start"] - on_pay, 0.0)
        cekimler.append((c, t, i))
        imlec = i + 1
    sure = round(W[-1]["end"] + a.kuyruk, 2)
    cikti = []
    for k, (c, t, i) in enumerate(cekimler):
        son = cekimler[k + 1][1] if k + 1 < len(cekimler) else sure
        d = {kk: v for kk, v in c.items() if kk != "soz"}
        d = {"no": c["no"], "bas": round(t, 2), "son": round(son, 2), **{kk: v for kk, v in d.items() if kk != "no"}}
        d["not"] = (d.get("not", "") + f" | söz: {c['soz']}").strip(" |")
        cikti.append(d)
        uz = son - t
        isaret = "  <-- kısa" if uz < 1.2 else ("  <-- uzun" if uz > 6.5 else "")
        print(f"çekim {c['no']:2d} {t:6.2f}-{son:6.2f} ({uz:4.2f} sn) {c.get('tur','KAMERA'):7s} {c['soz'][:40]}{isaret}")
    ayar = dict(plan["ayar"])
    ayar["sure"] = sure
    (IS / "montaj" / "cekimler.json").write_text(
        json.dumps({"_aciklama": plan.get("_aciklama", ""), "ayar": ayar, "cekimler": cikti}, ensure_ascii=False, indent=1))
    print(f"-> {IS / 'montaj' / 'cekimler.json'} (süre {sure})")

    ses = plan.get("ses")
    if ses:
        bas = {c["no"]: t for c, t, _ in cekimler}
        sfx = []
        for e in ses.get("sfx", []):
            e = dict(e)
            if "cekim" in e:
                e["t"] = round(bas[e.pop("cekim")] + float(e.get("t", 0.0)), 2)
            sfx.append(e)
        muzik = dict(ses.get("muzik", {}))
        for f in muzik.get("fade", []):
            if f.get("t") == "son":
                f["t"] = round(sure - float(f.get("sure_sn", 2.0)), 2)
            elif "cekim" in f:
                f["t"] = round(bas[f.pop("cekim")] + float(f.get("t", 0.0)), 2)
        out = {"muzik": muzik, "sfx": sorted(sfx, key=lambda e: e["t"])} if muzik else {"sfx": sfx}
        p = IS / "montaj" / "ses" / "plan.json"
        p.write_text(json.dumps(out, ensure_ascii=False, indent=1))
        print(f"-> {p} ({len(sfx)} SFX)")


if __name__ == "__main__":
    main()
