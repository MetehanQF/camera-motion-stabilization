# Test Sonuçları

Bu dosyadaki tüm sayılar `python testleri_calistir.py` çalıştırılarak **gerçekten ölçülmüştür**
(28.11.2026, Windows 11, Python 3.14.3, OpenCV 5.0.0). Ham çıktı: [testler/olcum_sonuclari.md](testler/olcum_sonuclari.md).
Ayarlar: yumuşatma yarıçapı = 30 kare, kenar zoom = 1.08.

---

## 1. Nasıl ölçüldü?

### Sentetik videolar: gerçek değerle karşılaştırma
`test_videosu_olustur.py` videoyu üretirken her karede kullandığı **gerçek kamera matrisini** ve
**titremesiz (kameramanın istediği) kamera matrisini** `.npz` dosyasına kaydeder. Stabil videodaki kameranın
gerçekte nerede olduğu da hesaplanabilir: `(uygulanan düzeltme) × (gerçek kamera)`. Böylece algoritmanın kendi
tahminine güvenmeden ölçüm yapılır:

- **Titreme:** Hatanın kareden kareye değişiminin RMS'i. *Ne kadar sarsıntılı?* (0 = hiç sarsıntı yok)
- **Sapma:** İstenen kamera yolundan farkın RMS'i. *Bilinçli pan/tilt/zoom korundu mu?* Stabilizasyon bilinçli
  hareketi de silseydi bu değer yüzlerce piksel olurdu.
- **Hareket tahmin hatası:** Algoritmanın tahmin ettiği kareler arası hareket ile gerçek hareket arasındaki fark.

Birimler: x, y = ekran pikseli (640×360); açı = derece; zoom = yüzde. Kenar zoom'unun (1.08) kendisi hata
sayılmaz; hesaptan çıkarılır.

### Gerçek video: algoritmanın kendi tahmini
Gerçek yayın videosunda kameranın gerçek hareketi bilinmez. Bu yüzden:
1. **Doğal video:** Titreme, orijinal ve stabil videoda algoritmanın hareket tahminiyle ölçüldü. Bu ölçüt
   tahmin hatasını da içerir; daha zayıf bir ölçüttür.
2. **Yapay titreme eklenmiş gerçek video:** Videoya **bilinen** rastgele titreme eklendi. Titremeli videonun stabil
   sonucu, titremesiz videonun stabil sonucuyla karşılaştırıldı. Fark = giderilemeyen titreme.
   Bu, doğal titreme testinden **ayrı** bir testtir.

---

## 2. Sentetik senaryolar (yeni algoritma)

| # | Senaryo | Titreme x (orij → stabil) | Titreme y | Titreme açı | Titreme zoom | Güvenilmez geçiş |
|---|---|---|---|---|---|---|
| 1 | Sadece pan titremesi | 13.79 → **0.34** | 0.00 → 0.03 | 0 → 0.005 | 0 → 0.016 | 0 / 299 |
| 2 | Sadece tilt titremesi | 0.00 → 0.03 | 13.15 → **0.25** | 0 → 0.006 | 0 → 0.016 | 0 / 299 |
| 3 | Sadece zoom titremesi | 0.00 → 0.04 | 0.00 → 0.03 | 0 → 0.004 | 0.848 → **0.019** | 0 / 299 |
| 4 | Sadece dönme titremesi | 0.00 → 0.03 | 0.00 → 0.06 | 0.858 → **0.023** | 0 → 0.009 | 0 / 299 |
| 5 | **Birleşik** (ana test videosu) | 13.80 → **0.37** | 13.15 → **0.31** | 0.858 → **0.023** | 0.848 → **0.020** | 0 / 299 |
| 6 | Kalabalık ön plan | 13.80 → 1.01 | 13.15 → 2.56 | 0.858 → 0.308 | 0.848 → 0.422 | 2 / 299 |
| 7 | Dokusuz arka plan | 13.80 → 11.34 | 13.15 → 11.59 | 0.858 → 0.720 | 0.848 → 0.764 | 165 / 299 |
| 8 | Ani sahne geçişi | 13.83 → 1.11 | 13.15 → 1.65 | 0.858 → 0.064 | 0.847 → 0.036 | 2 / 299 |
| 9 | Zaten stabil video | 0.00 → 0.03 | 0.00 → 0.03 | 0 → 0.004 | 0 → 0.010 | 0 / 299 |

