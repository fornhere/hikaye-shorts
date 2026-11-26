#!/usr/bin/env bash
# Yeni hikâye Shorts iş klasörü: <kök>/<NN-kisa-ad>/
# Kullanım: is-ac.sh <NN-kisa-ad> [kök]   (kök: \$HIKAYE_SHORTS_KOK ya da ~/hikaye-shorts/isler)
set -euo pipefail
AD="${1:?iş adı ver, ör. 02-ice-ship}"
KOK="${2:-${HIKAYE_SHORTS_KOK:-$HOME/hikaye-shorts/isler}}"
IS="$KOK/$AD"
SK="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
[ -e "$IS" ] && { echo "zaten var: $IS (üzerine yazılmaz)" >&2; exit 1; }
mkdir -p "$IS"/{kare,hareket,zaman,montaj/ses/sfx,paket}
TARIH="$(date '+%Y-%m-%d %H:%M')"
cat > "$IS/KREDI.md" <<MD
# Kredi defteri · $AD

Başlangıç bakiyesi: ? ($TARIH) — \`balance\` ile doldur
Onay: (kullanıcının birebir sözü) — sınır ? kredi

| Saat | Adım | İş | Model | Kredi (tahmin) | Job id | Not |
|---|---|---|---|---|---|---|

Toplam tahmin: · Bitiş bakiyesi: · Gerçek harcama:
MD
cat > "$IS/METIN.md" <<MD
# $AD · <Başlık (4–7 kelime)>

Konu (tek cümle):
Ses: elevenlabs_v4_turbo · <ses adı ve id>
Hedef: 59–67 sn, 213–235 kelime, 3,3–3,8 kelime/sn (references/kalip.md)

## Anlatım (İngilizce)


## İddia → kaynak
| İddia | Kaynak | Not (tartışmalı mı, nasıl söylendi) |
|---|---|---|

## Başlık önerileri
1.
2.
3.
MD
cat > "$IS/CEKIM.md" <<MD
# $AD çekim listesi (anlatım: anlatim.wav, ? sn; zamanlar zaman/anlatim.json)

Tür: HAREKET = gemini_omni_flash_1_2 reference-to-video (refs: bu çekimin karesi + karakter sayfası); KAMERA = sabit kare + kod kamera.

| # | Zaman | Kare | Tür | Görüntü |
|---|---|---|---|---|

HAREKET: ? çekim — kredi tahmini:
MD
cp "$SK/assets/cekimler-sablon.json" "$IS/montaj/cekimler.json"
sed -i "s/__AD__/$AD/g" "$IS/montaj/cekimler.json"
: > "$IS/kare-isler.txt"; : > "$IS/hareket-isler.txt"
echo "$IS"
