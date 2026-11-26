#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "opencv-python-headless", "pillow"]
# ///
"""Hikâye Shorts montaj hattı: çekim tablosu (cekimler.json) -> 1080x1920 30 fps video.

İş klasöründen bağımsızdır: tablodaki göreli yollar TABLONUN klasörüne göre çözülür
(S01'de montaj/), betiğin yerine göre değil. Ara çıktılar (ara/miks.wav, kontrol/) de oraya yazılır.

Her çekim: sabit kare + kod kamera (KAMERA) ya da klip (HAREKET). HAREKET klibi sırayla aranır:
  çekimin "klip" alanı -> <klip_klasoru>/<no:02d>.mp4 -> <hareket_klasoru>/<kare>.mp4
  hiçbiri yoksa aynı karenin KAMERA sürümü (konsolda "kare NN" yazar; klip bekleniyorsa bak).
Geçişler: kes / erime / ucus. Kelime zamanlı altyazı (font yoksa skill'in assets/Baloo2.ttf'i).
Katmanlar: ok, dalga (yayılan halka), renk (soğuma), parilti (ışık parlaması).
Ses: anlatım + (varsa) ses/plan.json ya da ses/muzik.wav + ses/sfx.json (müzik konuşmada kısılır).

Kullanım:  kur.py [TABLO|İŞ_KLASÖRÜ]          # tam render -> ayar.cikti
           kur.py TABLO --bas 20 --son 30      # parça render (cikti adına _20-30 eklenir)
           kur.py TABLO --kare 1.5,7.2         # yalnız bu saniyelerin PNG'leri -> kontrol/
           kur.py TABLO --sayfa 16             # eşit aralıklı 16 kare + kontrol/sayfa.jpg (4xN ızgara)
TABLO verilmezse ./cekimler.json; klasör verilirse içinde montaj/cekimler.json ya da cekimler.json aranır.
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SKILL_KOK = Path(__file__).resolve().parent.parent  # ~/.claude/skills/hikaye-shorts
VARSAYILAN_FONT = SKILL_KOK / "assets" / "Baloo2.ttf"
TEMEL = Path.cwd()  # main() tablonun klasörüne çeker; göreli yollar buna göre çözülür


def yol(p: str | Path) -> Path:
    p = Path(p).expanduser()
    return p if p.is_absolute() else (TEMEL / p).resolve()


def tablo_bul(arg: str | None) -> Path:
    p = Path(arg).expanduser() if arg else Path.cwd() / "cekimler.json"
    if p.is_dir():
        for aday in (p / "montaj" / "cekimler.json", p / "cekimler.json"):
            if aday.exists():
                return aday.resolve()
        sys.exit(f"cekimler.json bulunamadı: {p}/montaj/ ya da {p}/")
    if not p.exists():
        sys.exit(f"tablo yok: {p}")
    return p.resolve()


# ---------------------------------------------------------------- eğriler
def egri(ad: str, u: float) -> float:
    u = min(max(u, 0.0), 1.0)
    ss = u * u * (3 - 2 * u)
    if ad == "l":
        return u
    if ad == "i":  # hızlanarak
        return 0.2 * u + 0.8 * u * u
    if ad == "o":  # yavaşlayarak
        return 0.2 * u + 0.8 * (1 - (1 - u) ** 2)
    if ad == "ii":  # sert hızlanma (dalış)
        return u ** 3
    # "io": hiç tam durmayan yumuşak giriş-çıkış
    return 0.4 * u + 0.6 * ss


def smooth(u: float) -> float:
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


# ---------------------------------------------------------------- kaynaklar
class KareKaynak:
    def __init__(self, p: Path):
        img = cv2.imread(str(p), cv2.IMREAD_COLOR)
        if img is None:
            sys.exit(f"kare okunamadı: {p}")
        self.img = img
        self.H, self.W = img.shape[:2]
        self.klip = False

    def kare(self, tl: float):
        return self.img


class KlipKaynak:
    """Sıralı okunan video klip; yakın kareleri önbellekte tutar."""

    def __init__(self, p: Path, bas: float = 0.0):
        self.p = p
        self.cap = cv2.VideoCapture(str(p))
        if not self.cap.isOpened():
            sys.exit(f"klip açılamadı: {p}")
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30.0
        self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.W = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.H = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self.bas = bas
        self.pos = 0
        self.onbellek: dict[int, np.ndarray] = {}
        self.klip = True

    def _oku(self, i: int):
        if i in self.onbellek:
            return self.onbellek[i]
        if i < self.pos or i > self.pos + 90:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            self.pos = i
        img = None
        while self.pos <= i:
            ok, fr = self.cap.read()
            if not ok:
                break
            self.onbellek[self.pos] = fr
            img = fr
            self.pos += 1
        for k in [k for k in self.onbellek if k < i - 6]:
            del self.onbellek[k]
        if img is None:  # okunamadıysa son bilinen kare
            img = self.onbellek[max(self.onbellek)] if self.onbellek else np.zeros((self.H, self.W, 3), np.uint8)
            self.n = min(self.n, i)
        return self.onbellek.get(i, img)

    def kare(self, tl: float):
        i = int(round((tl + self.bas) * self.fps))
        i = min(max(i, 0), max(self.n - 1, 0))
        return self._oku(i)

    def kare_karisik(self, kt: float):
        """Klip içi kt saniyesinde iki komşu kareyi kesirle karıştır (yavaşlatmada kare tekrarı yerine)."""
        f = min(max(kt * self.fps, 0.0), max(self.n - 1, 0))
        i0 = int(math.floor(f))
        a = f - i0
        if a < 0.02 or i0 + 1 >= self.n:
            return self._oku(i0)
        b0 = self._oku(i0)
        b1 = self._oku(i0 + 1)
        if i0 + 1 >= self.n:  # son kare okunamadı
            return b0
        return cv2.addWeighted(b0, 1 - a, b1, a, 0)


# ---------------------------------------------------------------- çekim
class Cekim:
    def __init__(self, d: dict, ayar: dict, tablo_dir: Path):
        self.d = d
        self.no = d["no"]
        self.bas = float(d["bas"])
        self.son = float(d["son"])
        self.dur = self.son - self.bas
        self.gecis = d.get("gecis", "kes")
        self.ayar = ayar
        kare_dir = yol(ayar["kare_klasoru"])
        klip_dir = yol(ayar.get("klip_klasoru", "klip"))
        adaylar = [yol(d["klip"])] if d.get("klip") else []
        adaylar.append(klip_dir / f"{self.no:02d}.mp4")
        if ayar.get("hareket_klasoru") and d.get("kare"):
            adaylar.append(yol(ayar["hareket_klasoru"]) / f"{d['kare']}.mp4")
        klip_yol = next((p for p in adaylar if p.exists()), adaylar[0])
        self.hareket = d.get("tur", "KAMERA").upper().startswith("HAREKET")
        self.klip_var = self.hareket and klip_yol.exists()
        if self.klip_var:
            self.kaynak = KlipKaynak(klip_yol, float(d.get("klip_bas", 0.0)))
            keys = d.get("klip_kamera") or [
                {"u": 0.0, "x": 0.5, "y": 0.5, "z": 1.02},
                {"u": 1.0, "x": 0.5, "y": 0.5, "z": 1.08, "egri": "io"},
            ]
            self.katmanlar = d.get("klip_katmanlar", [])
        else:
            self.kaynak = KareKaynak(kare_dir / f"{d['kare']}.png")
            keys = d["kamera"]
            self.katmanlar = d.get("katmanlar", [])
        self.keys = []
        for k in keys:
            t = float(k["t"]) if "t" in k else float(k.get("u", 0.0)) * self.dur
            self.keys.append((t, self._ulasilir(k)))
        self.keys.sort(key=lambda a: a[0])
        h = d.get("ucus_hedef")
        if self.klip_var:
            h = d.get("klip_ucus_hedef", {"x": 0.5, "y": 0.5})
        self.ucus_hedef = (h["x"], h["y"]) if h else None
        self.sarsinti = d.get("sarsinti", [])
        # klip zaman eşlemesi (S02): [[çekim_sn, klip_sn], ...] parça parça doğrusal; ya da klip_hiz
        self.klip_zaman = None
        if self.klip_var:
            kz = d.get("klip_zaman")
            if not kz and "klip_hiz" in d:
                kz = [[0.0, 0.0], [self.dur, self.dur * float(d["klip_hiz"])]]
            if kz:
                self.klip_zaman = sorted(([float(a), float(b)] for a, b in kz), key=lambda p: p[0])
            self.karisim = d.get("klip_karisim", "oto")  # true | false | "oto" (yerel hız < 0,9 ise)
            kl = self.kaynak.n / self.kaynak.fps
            son_kt = self._klip_t(self.dur) + float(d.get("klip_bas", 0.0))
            if son_kt > kl + 0.05:
                print(f"  uyarı: çekim {self.no} klibi {kl:.2f} sn, çekim sonu klipte {son_kt:.2f} sn "
                      f"-> son {son_kt - kl:.2f} sn donuk kare", file=sys.stderr)
        rng = np.random.default_rng(1000 + self.no)
        self.faz = rng.uniform(0, 2 * math.pi, 8)
        self.frek = rng.uniform(0.12, 0.32, 4)

    def _klip_t(self, tl: float) -> float:
        """Çekim içi zamanı klip içi zamana çevir (eşleme yoksa 1:1); uçlarda son eğimle uzatır."""
        kz = self.klip_zaman
        if not kz:
            return tl
        if len(kz) == 1:
            return kz[0][1] + (tl - kz[0][0])
        for j in range(1, len(kz)):
            if tl <= kz[j][0] or j == len(kz) - 1:
                (a0, b0), (a1, b1) = kz[j - 1], kz[j]
                return b0 + (b1 - b0) * (tl - a0) / max(a1 - a0, 1e-6)
        return tl

    def kaynak_kare(self, tl: float):
        if not self.klip_var:
            return self.kaynak.kare(tl)
        kt = self._klip_t(tl) + self.kaynak.bas
        kar = self.karisim
        if kar == "oto":
            hiz = abs(self._klip_t(tl + 0.02) - self._klip_t(tl - 0.02)) / 0.04
            kar = hiz < 0.9
        if kar:
            return self.kaynak.kare_karisik(kt)
        return self.kaynak.kare(kt - self.kaynak.bas)

    def _ulasilir(self, k: dict) -> dict:
        """Anahtarı kadraj sınırı içine çek (nefes payıyla). Kare anında kırpılırsa
        hareket kenarda takılıp sonra birden fırlar; bunu anahtar düzeyinde önler."""
        A = self.ayar
        Wo, Ho = A["genislik"], A["yukseklik"]
        W, H = self.kaynak.W, self.kaynak.H
        k = dict(k)
        z = float(k.get("z", 1.1))
        rad = math.radians(float(k.get("r", 0.0)) + 0.4 * float(A.get("nefes", 1.0)))
        c, s = abs(math.cos(rad)), abs(math.sin(rad))
        pay_x, pay_y = 0.008 * W, 0.007 * H
        while True:
            S = max(Wo / W, Ho / H) * z
            hw, hh = Wo / (2 * S), Ho / (2 * S)
            bw, bh = hw * c + hh * s + pay_x, hw * s + hh * c + pay_y
            if 2 * bw <= W and 2 * bh <= H:
                break
            z *= 1.01
        x = min(max(float(k.get("x", 0.5)) * W, bw), W - bw) / W
        y = min(max(float(k.get("y", 0.5)) * H, bh), H - bh) / H
        if abs(x - k.get("x", 0.5)) > 0.02 or abs(y - k.get("y", 0.5)) > 0.02 or z > float(k.get("z", 1.1)) * 1.02:
            print(f"  uyarı: çekim {self.no} anahtarı ulaşılamaz -> x={x:.3f} y={y:.3f} z={z:.2f} "
                  f"(istenen x={k.get('x')} y={k.get('y')} z={k.get('z')})", file=sys.stderr)
        k.update(x=x, y=y, z=z)
        return k

    # anahtarlar arası değer (uçlarda doğrusal uzatma -> geçişte donma yok)
    def _ara(self, tl: float):
        ks = self.keys
        alanlar = ("x", "y", "z", "r")

        def deger(k, a):
            return float(k[1].get(a, {"x": 0.5, "y": 0.5, "z": 1.1, "r": 0.0}[a]))

        if len(ks) == 1:
            return {a: deger(ks[0], a) for a in alanlar}

        def seg(t):
            for j in range(1, len(ks)):
                if t <= ks[j][0] or j == len(ks) - 1:
                    t0, k0 = ks[j - 1]
                    t1, k1 = ks[j]
                    u = (t - t0) / max(t1 - t0, 1e-6)
                    e = egri(k1.get("egri", "io"), u)
                    return {a: deger(ks[j - 1], a) + (deger(ks[j], a) - deger(ks[j - 1], a)) * e for a in alanlar}

        t_ilk, t_son = ks[0][0], ks[-1][0]
        if tl < t_ilk:
            v0, v1 = seg(t_ilk), seg(t_ilk + 0.05)
            f = (tl - t_ilk) / 0.05
            return {a: v0[a] + (v1[a] - v0[a]) * f for a in alanlar}
        if tl > t_son:
            v0, v1 = seg(t_son - 0.05), seg(t_son)
            f = (tl - t_son) / 0.05
            return {a: v1[a] + (v1[a] - v0[a]) * f for a in alanlar}
        return seg(tl)

    def kamera(self, t: float, ucus_cikis=None, ucus_giris=None):
        """Global t için kaynak->çıkış afin matrisi ve ölçek."""
        A = self.ayar
        Wo, Ho = A["genislik"], A["yukseklik"]
        W, H = self.kaynak.W, self.kaynak.H
        s0 = max(Wo / W, Ho / H)
        tl = t - self.bas
        v = self._ara(tl)
        x, y, z, r = v["x"], v["y"], v["z"], v["r"]

        # sürekli mikro hareket (nefes)
        n = float(A.get("nefes", 1.0))
        f, p = self.frek, self.faz
        x += n * 0.006 * (0.6 * math.sin(2 * math.pi * f[0] * tl + p[0]) + 0.4 * math.sin(2 * math.pi * f[1] * tl + p[1]))
        y += n * 0.005 * (0.6 * math.sin(2 * math.pi * f[2] * tl + p[2]) + 0.4 * math.sin(2 * math.pi * f[3] * tl + p[3]))
        z *= 1 + n * 0.012 * math.sin(2 * math.pi * f[1] * 0.8 * tl + p[4])
        r += n * 0.35 * math.sin(2 * math.pi * f[3] * 0.7 * tl + p[5])

        # sarsıntı
        for s in self.sarsinti:
            d = tl - float(s["t"])
            sure = float(s.get("sure", 0.5))
            if 0 <= d <= sure:
                env = float(s.get("guc", 1.0)) * (1 - d / sure) ** 2
                x += env * 0.018 * (math.sin(2 * math.pi * 11.3 * d + p[6]) + 0.6 * math.sin(2 * math.pi * 17.9 * d))
                y += env * 0.014 * (math.sin(2 * math.pi * 9.7 * d + p[7]) + 0.6 * math.sin(2 * math.pi * 15.1 * d + 1.3))
                r += env * 0.9 * math.sin(2 * math.pi * 7.1 * d + p[2])
                z *= 1 + 0.05 * env

        # uçuş geçişi: çıkışta hedefe dalış, girişte yakından açılma
        G = A.get("gecis", {})
        Zu = float(G.get("ucus_zoom", 2.2))
        if ucus_cikis is not None:  # 0..1(+)
            q = max(ucus_cikis, 0.0)
            hx, hy = self.ucus_hedef or (x, y)
            e = egri("i", min(q, 1.0))
            x, y = x + (hx - x) * e, y + (hy - y) * e
            z *= 1 + (Zu - 1) * q ** 2.2
        if ucus_giris is not None:  # 0..1, 0 = sınır anı
            q = min(max(ucus_giris, -0.4), 1.0)
            z *= 1 + (Zu - 1) * (1 - max(q, 0.0)) ** 2.2 * (1 + 0.6 * max(-q, 0.0))

        S = s0 * z
        rad = math.radians(r)
        c, s = abs(math.cos(rad)), abs(math.sin(rad))
        hw, hh = Wo / (2 * S), Ho / (2 * S)
        bw, bh = hw * c + hh * s, hw * s + hh * c
        need = max(2 * bw / W, 2 * bh / H)
        if need > 1:  # kenar görünmesin: yakınlığı artır
            S *= need * 1.001
            hw, hh = Wo / (2 * S), Ho / (2 * S)
            bw, bh = hw * c + hh * s, hw * s + hh * c
        cx = min(max(x * W, bw), W - bw)
        cy = min(max(y * H, bh), H - bh)
        ca, sa = math.cos(rad), math.sin(rad)
        # çıkış = S*R*(p - c) + merkez
        M = np.array([[S * ca, -S * sa, 0.0], [S * sa, S * ca, 0.0]])
        M[:, 2] = np.array([Wo / 2, Ho / 2]) - M[:, :2] @ np.array([cx, cy])
        return M, S

    def ciz(self, t: float, ucus_cikis=None, ucus_giris=None) -> np.ndarray:
        A = self.ayar
        Wo, Ho = A["genislik"], A["yukseklik"]
        M, S = self.kamera(t, ucus_cikis, ucus_giris)
        src = self.kaynak_kare(t - self.bas)
        if S < 1.0:  # küçültmede örtüşme olmasın: önce alan ortalamasıyla küçült
            k = S * 1.0
            src = cv2.resize(src, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
            M = M.copy()
            M[:, :2] /= k
        out = cv2.warpAffine(src, M, (Wo, Ho), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
        ks = float(A.get("keskinlik", 0.0))
        if ks > 0 and S > 1.2:
            bl = cv2.GaussianBlur(out, (0, 0), 1.4)
            out = cv2.addWeighted(out, 1 + ks, bl, -ks, 0)
        for kat in self.katmanlar:
            tip = kat.get("tip")
            if tip == "ok":
                ok_ciz(out, kat, M, self.kaynak.W, self.kaynak.H, t - self.bas)
            elif tip == "dalga":
                out = dalga_ciz(out, kat, M, self.kaynak.W, self.kaynak.H, t - self.bas)
            elif tip == "renk":
                out = renk_uygula(out, kat, t - self.bas)
            elif tip == "parilti":
                out = parilti_ciz(out, kat, M, self.kaynak.W, self.kaynak.H, t - self.bas)
        return out


def dalga_ciz(img, kat, M, W, H, tl):
    """Kaynaktaki bir noktadan dışa yayılan radyo dalgası yayları (ekranda; kamerayla birlikte hareket eder)."""
    t0, t1 = float(kat.get("t0", 0.0)), float(kat.get("t1", 99.0))
    if not (t0 <= tl <= t1 + 0.6):
        return img
    pc = M @ np.array([kat["merkez"][0] * W, kat["merkez"][1] * H, 1.0])
    per = float(kat.get("periyot", 0.35))      # yeni halka aralığı
    omur = float(kat.get("omur", 1.1))          # her halkanın ömrü
    rmax = float(kat.get("yaricap", 300))
    a0, a1 = kat.get("aci", [-70, 70])
    renk = tuple(int(c) for c in kat.get("renk", [255, 230, 90]))  # BGR
    kal = int(kat.get("kalinlik", 9))
    giris = smooth((tl - t0) / 0.2) * (1 - smooth((tl - t1) / 0.4))
    kat_img = np.zeros_like(img)
    alfa = np.zeros(img.shape[:2], np.float32)
    k = 0
    while t0 + k * per <= min(tl, t1):
        fz = (tl - (t0 + k * per)) / omur
        k += 1
        if fz > 1.0:
            continue
        r = 20 + rmax * (1 - (1 - fz) ** 1.6)
        a = (1 - fz) ** 1.2
        m = np.zeros(img.shape[:2], np.uint8)
        for (aa, bb) in ((a0, a1), (a0 + 180, a1 + 180)) if kat.get("iki_yan", True) else ((a0, a1),):
            cv2.ellipse(m, (int(pc[0] * 16), int(pc[1] * 16)), (int(r * 16), int(r * 16)), 0, aa, bb, 255,
                        max(2, int(kal * (1.2 - 0.6 * fz))), cv2.LINE_AA, shift=4)
        alfa = np.maximum(alfa, m.astype(np.float32) / 255 * a)
    # vericinin kendisi: nabız atan küçük ışık
    if tl <= t1 + 0.4:
        nb = 0.6 + 0.4 * math.sin(2 * math.pi * tl / per)
        m = np.zeros(img.shape[:2], np.uint8)
        cv2.circle(m, (int(pc[0] * 16), int(pc[1] * 16)), int(11 * 16), 255, -1, cv2.LINE_AA, shift=4)
        alfa = np.maximum(alfa, m.astype(np.float32) / 255 * nb)
    alfa *= giris
    if alfa.max() <= 0:
        return img
    # yumuşak parıltı + net çizgi
    glow = cv2.GaussianBlur(alfa, (0, 0), 7) * 0.9
    toplam = np.clip(np.maximum(alfa, glow), 0, 1)[:, :, None]
    kat_img[:] = renk
    return np.clip(img.astype(np.float32) * (1 - toplam) + kat_img.astype(np.float32) * toplam
                   + 60 * glow[:, :, None], 0, 255).astype(np.uint8)


def renk_uygula(img, kat, tl):
    """'soguk': t0..t1 arasında ışığın soğuması (mavi artar, kırmızı azalır, hafif karartma)."""
    t0, t1 = float(kat.get("t0", 0.0)), float(kat.get("t1", 1.0))
    g = smooth((tl - t0) / max(t1 - t0, 1e-3)) * float(kat.get("guc", 1.0))
    if g <= 0:
        return img
    f = img.astype(np.float32)
    f[:, :, 0] *= 1 + 0.14 * g
    f[:, :, 1] *= 1 - 0.02 * g
    f[:, :, 2] *= 1 - 0.13 * g
    f *= 1 - 0.08 * g
    return np.clip(f, 0, 255).astype(np.uint8)


def parilti_ciz(img, kat, M, W, H, tl):
    """Gözlükte ışık parlaması: t0'da açılıp kapanan dört kollu yıldız + yumuşak hale (toplamalı)."""
    t0, d = float(kat.get("t0", 0.0)), float(kat.get("sure", 0.5))
    u = (tl - t0) / d
    if not (0 <= u <= 1):
        return img
    a = math.sin(math.pi * u) ** 1.5
    p = M @ np.array([kat["merkez"][0] * W, kat["merkez"][1] * H, 1.0])
    L = float(kat.get("boy", 150)) * (0.6 + 0.4 * a)
    m = np.zeros(img.shape[:2], np.float32)
    c = (int(p[0] * 16), int(p[1] * 16))
    for ang, ol in ((0, 1.0), (90, 1.0), (45, 0.45), (135, 0.45)):
        rad = math.radians(ang + 20 * u)
        dx, dy = math.cos(rad) * L * ol, math.sin(rad) * L * ol
        cv2.line(m, (int((p[0] - dx) * 16), int((p[1] - dy) * 16)), (int((p[0] + dx) * 16), int((p[1] + dy) * 16)),
                 1.0, 3, cv2.LINE_AA, shift=4)
    m = cv2.GaussianBlur(m, (0, 0), 1.5) * 1.6
    cv2.circle(m, c, int(L * 0.18 * 16), 1.0, -1, cv2.LINE_AA, shift=4)
    hale = cv2.GaussianBlur(m, (0, 0), 14) * 2.5
    top = np.clip(m + hale, 0, 1.2) * a
    return np.clip(img.astype(np.float32) + 255 * top[:, :, None] * np.array([0.92, 0.97, 1.0], np.float32),
                   0, 255).astype(np.uint8)


