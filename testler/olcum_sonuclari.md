# Ölçüm sonuçları (testleri_calistir.py tarafından üretildi)

Ayarlar: yumuşatma yarıçapı = 30 kare, kenar zoom = 1.08

## 1. Sentetik senaryolar (gerçek kamera hareketiyle karşılaştırma)

Birimler: x, y = ekran pikseli; açı = derece; zoom = yüzde.

### 1_sadece_pan_titremesi: Sadece X (pan) titremesi

Dosyalar: testler/1_sadece_pan_titremesi/

| | x | y | açı | zoom |
|---|---|---|---|---|
| Titreme - orijinal | 13.79 | 0.00 | 0.000 | 0.000 |
| Titreme - stabil | 0.34 | 0.03 | 0.005 | 0.016 |
| Sapma (RMS) - orijinal | 9.47 | 0.00 | 0.000 | 0.000 |
| Sapma (RMS) - stabil | 4.39 | 1.83 | 0.009 | 0.042 |
| Hareket tahmin hatası (RMS) | 0.03 | 0.02 | 0.005 | 0.017 |

- En büyük sapma (x, y) - orijinal: 30.0, 0.0 px; stabil: 22.2, 2.7 px
- Güvenilmez bulunan kare geçişi sayısı: 0 / 299

### 2_sadece_tilt_titremesi: Sadece Y (tilt) titremesi

Dosyalar: testler/2_sadece_tilt_titremesi/

| | x | y | açı | zoom |
|---|---|---|---|---|
| Titreme - orijinal | 0.00 | 13.15 | 0.000 | 0.000 |
| Titreme - stabil | 0.03 | 0.25 | 0.006 | 0.016 |
| Sapma (RMS) - orijinal | 0.00 | 9.48 | 0.000 | 0.000 |
| Sapma (RMS) - stabil | 0.99 | 2.87 | 0.011 | 0.039 |
| Hareket tahmin hatası (RMS) | 0.02 | 0.04 | 0.006 | 0.018 |

- En büyük sapma (x, y) - orijinal: 0.0, 27.9 px; stabil: 1.2, 8.4 px
- Güvenilmez bulunan kare geçişi sayısı: 0 / 299

### 3_sadece_zoom_titremesi: Sadece zoom titremesi

Dosyalar: testler/3_sadece_zoom_titremesi/

| | x | y | açı | zoom |
|---|---|---|---|---|
| Titreme - orijinal | 0.00 | 0.00 | 0.000 | 0.848 |
| Titreme - stabil | 0.04 | 0.03 | 0.004 | 0.019 |
| Sapma (RMS) - orijinal | 0.00 | 0.00 | 0.000 | 0.604 |
| Sapma (RMS) - stabil | 0.99 | 1.84 | 0.011 | 0.150 |
| Hareket tahmin hatası (RMS) | 0.02 | 0.03 | 0.004 | 0.013 |

- En büyük sapma (x, y) - orijinal: 0.0, 0.0 px; stabil: 1.3, 2.7 px
- Güvenilmez bulunan kare geçişi sayısı: 0 / 299

### 4_sadece_donme_titremesi: Sadece dönme titremesi

Dosyalar: testler/4_sadece_donme_titremesi/

| | x | y | açı | zoom |
|---|---|---|---|---|
| Titreme - orijinal | 0.00 | 0.00 | 0.858 | 0.000 |
| Titreme - stabil | 0.03 | 0.06 | 0.023 | 0.009 |
| Sapma (RMS) - orijinal | 0.00 | 0.00 | 0.609 | 0.000 |
| Sapma (RMS) - stabil | 0.99 | 1.84 | 0.288 | 0.034 |
| Hareket tahmin hatası (RMS) | 0.02 | 0.02 | 0.005 | 0.011 |

- En büyük sapma (x, y) - orijinal: 0.0, 0.0 px; stabil: 1.1, 2.8 px
- Güvenilmez bulunan kare geçişi sayısı: 0 / 299

### 5_birlesik: Pan+tilt+dönme+zoom titremesi (ana test videosu)

Dosyalar: proje klasörü (test_video*.mp4)

| | x | y | açı | zoom |
|---|---|---|---|---|
| Titreme - orijinal | 13.80 | 13.15 | 0.858 | 0.848 |
| Titreme - stabil | 0.37 | 0.31 | 0.023 | 0.020 |
| Sapma (RMS) - orijinal | 9.48 | 9.48 | 0.609 | 0.604 |
| Sapma (RMS) - stabil | 4.51 | 2.97 | 0.287 | 0.142 |
| Hareket tahmin hatası (RMS) | 0.02 | 0.02 | 0.006 | 0.013 |

- En büyük sapma (x, y) - orijinal: 30.2, 27.6 px; stabil: 22.3, 7.9 px
- Güvenilmez bulunan kare geçişi sayısı: 0 / 299

### 6_kalabalik_on_plan: Birleşik + görüntünün çoğunu kaplayan oyuncu grubu

Dosyalar: testler/6_kalabalik_on_plan/

| | x | y | açı | zoom |
|---|---|---|---|---|
| Titreme - orijinal | 13.80 | 13.15 | 0.858 | 0.848 |
| Titreme - stabil | 1.01 | 2.56 | 0.308 | 0.422 |
| Sapma (RMS) - orijinal | 9.48 | 9.48 | 0.609 | 0.604 |
| Sapma (RMS) - stabil | 6.08 | 7.93 | 0.866 | 1.500 |
| Hareket tahmin hatası (RMS) | 11.11 | 2.63 | 0.315 | 0.420 |

