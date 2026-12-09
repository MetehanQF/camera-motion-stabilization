"""
Testleri çalıştırır ve sayısal sonuçları testler/olcum_sonuclari.md dosyasına yazar.

1) Sentetik senaryolar (test_videosu_olustur.py ile üretilir):
   Kameranın GERÇEK hareketi bilindiği için, stabil videodaki kameranın
   "kameramanın istediği" yoldan ne kadar saptığı doğrudan ölçülür.
2) Gerçek yayın videosu (gercek_video klasöründe varsa):
   Gerçek hareket bilinmez; titreme, algoritmanın kendi hareket tahminiyle
   ölçülür. Ayrıca videoya bilinen yapay titreme eklenip ne kadarının
   giderildiği ölçülür.

Ölçütler (ekran pikseli, derece, yüzde):
  Titreme : hatanın kareden kareye değişiminin RMS'i  (küçük = sarsıntısız)
  Sapma   : istenen kamera yolundan farkın RMS'i      (küçük = bilinçli pan/tilt/zoom korunmuş)
"""

import os

import cv2
import numpy as np

import stabilizer
import test_videosu_olustur as uretici

YARICAP = 30
KIRPMA = 1.08

SENARYOLAR = [
    # (klasör adı, açıklama, video_uret ayarları)
    ("1_sadece_pan_titremesi", "Sadece X (pan) titremesi", dict(titreme=(6, 0, 0, 0))),
    ("2_sadece_tilt_titremesi", "Sadece Y (tilt) titremesi", dict(titreme=(0, 6, 0, 0))),
    ("3_sadece_zoom_titremesi", "Sadece zoom titremesi", dict(titreme=(0, 0, 0, 0.006))),
    ("4_sadece_donme_titremesi", "Sadece dönme titremesi", dict(titreme=(0, 0, 0.6, 0))),
    ("5_birlesik", "Pan+tilt+dönme+zoom titremesi (ana test videosu)", dict()),
    ("6_kalabalik_on_plan", "Birleşik + görüntünün çoğunu kaplayan oyuncu grubu", dict(kalabalik=True)),
    ("7_dokusuz_arka_plan", "Birleşik + dokusuz (düz yeşil) saha", dict(dokulu=False)),
    ("8_ani_sahne_gecisi", "Birleşik + videonun ortasında sahne geçişi", dict(sahne_gecisi=True)),
    ("9_zaten_stabil", "Titreme yok, sadece bilinçli pan/tilt/zoom", dict(titreme=(0, 0, 0, 0))),
]


# ---------------- Yardımcı matematik ----------------
def h3(m):
    """2x3 matrisi 3x3 homojen matrise çevirir."""
    return np.vstack([m, [0, 0, 1]])


def merkez_zoom(oran, w, h):
    """Görüntü merkezine göre ölçekleme matrisi (3x3)."""
    return h3(cv2.getRotationMatrix2D((w / 2, h / 2), 0, oran))


def hata_parametreleri(E, w, h):
    """Bir hata matrisini [x px, y px, açı derece, zoom %] olarak ifade eder.
    x, y: ekran merkezindeki noktanın ne kadar kaydığı."""
    p = E @ [w / 2, h / 2, 1]
    return [p[0] - w / 2, p[1] - h / 2,
            np.degrees(np.arctan2(E[1, 0], E[0, 0])),
            (np.hypot(E[0, 0], E[1, 0]) - 1) * 100]


def rms(x, eksen=0):
    return np.sqrt(np.mean(np.square(x), axis=eksen))


def titreme_ve_sapma(hatalar, haric=()):
    """hatalar: her kare için [x, y, açı, zoom] hata. haric: sahne geçişi gibi
    titreme hesabına katılmayacak kare geçişleri."""
    d = np.delete(np.diff(hatalar, axis=0), list(haric), axis=0)
    return rms(d), rms(hatalar), np.abs(hatalar[:, :2]).max(axis=0)


def duzeltmeler(yorunge, yumusak, w, h, kirpma):
    """stabilizer'ın her kareye uyguladığı 3x3 düzeltme matrisleri."""
    return [h3(stabilizer.duzeltme_matrisi(f, w, h, kirpma)).astype(float)
            for f in yumusak - yorunge]