def ok_ciz(img, kat, M, W, H, tl):
    t0 = float(kat.get("t0", 0.0))
    if tl < t0:
        return
    g = egri("o", (tl - t0) / max(float(kat.get("buyume", 0.35)), 1e-3))
    a = np.array([kat["bas"][0] * W, kat["bas"][1] * H, 1.0])
    b = np.array([kat["son"][0] * W, kat["son"][1] * H, 1.0])
    pa, pb = M @ a, M @ b
    # varınca hafif nabız
    nab = 0.0 if g < 1 else 0.04 * math.sin(2 * math.pi * 2.0 * (tl - t0))
    uc = pa + (pb - pa) * min(g + nab, 1.06)
    d = uc - pa
    L = float(np.hypot(*d))
    if L < 4:
        return
    u = d / L
    nrm = np.array([-u[1], u[0]])
    k = int(kat.get("kalinlik", 16))
    bas_boy = min(k * 3.2, L * 0.6)
    gov_son = uc - u * bas_boy * 0.8
    uc_poli = np.array([uc + u * 2, uc - u * bas_boy + nrm * bas_boy * 0.75, uc - u * bas_boy - nrm * bas_boy * 0.75])
    for renk, ek in (((0, 0, 0), 9), ((255, 255, 255), 0)):
        cv2.line(img, tuple(np.int32(pa * 16)), tuple(np.int32(gov_son * 16)), renk, k + 2 * ek, cv2.LINE_AA, shift=4)
        poli = uc_poli.copy()
        if ek:
            mrk = poli.mean(axis=0)
            poli = mrk + (poli - mrk) * (1 + ek * 2.2 / bas_boy)
        cv2.fillPoly(img, [np.int32(poli * 16)], renk, cv2.LINE_AA, shift=4)