**Bilinçli hareketin korunması (sapma, RMS):**

| # | Senaryo | Sapma x (orij → stabil) | Sapma y | Hareket tahmin hatası x / y |
|---|---|---|---|---|
| 1 | Sadece pan | 9.47 → 4.39 | 0.00 → 1.83 | 0.03 / 0.02 px |
| 2 | Sadece tilt | 0.00 → 0.99 | 9.48 → 2.87 | 0.02 / 0.04 px |
| 3 | Sadece zoom | 0.00 → 0.99 | 0.00 → 1.84 | 0.02 / 0.03 px |
| 5 | Birleşik | 9.48 → 4.51 | 9.48 → 2.97 | 0.02 / 0.02 px |
| 6 | Kalabalık | 9.48 → 6.08 | 9.48 → 7.93 | **11.11 / 2.63 px** |
| 7 | Dokusuz | 9.48 → 8.08 | 9.48 → 9.46 | 3.44 / 2.41 px |
| 8 | Sahne geçişi | 9.48 → 5.60 | 9.48 → 5.77 | 0.03 / 0.03 px |
| 9 | Zaten stabil | 0.00 → 0.99 | 0.00 → 1.83 | 0.02 / 0.02 px |

### Yorum

- **Senaryo 1–5 (tek tek ve birlikte titreme):** Titreme her eksende **%97–98** azaldı. Algoritmanın kareler arası
  hareket tahmini gerçek değerden ortalama yalnızca 0.02–0.04 px farklı. Pan, tilt ve zoom ayrı ayrı doğru ölçülüyor
  ve düzeltiliyor; bir eksendeki titreme diğer eksenlere sızmıyor.
- **Bilinçli hareket korunuyor:** Kamera 300 karede yaklaşık 1500 px pan ve 1.0 → 1.5 zoom yaptığı halde stabil
  kamera istenen yoldan ortalama 1–4.5 px sapıyor.
  - **Kalan sapmanın kaynağı 1, uçlar:** Hareketli ortalama (odd reflect dolgusu) ilk ve son kareyi kendi konumunda
    bırakır. Son karenin titremesi düzeltilmez ve son yaklaşık 1 saniyede görüntü yavaşça o konuma kayar. En büyük
    sapma (22 px) **son karede** oluşuyor. Videonun ortasında (kare 30–270) sapma x'te yaklaşık 1.9 px, y'de
    2.0–2.9 px.
  - **Kalan sapmanın kaynağı 2, eğrilik:** Tilt yolu eğri (sinüs) olduğu için ortalama alınınca 1–2 px yuvarlanma
    oluşuyor. Bu, alçak geçiren filtrenin doğal sonucu.
- **Senaryo 9 (zaten stabil):** Algoritma titreme **eklemiyor** (0.03 px).
- **Senaryo 6 (kalabalık ön plan), kısmi başarısızlık:** Birlikte koşan büyük oyuncu grubu görüntünün çoğunu kaplıyor.
  Bazı karelerde RANSAC oyuncuların hareketini kamera hareketi sanıyor; tahmin hatası x'te 11 px. Öteleme titremesi
  yine de büyük ölçüde azaldı (x: −93%, y: −81%), ama dönme (−64%) ve zoom (−50%) iyi düzeltilemedi.
  **Beklenen sınırlama:** RANSAC "arka plan en büyük grup" varsayımına dayanır.
- **Senaryo 7 (dokusuz), başarısız:** Düz yeşil sahada köşe bulunamıyor; 299 geçişin 165'i güvenilmez. Titreme yalnızca
  %10–18 azaldı. Güvenlik kontrolleri **büyük yanlış düzeltmeleri önlüyor** (titreme ise eski sürümle benzer, y biraz daha kötü): eski sürümde sapma 26 px ve en büyük
  sapma 93 px idi, yeni sürümde 8 px ve 27 px.