# ---------------- 1) Sentetik senaryolar ----------------
def sentetik_test(klasor, ayarlar, ana_test=False):
    """Bir senaryo videosu üretir, stabilize eder ve gerçek değerle karşılaştırır."""
    if ana_test:   # ana test videosu proje klasöründe durur (README'deki örnek)
        orijinal = "test_video.mp4"
        yanyana, grafik = "test_video_yanyana.mp4", "test_video_yorunge.png"
    else:
        os.makedirs(klasor, exist_ok=True)
        orijinal = os.path.join(klasor, "orijinal.mp4")
        yanyana = os.path.join(klasor, "yanyana.mp4")
        grafik = os.path.join(klasor, "yorunge.png")
    uretici.video_uret(orijinal, **ayarlar)
    gercek = np.load(orijinal.replace(".mp4", "_gercek.npz"))
    kamera, istenen, gecis = gercek["kamera"], gercek["istenen"], int(gercek["gecis"])
    w, h = uretici.W, uretici.H

    yorunge, yumusak, gecersizler = stabilizer.stabilize_et(
        orijinal, yanyana, YARICAP, KIRPMA, yan_yana=True)
    stabilizer.grafik_kaydet(yorunge, yumusak, grafik, gecersizler)
    if ana_test:
        stabilizer.stabilize_et(orijinal, "test_video_stabil.mp4", YARICAP, KIRPMA, yan_yana=False)

    # Hata = (gerçekleşen kamera) x (istenen kamera)^-1 ; mükemmel sonuçta birim matris
    K_ters = np.linalg.inv(merkez_zoom(KIRPMA, w, h))   # kenar zoom'u hesaba katma
    D = duzeltmeler(yorunge, yumusak, w, h, KIRPMA)
    ham, stabil = [], []
    for i in range(len(kamera)):
        ist_ters = np.linalg.inv(h3(istenen[i]))
        ham.append(hata_parametreleri(h3(kamera[i]) @ ist_ters, w, h))
        stabil.append(hata_parametreleri(K_ters @ D[i] @ h3(kamera[i]) @ ist_ters, w, h))
    haric = [gecis - 1] if gecis > 0 else []

    # Hareket tahmininin doğruluğu: tahmin edilen kareler arası hareket - gerçek hareket
    tahmin = np.diff(yorunge, axis=0)
    tahmin_hatasi = []
    for i in range(len(tahmin)):
        if i in gecersizler or i in haric:
            continue
        g = hata_parametreleri(h3(kamera[i + 1]) @ np.linalg.inv(h3(kamera[i])), w, h)
        t = [tahmin[i, 0], tahmin[i, 1], np.degrees(tahmin[i, 2]), (np.exp(tahmin[i, 3]) - 1) * 100]
        tahmin_hatasi.append(np.subtract(t, g))
    return dict(ham=titreme_ve_sapma(np.array(ham), haric),
                stabil=titreme_ve_sapma(np.array(stabil), haric),
                tahmin=rms(np.array(tahmin_hatasi)) if tahmin_hatasi else None,
                gecersiz=len(gecersizler), gecis=gecis,
                gecis_bulundu=(gecis - 1) in gecersizler if gecis > 0 else None)


# ---------------- 2) Gerçek video ----------------
def tahmini_titreme(hareketler, gecersizler):
    """Kareler arası hareketin değişiminin RMS'i: [x px, y px, açı derece, zoom %]."""
    h = hareketler.copy()
    h[:, 2] = np.degrees(h[:, 2])
    h[:, 3] = (np.exp(h[:, 3]) - 1) * 100
    haric = set(gecersizler) | {g - 1 for g in gecersizler}
    d = np.delete(np.diff(h, axis=0), [i for i in haric if 0 <= i < len(h) - 1], axis=0)
    return rms(d)