# ---------------------------------------------------------------- altyazı
NOKTA_SONU = (".", ",", "?", "!", ":", ";")


def altyazi_parcala(kelimeler, cfg, sure):
    en_cok = int(cfg.get("en_cok_kelime", 3))
    harf = int(cfg.get("en_cok_harf", 17))
    bosluk = float(cfg.get("bosluk_kir", 0.28))
    parcalar, cur = [], []
    for w in kelimeler:
        metin = w["word"].strip()
        if not metin:
            continue
        if cur:
            yazi = " ".join(c["word"].strip() for c in cur + [w])
            if (len(cur) >= en_cok or len(yazi) > harf or w["start"] - cur[-1]["end"] > bosluk
                    or cur[-1]["word"].strip().endswith(NOKTA_SONU)):
                parcalar.append(cur)
                cur = []
        cur.append(w)
    if cur:
        parcalar.append(cur)
    # "a / the / in" gibi bağlaçla biten parçanın son kelimesini sonrakine kaydır
    bag = set(cfg.get("bag_kelimeler", "a an the of to in at on and or but with from that is are his her my".split()))
    for i in range(len(parcalar) - 1):
        p, q = parcalar[i], parcalar[i + 1]
        son = p[-1]["word"].strip().lower()
        if (len(p) > 1 and len(q) < en_cok and son in bag
                and q[0]["start"] - p[-1]["end"] <= bosluk
                and len(" ".join(w["word"].strip() for w in [p[-1]] + q)) <= harf):
            q.insert(0, p.pop())
    kuyruk = float(cfg.get("kuyruk", 0.35))
    sonuc = []
    for i, p in enumerate(parcalar):
        bas = p[0]["start"]
        son = p[-1]["end"] + kuyruk
        if i + 1 < len(parcalar):
            son = min(son, parcalar[i + 1][0]["start"])
        son = min(son, sure)
        yazi = " ".join(w["word"].strip() for w in p)
        if not cfg.get("noktalama", False):
            yazi = " ".join(s.rstrip(".,;:") for s in yazi.split())
        if cfg.get("buyuk_harf"):
            yazi = yazi.upper()
        sonuc.append((bas, son, yazi))
    return sonuc