- **Senaryo 8 (sahne geçişi):** Geçiş (kare 150) **tespit edildi** (5 iç nokta). Ancak ikinci sahnede, kare 247'de
  gerçekten büyük bir sarsıntı (21 px, −28 px) optik akışla iyi takip edilemedi; 9 iç nokta kaldığı için bu kare de
  "güvenilmez" sayıldı. Sonuç: stabil videoda **tek karelik 27 px sıçrama**. Y titremesinin 1.65 px çıkmasının sebebi
  bu.
  - **Bu bir eşik ödünleşimidir:** Eşik 10'dan küçük seçilseydi bu sarsıntı kurtarılırdı, ama sahne geçişleri (5 iç
    nokta) kaçabilirdi.
  - **Bilerek bu teste göre ayar yapılmadı.** Optik akış penceresini 21'den 31'e büyütmek iç nokta sayısını yalnızca
    12'ye çıkarıyordu; hâlâ sınırda.

---

## 3. Eski ve yeni algoritma karşılaştırması

Aynı videolar, aynı gerçek değer ölçütü. "Eski" = `_eski_surum_yedek/stabilizer.py`.

| Senaryo | Sürüm | Titreme x | Titreme y | Titreme açı | Titreme zoom | Sapma x | Sapma y | En büyük sapma x / y |
|---|---|---|---|---|---|---|---|---|
| 1 Sadece pan | eski | 1.24 | 0.20 | 0.005 | 0.025 | 9.12 | 2.85 | 53.5 / 13.1 |
| | **yeni** | **0.34** | **0.03** | 0.005 | **0.016** | **4.39** | **1.83** | **22.2 / 2.7** |
| 2 Sadece tilt | eski | 0.62 | 1.02 | 0.006 | 0.026 | 7.58 | 3.73 | 41.9 / 17.7 |
| | **yeni** | **0.03** | **0.25** | 0.006 | **0.016** | **0.99** | **2.87** | **1.2 / 8.4** |
| 3 Sadece zoom | eski | 0.62 | 0.21 | 0.004 | 0.028 | 7.58 | 2.85 | 41.9 / 13.1 |
| | **yeni** | **0.04** | **0.03** | 0.004 | **0.019** | **0.99** | **1.84** | **1.3 / 2.7** |
| 4 Sadece dönme | eski | 0.62 | 0.21 | 0.017 | 0.021 | 7.57 | 2.85 | 41.9 / 13.0 |
| | **yeni** | **0.03** | **0.06** | 0.023 | **0.009** | **0.99** | **1.84** | **1.1 / 2.8** |
| 5 Birleşik | eski | 1.25 | 1.04 | 0.018 | 0.029 | 9.17 | 3.75 | 53.2 / 17.3 |
| | **yeni** | **0.37** | **0.31** | 0.023 | **0.020** | **4.51** | **2.97** | **22.3 / 7.9** |
| 6 Kalabalık | eski | 1.49 | 3.84 | 0.315 | 0.456 | 8.65 | 9.31 | 39.2 / 25.2 |
| | **yeni** | **1.01** | **2.56** | 0.308 | 0.422 | **6.08** | **7.93** | **22.3 / 18.8** |
| 7 Dokusuz | eski | 10.61 | 10.11 | 0.732 | 1.222 | 25.86 | 17.95 | 93.1 / 59.1 |
| | yeni | 11.34 | 11.59 | 0.720 | **0.764** | **8.08** | **9.46** | **26.5 / 27.6** |
| 8 Sahne geçişi | eski | 1.37 | 1.11 | 0.022 | 0.170 | 13.15 | 3.82 | 66.0 / 10.9 |
| | yeni | **1.11** | 1.65 | 0.064 | **0.036** | **5.60** | 5.77 | **22.3** / 18.0 |
| 9 Zaten stabil | eski | 0.62 | 0.20 | 0.004 | 0.022 | 7.57 | 2.85 | 41.9 / 13.1 |
| | **yeni** | **0.03** | **0.03** | 0.004 | **0.010** | **0.99** | **1.83** | **1.2 / 2.7** |

**Farkın nedenleri:**
1. **Uç dolgusu (`edge` → `odd reflect`):** Eski sürüm, pan sürerken videonun başında ve sonunda 40–53 px kaydırıyordu.
   Bu kayma %8'lik kenar payından (yaklaşık 24 px) büyük olduğu için uçlarda kenar boşlukları görünür hale geliyordu.
   Eski sürüm **zaten stabil videoya bile** 0.62 px titreme ekliyordu.
