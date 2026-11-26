# Montaj: kur.py ve cekimler.json

Betik: `~/.claude/skills/hikaye-shorts/scripts/kur.py` (S01 montaj hattı + klip zaman eşlemesi, çoklu
müzik ve dalga/renk/parıltı katmanları).

## Kullanım
```bash
kur.py <iş>                       # <iş>/montaj/cekimler.json -> ayar.cikti (tam render)
kur.py <iş> --sayfa 16            # eşit aralıklı 16 kare + montaj/kontrol/sayfa.jpg (4 sütun ızgara)
kur.py <iş> --kare 1.5,24.3       # yalnız bu saniyelerin PNG'leri -> montaj/kontrol/
kur.py <iş> --bas 30 --son 37     # parça render (adına _30-37 eklenir), sesli
kur.py <iş> --yalniz-anlatim      # müzik/SFX'siz
kur.py <iş> --cikti x.mp4 --ara /tmp/deneme   # çıktı ve ara dosyalar (miks.wav, kontrol/) başka yere
```
`<iş>` yerine doğrudan `cekimler.json` yolu da verilir. **Tablodaki göreli yollar tablonun klasörüne
göre çözülür**; `--cikti`/`--ara` göreliyse çalışılan klasöre göre. Konsol her çekimin kaynağını yazar
(`KLİP hareket/07.mp4` ya da `kare 08`); `(HAREKET klibi yok -> kod kamera)` görürsen klip eksik.
`uyarı: çekim N anahtarı ulaşılamaz` = istenen kadraj karede yok, sınıra çekildi (bilgi; gerekiyorsa z artır).
Bağımlılık: `uv` (numpy, opencv-python-headless, pillow; ilk çalıştırmada indirir) ve `ffmpeg`.