def yapay_titreme_ekle(giris, cikis, tohum=7):
    """Gerçek videoya bilinen rastgele titreme ekler. Eklenen matrisleri döndürür."""
    rng = np.random.default_rng(tohum)
    video = cv2.VideoCapture(giris)
    w = int(video.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(video.get(cv2.CAP_PROP_FRAME_HEIGHT))
    yaz = cv2.VideoWriter(cikis, cv2.VideoWriter_fourcc(*"mp4v"),
                          video.get(cv2.CAP_PROP_FPS), (w, h))
    eklenen = []
    while True:
        ok, kare = video.read()
        if not ok:
            break
        aci = rng.normal(0, 0.4)
        m = cv2.getRotationMatrix2D((w / 2, h / 2), aci, 1 + rng.normal(0, 0.004))
        m[0, 2] += rng.normal(0, 8)
        m[1, 2] += rng.normal(0, 8)
        yaz.write(cv2.warpAffine(kare, m, (w, h), borderMode=cv2.BORDER_REPLICATE))
        eklenen.append(h3(m))
    video.release()
    yaz.release()
    return eklenen, w, h


def gercek_video_testi(klip, klasor):
    """Doğal yayın videosu: stabil çıktı + tahmine dayalı titreme ölçümü."""
    os.makedirs(klasor, exist_ok=True)
    stabil = os.path.join(klasor, "stabil.mp4")
    yanyana = os.path.join(klasor, "yanyana.mp4")
    yorunge, yumusak, gecersizler = stabilizer.stabilize_et(klip, stabil, YARICAP, KIRPMA, yan_yana=False)
    stabilizer.stabilize_et(klip, yanyana, YARICAP, KIRPMA, yan_yana=True)
    stabilizer.grafik_kaydet(yorunge, yumusak, os.path.join(klasor, "yorunge.png"), gecersizler)

    h_orj, g_orj = stabilizer.hareketleri_hesapla(klip)
    h_stb, g_stb = stabilizer.hareketleri_hesapla(stabil)
    gecerli = [i for i in range(len(h_orj)) if i not in g_orj]
    return dict(orijinal=tahmini_titreme(h_orj, g_orj), stabil=tahmini_titreme(h_stb, g_stb),
                gecersiz=len(gecersizler), kare=len(yorunge),
                pan_orj=h_orj[gecerli, 0].sum(), pan_stb=h_stb[gecerli, 0].sum(),
                tilt_orj=h_orj[gecerli, 1].sum(), tilt_stb=h_stb[gecerli, 1].sum())


def yapay_titreme_testi(klip, klasor):
    """Gerçek videoya bilinen titreme eklenir. Stabilizasyon sonucu, titremesiz
    videonun stabilizasyon sonucuyla karşılaştırılır; fark = giderilemeyen titreme."""
    os.makedirs(klasor, exist_ok=True)
    titrek = os.path.join(klasor, "orijinal_yapay_titremeli.mp4")
    eklenen, w, h = yapay_titreme_ekle(klip, titrek)
    y1, ym1, _ = stabilizer.stabilize_et(titrek, os.path.join(klasor, "yanyana.mp4"),
                                         YARICAP, KIRPMA, yan_yana=True)
    stabilizer.grafik_kaydet(y1, ym1, os.path.join(klasor, "yorunge.png"))
    hareket, gecersiz = stabilizer.hareketleri_hesapla(klip)
    y0, ym0 = stabilizer.yorunge_hesapla(hareket, gecersiz, YARICAP)

    D1 = duzeltmeler(y1, ym1, w, h, 1.0)
    D0 = duzeltmeler(y0, ym0, w, h, 1.0)
    n = min(len(D0), len(D1), len(eklenen))
    once = np.array([hata_parametreleri(eklenen[i], w, h) for i in range(n)])
    kalan = np.array([hata_parametreleri(D1[i] @ eklenen[i] @ np.linalg.inv(D0[i]), w, h)
                      for i in range(n)])
    return dict(once=titreme_ve_sapma(once), sonra=titreme_ve_sapma(kalan))


# ---------------- Rapor ----------------
def satir(ad, deger, ondalik=(2, 2, 3, 3)):
    return f"| {ad} | " + " | ".join(f"{v:.{o}f}" for v, o in zip(deger, ondalik)) + " |"


def main():
    satirlar = ["# Ölçüm sonuçları (testleri_calistir.py tarafından üretildi)", "",
                f"Ayarlar: yumuşatma yarıçapı = {YARICAP} kare, kenar zoom = {KIRPMA}", "",
                "## 1. Sentetik senaryolar (gerçek kamera hareketiyle karşılaştırma)", "",
                "Birimler: x, y = ekran pikseli; açı = derece; zoom = yüzde.", ""]
    for i, (klasor, aciklama, ayarlar) in enumerate(SENARYOLAR):
        print("Senaryo:", klasor)
        ana = klasor == "5_birlesik"
        s = sentetik_test(os.path.join("testler", klasor), ayarlar, ana_test=ana)
        konum = "proje klasörü (test_video*.mp4)" if ana else f"testler/{klasor}/"
        satirlar += [f"### {klasor}: {aciklama}", "", f"Dosyalar: {konum}", "",
                     "| | x | y | açı | zoom |", "|---|---|---|---|---|",
                     satir("Titreme - orijinal", s["ham"][0]),
                     satir("Titreme - stabil", s["stabil"][0]),
                     satir("Sapma (RMS) - orijinal", s["ham"][1]),
                     satir("Sapma (RMS) - stabil", s["stabil"][1]),
                     satir("Hareket tahmin hatası (RMS)", s["tahmin"]) if s["tahmin"] is not None
                     else "| Hareket tahmin hatası | - | - | - | - |", "",
                     f"- En büyük sapma (x, y) - orijinal: {s['ham'][2][0]:.1f}, {s['ham'][2][1]:.1f} px;"
                     f" stabil: {s['stabil'][2][0]:.1f}, {s['stabil'][2][1]:.1f} px",
                     f"- Güvenilmez bulunan kare geçişi sayısı: {s['gecersiz']} / {uretici.KARE - 1}"]
        if s["gecis"] > 0:
            satirlar.append(f"- Sahne geçişi (kare {s['gecis']}) tespit edildi mi: "
                            f"{'evet' if s['gecis_bulundu'] else 'hayır'}")
        satirlar.append("")

    klasor = "gercek_video"
    klipler = sorted(f for f in os.listdir(klasor) if f.endswith(".mp4")) if os.path.isdir(klasor) else []
    if klipler:
        satirlar += ["## 2. Gerçek yayın videosu", "",
                     "Gerçek hareket bilinmediği için titreme algoritmanın kendi tahminiyle ölçülmüştür "
                     "(kareler arası hareketin değişiminin RMS'i).", ""]
    for klip in klipler:
        ad = os.path.splitext(klip)[0]
        print("Gerçek video:", klip)
        g = gercek_video_testi(os.path.join(klasor, klip), os.path.join("testler", "gercek_" + ad))
        satirlar += [f"### {klip} (doğal kamera hareketi)", "", f"Dosyalar: testler/gercek_{ad}/", "",
                     "| | x | y | açı | zoom |", "|---|---|---|---|---|",
                     satir("Titreme (tahmini) - orijinal", g["orijinal"]),
                     satir("Titreme (tahmini) - stabil", g["stabil"]), "",
                     f"- Kare sayısı: {g['kare']}, güvenilmez kare geçişi: {g['gecersiz']}",
                     f"- Toplam yatay kamera hareketi (pan): orijinal {g['pan_orj']:.0f} px, "
                     f"stabil {g['pan_stb']:.0f} px",
                     f"- Toplam dikey kamera hareketi (tilt): orijinal {g['tilt_orj']:.0f} px, "
                     f"stabil {g['tilt_stb']:.0f} px", ""]
        if klip.startswith("klip1"):
            print("Yapay titreme testi:", klip)
            y = yapay_titreme_testi(os.path.join(klasor, klip),
                                    os.path.join("testler", "gercek_" + ad + "_yapay_titreme"))
            satirlar += [f"### {klip} + bilinen yapay titreme", "",
                         f"Dosyalar: testler/gercek_{ad}_yapay_titreme/", "",
                         "Eklenen titreme ile, stabilizasyondan sonra kalan kısmı (titremesiz videonun "
                         "stabil sonucuna göre fark) karşılaştırılır.", "",
                         "| | x | y | açı | zoom |", "|---|---|---|---|---|",
                         satir("Titreme - eklenen", y["once"][0]),
                         satir("Titreme - stabilizasyon sonrası kalan", y["sonra"][0]),
                         satir("Sapma (RMS) - eklenen", y["once"][1]),
                         satir("Sapma (RMS) - kalan", y["sonra"][1]), ""]

    with open(os.path.join("testler", "olcum_sonuclari.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(satirlar))
    print("testler/olcum_sonuclari.md yazildi.")


if __name__ == "__main__":
    main()