2. **Kenar zoom'unun ötelemeye de uygulanması:** Eski sürüm titremenin %8'ini eksik düzeltiyordu.
3. **Güvenilirlik kontrolleri:** Dokusuz ve sahne geçişli videolarda büyük yanlış düzeltmeler (93 px, 66 px) önlendi.
4. **Yeni sürümün daha kötü olduğu yer:** Senaryo 8'de y titremesi (1.11 → 1.65) ve dönme (0.022 → 0.064). Nedeni
   yukarıda açıklanan, yanlışlıkla güvenilmez sayılan kare 247'dir.

> Not: Eski README'deki "%92 azalma" sonucu, algoritmanın kendi hareket tahminiyle ölçülmüştü. Bu dosyadaki sayılar
> gerçek kamera hareketiyle ölçüldüğü için daha güvenilirdir. Eski README sayıları kullanılmamalıdır.

---

## 4. Gerçek yayın videosu testi

**Kaynak:** "Oregon vs. Washington St | FOX COLLEGE FOOTBALL HIGHLIGHTS", FOX Sports, Wikimedia Commons, **CC BY 3.0**
(ayrıntılar: [gercek_video/KAYNAK.md](gercek_video/KAYNAK.md)). Amerikan futbolu maç özeti. 640×360, 29.97 fps'e
dönüştürüldü.

### 4.1 Klip 1: Geniş açı, doğal kamera hareketi (605 kare, 20 sn)
İçerik: yayın kamerası oyunu takip ediyor. Yaklaşık 1650 px pan, 290 px tilt, 1.0 → 4.4 → 2.2 zoom, hareket eden
oyuncular, saha çizgileri, sabit skor bandı ve logo.

| Titreme (algoritmanın tahminiyle) | x | y | açı | zoom |
|---|---|---|---|---|
| Orijinal | 0.85 | 0.44 | 0.062 | 0.193 |
| Stabil | 1.11 | 0.54 | 0.090 | 0.336 |

- **Sonuç: İyileşme yok; tahmini titreme biraz arttı.** Profesyonel yayın kamerası zaten sarsıntısız. Ölçülen 0.85 px
  büyük ölçüde **tahmin gürültüsüdür**: geniş açılı sahada perspektif değişimi, oyuncular, hareket bulanıklığı.
  Düzeltme de bu gürültülü tahminden hesaplandığı için zaten düzgün videoya küçük bir titreme ekleniyor. Kenar
  zoom'u (×1.08) da piksel hareketlerini %8 büyütüyor.
- Bilinçli hareket korundu: Toplam pan orijinalde 1649 px, stabilde 1768 px (fark büyük ölçüde ×1.08 zoom'dan
  geliyor). Toplam tilt 290 px → 264 px.
- Grafikte açının 15°'ye çıktığı görülüyor. Kamera aslında dönmüyor; perspektifli sahada pan yapılınca çizgilerin
  eğimi değişiyor ve benzerlik dönüşümü bunu dönme olarak yorumluyor. Değişim yavaş olduğu için korunuyor.

Dosyalar: `testler/gercek_klip1_genis_aci_pan_zoom/` (stabil.mp4, yanyana.mp4, yorunge.png)

### 4.2 Klip 1 + bilinen yapay titreme (ayrı test)
Videoya rastgele titreme eklendi: σ = 8 px öteleme, 0.4° dönme, %0.4 zoom.

| | x | y | açı | zoom |
|---|---|---|---|---|
| Eklenen titreme | 10.64 | 11.60 | 0.560 | 0.544 |
| Stabilizasyondan sonra kalan | **1.05** | **0.54** | **0.072** | **0.220** |
| Azalma | %90 | %95 | %87 | %60 |

- Gerçek yayın görüntüsünde eklenen sarsıntının öteleme ve dönmede **%87–95'i** giderildi.
- Zoom daha zayıf (%60). Ayrıca zoom'da yavaş bir kayma var: kalan sapma %0.50, eklenen %0.40. Gerçek görüntüde
  perspektif nedeniyle zoom tahmini gürültülü ve bu gürültü yörüngede birikiyor.

