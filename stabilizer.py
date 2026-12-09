"""
Kamera Hareket Stabilizasyonu (Camera Motion Stabilization)

Yöntem (arka plan öznitelikleri ile):
  1) Her karede köşe noktaları (Shi-Tomasi) bulunur.
  2) Bu noktalar bir sonraki karede optik akış (Lucas-Kanade) ile takip edilir.
  3) RANSAC ile benzerlik dönüşümü (öteleme + dönme + ölçek) hesaplanır.
     RANSAC, hareket eden ön plan nesnelerine (oyuncu, araba vb.) ait noktaları
     "aykırı değer" olarak atar; böylece sadece ARKA PLAN noktaları kullanılır.
     - Öteleme (dx, dy) -> pan / tilt
     - Ölçek (s)        -> zoom
     - Açı (a)          -> kamera dönmesi
  4) Kareler boyunca toplam hareket (yörünge) çıkarılır ve hareketli ortalama
     ile yumuşatılır. Yumuşak kısım = kameramanın İSTEDİĞİ pan/tilt/zoom,
     aradaki fark = istenmeyen titreme.
  5) Her kare, titremeyi yok edecek şekilde ters yönde bükülür (warpAffine).
"""

import os

import cv2
import numpy as np

# Bir kare geçişindeki hareketin güvenilir sayılması için sınırlar.
# Bunlar aşılırsa (sahne geçişi, dokusuz görüntü, hatalı eşleşme) o geçişteki
# hareket kullanılmaz.
EN_AZ_NOKTA = 10                  # en az bu kadar nokta / arka plan eşleşmesi gerekli
EN_FAZLA_KAYMA = 0.25             # bir karede görüntü boyunun en fazla %25'i kadar kayma
EN_FAZLA_ACI = np.radians(5)      # bir karede en fazla 5 derece dönme
EN_FAZLA_ZOOM = np.log(1.10)      # bir karede en fazla %10 zoom


def hareket_tahmin_et(onceki_gri, simdiki_gri):
    """İki kare arasındaki kamera hareketini [dx, dy, açı, log(ölçek)] olarak
    ve RANSAC'ın kabul ettiği arka plan nokta sayısını döndürür.
    Güvenilir bir hareket bulunamazsa hareket yerine None döner."""
    h, w = onceki_gri.shape
    noktalar = cv2.goodFeaturesToTrack(onceki_gri, maxCorners=300,
                                       qualityLevel=0.01, minDistance=20,
                                       blockSize=3)
    if noktalar is None or len(noktalar) < EN_AZ_NOKTA:
        return None, 0           # dokusuz görüntü: köşe bulunamadı

    yeni_noktalar, durum, _ = cv2.calcOpticalFlowPyrLK(onceki_gri, simdiki_gri,
                                                       noktalar, None)
    if yeni_noktalar is None:
        return None, 0
    durum = durum.reshape(-1) == 1
    p0 = noktalar[durum]
    p1 = yeni_noktalar[durum]
    if len(p0) < EN_AZ_NOKTA:
        return None, 0           # noktaların çoğu takip edilemedi

    # Koordinatları görüntü merkezine göre al (dönme/zoom merkezden olsun)
    merkez = np.array([w / 2, h / 2], np.float32)
    p0 = p0 - merkez
    p1 = p1 - merkez

    # RANSAC ile arka plan hareketini bul (ön plan noktaları elenir)
    m, icdekiler = cv2.estimateAffinePartial2D(p0, p1, method=cv2.RANSAC,
                                               ransacReprojThreshold=3.0)
    if m is None:
        return None, 0
    icdeki_sayisi = int(icdekiler.sum())

    # m = [[s*cos(a), -s*sin(a), dx],
    #      [s*sin(a),  s*cos(a), dy]]
    dx = m[0, 2]
    dy = m[1, 2]
    aci = np.arctan2(m[1, 0], m[0, 0])
    log_olcek = np.log(np.sqrt(m[0, 0] ** 2 + m[1, 0] ** 2))

    # Çok az arka plan eşleşmesi veya fiziksel olarak mantıksız büyük hareket:
    # büyük ihtimalle sahne geçişi ya da yanlış eşleşme -> kullanma
    if (icdeki_sayisi < EN_AZ_NOKTA
            or abs(dx) > EN_FAZLA_KAYMA * w or abs(dy) > EN_FAZLA_KAYMA * h
            or abs(aci) > EN_FAZLA_ACI or abs(log_olcek) > EN_FAZLA_ZOOM):
        return None, icdeki_sayisi
    return [dx, dy, aci, log_olcek], icdeki_sayisi


