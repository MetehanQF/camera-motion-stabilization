"""
Sentetik test videosu üretir: Yayın kamerası benzeri yavaş PAN + TILT + ZOOM
hareketi, üzerine el titremesi (jitter) eklenir. Sahnede hareket eden
"oyuncular" da var (ön plan nesneleri; stabilizasyon bunlardan etkilenmemeli).

Videoyu biz ürettiğimiz için kameranın GERÇEK hareketini biliyoruz. Bu yüzden
her video için bir de .npz dosyası kaydedilir:
  kamera  : her karede uygulanan gerçek kamera matrisi (titreme dahil)
  istenen : aynı kamera, titreme olmadan (kameramanın istediği hareket)
Bu dosyalar testleri_calistir.py tarafından doğruluk ölçümünde kullanılır.

Doğrudan çalıştırılırsa: test_video.mp4 (+ test_video_gercek.npz)
"""

import cv2
import numpy as np

W, H = 640, 360
KARE = 300
FPS = 30


def arka_plan_ciz(rng, dokulu=True):
    """2400x1400 boyutunda futbol sahası + tribün resmi çizer."""
    arka = np.zeros((1400, 2400, 3), np.uint8)
    arka[:] = (40, 140, 40)                                  # yeşil saha
    arka[:350] = rng.integers(60, 200, (350, 2400, 3), dtype=np.uint8)  # tribün (seyirci)
    arka[:350] = cv2.GaussianBlur(arka[:350], (3, 3), 0)
    for x in range(0, 2400, 150):                            # çim şeritleri
        cv2.rectangle(arka, (x, 350), (x + 75, 1400), (50, 160, 50), -1)
    cv2.rectangle(arka, (150, 450), (2250, 1300), (255, 255, 255), 4)   # saha çizgileri
    cv2.line(arka, (1200, 450), (1200, 1300), (255, 255, 255), 4)
    cv2.circle(arka, (1200, 875), 180, (255, 255, 255), 4)
    cv2.rectangle(arka, (150, 700), (450, 1050), (255, 255, 255), 4)
    cv2.rectangle(arka, (1950, 700), (2250, 1050), (255, 255, 255), 4)
    for i in range(30):                                      # reklam panoları
        renk = tuple(int(c) for c in rng.integers(0, 255, 3))
        cv2.rectangle(arka, (i * 80, 360), (i * 80 + 70, 410), renk, -1)
        cv2.putText(arka, "AD", (i * 80 + 15, 395), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    # Çim dokusu (gerçek sahada olduğu gibi; köşe noktası bulmayı kolaylaştırır)
    doku = rng.normal(0, 25, (1400, 2400)).astype(np.float32)
    doku = cv2.GaussianBlur(doku, (5, 5), 0)
    if dokulu:
        arka = np.clip(arka.astype(np.float32) + doku[:, :, None], 0, 255).astype(np.uint8)
    return arka


def kamera_matrisi(cx, cy, aci, zoom):
    """Sahnedeki (cx, cy) noktasını ekranın ortasına getiren 2x3 matris."""
    m = cv2.getRotationMatrix2D((cx, cy), aci, zoom * 1.2)
    m[0, 2] += W / 2 - cx
    m[1, 2] += H / 2 - cy
    return m


def video_uret(dosya, titreme=(6, 6, 0.6, 0.006), dokulu=True,
               kalabalik=False, sahne_gecisi=False):
    """
    titreme      : (x [piksel], y [piksel], açı [derece], zoom [oran]) standart sapmaları
    dokulu       : False ise çimde doku olmaz (düz yeşil saha)
    kalabalik    : True ise görüntünün büyük kısmını kaplayan, birlikte koşan
                   büyük oyuncu grubu eklenir (RANSAC için zor durum)
    sahne_gecisi : True ise videonun ortasında ters açı kamerasına geçilir
    """
    rng = np.random.default_rng(1)
    arka = arka_plan_ciz(rng, dokulu)
    arka2 = cv2.flip(arka, -1)          # ikinci sahne: ters açı kamera
    gecis = KARE // 2 if sahne_gecisi else -1

    yaz = cv2.VideoWriter(dosya, cv2.VideoWriter_fourcc(*"mp4v"), FPS, (W, H))
    kamera, istenen = [], []

    for t in range(KARE):
        k = t / KARE
        # İstenen kamera hareketi: soldan sağa pan, hafif tilt, yavaş zoom-in
        cx0 = 700 + 1000 * k
        cy0 = 550 + 100 * np.sin(np.pi * k)
        zoom0 = 1.0 + 0.5 * k
        if gecis >= 0 and t >= gecis:   # ikinci sahnede farklı bir yol
            cx0 = 1500 - 500 * k
            cy0 = 800
        # İstenmeyen titreme
        cx = cx0 + rng.normal(0, 1) * titreme[0]
        cy = cy0 + rng.normal(0, 1) * titreme[1]
        aci = rng.normal(0, 1) * titreme[2]
        zoom = zoom0 * (1 + rng.normal(0, 1) * titreme[3])

        # Sahne üzerine hareket eden oyuncular çiz
        sahne = (arka2 if 0 <= gecis <= t else arka).copy()
        for j in range(6):
            ox = int(600 + j * 250 + 300 * np.sin(2 * np.pi * k * 2 + j))
            oy = int(700 + j * 60 + 150 * np.cos(2 * np.pi * k * 3 + j))
            renk = (0, 0, 220) if j % 2 else (220, 220, 0)
            cv2.circle(sahne, (ox, oy), 22, renk, -1)
        bx = int(900 + 900 * k + 200 * np.sin(8 * np.pi * k))
        cv2.circle(sahne, (bx, 850), 9, (255, 255, 255), -1)  # top

        if kalabalik:
            # Kameranın önünde birlikte koşan büyük, numaralı oyuncular
            for j in range(12):
                ox = int(cx0 - 260 + (j % 4) * 120 + 4 * t % 240 - 60)
                oy = int(cy0 - 110 + (j // 4) * 90 + 15 * np.sin(0.2 * t + j))
                cv2.circle(sahne, (ox, oy), 55, (30, 30, 200) if j % 2 else (200, 200, 200), -1)
                cv2.putText(sahne, str(j + 2), (ox - 25, oy + 15),
                            cv2.FONT_HERSHEY_SIMPLEX, 1.4, (0, 0, 0), 4)

        # Sanal kamera: (cx, cy) merkezli, zoom'lu ve dönmüş görüntü kesiti
        m = kamera_matrisi(cx, cy, aci, zoom)
        kare = cv2.warpAffine(sahne, m, (W, H))
        yaz.write(kare)
        kamera.append(m)
        istenen.append(kamera_matrisi(cx0, cy0, 0, zoom0))

    yaz.release()
    np.savez(dosya.replace(".mp4", "_gercek.npz"), kamera=np.array(kamera),
             istenen=np.array(istenen), gecis=gecis)


if __name__ == "__main__":
    video_uret("test_video.mp4")
    print("test_video.mp4 olusturuldu.")