Dosyalar: `testler/gercek_klip1_genis_aci_pan_zoom_yapay_titreme/` (orijinal_yapay_titremeli.mp4, yanyana.mp4, yorunge.png)

### 4.3 Klip 2: Sahne geçişleri, yakın çekimler, yayın grafiği (768 kare, 25.6 sn)

| Titreme (algoritmanın tahminiyle) | x | y | açı | zoom |
|---|---|---|---|---|
| Orijinal | 2.45 | 0.98 | 0.218 | 0.666 |
| Stabil | 3.11 | 1.21 | 0.261 | 0.747 |

- **Sahne geçişi (kare 497 → 498, geniş açıdan yakın çekime) tespit edildi.** Histogram karşılaştırmasıyla yapılan
  bağımsız kontrol de bu klipte tek sert geçiş buldu.
- **Başarısız olduğu iki durum** (`testler/gercek_klip2_sahne_gecisli/sorunlu_kareler.jpg`):
  1. **Yakın çekim, kare 580–620:** El kamerası oyuncuyu yakından çekiyor ve oyuncu görüntünün çoğunu kaplıyor.
     RANSAC oyuncunun hareketini kamera hareketi sanıyor; stabil kare dönüyor, sağ kenarda boşluk görülüyor.
     Senaryo 6'nın gerçek hayattaki karşılığı budur.
  2. **Yayın geçiş animasyonu, kare 650–660:** Ekranda büyüyen "FOX PAC12" logosu kamera zoom'u olarak algılanıyor
     (her karede yaklaşık %5); geçiş fark edilmiyor.
- **Sonuç:** Yöntem **tek ve kesintisiz bir kamera çekimi** için tasarlanmıştır. Özet ya da kurgu videolarında önce
  videoyu çekimlere ayırmak gerekir.

---

## 5. Diğer kontroller

| Kontrol | Sonuç |
|---|---|
| Arayüz: işlem %30'da iptal | "İptal edildi" yazıyor, "Tamamlandı" mesajı çıkmıyor, yarım dosya silindi ✔ |
| Arayüz: işlem %75'te (video yazılırken) iptal | Aynı ✔ |
| Arayüz: işlem sürerken ikinci başlatma | Engellendi ✔ |
| Arayüz: normal çalışma | Video ve grafik oluştu, bilgi mesajı ✔ |
| Bozuk video dosyası | "Video açılamadı. Dosya bozuk veya desteklenmeyen bir biçimde olabilir" ✔ |
| Olmayan dosya | "Lütfen geçerli bir video dosyası seçin" ✔ |
| Türkçe karakterli ve boşluklu yol (`EXE Testi ğüşıöç\maç videosu.mp4`) | Okuma ve yazma çalıştı ✔ |
| EXE: Python PATH'te yokken, farklı klasörden çalışma | Çıkış kodu 0, video + grafik oluştu ✔ |
| EXE çıktısı ile Python çıktısının karşılaştırması | Piksel piksel aynı (fark 0) ✔ |
| EXE: olmayan dosya | Çıkış kodu 1 ✔ |
| EXE: arayüz penceresi | "Kamera Hareket Stabilizasyonu" penceresi açıldı ✔ |
| Python kurulu olmayan **temiz** bir Windows | **Test edilemedi** (bu bilgisayarda Python kurulu). Prosedür README'de. |

---

## 6. Raporda kullanılabilecek özet

- Sentetik testte (gerçek kamera hareketi biliniyor) titreme x, y, dönme ve zoom'da **%97–98** azaldı. Bilinçli pan,
  tilt ve zoom korundu; videonun ortasında ortalama sapma yaklaşık 2–3 px.
- Gerçek yayın görüntüsüne eklenen bilinen titremenin ötelemede **%90–95**'i, dönmede %87'si, zoom'da %60'ı giderildi.
- Zaten sarsıntısız profesyonel yayın çekiminde iyileşme olmadı; tahmin gürültüsü nedeniyle ölçülen titreme biraz arttı.
- **Başarısız olduğu durumlar:** görüntünün çoğunu kaplayan, birlikte hareket eden ön plan; dokusuz sahne; yayın
  grafik animasyonları; büyük sarsıntının yanlışlıkla güvenilmez sayılması (tek karelik sıçrama).
