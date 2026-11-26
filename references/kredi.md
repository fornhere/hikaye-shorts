# Kredi kuralı ve defter

Higgsfield kredisi kullanıcının parasıdır. Kural SKILL.md'de; burada defter biçimi ve maliyet bilgisi.

## Sıra (her ücretli çağrı için)
1. Aynı `params` ile `estimate_*_cost` çağır (ücretsiz; `quote_ref` döner).
2. `harcanan + tahmin ≤ sınır` mı? Değilse dur, kullanıcıya sor: ne üretilecek, kaç kredi, neden gerekli,
   sınır ne kadar artmalı. Onay gelirse sözünü deftere birebir yaz.
3. Deftere satırı yaz (tahminle), sonra `params: {"ref": "<quote_ref>"}` ile üret, job id'yi satıra ekle.
4. Başarısız/iptal iş: satırda "başarısız, ücret iadesi?" diye işaretle; bakiyeyle sonradan doğrula.
5. Bitişte `balance` → gerçek harcama = başlangıç − bitiş; deftere ve pakete yaz.
`use_unlim` seçimini kendin yapma; `unlim_choice` dönerse kullanıcıya sor.

## KREDI.md biçimi
```markdown
# Kredi defteri · <NN-ad>

Başlangıç bakiyesi: <balance> (<tarih saat>)
Onay: <kullanıcının birebir sözü> — sınır <N> kredi (<tarih>)

| Saat | Adım | İş | Model | Kredi (tahmin) | Job id | Not |
|---|---|---|---|---|---|---|
| 14:32 | 3 | anlatım (227 kelime) | elevenlabs_v4_turbo | 2,4 | c32a68c6… | Archie |
| 14:35 | 6 | 16 sabit kare | gpt_image_2_6 | 4 | kare-isler.txt | |

Toplam tahmin: … · Bitiş bakiyesi: … · Gerçek harcama: …
```

## Bilinen maliyetler (değişiyor — 20 → 26 Kasım arasında görsel 3 katına çıktı; her seferinde tahmin al)
| İş | Model | 20 Kas | 26 Kas |
|---|---|---|---|
| 1 görsel (1k, varsayılan kalite) | gpt_image_2_6 | 0,25 | 0,75 |
| HAREKET 3 sn, 720p | gemini_omni_flash_1_2 reference-to-video | 6,75 | 6,75 |
| HAREKET 4 sn, 720p | gemini_omni_flash_1_2 reference-to-video | 9 | 9 |
| ~60 sn anlatım (~230 kelime) | elevenlabs_v4_turbo | ~2,4 | 3,75 |
| ~60 sn anlatım, hız ayarlı | seed_audio (`speech_rate`) | — | 8,3 |

S01 (20 Kas): ≈ 72. 01-red-flag (26 Kas): **88,55** = anlatım 12,05 (ElevenLabs denemesi boşa) + sayfa/stil 1,5 +
22 kare 16,5 + kare düzeltmeleri 4,5 + 7 HAREKET 54. Sınır önerisi **~100**. Maliyetin %85'i HAREKET'tir: kredi daralırsa önce
HAREKET sayısını 8'den 5–6'ya indir (kanca, ana darbe, mekanizma, final kalsın), gerisi KAMERA.
