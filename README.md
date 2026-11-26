# Hikâye Shorts — Claude ile yüzsüz animasyon Short'u

Gerçek bir tarih/mühendislik hikâyesinden ~60 saniyelik, İngilizce anlatımlı, dikey animasyonlu bir Short üreten **Claude Code skill'i**. Konuyu sen verirsin; Claude kaynakları doğrular, metni yazar, anlatımı seslendirir, karakter sayfasını ve kareleri çizdirir, seçili anları hareketlendirir, altyazılı ve müzikli montajı yapar, karelere kendisi bakıp kusurları düzeltir ve sana bir inceleme paketi bırakır. **Hiçbir şeyi yüklemez.**

Görüntü, video ve ses üretimi [Higgsfield MCP](https://mcp.higgsfield.ai/mcp) üzerinden yapılır; montaj yerelde, bu depodaki `scripts/kur.py` ile.

## Akış

| # | Adım | Kredi (Higgsfield) |
|---|---|---|
| 0 | İş klasörü, bakiye, **kredi sınırı onayı** (onaysız ücretli çağrı yok) | 0 |
| 1–2 | Konu + kaynak tablosu, 213–235 kelimelik İngilizce metin | 0 |
| 3 | ElevenLabs anlatım + kelime zamanları (yerel faster-whisper) | ~3–8 |
| 4–6 | Karakter sayfası, stil karesi, ~20 sabit kare | ~15–20 |
| 7 | 6–8 hareket klibi (yalnız fiziksel olay anları) | ~55–65 |
| 8 | Müzik + efekt planı (Epidemic Sound MCP, isteğe bağlı) | 0 |
| 9–10 | Montaj (kod kamera, geçişler, altyazı, miks −14 LUFS) + kare kontrolü | 0 |
| 11 | İnceleme paketi: video, kontrol ızgarası, başlık/açıklama önerisi, kredi özeti | 0 |

Ölçülen örnek (26 Kasım 2026): bir dakikalık short düzeltmeler dahil **88,55 kredi**, yarım saatten kısa sürdü. Maliyetin ~%85'i hareket klipleri; kredi daralırsa onları azalt. Fiyatlar değişiyor, skill her üretimden önce tahmin alır ve `KREDI.md` defterine yazar.

## Gerekenler

- [Claude Code](https://claude.com/claude-code) (terminal ya da masaüstü uygulamasının Code sekmesi)
- Higgsfield hesabı ve MCP bağlantısı:
  ```bash
  claude mcp add --transport http higgsfield https://mcp.higgsfield.ai/mcp
  ```
  (ya da Claude ayarlarında Connectors → custom connector → `https://mcp.higgsfield.ai/mcp`)
- `ffmpeg` ve [`uv`](https://docs.astral.sh/uv/) (Python bağımlılıklarını ilk çalıştırmada kendisi kurar)
- İsteğe bağlı: Epidemic Sound MCP (lisanslı müzik/efekt), NVIDIA GPU (whisper'ı hızlandırır; yoksa CPU)

## Kurulum

```bash
git clone https://github.com/fornhere/hikaye-shorts ~/.claude/skills/hikaye-shorts
```

Sonra Claude Code'da: **"hikâye shorts üret: <konu>"** ya da yalnız "hikâye shorts üret" (konu önerir). İş klasörleri varsayılan olarak `~/hikaye-shorts/isler/` altına açılır (`HIKAYE_SHORTS_KOK` ile değiştirilebilir).

## Kurallar (skill'in içinde)

- **Kredi senin paran:** iş başında sınır onayı, her ücretli çağrıdan önce tahmin, sınırı aşan her şey için soru.
- **Özgün içerik:** üçüncü taraf marka/logo/karakter, oyun ya da film görüntüsü yok; başka kanalın adı, sloganı, imzası kopyalanmaz.
- **Olgu:** her iddia kaynaklı; tartışmalı ayrıntı söylenmez ya da işaretlenir.
- **Yükleme yok:** paket sende kalır; izleyip kendin yüklersin. YouTube'da yapay zekâ ile üretilmiş içerik beyanını işaretlemeyi unutma.

Claude videoyu izleyemez ve sesi duyamaz; kontrolü kareler ve ölçümle yapar ve raporda bunu söyler. Son karar senin.

## Dosyalar

```
SKILL.md                 skill'in kendisi (akış, kurallar)
references/              metin kalıbı, görsel istemleri, montaj, kontrol listesi, kredi defteri
scripts/kur.py           montaj motoru: cekimler.json -> 1080x1920 30 fps video
scripts/zamanla.py       çekim planını anlatımın kelime zamanlarına oturtur
scripts/zaman.sh         kelime zamanları (scripts/kelime_zaman.py, faster-whisper)
scripts/is-ac.sh         yeni iş klasörü iskeleti
assets/                  altyazı fontu (Baloo 2, OFL) ve çekim tablosu şablonu
```

## Lisans

Kod ve metinler MIT ([LICENSE](LICENSE)). `assets/Baloo2.ttf`: SIL Open Font License 1.1 ([assets/OFL.txt](assets/OFL.txt)).

---

## English

A **Claude Code skill** that turns a real history/engineering story into a ~60-second vertical animated Short with English narration: sourced script, ElevenLabs voice, character sheet and frames, a few AI motion clips, captioned and scored edit, frame-by-frame check, and a review package. Generation runs through the Higgsfield MCP; the edit runs locally (`scripts/kur.py`). It asks you to approve a credit limit before any paid call and **never uploads**.

Install: `git clone https://github.com/fornhere/hikaye-shorts ~/.claude/skills/hikaye-shorts`, connect the Higgsfield MCP (`claude mcp add --transport http higgsfield https://mcp.higgsfield.ai/mcp`), have `ffmpeg` and `uv` installed, then ask Claude Code to "make a story Short about <topic>". The skill's instructions are in Turkish; Claude follows them in any language.
