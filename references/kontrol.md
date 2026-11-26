# Kare kontrolü ve paket

Claude videoyu izleyemez ve sesi duyamaz: kontrol kareler + ölçümle yapılır, raporda böyle söylenir.
Kaynak: S01 ve 01-red-flag kalite incelemeleri.

## Nasıl bakılır
```bash
kur.py <iş> --sayfa 16                                   # montaj/kontrol/sayfa.jpg
ffmpeg -i hareket/07.mp4 -vf "fps=4,scale=180:-1,tile=6x2" -frames:v 1 serit-07.jpg   # klip şeridi
ffmpeg -i <ad>.mp4 -af ebur128=peak=true -f null - 2>&1 | tail -12                    # LUFS + tepe
```
Büyük görüntüyü okumadan önce küçült (ör. `scale=1000:-1`), yoksa bağlam dolar.

## Liste
**Kanca (0–3,5 sn)**
- [ ] 0,0 karesinde aykırı nesne/tehlike kadrajın ≥%30'u; boş oda, yürüyüş girişi yok.
- [ ] İlk cümledeki özne, ekranda o eylemi yapan kişi.
- [ ] İlk 3,5 sn'de SFX darbesi ve müzik var.

**Görüntü**
- [ ] Ana karakter her çekimde aynı çizim (yüz gerçekçiye kaymamış, kıyafet aynı); tek kopya.
- [ ] Anlatılan eylem ekranda oluyor ("snaps" denince halat kopmuş).
- [ ] Mekanizma tek ve doğru şema; parça çekimden çekime şekil değiştirmiyor.
- [ ] AI bozulması yok: fazladan el/uzuv, klon kalabalık, eriyen nesne, yanlış yöne kayan hareket,
      klibin son karelerinde eriyen kuyruk, okunmaz/bozuk yazı.
- [ ] Aynı kare/klip iki kez kullanılmamış; art arda iki durağan tepki planı yok; her 2–4 sn yeni bilgi.
- [ ] Dönem ve dünya tutarlı (finalde bilim-kurgu kulesi yok).
- [ ] Marka/logo/tanınır karakter/oyun arayüzü yok (fikri mülkiyet kuralı).
- [ ] Altyazı aksiyonun tam üstünü kapatmıyor; 1–3 kelime; yazım doğru (whisper özel adları bölebilir).

**Tempo ve ses**
- [ ] Süre 59–67 sn; ölü an (görsel ya da işitsel) yok.
- [ ] Müzik baştan sona sürüyor; konuşma aralarında −45 dB'nin altına düşen boşluk yok.
- [ ] Görünen her fiziksel eylemin sesi var; darbe SFX'i görsel darbeyle aynı karede.
- [ ] Miks −14 LUFS (±1), gerçek tepe ≤ −1 dBFS.

**Olgu**
- [ ] METIN.md kaynak tablosundaki her iddia anlatımda aynı kesinlikte; tartışmalı ayrıntı yok ya da işaretli.

Kusur bulunca: ücretsiz düzeltme (kamera, kesim, ses planı, altyazı) hemen; ücretli yeniden üretim
kredi kuralına göre. Kullanıcıya düzeltmeyi değil kusuru, saniyesiyle söyle.

## Paket (`paket/`)
| Dosya | İçerik |
|---|---|
| `<ad>.mp4` | tam kalite (crf 17) |
| `<ad>-paylas.mp4` | `-crf 26 -preset slow -b:a 128k` (~15–20 MB; telefonda izleme/paylaşma) |
| `sayfa.jpg` | 16 karelik kontrol ızgarası |
| `YAYIN.md` | 3 başlık önerisi (4–7 kelime), açıklama (2–3 cümle + kaynak linkleri + "Animated with AI tools" notu), 3–5 hashtag; kanal/marka adı yok |
| `KREDI-OZET.md` | onaylanan sınır, tahmini toplam, gerçek harcama, adım dökümü |
| `RAPOR.md` | kalan kusurlar (saniyeyle), kontrol edilemeyenler (ses dinlenmedi, akış izlenmedi) |

Yükleme yapılmaz.