def yumusat(yorunge, yaricap):
    """Yörüngeyi hareketli ortalama filtresi ile yumuşatır."""
    pencere = 2 * yaricap + 1
    filtre = np.ones(pencere) / pencere
    sonuc = np.copy(yorunge)
    for i in range(yorunge.shape[1]):
        # Uçlarda ortalama için yeterli kare yok. Diziyi uç noktaya göre ters
        # yansıtarak uzatıyoruz ("odd reflect"): kamera o hızla gitmeye devam
        # ediyormuş gibi. Böylece pan sürerken başta/sonda kayma oluşmaz.
        genis = np.pad(yorunge[:, i], (yaricap, yaricap), mode="reflect",
                       reflect_type="odd")
        sonuc[:, i] = np.convolve(genis, filtre, mode="valid")
    return sonuc


def yorunge_hesapla(hareketler, gecersizler, yaricap):
    """Kareler arası hareketleri toplayarak kamera yörüngesini bulur ve yumuşatır.
    gecersizler: güvenilir hareket bulunamayan geçişlerin numaraları. Bu
    noktalarda (ör. sahne geçişi) yörünge parçalara ayrılır ve her parça ayrı
    yumuşatılır; böylece iki farklı sahnenin hareketi birbirine karışmaz."""
    # İlk karenin konumu 0 kabul edilir, sonra hareketler toplanır.
    # (Toplama, kareler arası açı/zoom küçük olduğu için iyi bir yaklaşımdır.)
    yorunge = np.vstack([np.zeros(4), np.cumsum(hareketler, axis=0)])
    yumusak = np.zeros_like(yorunge)
    sinirlar = [0] + [i + 1 for i in gecersizler] + [len(yorunge)]
    for bas, son in zip(sinirlar[:-1], sinirlar[1:]):
        if son > bas:
            yumusak[bas:son] = yumusat(yorunge[bas:son], yaricap)
    return yorunge, yumusak


def duzeltme_matrisi(fark, w, h, kirpma):
    """Yörünge farkını (dx, dy, açı, log ölçek) kareye uygulanacak 2x3
    matrise çevirir. Dönme ve ölçek görüntü merkezine göre uygulanır.
    kirpma: siyah kenarları gizlemek için ek yakınlaştırma oranı. Önce düzeltme,
    sonra merkezden zoom yapıldığı için öteleme de kirpma ile çarpılır."""
    dx, dy, aci, log_s = fark
    s = np.exp(log_s) * kirpma
    a = s * np.cos(aci)
    b = s * np.sin(aci)
    dx, dy = dx * kirpma, dy * kirpma
    cx, cy = w / 2, h / 2
    # x' = R*(x - c) + c + t
    return np.array([[a, -b, cx - a * cx + b * cy + dx],
                     [b,  a, cy - b * cx - a * cy + dy]], np.float32)


def video_ac(yol):
    """Videoyu açar; açılamazsa anlaşılır bir hata verir."""
    video = cv2.VideoCapture(yol)
    if not video.isOpened():
        raise IOError("Video açılamadı. Dosya bozuk veya desteklenmeyen "
                      "bir biçimde olabilir:\n" + yol)
    return video


def hareketleri_hesapla(giris_yolu, ilerleme=None):
    """1. geçiş: videonun her iki ardışık karesi arasındaki hareketi ölçer.
    Dönüş: (hareketler dizisi, güvenilmez geçişlerin listesi).
    ilerleme False döndürürse (kullanıcı iptal etti) (None, None) döner."""
    video = video_ac(giris_yolu)
    try:
        n = int(video.get(cv2.CAP_PROP_FRAME_COUNT))
        ok, onceki = video.read()
        if not ok:
            raise IOError("Videodan kare okunamadı. Dosya bozuk olabilir.")
        onceki_gri = cv2.cvtColor(onceki, cv2.COLOR_BGR2GRAY)

        hareketler, gecersizler = [], []
        while True:
            ok, kare = video.read()
            if not ok:
                break
            gri = cv2.cvtColor(kare, cv2.COLOR_BGR2GRAY)
            hareket, _ = hareket_tahmin_et(onceki_gri, gri)
            if hareket is None:
                # Güvenilir hareket yok: "kamera hareket etmedi" kabul et
                gecersizler.append(len(hareketler))
                hareket = [0, 0, 0, 0]
            hareketler.append(hareket)
            onceki_gri = gri
            yuzde = min(50, 50 * len(hareketler) / max(n, 1))
            if ilerleme and ilerleme(yuzde, "Hareket analiz ediliyor...") is False:
                return None, None
    finally:
        video.release()

    if len(hareketler) == 0:
        raise IOError("Video çok kısa (en az 2 kare gerekli).")
    return np.array(hareketler, dtype=np.float64), gecersizler


