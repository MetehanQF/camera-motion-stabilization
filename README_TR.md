# Kamera Hareket Stabilizasyonu (Camera Motion Stabilization)

**Ders:** Digital Image Processing
**Konu:** *Stabilizing broadcast video containing pan, tilt, and zoom by using background features.*
**Dil:** Python 3 + OpenCV + NumPy (+ Tkinter arayüz, Matplotlib grafik). Yapay zekâ modeli, derin öğrenme ya da
GPU kullanılmaz.

Program, yayın videosundaki **istenmeyen titremeyi** siler; kameramanın **bilinçli pan, tilt ve zoom** hareketlerini
korur. Kamera hareketi, arka plandaki köşe noktalarının ortak hareketinden bulunur.

---

## Hızlı başlangıç

**EXE ile (Python gerekmez):** EXE depoda yoktur; önce `build_exe.bat` ile oluşturun. Sonra `dist\KameraStabilizasyon.exe` dosyasını çift tıklayın, *Gözat* ile video seçin ve
*Stabilize Et*'e basın. İşlem sürerken aynı buton **İptal Et** olur; önizleme penceresinde **ESC** de iptal eder.

Sonuçlar seçilen videonun yanına kaydedilir:
- `video_stabil.mp4`: stabil video ("yan yana" seçiliyse solda orijinal, sağda stabil)
- `video_yorunge.png`: ham ve yumuşatılmış kamera yörüngesi grafiği

**Python ile:**
```
pip install -r requirements.txt
python main.py
```