- En büyük sapma (x, y) - orijinal: 30.2, 27.6 px; stabil: 22.3, 18.8 px
- Güvenilmez bulunan kare geçişi sayısı: 2 / 299

### 7_dokusuz_arka_plan: Birleşik + dokusuz (düz yeşil) saha

Dosyalar: testler/7_dokusuz_arka_plan/

| | x | y | açı | zoom |
|---|---|---|---|---|
| Titreme - orijinal | 13.80 | 13.15 | 0.858 | 0.848 |
| Titreme - stabil | 11.34 | 11.59 | 0.720 | 0.764 |
| Sapma (RMS) - orijinal | 9.48 | 9.48 | 0.609 | 0.604 |
| Sapma (RMS) - stabil | 8.08 | 9.46 | 0.745 | 0.914 |
| Hareket tahmin hatası (RMS) | 3.44 | 2.41 | 0.610 | 1.180 |

- En büyük sapma (x, y) - orijinal: 30.2, 27.6 px; stabil: 26.5, 27.6 px
- Güvenilmez bulunan kare geçişi sayısı: 165 / 299

### 8_ani_sahne_gecisi: Birleşik + videonun ortasında sahne geçişi

Dosyalar: testler/8_ani_sahne_gecisi/

| | x | y | açı | zoom |
|---|---|---|---|---|
| Titreme - orijinal | 13.83 | 13.15 | 0.858 | 0.847 |
| Titreme - stabil | 1.11 | 1.65 | 0.064 | 0.036 |
| Sapma (RMS) - orijinal | 9.48 | 9.48 | 0.609 | 0.604 |
| Sapma (RMS) - stabil | 5.60 | 5.77 | 0.426 | 0.398 |
| Hareket tahmin hatası (RMS) | 0.03 | 0.03 | 0.009 | 0.020 |

- En büyük sapma (x, y) - orijinal: 30.2, 27.6 px; stabil: 22.3, 18.0 px
- Güvenilmez bulunan kare geçişi sayısı: 2 / 299
- Sahne geçişi (kare 150) tespit edildi mi: evet

### 9_zaten_stabil: Titreme yok, sadece bilinçli pan/tilt/zoom

Dosyalar: testler/9_zaten_stabil/

| | x | y | açı | zoom |
|---|---|---|---|---|
| Titreme - orijinal | 0.00 | 0.00 | 0.000 | 0.000 |
| Titreme - stabil | 0.03 | 0.03 | 0.004 | 0.010 |
| Sapma (RMS) - orijinal | 0.00 | 0.00 | 0.000 | 0.000 |
| Sapma (RMS) - stabil | 0.99 | 1.83 | 0.007 | 0.041 |
| Hareket tahmin hatası (RMS) | 0.02 | 0.02 | 0.004 | 0.011 |

- En büyük sapma (x, y) - orijinal: 0.0, 0.0 px; stabil: 1.2, 2.7 px
- Güvenilmez bulunan kare geçişi sayısı: 0 / 299

## 2. Gerçek yayın videosu

Gerçek hareket bilinmediği için titreme algoritmanın kendi tahminiyle ölçülmüştür (kareler arası hareketin değişiminin RMS'i).

### klip1_genis_aci_pan_zoom.mp4 (doğal kamera hareketi)

Dosyalar: testler/gercek_klip1_genis_aci_pan_zoom/

| | x | y | açı | zoom |
|---|---|---|---|---|
| Titreme (tahmini) - orijinal | 0.85 | 0.44 | 0.062 | 0.193 |
| Titreme (tahmini) - stabil | 1.11 | 0.54 | 0.090 | 0.336 |

- Kare sayısı: 605, güvenilmez kare geçişi: 0
- Toplam yatay kamera hareketi (pan): orijinal 1649 px, stabil 1768 px
- Toplam dikey kamera hareketi (tilt): orijinal 290 px, stabil 264 px

### klip1_genis_aci_pan_zoom.mp4 + bilinen yapay titreme

Dosyalar: testler/gercek_klip1_genis_aci_pan_zoom_yapay_titreme/

Eklenen titreme ile, stabilizasyondan sonra kalan kısmı (titremesiz videonun stabil sonucuna göre fark) karşılaştırılır.

| | x | y | açı | zoom |
|---|---|---|---|---|
| Titreme - eklenen | 10.64 | 11.60 | 0.560 | 0.544 |
| Titreme - stabilizasyon sonrası kalan | 1.05 | 0.54 | 0.072 | 0.220 |
| Sapma (RMS) - eklenen | 7.60 | 8.21 | 0.393 | 0.397 |
| Sapma (RMS) - kalan | 2.74 | 1.79 | 0.154 | 0.501 |

### klip2_sahne_gecisli.mp4 (doğal kamera hareketi)

Dosyalar: testler/gercek_klip2_sahne_gecisli/

| | x | y | açı | zoom |
|---|---|---|---|---|
| Titreme (tahmini) - orijinal | 2.45 | 0.98 | 0.218 | 0.666 |
| Titreme (tahmini) - stabil | 3.11 | 1.21 | 0.261 | 0.747 |

- Kare sayısı: 768, güvenilmez kare geçişi: 1
- Toplam yatay kamera hareketi (pan): orijinal -55 px, stabil -241 px
- Toplam dikey kamera hareketi (tilt): orijinal 298 px, stabil 354 px
