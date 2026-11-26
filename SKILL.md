---
name: hikaye-shorts
description: Gerçek bir olgu/tarih/mühendislik hikâyesinden ~60 sn'lik, İngilizce anlatımlı, düz 2B kalın konturlu karakterlerin 3B ortamda oynadığı dikey animasyonlu Shorts üretir (Claude + Higgsfield MCP + yerel kur.py montajı); konu ve kaynak → metin → ElevenLabs anlatım → karakter sayfası → sabit kareler → seçili AI hareket klipleri → altyazılı/müzikli montaj → kare kontrolü → inceleme paketi. "hikâye shorts üret", "animasyonlu anlatım short'u", "yüzsüz kanal için hikâye videosu", "Higgsfield ile animasyonlu Short", "gerçek olaydan animasyonlu kısa video" dendiğinde ya da yüzsüz/faceless hikâye Shorts'u istendiğinde kullan. Higgsfield kredisi harcar: her üretimden önce tahmin + KREDI.md defteri + kullanıcının onayladığı sınır.
---

# Hikâye Shorts

Bu skill, Claude + Higgsfield MCP ile elle yürütülen iki Short'tan çıkarıldı:
S01 "The Elevator Test That Cut Its Own Rope" (20 Kasım 2026, ~72 kredi) ve 01-red-flag
(26 Kasım 2026, 88,55 kredi). Skill o hattı konudan bağımsız yapar.

## Değişmez kurallar

**Kredi (kullanıcının parası):**
1. İşe başlarken `balance` ile bakiyeyi al, iş klasöründeki `KREDI.md`'ye yaz.
2. Kullanıcıdan bu Short için **kredi sınırı** onayı al (tahmini dökümüyle; tipik 75–95). Onay sözünü
   KREDI.md'ye birebir yaz. Onay yoksa ücretli hiçbir çağrı yapılmaz; ücretsiz adımlar (metin, kaynak,
   montaj, kontrol) sürer.
3. Her ücretli çağrıdan (generate_image/_batch, generate_video/_batch, generate_audio) önce aynı
   parametrelerle `estimate_image_cost` / `estimate_video_cost` / `estimate_audio_cost` çağır.
   Tahmini KREDI.md'ye satır olarak yaz, sonra üret, job id'yi aynı satıra ekle.
4. Harcanan + bu çağrının tahmini sınırı aşacaksa durup kullanıcıya sor (ne için, kaç kredi, neden).
   Yeniden üretimler de sınıra dahildir. Bitişte `balance` ile gerçek harcamayı yaz.
5. `use_unlim` sorusu gelirse (unlim_choice) kullanıcıya sor; kendin seçme.
Defter biçimi ve maliyet tablosu: `references/kredi.md`.

**Fikri mülkiyet:**
- Üçüncü taraf marka, logo, ürün ambalajı, ünlü karakter, oyun görüntüsü/arayüzü (HUD, harita, yıldız),
  film/dizi karesi yok. Başka kanalın adı, videosu, klibi, sloganı yok — metinde, ekranda, başlıkta,
  açıklamada. Referans kanal yalnız iç araştırma notudur; adı hiçbir çıktıya girmez.
- Karakterler ve yerler özgün. Gerçek kişi (ör. Otis) olgunun öznesiyse adıyla anlatılabilir ama
  özgün karikatürle çizilir; gerçek şirketin bugünkü logosu/markası gösterilmez.
- Bu türün popüler kanallarının imzası kopyalanmaz: bembeyaz tam yuvarlak kafa + kapsül
  gövde + tek çizgi çöp uzuv silüeti, her videoda sabit "You see," bağlacı, aynı klon erkek ses,
  şezlong/kurbağa/neon tabela şakaları. Bizim görünüş: düz 2B, kalın siyah konturlu, kendi anatomisi
  olan karakterler (ten rengi yüz, gerçek kol-bacak) 3B hacimli ortamda.