**Arayüzsüz kullanım** (varsayılan ayarlarla; EXE'yi test etmek için de kullanılabilir):
```
KameraStabilizasyon.exe video.mp4
python main.py video.mp4
```
Başarılıysa çıkış kodu 0, hata olursa 1 döner.

---

## Dosyalar

| Dosya / klasör | Açıklama |
|---|---|
| `stabilizer.py` | Stabilizasyon algoritması (asıl kod) |
| `main.py` | Tkinter arayüzü (+ arayüzsüz kullanım) |
| `test_videosu_olustur.py` | Gerçek kamera hareketi bilinen sentetik test videoları üretir |
| `testleri_calistir.py` | Bütün testleri çalıştırır, `testler/olcum_sonuclari.md` dosyasını yazar |
| `requirements.txt` | Kullanılan kütüphaneler ve test edilen sürümler |
| `build_exe.bat` | EXE'yi kaynak koddan oluşturur |
| `KameraStabilizasyon.spec` | PyInstaller ayar dosyası |
| `dist/KameraStabilizasyon.exe` | `build_exe.bat` ile oluşturulan tek dosyalık Windows x64 programı (depoda yok) |
| `ALGORITMA_ANLATIMI.md` | Her yöntemin ayrıntılı anlatımı |
| `TEST_SONUCLARI.md` | Ölçülen test sonuçları ve yorumları |
| `test_video.mp4`, `test_video_stabil.mp4`, `test_video_yanyana.mp4`, `test_video_yorunge.png` | Ana örnek (sentetik futbol sahası): giriş, stabil, karşılaştırma, grafik. `testleri_calistir.py` ile üretilir (depoda yalnızca grafik var: `media/`) |
| `testler/` | 8 ek sentetik senaryo + gerçek video testlerinin grafikleri ve ölçümleri (videolar `testleri_calistir.py` ile yeniden üretilir) |
| `gercek_video/` | Açık lisanslı gerçek yayın klipleri (kaynak ve lisans: `gercek_video/KAYNAK.md`) |

---

## Yöntem (özet)

1. **Gri tonlama**: renkli kare → gri (`cvtColor`)
2. **Shi-Tomasi köşe bulma**: takip edilebilir arka plan noktaları (`goodFeaturesToTrack`)
3. **Piramitli Lucas-Kanade optik akış**: noktaların bir sonraki karedeki yeri (`calcOpticalFlowPyrLK`)
4. **RANSAC + benzerlik dönüşümü**: ön plan noktalarını eleyerek kameranın hareketi
   (`estimateAffinePartial2D`). Öteleme → **pan/tilt**, ölçek → **zoom**, açı → dönme.
5. **Güvenilirlik kontrolleri**: az eşleşme veya mantıksız büyük hareket (sahne geçişi, dokusuz görüntü) → o geçiş
   kullanılmaz; yörünge orada bölünür.
6. **Kamera yörüngesi**: kareler arası hareketlerin toplamı (`np.cumsum`; ölçek logaritmik)
7. **Hareketli ortalama** (alçak geçiren filtre): yumuşak yörünge = bilinçli hareket
8. **Affine dönüşüm**: her kare (yumuşak − ham) kadar ters yöne bükülür (`warpAffine`, bilinear interpolasyon)
9. **Kenar kırpma + BORDER_REPLICATE**: oluşan boş kenarlar gizlenir
10. **Yan yana karşılaştırma** ve **yörünge grafikleri**

Ayrıntılı anlatım, matematik ve olası sınav soruları: **[ALGORITMA_ANLATIMI.md](ALGORITMA_ANLATIMI.md)**

---

## Ayarlar

| Ayar | Varsayılan | Etkisi |
|---|---|---|
| Yumuşatma (kare) | 30 | Hareketli ortalama yarıçapı. Büyük = daha sabit, ama kamera hareketini daha geç takip eder |
| Kenar zoom oranı | 1.08 | Boş kenarları gizlemek için büyütme. 1.08 → her kenarda yaklaşık %3.7 pay |
| Yan yana kaydet | açık | Çıktıda orijinal \| stabil yan yana |
| Önizleme | açık | İşlem sırasında kareleri gösterir; ESC = iptal |

---

## Test sonuçları (özet)

Ayrıntılar ve tüm tablolar: **[TEST_SONUCLARI.md](TEST_SONUCLARI.md)**

- **Sentetik test** (gerçek kamera hareketi biliniyor; 300 kare, pan + tilt + 1.0→1.5 zoom + titreme + oyuncular):
  titreme x, y, dönme ve zoom'da **%97–98** azaldı. Bilinçli hareket korundu (videonun ortasında sapma 2–3 px).
- **Gerçek yayın videosu + bilinen yapay titreme:** eklenen titremenin ötelemede **%90–95**'i, dönmede %87'si, zoom'da
  %60'ı giderildi.
- **Doğal (zaten sarsıntısız) profesyonel yayın çekimi:** iyileşme yok; tahmin gürültüsü nedeniyle ölçülen titreme
  biraz arttı.
- **Başarısız olduğu durumlar:** görüntünün çoğunu kaplayan, birlikte hareket eden ön plan; dokusuz sahne; yayın grafik
  animasyonları; tek karelik çok büyük sarsıntının yanlışlıkla güvenilmez sayılması.

Testleri yeniden çalıştırmak için (birkaç dakika sürer): `python testleri_calistir.py`

---

## Sınırlamalar

1. **Ses korunmaz.** OpenCV `VideoWriter` yalnızca görüntü yazar; çıktı videosu sessizdir. Sesi eklemek için FFmpeg
   gibi büyük bir ek araç gerekir. Hocanın zorunlu şartı olmadığı için eklenmedi.
2. **Ön plan baskınsa** (yakın çekimde oyuncu, kalabalık) RANSAC yanlış hareketi seçebilir.
3. **Dokusuz sahnede** (düz çim, gökyüzü) köşe bulunamaz; o kareler düzeltilmez.
4. **Tek, kesintisiz kamera çekimi** için tasarlanmıştır. Sert sahne geçişleri büyük ölçüde yakalanır; yumuşak
   geçişler (dissolve) ve yayın grafik animasyonları yakalanamaz.
5. **İlk ve son kare** kendi konumunda kalır; son yaklaşık 1 saniyede görüntü yavaşça son karenin konumuna kayar.
6. **Gerçek zamanlı değildir:** Hareketli ortalama gelecekteki kareleri de kullandığı için video iki kez okunur.
7. **Perspektif ve hareket bulanıklığı** düzeltilmez (benzerlik dönüşümü kullanılır).
8. Kenar zoom'u nedeniyle görüntünün kenarları kırpılır; çıktı `mp4v` kodekiyle yazılır.

---

## EXE

**Oluşturma:** `build_exe.bat` dosyasını çift tıklayın. Bu dosya `pip install -r requirements.txt` ve
`python -m PyInstaller --noconfirm KameraStabilizasyon.spec` komutlarını çalıştırır. Spec dosyası şu komutla
üretilmiştir: `python -m PyInstaller --onefile --windowed --name KameraStabilizasyon main.py`

**Bu bilgisayarda yapılan doğrulama (28.11.2026):**
- EXE, `build_exe.bat` ile güncel kaynak koddan oluşturuldu (81.7 MB, Windows x64, Python 3.14.3).
- Python PATH'ten kaldırılmışken, Türkçe karakterli ve boşluklu başka bir klasöre kopyalanıp çalıştırıldı:
  video ve grafik oluştu, çıktı Python sürümüyle piksel piksel aynıydı.
- Arayüz penceresi açıldı.
- **Python kurulu olmayan temiz bir Windows'ta test edilemedi.**

**Temiz bilgisayarda kısa test prosedürü** (Python kurulu olmayan bir laboratuvar veya arkadaş bilgisayarında):
1. `KameraStabilizasyon.exe` ve `test_video.mp4` dosyalarını bir USB belleğe kopyalayın ve hedef bilgisayarda
   masaüstünde bir klasöre koyun.
2. EXE'yi çift tıklayın. Windows SmartScreen uyarı verirse *Ek bilgi → Yine de çalıştır*'ı seçin (imzasız program).
   İlk açılış 5–15 saniye sürebilir.
3. *Gözat* ile `test_video.mp4` dosyasını seçin ve *Stabilize Et*'e basın.
4. Beklenen sonuç: "Tamamlandı" mesajı; klasörde `test_video_stabil.mp4` ve `test_video_yorunge.png` oluşur.
   Videoyu açın: sağ yarı (STABIL) titremeden arınmış olmalı.
5. Bir kez daha başlatıp %30 civarında *İptal Et*'e basın: "İptal edildi" yazmalı ve yarım dosya kalmamalı.

---

## Yapay zekâ kullanımı

Bu projede Anthropic Claude yapay zekâ asistanı kullanılmıştır. Hangi aşamada ne yapıldığı
[ALGORITMA_ANLATIMI.md](ALGORITMA_ANLATIMI.md) dosyasının 21. bölümünde dürüstçe belgelenmiştir.

## Gerçek video lisansı

`gercek_video/` ve `testler/gercek_*` klasörlerindeki görüntüler "Oregon vs. Washington St | FOX COLLEGE FOOTBALL
HIGHLIGHTS" (FOX Sports) videosundan alınmıştır. Video Wikimedia Commons'ta **CC BY 3.0** lisansıyla yayımlanmıştır.
Ayrıntılar: [gercek_video/KAYNAK.md](gercek_video/KAYNAK.md)

## Kaynaklar

- OpenCV dokümantasyonu: `goodFeaturesToTrack`, `calcOpticalFlowPyrLK`, `estimateAffinePartial2D`, `warpAffine`
- LearnOpenCV: *Video Stabilization Using Point Feature Matching in OpenCV*
- Shi & Tomasi (1994); Lucas & Kanade (1981); Fischler & Bolles (1981): ayrıntılı liste ALGORITMA_ANLATIMI.md'de
