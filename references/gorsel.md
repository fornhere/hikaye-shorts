# Görsel üretim: karakter sayfası, stil karesi, kareler, HAREKET klipleri

Aşağıdaki istem kalıpları S01 ve 01-red-flag çıktılarına bakılarak yazıldı; ilk kullanımda
sonucu gözle doğrula, iyi çalışan istemi iş klasöründe `istemler.md`'ye kaydet.

## Görünüş (bizim stilimiz)
- Karakterler: düz 2B, kalın siyah dış kontur, sade yüz (iri göz, basit ağız), **ten renkli yüz ve gerçek
  kol-bacak**, dönemine uygun kıyafet, ana karakterde değişmeyen ayırt edici öğe (şapka, bıyık, renkli
  yelek). Bu türün popüler kanallarının "bembeyaz tam yuvarlak kafa + kapsül gövde + çöp uzuv" silüetini
  kullanma. Not: S01'in karakter sayfasında yüzler beyaz-yuvarlaktı; bu sınıra yakındı, yeni işte
  ten rengi ve farklı kafa biçimi seç.
- Ortam: hacimli 3B/toon-3B, sıcak sinematik ışık, derin perspektif, dikey kaçış çizgileri (yol, ray,
  kule alttan üst-ortaya uzanır).
- Okunur sahne yazısı az ve kısa (İngilizce, 1–3 kelime); AI harf bozulması riski yüksek, önemli
  yazıyı mümkünse kod katmanıyla ekle ya da hiç koyma.