class Altyazi:
    def __init__(self, cfg, kelime_yolu, sure, Wo):
        d = json.loads(Path(kelime_yolu).read_text())
        self.cfg = cfg
        self.parcalar = altyazi_parcala(d["words"], cfg, sure)
        self.Wo = Wo
        self.onbellek = {}
        font = yol(cfg["font"]) if cfg.get("font") else VARSAYILAN_FONT
        if not font.exists():
            print(f"  uyarı: altyazı fontu yok ({font}) -> {VARSAYILAN_FONT}", file=sys.stderr)
            font = VARSAYILAN_FONT
        self.font_yolu = str(font)

    def _goruntu(self, yazi):
        if yazi in self.onbellek:
            return self.onbellek[yazi]
        boy = int(self.cfg.get("boyut", 92))
        kontur = int(self.cfg.get("kontur", 9))
        azami = int(self.cfg.get("azami_genislik", 820))
        while True:
            f = ImageFont.truetype(self.font_yolu, boy)
            try:
                f.set_variation_by_name(self.cfg.get("agirlik", "ExtraBold"))
            except Exception:
                pass
            bb = f.getbbox(yazi, stroke_width=kontur)
            if bb[2] - bb[0] <= azami or boy < 40:
                break
            boy -= 4
        # dikey yerleşimi sabit tutmak için yüksekliği font metriğinden al
        asc, desc = f.getmetrics()
        w = bb[2] - bb[0] + 2 * kontur + 8
        h = asc + desc + 2 * kontur + 8
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        dr.text((kontur + 4 - bb[0], kontur + 4), yazi, font=f, fill=(255, 255, 255, 255),
                stroke_width=kontur, stroke_fill=(0, 0, 0, 255))
        arr = np.asarray(im).astype(np.float32) / 255.0
        self.onbellek[yazi] = arr
        return arr

    def uygula(self, img, t):
        for bas, son, yazi in self.parcalar:
            if bas <= t < son:
                break
        else:
            return img
        arr = self._goruntu(yazi)
        pop = float(self.cfg.get("pop", 0.0))
        if pop > 0 and t - bas < pop:
            k = 0.86 + 0.14 * smooth((t - bas) / pop)
            arr = cv2.resize(arr, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        h, w = arr.shape[:2]
        cx = self.Wo // 2
        cy = int(self.cfg.get("orta_y", 1390))
        x0, y0 = cx - w // 2, cy - h // 2
        roi = img[y0:y0 + h, x0:x0 + w].astype(np.float32)
        a = arr[:, :, 3:4]
        rgb = arr[:, :, 2::-1] * 255.0  # RGBA -> BGR
        img[y0:y0 + h, x0:x0 + w] = np.clip(roi * (1 - a) + rgb * a, 0, 255).astype(np.uint8)
        return img


# ---------------------------------------------------------------- zaman çizgisi
class Montaj:
    def __init__(self, tablo_yolu: Path):
        self.tablo = json.loads(tablo_yolu.read_text())
        self.A = self.tablo["ayar"]
        self.cekimler = [Cekim(d, self.A, tablo_yolu.parent) for d in self.tablo["cekimler"]]
        self.cekimler.sort(key=lambda c: c.bas)
        G = self.A.get("gecis", {})
        self.erime = float(G.get("erime_sure", 0.3))
        self.ucus = float(G.get("ucus_sure", 0.5))
        self.ucus_erime = 0.16
        self.sure = float(self.A.get("sure", self.cekimler[-1].son))
        self.fps = int(self.A["fps"])
        self.altyazi = Altyazi(self.A["altyazi"], yol(self.A["kelimeler"]), self.sure, self.A["genislik"])

    def _cekim_index(self, t):
        for i, c in enumerate(self.cekimler):
            if t < c.son:
                return i
        return len(self.cekimler) - 1

    def _katkilar(self, t):
        """[(i, ağırlık)] — geçiş penceresinde iki çekim."""
        i = self._cekim_index(t)
        C = self.cekimler
        for j in (i, i + 1):  # j: sınırdaki gelen çekim
            if j <= 0 or j >= len(C):
                continue
            T = C[j].bas
            g = C[j].gecis
            if g == "erime":
                h = self.erime / 2
                if T - h <= t < T + h:
                    a = smooth((t - (T - h)) / (2 * h))
                    return [(j - 1, 1 - a), (j, a)]
            elif g == "ucus":
                h = self.ucus_erime / 2
                if T - h <= t < T + h:
                    a = smooth((t - (T - h)) / (2 * h))
                    return [(j - 1, 1 - a), (j, a)]
        return [(i, 1.0)]

    def _ucus_param(self, i, t):
        C = self.cekimler
        h = self.ucus / 2
        cikis = giris = None
        if i + 1 < len(C) and C[i + 1].gecis == "ucus" and t > C[i].son - h:
            cikis = (t - (C[i].son - h)) / h
        if i > 0 and C[i].gecis == "ucus" and t < C[i].bas + h:
            giris = (t - C[i].bas) / h
        return cikis, giris

    def _ucusta_mi(self, t):
        h = self.ucus / 2
        return any(c.gecis == "ucus" and abs(t - c.bas) < h for c in self.cekimler[1:])

    def cekim_kare(self, i, t):
        c = self.cekimler[i]
        cikis, giris = self._ucus_param(i, t)
        return c.ciz(t, cikis, giris).astype(np.float32)

    def kare(self, t):
        # uçuş sırasında hareket bulanıklığı: kare aralığında alt örnekler
        if self._ucusta_mi(t):
            n = int(self.A.get("gecis", {}).get("bulaniklik_ornek", 12))
            perde = float(self.A.get("gecis", {}).get("bulaniklik_perde", 0.5))  # kare aralığının oranı
            alt = [t + perde * ((k + 0.5) / n - 0.5) / self.fps for k in range(n)]
        else:
            alt = [t]
        top = None
        for ts in alt:
            acc = None
            for i, w in self._katkilar(ts):
                if w <= 0:
                    continue
                f = self.cekim_kare(i, ts) * w
                acc = f if acc is None else acc + f
            top = acc if top is None else top + acc
        img = np.clip(top / len(alt) + 0.5, 0, 255).astype(np.uint8)
        return self.altyazi.uygula(img, t)


# ---------------------------------------------------------------- ses
SR = 48000


def ses_oku(p: Path, bas: float = 0.0, sure: float | None = None, af: str | None = None) -> np.ndarray:
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{bas:.4f}"]
    if sure is not None:
        cmd += ["-t", f"{sure:.4f}"]
    cmd += ["-i", str(p)] + (["-af", af] if af else []) + ["-f", "f32le", "-ac", "2", "-ar", str(SR), "-"]
    raw = subprocess.run(cmd, check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def _yerlestir(hedef, x, t):
    i = int(round(t * SR))
    if i < 0:
        x, i = x[-i:], 0
    n = min(len(x), len(hedef) - i)
    if n > 0:
        hedef[i:i + n] += x[:n]


def _rampa(n, bas, son):
    return np.linspace(bas, son, max(n, 1), dtype=np.float32)[:, None]


def ses_plani(A) -> dict | None:
    """ses/plan.json (ses şeridinin biçimi) ya da sade biçim: ses/muzik.wav + ses/sfx.json."""
    ses_dir = yol(A.get("ses_klasoru", "ses"))
    pj = yol(A["ses_plani"]) if A.get("ses_plani") else ses_dir / "plan.json"
    if A.get("ses_plani") and not pj.exists():
        sys.exit(f"ses planı yok: {pj}")
    if pj.exists():
        print(f"ses planı: {pj}", file=sys.stderr)
        return json.loads(pj.read_text())
    plan = {}
    M = A.get("muzik", {})
    for ad in ("muzik.wav", "muzik.mp3"):
        if (ses_dir / ad).exists():
            plan["muzik"] = {"dosya": ad, "seviye_db": M.get("db", -20)}
            break
    if (ses_dir / "sfx.json").exists():
        plan["sfx"] = [{"t": e["t"], "dosya": e["dosya"], "seviye_db": e.get("db", e.get("seviye_db", -6)),
                        **{k: e[k] for k in ("kirp_bas_sn", "kirp_sure_sn", "fade_cikis_sn") if k in e}}
                       for e in json.loads((ses_dir / "sfx.json").read_text())]
    return plan or None


def lufs_olc(x: np.ndarray) -> float | None:
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "info", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
                        "-af", "ebur128=framelog=quiet", "-f", "null", "-"],
                       input=x.astype(np.float32).tobytes(), capture_output=True)
    for satir in r.stderr.decode(errors="ignore").splitlines()[::-1]:
        if satir.strip().startswith("I:"):
            v = float(satir.split()[1])
            return v if v > -70 else None
    return None