## Klasör (iş klasörüne göre)
| Yol | Ne |
|---|---|
| `montaj/cekimler.json` | çekim tablosu |
| `kare/NN.png` | sabit kareler (`ayar.kare_klasoru: "../kare"`) |
| `hareket/NN.mp4` | HAREKET klipleri, **kare numarasıyla** (`ayar.hareket_klasoru: "../hareket"`) |
| `montaj/klip/NN.mp4` | isteğe bağlı, **çekim numarasıyla** klip (hareket/'ten önce aranır) |
| `montaj/ses/` | `plan.json`, müzik, `sfx/` |
| `montaj/ara/miks.wav` | son miks (her render'da yeniden yazılır) |

Klip arama sırası: çekimin `klip` alanı → `klip_klasoru/<çekim no:02d>.mp4` → `hareket_klasoru/<kare>.mp4`.
Hiçbiri yoksa HAREKET çekimi aynı karenin kod kamerasıyla çizilir (animatik böyle başlar).

## `ayar`
- `genislik, yukseklik, fps, sure` — 1080, 1920, 30, anlatım süresi.
- `anlatim, kelimeler, kare_klasoru, hareket_klasoru, klip_klasoru, ses_klasoru, cikti` — yollar.
- `nefes` — sürekli mikro hareket çarpanı (1 = ±%0,6 kayma, ±%1,2 yakınlık, ±0,35°; 0 = kapalı).
- `keskinlik` — büyütme sonrası keskinleştirme (0–1; S01: 0,35).
- `gecis` — `erime_sure` (0,3), `ucus_sure` (0,5: çıkan çekim hedefe dalar, giren yakından açılır, ortada
  0,16 sn erime), `ucus_zoom` (2,2), `bulaniklik_ornek` (12), `bulaniklik_perde` (0,5).
- `altyazi` — `font` (yoksa skill'in `assets/Baloo2.ttf`'i), `agirlik` ("ExtraBold"), `boyut` 92,
  `kontur` 9, `orta_y` 1390 (alt %18'in üstü), `azami_genislik` 820 (sağdaki platform düğmelerinden uzak),
  `en_cok_kelime` 3, `en_cok_harf` 17, `bosluk_kir` 0,28, `kuyruk` 0,35, `buyuk_harf` false, `pop` 0,07,
  `noktalama` false, `bag_kelimeler` (parça "a/the/of…" ile bitmesin).
- `muzik.db` (sade biçimde müzik seviyesi), `muzik.konusmada_kis_db` (-6), `anlatim_zinciri` (ffmpeg
  kompresör+sınırlayıcı), `anlatim_lufs` (-16: plan seviyelerinin "anlatım 0 dB" referansı), `ses_lufs` (-14),
  `ses_plani` (plan.json dışında bir plan dosyası).

## `cekimler[]`
- `no, bas, son` (global sn), `kare` ("07"), `tur` (`KAMERA` | `HAREKET`), `not`.
- `gecis` — bu çekime GİRİŞ: `kes` (darbe/komik vuruş), `erime` (zaman/alt-sahne atlaması), `ucus`
  (aynı mekânda hızlı dalışla geçiş; önceki çekimde `ucus_hedef: {x,y}` dalış noktası).
- `kamera` — anahtarlar: `t` (çekim başından sn) ya da `u` (0–1), `x, y` (karede 0–1 odak), `z` (1 = kare
  9:16'yı tam kaplar), `r` (derece), `egri` (`io` hiç durmayan yumuşak, `i` hızlanan, `o` yavaşlayan,
  `ii` sert hızlanma, `l` doğrusal). Uçlarda doğrusal uzatılır.
- `sarsinti` — `[{t, sure, guc}]`.
- `katmanlar` (kare koordinatında, kamerayla hareket eder):
  - `{"tip":"ok", "bas":[x,y], "son":[x,y], "t0", "buyume", "kalinlik"}` — beyaz/siyah konturlu ok.
  - `{"tip":"dalga", "merkez":[x,y], "t0", "t1", "periyot", "omur", "yaricap", "aci":[a0,a1], "renk":[B,G,R], "kalinlik", "iki_yan"}` — yayılan halkalar.
  - `{"tip":"renk", "t0", "t1", "guc"}` — ışığın soğuması (mavi artar).
  - `{"tip":"parilti", "merkez":[x,y], "t0", "sure", "boy"}` — dört kollu ışık parlaması.
- Klip alanları: `klip` (yol), `klip_bas` (klip içi başlangıç sn), `klip_kamera` (varsayılan merkezde
  1,02→1,08), `klip_ucus_hedef`, `klip_katmanlar`, `klip_hiz` (ör. 0,8 = ağır), `klip_zaman`
  (`[[çekim_sn, klip_sn], …]` parça parça doğrusal; olayı SFX'e oturtmak için), `klip_karisim`
  (`"oto"`: yavaşlatmada komşu kareleri karıştırır).

## Çekim tablosunu yazma
1. `montaj/cekim-plan.json` yaz (her çekimde `soz`: o çekimin başladığı söz, sırayla) ve
   `scripts/zamanla.py <iş>` çalıştır: söz whisper kelimelerine difflib ile eşlenir, çekim sözün ilk
   kelimesinden `on_pay` (0,08 sn) önce başlar, `ayar.sure` = son kelime + 0,6 sn. Plandaki `ses.sfx[]`
   öğelerinde `"cekim": N, "t": göreli_sn`; `ses.muzik.fade[]`'de `"cekim": N` ya da `"t": "son"` kullanılabilir.
   Çekim 2–4 sn (en çok ~6), görsel odak 2–4 sn'de yenilenir; çıktıdaki `<-- kısa/uzun` işaretlerine bak.
2. Kanca çekimi 0,0'da eylemin içinde başlar (yakın → geri açılma).
3. Geçiş: varsayılan `kes`; zaman atlamasında `erime`; aynı mekânda dalışta `ucus`. Erimeyi aksiyon
   çekimlerinin arasına koyma (hayalet bindirme olur).
4. Sarsıntıları ve SFX'i aynı zamana koy (darbe karesi = SFX tepe anı).
5. Kesitte açıklanan parçayı `ok` katmanıyla göster.
6. `--sayfa 16` ile bak, `--bas/--son` ile kritik anları sesli dinle-ölç, sonra tam render.

## Ses (`montaj/ses/plan.json`)
```json
{"muzik": {"dosya": "muzik.mp3", "baslangic_ofset_sn": 0, "seviye_db": -20,
           "kes": [[27.04, 40.4]],
           "fade": [{"t": 22.1, "tur": "azalt", "sure_sn": 4.9, "hedef_db": -26},
                    {"t": 27.04, "tur": "tam_miks_cikis", "sure_sn": 0.15},
                    {"t": 40.4, "tur": "tam_miks_giris", "sure_sn": 0.4},
                    {"t": 60.5, "tur": "cikis", "sure_sn": 2.0, "hedef_db": -80}],
           "stem_araliklari": [{"bas": 27.04, "bit": 40.7, "dosya": "muzik-bas.mp3", "seviye_db": -27,
                                "fade_giris_sn": 0.3, "fade_cikis_sn": 0.4}]},
 "sfx": [{"t": 0.25, "dosya": "sfx/01-balta.wav", "seviye_db": -6,
          "kirp_bas_sn": 0, "kirp_sure_sn": 1.2, "fade_giris_sn": 0, "fade_cikis_sn": 0.1}]}
```
Birden çok parça müzik: `"muzik": {"parcalar": [{"t", "bit", "dosya", "dosya_bas_sn", "seviye_db" ya da
"seviye_noktalari": [[t, db], …], "fade_giris_sn", "fade_cikis_sn"}]}` (S02 biçimi).
Sade biçim: `ses/muzik.mp3` + `ses/sfx.json` = `[{"t": 6.5, "dosya": "sfx/x.wav", "db": -6}]`.
Zincir: anlatım kompresör → −16 LUFS → müzik (konuşmada −6 dB ek kısma) + SFX → miks −14 LUFS →
ileri bakışlı sınırlayıcı (−1,5 dBFS). S01 ölçümü: −14,1 LUFS, gerçek tepe −0,9 dBFS.
Müzik kuralı: baştan sona kesintisiz (en geç 3,5 sn'de girer); gerilimde yalnız davul/bas stemine
iner ama susmaz. SFX: ilk 3,5 sn'de darbe + her görünen fiziksel eylem + komedi tepkisi + mekanizma +
final; 0 dB'ye vuran tek tek gürültü olmasın.
Kaynak: Epidemic Sound MCP (`SearchRecordings`, `DownloadRecording`, `SearchSoundEffects`,
`DownloadSoundEffect`). Seçimi `montaj/ses/NOTLAR.md`'ye (parça adı, sanatçı, BPM, neden) yaz.

## Bilinen sınırlar
- Kareler 752x1344 → yakın planlarda (z 1,7–2,3) 2,5–3,3x büyütme, yumuşaklık.
- Yukarı eğilme kare yüksekliğiyle sınırlı (~0,71→0,32); daha uzun eğilme için daha uzun kare iste.
- Kamera 2B (gerçek paralaks yok); paralaks gereken yer HAREKET klibine verilir.
- Klip fps'i farklıysa en yakın kareye yuvarlanır.