- Karakter ağzı dış ses sırasında kapalı; yalnız sahne içi replikte açık.
- Bir karede **tek** ana karakter kopyası (klon işçi/klon kahraman AI'nin sık hatası).

## Model ve parametreler (Higgsfield MCP, 26 Kasım 2026 kataloğu)
| İş | Araç | Model | Parametre |
|---|---|---|---|
| Karakter sayfası | generate_image | `gpt_image_2_6` | `aspect_ratio:"16:9"` (1344x752 geldi), `quality` varsayılan |
| Stil karesi | generate_image | `gpt_image_2_6` | `aspect_ratio:"9:16"` (752x1344), medias: karakter sayfası |
| Sabit kareler | generate_image_batch (≤12/çağrı) | `gpt_image_2_6` | `aspect_ratio:"9:16"`, `medias:[{role:"image_references", value:<sayfa job id>}, {role:"image_references", value:<stil karesi job id>}]` |
| HAREKET | generate_video_batch | `gemini_omni_flash_1_2` | `mode:"reference-to-video"`, `aspect_ratio:"9:16"`, `resolution:"720p"`, `duration:3` ya da `4`, `medias:[{role:"image_references", value:<o çekimin kare job id>}, {role:"image_references", value:<sayfa job id>}]` |

`medias.value` önceki üretimin job id'si olabilir; yerel dosya için `media_upload` → curl PUT →
`media_confirm`. Sonuç indirme: `jobs_wait` (≤12 iş, `result_url`) → `curl -L -o kare/NN.png <url>`.
Model adı/parametre değişmiş olabilir: şüphede `models_explore(action:"get", model_id:…)` (ücretsiz).
Çözünürlük: kareler 752x1344 geliyor; kur.py 1080x1920'ye büyütür, yakın planlarda yumuşar.
`resolution:"2k"` daha keskin kare verir ama maliyeti `estimate_image_cost` ile kontrol et.

## İstem kalıpları
**Karakter sayfası** (tüm kadro tek sayfada):
```
Character reference sheet, flat 2D cartoon characters with thick black outlines, simple expressive faces,
skin-toned faces, proper arms and legs, on a plain off-white background. [DÖNEM/YER] setting.
Main character: [AD], [yaş/beden], [ayırt edici öğe: şapka, bıyık, yelek rengi]; front, three-quarter and
side views plus 3 expression heads (calm, angry, laughing).
Supporting cast: [her biri 1 satır: rol, kıyafet, tipik ifade/eylem].
No text, no logos, no brand names.
```
**Stil karesi** (dünyanın ana mekânı, kadroyla):
```
Vertical 9:16 frame. The same flat 2D thick-outlined characters from the reference sheet placed inside a
fully 3D volumetric [ANA MEKÂN], warm cinematic light, deep perspective with lines leading from bottom to
upper center. [Ana çapa nesne] dominates the center. Crowd of the same cartoon style in foreground.
No text, no logos.
```
**Kare** (her çekim için bir kare):
```
Vertical 9:16 frame, same style and characters as the references. [Çekim türü: extreme close-up /
wide establishing / low angle / top-down / cross-section]. [Kim, ne yapıyor — anlatımdaki eylemin tam anı].
[Mekân ayrıntısı, ışık, saat]. [Kamera boşluğu: kur.py'nin kaydıracağı yön için kenarda pay bırak].
Exactly one [ana karakter]. No text, no logos.
```
**HAREKET** (kare + karakter sayfası referansıyla):
```
Animate this exact frame for [3|4] seconds. [Tek net fiziksel eylem, başı ve sonu: "the rope snaps
and whips away, the platform drops a few inches and stops dead"]. Keep the flat 2D thick-outlined cartoon
style of the character sheet for every character; faces stay cartoon, never realistic. Camera: [hafif
geri açılma / sabit / yukarı takip]. No new characters, no text.
```

## Hangi çekim HAREKET olur
- Toplam 18–20 çekim, 6–8'i HAREKET (S01: 8 × 3–4 sn ≈ 60,75 kredi). Gerisi KAMERA (sabit kare + kod kamera).
- HAREKET'e ver: ilk 3 sn kanca eylemi, kopma/düşme/çarpma gibi fiziksel darbeler, komik oyunculuk
  (geri geri kaçma), mekanizmanın çalıştığı an (yay açılır, tırnak geçer), final ödeme/tepki.
- KAMERA'ya bırak: kuruluş planları, kesitler (kodla ok eklenir), tepki yüzleri, tabelalar, yukarı eğilmeler.
- Klip süresi çekimden kısaysa kur.py son karede bekler (S01 çekim 13: 0,78 sn donuk). Çekim 4 sn'den
  uzunsa ya `duration:4` + `klip_zaman` ile yavaşlat ya çekimi ikiye böl.

## S01 dersleri (kalite incelemesi + kare gözlemi)
- **Stil kayması:** Otis HAREKET kliplerinde 4 farklı çizime büründü, yüzü yarı gerçekçiye kaydı
  (25–27 ve 50–54 sn klipleri). İstemde "faces stay cartoon" de, karakter sayfasını referans ver, her
  klibin ilk/orta/son karesine bak; kaymışsa yeniden üret.
- **Söz–görüntü çelişkisi:** "Rope snaps" denirken halat gergin duruyordu; kancada kesen kişi Otis
  değildi; mekanizmada halat yanlış yere bağlıydı ve yay şekil değiştirdi. Kare ve klip istemi anlatılan
  eylemi birebir göstermeli; mekanizma tek ve doğru şemayla, tüm çekimlerde aynı parçayla çizilmeli.
- **AI bozulmaları:** sandıktan fırlayan insan, fazladan el, eriyen platform kuyruğu, klon işçiler,
  geri geri kayan at. Klibin son 0,2 sn'sini kontrol et (eriyen kuyruk sık).
- **Tekrar ve donukluk:** Aynı kareyi iki çekimde kullanma (S01 çekim 6 ve 8); üç durağan kalabalık
  planını art arda dizme; her 2–4 sn'de yeni görsel bilgi.
- **Dönem tutarlılığı:** Final planında gökdelenler bilim-kurgu kulelerine döndü; dönem ve dünya
  tek kalmalı.
- **Pilot dersi:** image-to-video karakter sayfasını bilmez; referans vermeyince polisler gerçekçi
  insana döndü, gözlük sızdı → iki boşa üretim. Her HAREKET reference-to-video + karakter sayfası.

## 01-red-flag dersleri (26 Kasım)
- **Kadro sızıntısı:** Tüm kadroyu içeren karakter sayfası referans verilince model sayfadaki herkesi sahneye koyar
  (stil karesi 4 kopya yaya + yasa koyucu + arabacıyla geldi; günümüz final planına 1865 kadrosu oturdu). Çözüm:
  istemde "Only the characters named in this prompt appear, each exactly once; do not add any other characters from
  the reference sheet"; adı geçen karakter olmayan sahnelerde (kalabalık, günümüz, manzara) sayfayı **verme**, stil
  için isimsiz kişilerin olduğu bir kareyi referans ver. Stil karesini karelere referans vermek gerekmedi.
- **Yaşlı/genç sürüm karışması:** Sayfada aynı kişinin yaşlı sürümü + başka yaşlı karakter varsa "older walker" istemi
  yasa koyucuyu getirdi. Doğru çıkan bir kareyi ikinci referans vermek düzeltti.
- **Dönem nesneleri:** Yasayla kalkan nesne (bayrak) sonraki dönem karelerine sızdı; "carrying nothing, absolutely no flags"
  açıkça yazılmalı ve her dönem karesi anlatımla karşılaştırılmalı.
- 7 HAREKET klibinin hiçbiri yeniden üretilmedi: kare doğruysa ve referanslar (kare + sayfa) verilirse klip tutarlı geldi.

## Görsel şablon (türün tutan videolarından iç ölçüm)
0–3 sn yakın eylemle açılış ve hemen geri açılma; aynı uzayda kamera uçuşları; zaman atlamasında
0,3–0,5 sn erime, komik vuruşta sert kesim; uç ölçek sıçramaları (yarım ekran yüz ↔ nokta kadar karakter);
kamera hiç donmaz; son üçte birde ışık/hava kırılması (S01: kopma anında kırmızı ışık); yüze bindirilen
karikatür tepkileri (ter damlası, gözyaşı).