- Görsel prompt'larda marka/sanatçı/stüdyo/oyun adı kullanma; stili sıfatlarla tarif et.
- Müzik ve SFX yalnız lisanslı kaynaktan (Epidemic Sound MCP; kanal hesabı Epidemic'e bağlı olmalı).

**Olgu:** Her iddia en az bir güvenilir kaynağa dayanır (iki tercih edilir); METIN.md'de
iddia → kaynak tablosu olur. Kaynaklar arasında tartışmalı ayrıntı (sayı, tarih, söz, araç) söylenmez;
hikâye için vazgeçilmezse "reportedly / legend says" ile işaretlenir ve tabloda gerekçesi yazılır.
Anlatım kolaylığı için olgu bükülmez (S01: "within a few years" yanlış olurdu → "over the next decades").

**Yükleme yok.** Skill inceleme paketiyle biter; yayın kullanıcının elle yaptığı iştir.

## Akış

İş klasörü: `$HIKAYE_SHORTS_KOK/<NN-kisa-ad>/` (varsayılan `~/hikaye-shorts/isler/`) — `scripts/is-ac.sh <NN-kisa-ad>` iskeleti kurar
(KREDI.md, METIN.md, CEKIM.md şablonları, `kare/ hareket/ zaman/ montaj/ses/sfx paket/`).
Komutlarda `$SK=~/.claude/skills/hikaye-shorts`.

| # | Adım | Çıktı | Kredi |
|---|---|---|---|
| 0 | İş aç, bakiye al, **sınır onayı** iste | `KREDI.md` | 0 |
| 1 | Konu + olgu dayanağı | `METIN.md` (konu, kaynak tablosu) | 0 |
| 2 | İngilizce metin (kalıp) | `METIN.md` anlatım bölümü | 0 |
| 3 | ElevenLabs anlatım + kelime zamanları | `anlatim.wav`, `zaman/anlatim.json` | ~2–4 |
| 4 | Karakter sayfası + stil karesi | `karakter-sayfasi.png`, `stil-karesi.png` | ~0,5 |
| 5 | Çekim listesi (söz–görüntü) | `CEKIM.md` | 0 |
| 6 | Sabit kareler | `kare/NN.png`, `kare-isler.txt` | ~4–5 |
| 7 | Seçili HAREKET klipleri | `hareket/NN.mp4`, `hareket-isler.txt` | ~55–65 |
| 8 | Müzik + SFX planı | `montaj/ses/` + `plan.json` | 0 (Epidemic) |
| 9 | Montaj | `montaj/cekimler.json` → `<ad>.mp4` | 0 |
| 10 | Kare kontrolü, gerekirse düzeltme | `montaj/kontrol/sayfa.jpg`, notlar | yeniden üretim payı |
| 11 | Paket | `paket/` | 0 |

### 1 · Konu ve olgu
Konu verilmediyse 2–3 aday öner, kullanıcı seçsin. İyi konu: gerçek dünya
ilkesi + somut nesne + ölüm/yıkım/para/hile riski + alay eden/yanılan karşıt figürler + sözsüz de
gösterilebilen fiziksel ödeme (`references/kalip.md` §Konu). Kaynakları WebSearch ile doğrula,
tartışmalı ayrıntıları ayır.

### 2 · Metin
`references/kalip.md`'yi oku ve uygula: 59–67 sn, 213–235 kelime, kanca (soru değil, somut tuhaf eylem,
cevap ≥35. sn'ye saklı) → bağlam → 2–3 dalga tırmanma + alay → ters köşe → mekanizma (somut, gösterilebilir)
→ son fiziksel/ironik vuruş. Kelimeyi `wc -w` ile say. Başlık önerileri de burada (4–7 kelime, paradoks).

### 3 · Anlatım
`generate_audio`, model `elevenlabs_v4_turbo`, `dialogue: [{text, voice_type:"preset", voice_id}]`
(tek ses). S01 sesi Archie `bd072316-f77c-588b-b6e5-e46b9b03d008` (alternatif Holden
`3c9d6053-6334-592c-8997-4e325286af3f`); sesi kullanıcı değiştirebilir, `list_voices` ile bak.
Önce `estimate_audio_cost`. Sonucu indir (`jobs_wait`/sonuç URL → `curl -L`), 48 kHz WAV'a çevir:
`ffmpeg -i ses.mp3 -ar 48000 -ac 2 anlatim.wav`. Süre 59–67 sn ve 3,3–3,8 kelime/sn değilse metni
kısalt/uzat ve yeniden üret (hızı ffmpeg ile %8'den fazla oynatma; ses yapaylaşır).
26 Kasım'da `elevenlabs_v4_turbo` + Archie aynı uzunlukta metni 2,63 kelime/sn (88,8 sn) okudu; çözüm:
`seed_audio` + aynı `voice_id` + `speech_rate: 30` (8,3 kr; 70,6 sn) ve
`$SK/scripts/duraklama_kisalt.py anlatim-ham.wav zaman/anlatim.json anlatim.wav` (0,35 sn üstü duraklamalar
0,3'e + atempo 1,06 → 64,6 sn). Önce kısa bir paragrafla hızı dene, sonra tüm metni üret.
Kelime zamanları: `$SK/scripts/zaman.sh <iş klasörü>` → `zaman/anlatim.json` (yerel faster-whisper; `--cuda` ile NVIDIA GPU).

### 4–7 · Görseller
`references/gorsel.md`'yi oku: karakter sayfası ve stil karesi istemi, kare istemi kalıbı, HAREKET
seçimi, model parametreleri, S01 dersleri. Özü:
- `gpt_image_2_6`; karakter sayfası 16:9, stil karesi ve kareler 9:16. Her kare isteminde
  `medias: [{role:"image_references", value:<karakter sayfası job id>}, {…stil karesi}]`.
  Birden çok kare: `generate_image_batch` (≤12 iş/çağrı). Job id'leri `kare-isler.txt`'ye yaz.
- HAREKET yalnız fiziksel olay/oyunculuk anlarında (6–8 çekim, 3–4 sn): `gemini_omni_flash_1_2`,
  `mode:"reference-to-video"`, `aspect_ratio:"9:16"`, `resolution:"720p"`, `duration:3|4`,
  `medias: image_references = [o çekimin karesi, karakter sayfası]`. **Karakter sayfasını her zaman
  referans ver** (pilot dersi: vermeyince iki boşa üretim). İstem anlatımdaki eylemi birebir söyler.
- Kalan çekimler KAMERA: sabit kare + kur.py'nin kod kamerası (0 kredi).
- Her gelen kareye/klibe kendi gözünle bak; stil kayması, klon karakter, fazla el, eriyen nesne,
  anlatılanı göstermeyen eylem varsa (sınır içindeyse) yeniden üret.

### 8 · Ses
Epidemic Sound MCP: vokalsiz, konuya uygun tek müzik (stemli olursa gerilimde yalnız davul/bas),
6–12 odaklı SFX (ilk 3,5 sn darbesi, her görünen fiziksel eylem, komedi tepkisi, mekanizma, final).
Müzik baştan sona kesintisiz (gerilimde alçalır, susmaz). Plan biçimi: `references/montaj.md` §Ses.
Dinleyemediğini unutma: seçim etiket/BPM'e dayanır, NOTLAR'a "dinlenmedi" yaz.

### 9 · Montaj
`references/montaj.md`'yi oku. Çekim planını `montaj/cekim-plan.json` olarak yaz: `cekimler.json`
biçimi, ama `bas/son` yerine her çekimin başladığı söz (`"soz": "Then steam engines roll in"`) ve
isteğe bağlı `ses` bölümü (efektler `"cekim": 4, "t": 0.7` gibi çekime göre). Sonra
`$SK/scripts/zamanla.py <iş>` sözleri whisper zamanlarına oturtup `cekimler.json` + `ses/plan.json` yazar
(kısa/uzun çekimleri işaretler). Anlatım yeniden üretilirse yalnız bunu yeniden çalıştır. Elle yazmak
istersen şablon `$SK/assets/cekimler-sablon.json`. Sonra:
```bash
$SK/scripts/kur.py <iş klasörü> --sayfa 16          # hızlı kadraj denetimi -> montaj/kontrol/sayfa.jpg
$SK/scripts/kur.py <iş klasörü> --bas 30 --son 37   # parça (sesli) render
$SK/scripts/kur.py <iş klasörü>                     # tam render (~1–2 dk)
```
İlk çalıştırmada uv bağımlılıkları (numpy, opencv-python-headless, pillow) indirir.

### 10 · Kare kontrolü
`references/kontrol.md` listesini uygula: sayfa.jpg + klip şeritlerine kendin bak, ses seviyesini
ölç (−14 LUFS, tepe ≤ −1 dBFS). Kusuru düzelt; ücretli düzeltme sınır içinde değilse kullanıcıya sor.
Claude sesi dinleyemez ve videoyu izleyemez — kareler ve ölçümle karar verdiğini rapora yaz.

### 11 · Paket
`paket/`: `<ad>.mp4` (crf 17), `<ad>-paylas.mp4`
(`ffmpeg -i X.mp4 -c:v libx264 -crf 26 -preset slow -c:a aac -b:a 128k X-paylas.mp4`), `YAYIN.md`
(3 başlık önerisi, açıklama + kaynak linkleri, AI kullanımı notu), `sayfa.jpg`, KREDI özeti.
Kullanıcıya kısa Türkçe rapor: ne üretildi, kaç kredi, hangi kusurlar kaldı, neyi kontrol edemedin.

## İnsan kapıları
Kredi sınırı onayı (zorunlu) · konu seçimi (kullanıcı vermediyse) · sınırı aşan her yeniden üretim ·
yayın/yükleme. Ara adımlarda "devam edeyim mi" diye sorma; kareleri kendin denetle.