def stabilize_et(giris_yolu, cikis_yolu, yaricap=30, kirpma=1.08,
                 yan_yana=True, ilerleme=None, onizleme=None):
    """
    Videoyu stabilize eder.
      yaricap  : yumuşatma penceresi yarıçapı (kare sayısı). Büyük -> daha sabit.
      kirpma   : siyah kenarları gizlemek için yakınlaştırma oranı (1.0 = yok)
      yan_yana : çıkış videosunda orijinal | stabil yan yana gösterilsin mi
      ilerleme : ilerleme(yuzde, mesaj) şeklinde çağrılır; False dönerse iptal
      onizleme : onizleme(kare) şeklinde çağrılır; False dönerse iptal
    Dönüş: (ham_yorunge, yumusak_yorunge, gecersizler)
           İptal edilirse None döner ve yarım kalan çıkış dosyası silinir.
    """
    # ---------- 1. GEÇİŞ: kareler arası hareketi hesapla ----------
    hareketler, gecersizler = hareketleri_hesapla(giris_yolu, ilerleme)
    if hareketler is None:
        return None

    # ---------- Yörünge ve yumuşatma ----------
    yorunge, yumusak = yorunge_hesapla(hareketler, gecersizler, yaricap)
    farklar = yumusak - yorunge           # her kare için gereken düzeltme

    # ---------- 2. GEÇİŞ: kareleri düzelt ve yaz ----------
    video = video_ac(giris_yolu)
    w = int(video.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(video.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = video.get(cv2.CAP_PROP_FPS)
    if not 0 < fps <= 240:                # FPS okunamazsa / saçma ise varsayılan
        fps = 25
    cikis_w = w * 2 if yan_yana else w
    yazici = cv2.VideoWriter(cikis_yolu, cv2.VideoWriter_fourcc(*"mp4v"),
                             fps, (cikis_w, h))
    if not yazici.isOpened():
        video.release()
        raise IOError("Çıkış videosu oluşturulamadı. Klasöre yazma izni "
                      "olmayabilir:\n" + cikis_yolu)

    tamamlandi = False
    try:
        toplam = len(farklar)
        for i in range(toplam):
            ok, kare = video.read()
            if not ok:
                break
            # Kareyi titreme kadar ters yöne bük (+ kenarlar için hafif zoom)
            m = duzeltme_matrisi(farklar[i], w, h, kirpma)
            stabil = cv2.warpAffine(kare, m, (w, h), borderMode=cv2.BORDER_REPLICATE)

            if yan_yana:
                cikti = np.hstack([kare, stabil])
                cv2.putText(cikti, "ORIJINAL", (20, 40), cv2.FONT_HERSHEY_SIMPLEX,
                            1.0, (0, 0, 255), 2)
                cv2.putText(cikti, "STABIL", (w + 20, 40), cv2.FONT_HERSHEY_SIMPLEX,
                            1.0, (0, 255, 0), 2)
            else:
                cikti = stabil
            yazici.write(cikti)

            if onizleme and onizleme(cikti) is False:
                return None
            if ilerleme and ilerleme(50 + 50 * (i + 1) / toplam, "Video yazılıyor...") is False:
                return None
        tamamlandi = True
    finally:
        video.release()
        yazici.release()
        if not tamamlandi and os.path.exists(cikis_yolu):
            os.remove(cikis_yolu)         # iptal/hata: yarım kalan dosyayı sil

    return yorunge, yumusak, gecersizler


def grafik_kaydet(yorunge, yumusak, dosya, gecersizler=()):
    """Ham ve yumuşatılmış kamera yörüngesini PNG olarak kaydeder.
    Güvenilir hareket bulunamayan kareler (ör. sahne geçişi) kesikli çizgiyle gösterilir."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    basliklar = ["X (pan) [piksel]", "Y (tilt) [piksel]",
                 "Açı [derece]", "Ölçek (zoom)"]
    ham = yorunge.copy()
    yum = yumusak.copy()
    ham[:, 2] = np.degrees(ham[:, 2])
    yum[:, 2] = np.degrees(yum[:, 2])
    ham[:, 3] = np.exp(ham[:, 3])
    yum[:, 3] = np.exp(yum[:, 3])

    fig, eksenler = plt.subplots(4, 1, figsize=(9, 9), sharex=True)
    for i, ax in enumerate(eksenler):
        ax.plot(ham[:, i], color="tab:red", linewidth=1, label="Ham (titreyen)")
        ax.plot(yum[:, i], color="tab:green", linewidth=2, label="Yumuşatılmış")
        for j, g in enumerate(gecersizler):
            ax.axvline(g + 1, color="gray", linestyle="--", linewidth=1,
                       label="Güvenilmez hareket" if j == 0 else None)
        ax.set_ylabel(basliklar[i])
        ax.grid(alpha=0.3)
    eksenler[0].legend(loc="upper left")
    eksenler[-1].set_xlabel("Kare numarası")
    fig.suptitle("Kamera Yörüngesi")
    fig.tight_layout()
    fig.savefig(dosya, dpi=100)
    plt.close(fig)