def sinirla(x: np.ndarray, tavan: float, w_ms: float = 20.0) -> np.ndarray:
    """İleri bakışlı tepe sınırlayıcı: kazanç = min-filtre (2w) + kutu yumuşatma (w); tavanı aşmaz."""
    g = np.minimum(1.0, tavan / np.maximum(np.abs(x).max(axis=1), 1e-9)).astype(np.float32)
    w = max(int(w_ms / 1000 * SR), 3)
    g = cv2.erode(g.reshape(1, -1), np.ones((1, 2 * w + 1), np.uint8), borderType=cv2.BORDER_REPLICATE)
    g = cv2.blur(g, (w | 1, 1), borderType=cv2.BORDER_REPLICATE).reshape(-1)
    return x * g[:, None]


def konusma_kisma(nar: np.ndarray, kis: float) -> np.ndarray:
    """Konuşma varken müziğe uygulanacak kazanç (ducking): anlatım zarfı -> yumuşatılmış kazanç."""
    e = np.abs(nar.mean(axis=1))
    w = int(0.05 * SR)
    e = np.sqrt(np.convolve(e * e, np.ones(w, np.float32) / w, mode="same"))
    aktif = (e > 10 ** (-40 / 20)).astype(np.float32)
    # 0,25 sn genişlet (kelime arası boşlukta pompalamasın), sonra 80 ms yumuşat
    g = int(0.25 * SR)
    aktif = np.minimum(np.convolve(aktif, np.ones(g, np.float32), mode="same"), 1)
    s = int(0.08 * SR)
    aktif = np.convolve(aktif, np.ones(s, np.float32) / s, mode="same")
    return (1 - aktif * (1 - 10 ** (kis / 20))).astype(np.float32)


def miks(A, sure, cikti: Path, yalniz_anlatim=False):
    """Anlatım + müzik (zarf + konuşmada kısma) + SFX -> float wav. Dönen: kullanılan parça özeti."""
    N = int(round(sure * SR))
    nar = np.zeros((N, 2), np.float32)
    _yerlestir(nar, ses_oku(yol(A["anlatim"]), af=A.get("anlatim_zinciri")), 0.0)
    # plan.json seviyeleri "anlatım 0 dB" kabulüyle yazılır: anlatımı referans yüksekliğe getir
    l_nar = lufs_olc(nar)
    if l_nar is not None:
        nar *= 10 ** ((float(A.get("anlatim_lufs", -16)) - l_nar) / 20)
    plan = None if yalniz_anlatim else ses_plani(A)
    ses_dir = yol(A.get("ses_klasoru", "ses"))
    muz = np.zeros_like(nar)
    sfx = np.zeros_like(nar)
    ozet = ["anlatım"]
    t = np.arange(N, dtype=np.float32) / SR
    if plan and plan.get("muzik") and plan["muzik"].get("parcalar"):
        # S02 biçimi: müzik parçalar listesi (her biri kendi dosyası, dosya_bas_sn, seviye, fade'ler)
        n_par = 0
        for pr in plan["muzik"]["parcalar"]:
            if not pr.get("dosya"):
                continue
            a, b = float(pr["t"]), min(float(pr["bit"]), sure)
            if b <= a:
                continue
            x = ses_oku(ses_dir / pr["dosya"], float(pr.get("dosya_bas_sn", 0.0)), b - a)
            n = len(x)
            # seviye: sabit seviye_db ya da seviye_noktalari [[t_global, db], ...] arası doğrusal
            tt = a + np.arange(n, dtype=np.float32) / SR
            noktalar = pr.get("seviye_noktalari")
            if noktalar:
                ts = [float(p[0]) for p in noktalar]
                ds = [float(p[1]) for p in noktalar]
                lv = np.interp(tt, ts, ds).astype(np.float32)
            else:
                lv = np.full(n, float(pr.get("seviye_db", -20)), np.float32)
            x *= (10 ** (lv / 20))[:, None]
            fi = min(int(float(pr.get("fade_giris_sn", 0.01)) * SR), n)
            fo = min(int(float(pr.get("fade_cikis_sn", 0.01)) * SR), n)
            if fi:
                x[:fi] *= _rampa(fi, 0, 1)
            if fo:
                x[-fo:] *= _rampa(fo, 1, 0)
            _yerlestir(muz, x, a)
            n_par += 1
        kis = float(A.get("muzik", {}).get("konusmada_kis_db", -6))
        if kis < 0:
            muz *= konusma_kisma(nar, kis)[:, None]
        ozet.append(f"müzik {n_par} parça")
    elif plan and plan.get("muzik"):
        P = plan["muzik"]
        ofs = float(P.get("baslangic_ofset_sn", 0.0))
        m = ses_oku(ses_dir / P["dosya"], ofs, sure)
        _yerlestir(muz, m, 0.0)
        # seviye eğrisi (dB): azalt/artir/cikis olayları sırayla
        lv = np.full(N, float(P.get("seviye_db", -20)), np.float32)
        for f in sorted(P.get("fade", []), key=lambda f: f["t"]):
            if f.get("tur") in ("azalt", "artir", "cikis"):
                t0, d = float(f["t"]), max(float(f.get("sure_sn", 0.5)), 1e-3)
                hed = float(f.get("hedef_db", -80))
                i0 = int(t0 * SR)
                if i0 >= N:
                    continue
                cur = lv[i0]
                i1 = min(int((t0 + d) * SR), N)
                lv[i0:i1] = np.linspace(cur, hed, i1 - i0, dtype=np.float32)
                lv[i1:] = hed
        kaz = 10 ** (lv / 20)
        # kes aralıkları: tam_miks_cikis / tam_miks_giris süreleriyle yumuşak sustur
        mask = np.ones(N, np.float32)
        for a, b in P.get("kes", []):
            dc = float(next((f.get("sure_sn", 0.05) for f in P.get("fade", []) if f.get("tur") == "tam_miks_cikis"
                             and abs(f["t"] - a) < 0.05), 0.05))
            dg = float(next((f.get("sure_sn", 0.05) for f in P.get("fade", []) if f.get("tur") == "tam_miks_giris"
                             and abs(f["t"] - b) < 0.05), 0.05))
            mask = np.minimum(mask, np.clip(np.maximum((a - t) / dc, (t - b) / dg), 0, 1))
        muz *= (kaz * mask)[:, None]
        for st in P.get("stem_araliklari", []):
            a, b = float(st["bas"]), float(st["bit"])
            x = ses_oku(ses_dir / st["dosya"], ofs + a, b - a)
            x *= 10 ** (float(st.get("seviye_db", -24)) / 20)
            fi, fo = int(float(st.get("fade_giris_sn", 0.02)) * SR), int(float(st.get("fade_cikis_sn", 0.02)) * SR)
            if fi:
                x[:fi] *= _rampa(min(fi, len(x)), 0, 1)
            if fo:
                x[-fo:] *= _rampa(min(fo, len(x)), 1, 0)
            _yerlestir(muz, x, a)
        # konuşmada kısma (ducking): anlatım zarfı -> yumuşatılmış kazanç
        kis = float(A.get("muzik", {}).get("konusmada_kis_db", -6))
        if kis < 0:
            muz *= konusma_kisma(nar, kis)[:, None]
        ozet.append(f"müzik {P['dosya']} ({len(P.get('stem_araliklari', []))} stem)")
    if plan and plan.get("sfx"):
        for e in plan["sfx"]:
            x = ses_oku(ses_dir / e["dosya"], float(e.get("kirp_bas_sn", 0.0)), e.get("kirp_sure_sn"))
            x *= 10 ** (float(e.get("seviye_db", -6)) / 20)
            n5 = min(max(int(0.005 * SR), int(float(e.get("fade_giris_sn", 0.0)) * SR)), len(x))
            x[:n5] *= _rampa(n5, 0, 1)
            fo = min(int(float(e.get("fade_cikis_sn", 0.01)) * SR), len(x))
            if fo:
                x[-fo:] *= _rampa(fo, 1, 0)
            _yerlestir(sfx, x, float(e["t"]))
        ozet.append(f"{len(plan['sfx'])} SFX")
    toplam = nar + muz + sfx
    hedef_lufs = float(A.get("ses_lufs", -14))
    lufs = lufs_olc(toplam)
    if lufs is not None:
        toplam *= 10 ** ((hedef_lufs - lufs) / 20)
        ozet.append(f"miks {lufs:.1f} -> {hedef_lufs:.0f} LUFS")
    tepe = float(np.abs(toplam).max())
    toplam = sinirla(toplam, 10 ** (-1.5 / 20))
    cikti.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
                    "-c:a", "pcm_s24le", str(cikti)], input=toplam.astype(np.float32).tobytes(), check=True)
    ozet.append(f"tepe {20 * math.log10(max(tepe, 1e-9)):.1f} dBFS (limiter öncesi)")
    return ", ".join(ozet)


# ---------------------------------------------------------------- ana
def main():
    global TEMEL
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tablo_arg", nargs="?", default=None, metavar="TABLO",
                    help="cekimler.json ya da iş klasörü (varsayılan ./cekimler.json)")
    ap.add_argument("--tablo", default=None, help="TABLO ile aynı (eski kullanım)")
    ap.add_argument("--bas", type=float, default=0.0)
    ap.add_argument("--son", type=float, default=None)
    ap.add_argument("--cikti", default=None, help="çıktı yolu (göreliyse çalışılan klasöre göre)")
    ap.add_argument("--kare", default=None, help="virgüllü saniyeler; yalnız PNG yazar (kontrol/)")
    ap.add_argument("--sayfa", type=int, default=None, help="eşit aralıklı N kare + kontrol/sayfa.jpg ızgarası")
    ap.add_argument("--ara", default=None, help="ara çıktı klasörü (miks.wav, kontrol/); varsayılan tablonun klasörü")
    ap.add_argument("--crf", type=int, default=17)
    ap.add_argument("--yalniz-anlatim", action="store_true", help="müzik/SFX'i atla")
    ap.add_argument("--ses-plani", default=None, help="ayar.ses_plani yerine bu plan (tabloya göre)")
    a = ap.parse_args()

    cwd = Path.cwd()
    cikti_arg = (cwd / a.cikti).resolve() if a.cikti and not Path(a.cikti).is_absolute() else a.cikti
    ara_dir = (cwd / a.ara).resolve() if a.ara else None
    tablo = tablo_bul(a.tablo_arg or a.tablo)
    TEMEL = tablo.parent
    ara_dir = ara_dir or TEMEL
    print(f"tablo: {tablo}", file=sys.stderr)

    m = Montaj(tablo)
    A = m.A
    if a.ses_plani:
        A["ses_plani"] = a.ses_plani
    Wo, Ho, fps = A["genislik"], A["yukseklik"], m.fps
    for c in m.cekimler:
        kaynak = f"KLİP {c.kaynak.p.parent.name}/{c.kaynak.p.name}" if c.klip_var else "kare " + str(c.d.get("kare"))
        if c.hareket and not c.klip_var:
            kaynak += "  (HAREKET klibi yok -> kod kamera)"
        print(f"çekim {c.no:2d} {c.bas:6.2f}-{c.son:6.2f} {c.gecis:5s} {kaynak}", file=sys.stderr)

    if a.kare or a.sayfa:
        out_dir = ara_dir / "kontrol"
        out_dir.mkdir(parents=True, exist_ok=True)
        if a.sayfa:
            zamanlar = [round((i + 0.5) * m.sure / a.sayfa, 2) for i in range(a.sayfa)]
        else:
            zamanlar = [float(s) for s in a.kare.split(",")]
        kucuk = []
        for t in zamanlar:
            img = m.kare(t)
            p = out_dir / f"t{t:06.2f}.png"
            cv2.imwrite(str(p), img)
            print(p)
            if a.sayfa:
                k = cv2.resize(img, (Wo // 4, Ho // 4), interpolation=cv2.INTER_AREA)
                cv2.putText(k, f"{t:.1f}s", (8, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 4, cv2.LINE_AA)
                cv2.putText(k, f"{t:.1f}s", (8, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2, cv2.LINE_AA)
                kucuk.append(k)
        if kucuk:
            sut = 4
            while len(kucuk) % sut:
                kucuk.append(np.zeros_like(kucuk[0]))
            satirlar = [np.hstack(kucuk[i:i + sut]) for i in range(0, len(kucuk), sut)]
            sp = out_dir / "sayfa.jpg"
            cv2.imwrite(str(sp), np.vstack(satirlar), [cv2.IMWRITE_JPEG_QUALITY, 88])
            print(sp)
        return

    bas = a.bas
    son = a.son if a.son is not None else m.sure
    cikti = Path(cikti_arg) if cikti_arg else yol(A["cikti"])
    if cikti_arg is None and (bas > 0 or son < m.sure):
        cikti = cikti.with_name(f"{cikti.stem}_{bas:g}-{son:g}{cikti.suffix}")
    n0, n1 = int(round(bas * fps)), int(round(son * fps))
    miks_yolu = ara_dir / "ara" / "miks.wav" if not a.ara else ara_dir / "miks.wav"
    print("ses: " + miks(A, m.sure, miks_yolu, a.yalniz_anlatim), file=sys.stderr)
    cmd = ["ffmpeg", "-v", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{Wo}x{Ho}", "-r", str(fps), "-i", "-",
           "-ss", f"{bas:.3f}", "-i", str(miks_yolu), "-map", "0:v", "-map", "1:a",
           "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
           "-c:v", "libx264", "-preset", "medium", "-crf", str(a.crf),
           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
           "-c:a", "aac", "-b:a", "192k", "-t", f"{(n1 - n0) / fps:.3f}", "-movflags", "+faststart", str(cikti)]
    cikti.parent.mkdir(parents=True, exist_ok=True)
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for fi in range(n0, n1):
            pr.stdin.write(m.kare(fi / fps).tobytes())
            if (fi - n0) % 150 == 0:
                print(f"  kare {fi}/{n1}", file=sys.stderr)
    finally:
        pr.stdin.close()
        rc = pr.wait()
    if rc:
        sys.exit(f"ffmpeg hata {rc}")
    print(cikti)


if __name__ == "__main__":
    main()
