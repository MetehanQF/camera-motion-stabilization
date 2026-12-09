# Algoritma Anlatımı — Sözlü Sınava Hazırlık

Bu dosya, projede kullanılan her yöntemi **kodun gerçekten yaptığı işlemlerle birebir** anlatır.
Kod referansları `stabilizer.py` dosyasına aittir (satır numaraları yaklaşık olabilir; fonksiyon adları kesindir).

---

## 0. Büyük resim

**Problem:** Yayın kamerası iki tür hareket yapar:

| Hareket | Örnek | Frekans | Ne yapıyoruz? |
|---|---|---|---|
| Bilinçli (istenen) | Topu takip eden pan, tilt, zoom | Yavaş, düzgün (düşük frekans) | **Koruyoruz** |
| İstenmeyen | El titremesi, rüzgâr, sarsıntı | Hızlı, rastgele (yüksek frekans) | **Siliyoruz** |

**Fikir:** Kamera hareket edince arka plandaki her şey (saha çizgileri, çim, tribün) *birlikte* kayar.
Oyuncular ise kendi başlarına hareket eder. Arka plan noktalarının ortak hareketini bulursak kameranın
hareketini bulmuş oluruz.

**Akış (fonksiyon adlarıyla):**

```
stabilize_et()
 ├─ hareketleri_hesapla()        1. geçiş: her kare çifti için
 │    ├─ cv2.cvtColor            renkli -> gri
 │    └─ hareket_tahmin_et()
 │         ├─ goodFeaturesToTrack       Shi-Tomasi köşeleri
 │         ├─ calcOpticalFlowPyrLK      Lucas-Kanade takip (piramitli)
 │         ├─ estimateAffinePartial2D   RANSAC + benzerlik dönüşümü
 │         └─ güvenilirlik kontrolleri  (az nokta / mantıksız değer -> None)
 ├─ yorunge_hesapla()            cumsum ile yörünge + parça parça yumuşatma
 │    └─ yumusat()               hareketli ortalama (low-pass)
 ├─ duzeltme_matrisi()           yumuşak − ham farkından 2x3 affine matris
 ├─ cv2.warpAffine               kareyi bük (bilinear interpolasyon + BORDER_REPLICATE)
 └─ np.hstack                    orijinal | stabil yan yana
grafik_kaydet()                  ham ve yumuşak yörünge grafikleri
```

Program videoyu **iki kez** okur: Yumuşatma bir karenin hem *önceki* hem *sonraki* karelerine baktığı için
önce bütün hareketin bilinmesi gerekir.

---

## 1. Piksel matrisi ve grayscale (gri tonlama)

**Nedir?** Dijital görüntü bir sayı matrisidir. 640×360 renkli bir kare = 360 satır × 640 sütun × 3 kanal
(OpenCV'de sıra **B, G, R**), her değer 0–255 (8 bit). Gri tonlamada her piksel tek bir parlaklık değeridir.

**Matematik:** OpenCV `COLOR_BGR2GRAY` dönüşümü (ITU-R BT.601 ağırlıkları):

```
Y = 0.299·R + 0.587·G + 0.114·B
```

Yeşilin katsayısı büyüktür çünkü insan gözü yeşile en duyarlıdır.

**Kodda:** `hareketleri_hesapla()` içinde `cv2.cvtColor(kare, cv2.COLOR_BGR2GRAY)`.

**Neden?** Köşe bulma ve optik akış *parlaklık değişimine* bakar; renk gerekmez. Veri 3 kat azalır, işlem hızlanır.
Düzeltme (warp) ise **renkli** orijinal kareye uygulanır; gri görüntü sadece analiz için kullanılır.

**Kullanmasaydık?** Her işlemi 3 kanalda yapmak gerekirdi; 3 kat yavaş, sonuç neredeyse aynı.

**Sınırlama:** Parlaklığı aynı ama rengi farklı iki bölge gri görüntüde ayırt edilemez (örneğin aynı
parlaklıkta kırmızı ve yeşil).

**Hoca sorabilir:** *"Neden ağırlıklar eşit değil?"* → Gözün renk duyarlılığına göre seçilmiştir (BT.601).
*"OpenCV neden BGR?"* → Tarihsel nedenle; `imread`/`VideoCapture` kareleri BGR sırasıyla verir.

---

## 2. Image gradient (görüntü türevi)

**Nedir?** Parlaklığın x ve y yönündeki değişim hızı:
`Ix = ∂I/∂x`, `Iy = ∂I/∂y`. Ayrık görüntüde komşu piksel farklarıyla (ör. Sobel çekirdeği) hesaplanır:

```
Sobel x:  [-1 0 1]       Sobel y:  [-1 -2 -1]
          [-2 0 2]                 [ 0  0  0]
          [-1 0 1]                 [ 1  2  1]
```

**Kodda:** Doğrudan çağırmıyoruz. `goodFeaturesToTrack` (Sobel ile) ve `calcOpticalFlowPyrLK` (Scharr ile) türevleri
**içeride** hesaplar.

**Neden önemli?** Hem köşe bulma hem optik akış tamamen gradyanlara dayanır. Gradyanın sıfır olduğu yerde (düz
renk) hareket ölçülemez.

**Hoca sorabilir:** *"Kenar ile köşenin gradyan açısından farkı ne?"* → Kenarda gradyan tek bir yöndedir; köşede
iki farklı yönde güçlü gradyan vardır.

---

## 3. Aperture (açıklık) problemi

**Nedir?** Küçük bir pencereden bakınca hareketin tamamı görülemez:

| Bölge | Ne anlaşılır? |
|---|---|
| Düz yüzey (çim, gökyüzü) | Hiçbir şey; nokta nereye gitti belli değil |
| Düz çizgi (saha çizgisi) | Sadece çizgiye **dik** yöndeki hareket; çizgi boyunca kayma görünmez |
| Köşe | **İki yöndeki** hareket de belli |

**Projede sonucu:** Bu yüzden "takip edilecek nokta olarak **köşe**" seçiyoruz (Shi-Tomasi). Dokusuz saha
testinde (senaryo 7) köşe bulunamadığı için hareket güvenilmez sayılıyor.

**Hoca sorabilir:** *"Berber direği illüzyonu nedir?"* → Aperture probleminin klasik örneğidir: Dönen şeritler
yukarı kayıyor gibi görünür.

---

## 4. Shi-Tomasi köşe bulma ve özdeğer (eigenvalue) mantığı

**Nedir?** Takip için en uygun noktaları bulan yöntem (Shi & Tomasi, 1994, *"Good Features to Track"*).

**Matematik:** Her piksel çevresindeki küçük bir pencere W için **yapı tensörü** (structure tensor):

```
        ⎡ Σ Ix²     Σ Ix·Iy ⎤
M  =    ⎢                    ⎥        (toplamlar pencere W üzerinde)
        ⎣ Σ Ix·Iy   Σ Iy²   ⎦
```

M'nin iki özdeğeri λ1, λ2 o bölgedeki iki ana yöndeki "parlaklık değişimi gücünü" söyler:

| λ1 | λ2 | Bölge |
|---|---|---|
| küçük | küçük | düz yüzey |
| büyük | küçük | kenar |
| büyük | büyük | **köşe** |

Shi-Tomasi skoru: **R = min(λ1, λ2)**. Küçük özdeğer bile büyükse nokta her iki yönde de takip edilebilir.
(Harris yöntemi bunun yerine `det(M) − k·trace(M)²` kullanır.)

**Kodda:** `hareket_tahmin_et()`:

```python
cv2.goodFeaturesToTrack(onceki_gri, maxCorners=300, qualityLevel=0.01, minDistance=20, blockSize=3)
```

| Parametre | Anlamı |
|---|---|
| `maxCorners=300` | En güçlü 300 köşe alınır |
| `qualityLevel=0.01` | Skoru, en iyi köşenin skorunun %1'inden küçük olanlar atılır |
| `minDistance=20` | İki köşe arasında en az 20 piksel olur; noktalar görüntüye dağılır |
| `blockSize=3` | M matrisinin hesaplandığı pencere 3×3 |

10'dan az köşe bulunursa (`EN_AZ_NOKTA`) hareket **güvenilmez** sayılır ve `None` döner.

**Kullanmasaydık?** Rastgele ya da ızgara noktaları seçseydik çoğu düz çim veya çizgi üzerine düşer, aperture
problemi yüzünden yanlış takip edilirdi.

**Sınırlama:** Ön plandaki oyuncuların forma numaraları, skor bandı yazıları da köşedir; bunlar da seçilir.
Bunları RANSAC eler (bölüm 7).

**Hoca sorabilir:** *"Neden min(λ1, λ2)?"* → İki yönde de değişim olmasını garanti eder; Lucas-Kanade'nin
çözülebilmesi için gereken koşulla aynıdır (bölüm 5). *"minDistance olmasa ne olurdu?"* → Noktalar tek bir dokulu
bölgeye (ör. tribün) yığılırdı; o bölge oyuncu tarafından kapatılırsa tahmin bozulurdu.

---

## 5. Lucas-Kanade optik akış

**Nedir?** Bir noktanın bir sonraki karede nereye gittiğini bulan yöntem (Lucas & Kanade, 1981).

**Varsayımlar:**
1. **Parlaklık sabitliği:** Nokta hareket etse de parlaklığı değişmez: `I(x+u, y+v, t+1) = I(x, y, t)`
2. **Küçük hareket:** Taylor açılımı yapılabilir → `Ix·u + Iy·v + It = 0`
   (1 denklem, 2 bilinmeyen (u, v) → tek başına çözülemez; aperture problemi budur)
3. **Komşuluk:** Pencere içindeki tüm pikseller aynı (u, v) ile hareket eder → pencere kadar denklem.

**Çözüm (en küçük kareler):**

```
⎡ Σ Ix²    Σ IxIy ⎤ ⎡u⎤     ⎡ Σ Ix·It ⎤
⎢                  ⎥ ⎢ ⎥ = − ⎢         ⎥     yani   M · [u v]ᵀ = −b
⎣ Σ IxIy   Σ Iy²  ⎦ ⎣v⎦     ⎣ Σ Iy·It ⎦
```

Soldaki matris, **Shi-Tomasi'deki M matrisinin ta kendisidir.** M'nin tersinin alınabilmesi için iki özdeğerin de
büyük olması gerekir. Shi-Tomasi tam bu noktaları seçtiği için ikili birlikte çok iyi çalışır.

**Kodda:**

```python
yeni_noktalar, durum, _ = cv2.calcOpticalFlowPyrLK(onceki_gri, simdiki_gri, noktalar, None)
```

Varsayılan parametreler kullanılır: pencere `winSize=(21,21)`, piramit `maxLevel=3`, en fazla 30 iterasyon.
`durum` dizisinde 1 = bulundu, 0 = bulunamadı. Bulunamayanlar atılır; 10'dan az nokta kalırsa hareket güvenilmez sayılır.

**Kullanmasaydık?** Her karede köşeleri yeniden bulup "hangi köşe hangisine karşılık geliyor" diye eşleştirmek
gerekirdi (ör. ORB tanımlayıcılarıyla). Daha karmaşık ve ardışık karelerde gereksiz.

**Sınırlamalar:** Ani ışık değişimi (flaş), hareket bulanıklığı ve çok büyük hareketler takibi bozar.

**Hoca sorabilir:** *"Optik akış denklemini yazın."* → `Ix·u + Iy·v + It = 0`. *"Neden tek pikselde çözülemez?"* →
1 denklem, 2 bilinmeyen.

---

## 6. Image pyramid (görüntü piramidi)

**Nedir?** Görüntünün art arda yarıya küçültülmüş kopyaları: 640×360 → 320×180 → 160×90 → 80×45.
Her küçültmeden önce Gauss bulanıklaştırma yapılır (örtüşmeyi (aliasing) önlemek için).

**Neden?** Lucas-Kanade "küçük hareket" varsayar. Ekranda 40 piksellik bir kayma, 3. seviyede (1/8 boyut) sadece
5 pikseldir. Algoritma önce en küçük görüntüde kaba hareketi bulur, sonra her seviyede bunu 2 ile çarpıp inceltir
(*coarse-to-fine*).

**Kodda:** `calcOpticalFlowPyrLK` içindeki **"Pyr"**; `maxLevel=3` (varsayılan) → 4 seviye.

**Kullanmasaydık?** Hızlı pan hareketlerinde (kare başına 20–50 piksel) takip başarısız olurdu.

**Hoca sorabilir:** *"Piramit olmadan en fazla ne kadar hareket yakalanır?"* → Kabaca pencere boyutunun yarısı
mertebesinde (birkaç piksel).

---

## 7. RANSAC, inlier ve outlier

**Nedir?** *RANdom SAmple Consensus* (Fischler & Bolles, 1981). Aykırı verilerin çok olduğu durumda model
uydurma yöntemi.

**Neden?** Takip edilen noktaların bir kısmı **oyunculara, topa, skor bandına** aittir ve kamera hareketini
göstermez. Hepsinin ortalaması alınsaydı sonuç bozulurdu.

**Algoritma (estimateAffinePartial2D içinde):**
1. Rastgele **2 nokta çifti** seç (4 parametreli model için 2 nokta yeterli).
2. Bu 2 noktadan dönüşümü hesapla.
3. Tüm noktaları bu dönüşümle taşı; tahmini ile gerçek konumu **3 pikselden** yakın olanlar **inlier (iç değer)**,
   diğerleri **outlier (aykırı değer)**.
4. Çok sayıda tekrar et; **en çok inlier'ı olan modeli** seç.
5. Son modeli tüm inlier'larla yeniden hesapla (Levenberg–Marquardt ile iyileştirme).

Gerekli deneme sayısı: `N = log(1 − p) / log(1 − wˢ)` (p: başarı olasılığı, w: inlier oranı, s = 2 örnek).
Örnek: w = 0.5, p = 0.99 → N ≈ 16 deneme yeter. OpenCV en fazla 2000 deneme yapar.

**Kodda:**

```python
m, icdekiler = cv2.estimateAffinePartial2D(p0, p1, method=cv2.RANSAC, ransacReprojThreshold=3.0)
```

`icdekiler`: her nokta için 1 (inlier) / 0 (outlier). Inlier sayısı 10'dan azsa hareket güvenilmez sayılır.

**Temel varsayım:** *Arka plan noktaları, ortak hareket eden en büyük gruptur.* Arka plan baskınsa RANSAC kamera
hareketini seçer.

**Sınırlama (önemli):** Görüntünün çoğunu **birlikte hareket eden** ön plan nesneleri kaplarsa (yakın çekimde koşan
oyuncu grubu) en büyük grup onlar olur ve RANSAC **yanlış hareketi** seçer. Senaryo 6 bu durumu test eder (bkz.
TEST_SONUCLARI.md). Yayındaki **sabit grafikler** (skor bandı, kanal logosu) da "hareketsiz" bir grup oluşturur;
arka plandan küçük oldukları sürece sorun çıkarmazlar.

**Hoca sorabilir:** *"Inlier eşiğini 3 px'ten 30 px'e çıkarsak ne olur?"* → Oyuncu noktaları da inlier sayılır,
tahmin bozulur. *"Çok küçük, 0.1 px yapsak?"* → Gürültü yüzünden doğru noktalar bile outlier olur.
*"En küçük kareler neden yetmez?"* → Tek bir uzak aykırı nokta bile sonucu büyük ölçüde kaydırır.

---

## 8. Similarity (benzerlik) dönüşümü

**Nedir?** Öteleme + dönme + **eşit** ölçeklemedir. Şekiller korunur (daire daire kalır), sadece büyür/küçülür,
döner, kayar. **4 serbestlik derecesi** vardır.

```
⎡x'⎤   ⎡ s·cos(a)  −s·sin(a) ⎤ ⎡x⎤   ⎡dx⎤
⎣y'⎦ = ⎣ s·sin(a)   s·cos(a) ⎦ ⎣y⎦ + ⎣dy⎦
```

| Dönüşüm | Serbestlik | İçerdiği |
|---|---|---|
| Öteleme | 2 | dx, dy |
| **Benzerlik** | **4** | + dönme, eşit ölçek |
| Affine | 6 | + farklı x/y ölçek, kayma (shear) |
| Homografi | 8 | + perspektif |

**Neden benzerlik?** Konudaki pan, tilt, zoom ve kamera dönmesini **tam olarak** karşılar. Affine veya homografi
gereksiz serbestlik ekler: Gürültülü tahminde görüntüde yamulma ve eğilme (shear) oluşabilir.

**Parametrelerin çıkarılması** (`hareket_tahmin_et`):

```python
dx = m[0, 2];  dy = m[1, 2]
aci = np.arctan2(m[1, 0], m[0, 0])                       # atan2(s·sin a, s·cos a) = a
log_olcek = np.log(np.sqrt(m[0, 0]**2 + m[1, 0]**2))     # sqrt(s²cos²a + s²sin²a) = s
```

**Görüntü merkezi:** Noktalar önce `merkez = (w/2, h/2)` çıkarılarak merkeze göre ifade edilir. OpenCV'de orijin
**sol üst köşedir**. Orijine göre hesaplanan zoom, merkezdeki bir nesneyi de kaydırmış gibi görünür ve dx, dy'ye
sahte öteleme karışır. Merkeze göre hesaplanınca zoom ve dönme merkezden olur; dx, dy saf pan/tilt'i gösterir.

**Sınırlama:** Kamera gerçekte döndüğünde (pan) çok geniş açılı lenslerde hafif perspektif değişimi olur;
benzerlik dönüşümü bunu modelleyemez. Yayın kameralarında (uzak sahne, dar açı) bu etki küçüktür.

**Hoca sorabilir:** *"Neden 2 nokta yeterli?"* → Her nokta çifti 2 denklem verir (x ve y); 4 bilinmeyen için 2
çift gerekir. *"Homografi neden kullanmadınız?"* → 8 parametre gerekir, gürültüye daha duyarlıdır; konudaki
hareketler için gereksizdir.

---

## 9. Pan, tilt, rotation ve zoom

| Kamera hareketi | Görüntüdeki etkisi | Parametre |
|---|---|---|
| **Pan** (sağa-sola dönme) | Görüntü yatay kayar | `dx` |
| **Tilt** (yukarı-aşağı) | Görüntü dikey kayar | `dy` |
| **Rotation / roll** (eksen etrafında dönme) | Görüntü döner | `a` (açı) |
| **Zoom** | Görüntü büyür/küçülür | `s` (ölçek) |

Not: Kamera sağa pan yapınca sahne görüntüde **sola** kayar, yani dx < 0 olur. Bu yüzden yörünge grafiğinde
sağa pan yapan kameranın X eğrisi azalır.

**Zoom için logaritma:** Zoom **çarpımsal** birikir: Üç kare boyunca %10 zoom = 1.1 × 1.1 × 1.1 = 1.331.
Sonraki adımda hareketleri **topluyoruz**. Logaritma çarpmayı toplamaya çevirir:

```
log(1.1·1.1·1.1) = log 1.1 + log 1.1 + log 1.1 = 0.2859   →   e^0.2859 = 1.331
```

Bu yüzden ölçek `log(s)` olarak saklanır; grafikte tekrar `exp` ile gerçek ölçeğe çevrilir. Log kullanmasaydık
1.1 + 1.1 + 1.1 = 3.3 gibi anlamsız bir sonuç çıkardı. Bir başka güzel özellik: büyütme ve küçültme simetrik olur
(log 2 = −log 0.5).

**Hoca sorabilir:** *"Zoom'u neden toplamadınız da log aldınız?"* → Çarpımsal birikim; log ile toplanabilir.

---

## 10. Dönüşüm matrisleri ve homojen koordinatlar

2×3 matris `[A | t]` bir noktayı `x' = A·x + t` ile taşır. Matris çarpımıyla birleştirebilmek için 3×3
**homojen** biçim kullanılır:

```
⎡x'⎤   ⎡ a  −b  dx ⎤ ⎡x⎤
⎢y'⎥ = ⎢ b   a  dy ⎥ ⎢y⎥        (a = s·cos θ,  b = s·sin θ)
⎣1 ⎦   ⎣ 0   0   1 ⎦ ⎣1⎦
```

Böylece "önce A, sonra B" dönüşümü tek bir matris olur: `B · A`. Test betiğinde (`testleri_calistir.py`)
doğruluk ölçümü bu 3×3 matrislerle yapılır.

**Merkeze göre dönüşüm:** Merkez c etrafında dönme/ölçek: `x' = R·(x − c) + c + t`.
`duzeltme_matrisi()` bu formülü açık yazar:

```
x' = a(x − cx) − b(y − cy) + cx + dx
y' = b(x − cx) + a(y − cy) + cy + dy
```

---

## 11. Kamera yörüngesi (cumsum) ve yaklaşımın doğruluğu

**Nedir?** Her karede kameranın, ilk kareye göre **toplam** konumu.

**Kodda:** `yorunge_hesapla()`:

```python
yorunge = np.vstack([np.zeros(4), np.cumsum(hareketler, axis=0)])
```

İlk kare 0 kabul edilir; her satır `[toplam dx, toplam dy, toplam açı, toplam log ölçek]` olur.
Örnek: hareketler `5, 5, 6` px ise yörünge `0, 5, 10, 16` olur.

**Matematiksel not: Bu bir yaklaşımdır.** Tam doğru birikim matris çarpımıdır: `C_i = M_i · M_{i−1} ⋯ M_1`.

- **Açı ve log ölçek için toplama TAM doğrudur:** 2B dönmeler sıra değiştirebilir;
  `s1·R(a1) · s2·R(a2) = s1·s2·R(a1 + a2)` → açılar toplanır, log ölçekler toplanır.
- **Öteleme için yaklaşıktır:** Tam formül `t_toplam = Σ A_{i..k+1}·t_k`; yani önceki ötelemeler, sonradan gelen
  dönme/zoom ile çarpılmalıdır. `cumsum` bu çarpanları 1 kabul eder.

**Bu hata önemli mi?** Test ettik. Aynı videolarda 3×3 matris çarpımıyla tam hesap yapan bir sürüm ile `cumsum`
karşılaştırıldı (gerçek kamera hareketine göre):

| Video | Yöntem | Kalan titreme x | Kalan titreme y | Sapma x |
|---|---|---|---|---|
| Birleşik titreme | cumsum | 0.787 px | 0.372 px | 9.82 px |
| Birleşik titreme | matris çarpımı | 0.791 px | 0.322 px | 9.72 px |
| Sadece zoom titremesi | cumsum | 0.668 px | 0.222 px | 8.18 px |
| Sadece zoom titremesi | matris çarpımı | 0.670 px | 0.222 px | 8.34 px |

(Bu deney, dolgu düzeltmesinden (bölüm 12) önce yapıldı; sapma değerlerinin büyük kısmı o hatadan geliyordu.)

Fark 0.1 piksel mertebesindedir, çünkü düzeltme **yumuşak − ham** farkından hesaplanır. Kareden kareye açı ve
zoom değişimi küçük olduğu için (A ≈ birim matris) ihmal edilen çarpanlar farkı neredeyse hiç etkilemez.
**Bu yüzden basit `cumsum` yöntemi korunmuştur.**

**Ne zaman bozulur?** Kamera 1–2 saniye içinde çok büyük açılarla dönerse (yayında olmaz) veya video içinde
çok büyük zoom farkları ile hızlı pan birlikte olursa. Bu durumda 3×3 matris birikimi gerekir.

**Hoca sorabilir:** *"Ötelemeleri toplamak neden yaklaşık?"* → Zoom sonrası bir piksellik kayma, zoom öncesindeki
bir piksellik kaymayla aynı sahne mesafesi değildir. *"Açıları toplamak neden doğru?"* → 2B dönmeler sıra
değiştirebilir (komütatif).

---

## 12. Hareketli ortalama ve low-pass (alçak geçiren) filtreleme

**Nedir?** Her değer, kendisi ve çevresindeki değerlerin ortalamasıyla değiştirilir:

```
y[n] = (1 / (2r+1)) · Σ_{k=−r..r} x[n+k]
```

Projede r = 30 (arayüzde "Yumuşatma") → pencere 61 kare. Kodda `np.convolve` ile **konvolüsyon** olarak
yapılır (filtre çekirdeği = 61 tane 1/61).

**Neden low-pass?** Hızlı değişen titreme pencerede pozitif-negatif değerlerle birbirini götürür. Yavaş değişen
pan/zoom pencere boyunca neredeyse doğrusal olduğundan ortalaması kendisine eşittir, yani korunur.
Frekans tepkisi sinc biçimlidir: 30 fps'de 61 karelik pencere yaklaşık **0.5 Hz'den hızlı** hareketleri
bastırır.

**Uçlar sorunu ve düzeltmesi:** Videonun başında ve sonunda ortalama için yeterli kare yoktur; dizi uzatılmalıdır.

| Dolgu yöntemi | Uçta varsayım | Sonuç (pan sürerken) |
|---|---|---|
| `edge` (eski sürüm) | Kamera aniden durdu | Videonun başında/sonunda **30–45 px** kayma (ölçüldü) |
| `reflect`, `odd` (yeni) | Kamera aynı hızla devam ediyor | Kayma yok (≈1 px) |

`odd reflect` formülü: `x[−k] = 2·x[0] − x[k]`. Bu, doğrusal bir hareketi uca doğru aynen uzatır. Doğrusal bir
dizinin ortalaması kendisine eşit olduğu için uçta hata oluşmaz. Kodda:
`np.pad(..., mode="reflect", reflect_type="odd")`.

**Parçalı yumuşatma:** Sahne geçişinde iki farklı çekimin hareketi birbirine karışmasın diye yörünge güvenilmez
geçişlerde parçalara bölünür ve her parça ayrı yumuşatılır (`yorunge_hesapla`).

**Yarıçapın etkisi:**

| r | Sonuç |
|---|---|
| Küçük (5–15) | Hareketi hızlı takip eder, biraz titreme kalır |
| 20–40 | Dengeli |
| Büyük (60–100) | Çok sabit, ama ani pan'e geç yetişir; kenar boşluğu artar |

**Kullanmasaydık?** Yumuşak yörünge = sabit (0) alınsaydı bilinçli pan/zoom da "titreme" sayılıp silinirdi;
görüntü sahnenin dışına kayardı.

**Sınırlama:** Kamera aniden pan'e başlarsa ortalama bu köşeyi yuvarlar; başlangıçta düzeltme büyür ve kenarda
boşluk görülebilir. Ayrıca bütün videoyu gerektirir; canlı yayında gerçek zamanlı kullanılamaz (Kalman filtresi
gerekir).

**Hoca sorabilir:** *"Bu filtrenin frekans tepkisi nedir?"* → Sinc benzeri, alçak geçiren.
*"Gauss filtresi kullansaydınız?"* → Daha yumuşak frekans tepkisi verirdi; mantık aynıdır.

---

## 13. Affine dönüşüm ile kareyi düzeltme (warp)

**Düzeltme miktarı:** `farklar = yumusak − yorunge`. Bu, her karede kameranın istenen yerden ne kadar saptığının
**tersidir**.

**Yön kontrolü:** Kamera titreyip sahneyi 5 px **sağa** kaydırdıysa: ham yörünge yumuşak yörüngeden 5 px fazladır →
fark = −5 → kare 5 px **sola** itilir → sahne yerine döner. Aynı mantık açı ve log ölçek için de geçerlidir.
Bu, test videolarında gerçek kamera hareketiyle doğrulanmıştır (TEST_SONUCLARI.md): yön yanlış olsaydı titreme
azalmaz, iki katına çıkardı.

**Kenar zoom'u ile birlikte matris** (`duzeltme_matrisi`): Önce titreme düzeltmesi D, sonra merkezden k kat zoom
(K) uygulanır: `x' = k·[R(x − c) + t] + c`. Bu yüzden hem ölçek hem öteleme k ile çarpılır:

```python
s = np.exp(log_s) * kirpma
dx, dy = dx * kirpma, dy * kirpma
```

*(Eski sürümde öteleme k ile çarpılmıyordu; bu yüzden titreme %8 eksik düzeltiliyordu. Düzeltildi.)*

**warpAffine nasıl çalışır?** Çıkış görüntüsündeki **her piksel** için matrisin **tersi** ile kaynaktaki karşılığı
bulunur (ters eşleme / inverse mapping). İleri eşleme yapılsaydı çıkışta boş delikler kalırdı.

**Kodda:** `cv2.warpAffine(kare, m, (w, h), borderMode=cv2.BORDER_REPLICATE)`.

---

## 14. Interpolation (ara değer bulma)

Ters eşlemede kaynak konum genelde tam sayı değildir (ör. x = 120.37, y = 45.81). `warpAffine` varsayılan olarak
**bilinear interpolasyon** (`INTER_LINEAR`) kullanır; en yakın 4 pikselin uzaklığa göre ağırlıklı ortalamasını alır:

```
I(x, y) ≈ (1−α)(1−β)·I00 + α(1−β)·I10 + (1−α)β·I01 + αβ·I11      (α, β: kesirli kısımlar)
```

**Diğer seçenekler:** En yakın komşu (hızlı ama tırtıklı), bikübik (16 piksel; daha keskin ama yavaş).

**Sınırlama:** İnterpolasyon görüntüyü çok az yumuşatır (bulanıklaştırır). Kenar zoom'u büyüdükçe bu etki artar.

**Hoca sorabilir:** *"Neden ileri değil ters eşleme?"* → Her çıkış pikseline tam bir değer atanır, delik kalmaz.

---

## 15. Border replication (kenar çoğaltma)

Kare kaydırılınca bazı çıkış pikselleri kaynak görüntünün **dışına** düşer. `BORDER_REPLICATE`, en yakın kenar
pikselini tekrarlar:

```
aaaa | abcdefgh | hhhh
```

Varsayılan `BORDER_CONSTANT` siyah (0) koyardı; siyah şeritler titreme gibi yanıp söner ve göze çok batar.
Çoğaltılan kenar daha az fark edilir, ama uzun "çizgili" bir görünüm oluşturabilir.

---

## 16. Crop ve zoom (kenar zoom oranı)

**Nedir?** Düzeltmeden sonra görüntü merkezden k kat (varsayılan 1.08) büyütülür. Kenarlar kadrajın dışına çıkar.

**Ne kadar pay kalır?** Her kenarda `(1 − 1/k)/2` oranında pay vardır. k = 1.08 → her yanda **%3.7**;
640×360'ta yaklaşık **24 px** yatay, **13 px** dikey. Düzeltme bu paydan büyükse çoğaltılmış kenar görünür.

**Bedeli:** Görüntünün kenarları kaybolur; çözünürlük biraz düşer (interpolasyon).

**Hoca sorabilir:** *"Kırpmayı neden sabit seçtiniz?"* → Basitlik için. Daha gelişmiş yöntemler her video için
gereken en küçük kırpmayı otomatik hesaplar.

---

## 17. Güvenilirlik kontrolleri (hatalı hareketin engellenmesi)

`hareket_tahmin_et()` şu durumlarda `None` döndürür ve o kare geçişi "güvenilmez" sayılır:

| Kontrol | Sabit | Yakalanan durum |
|---|---|---|
| Köşe sayısı < 10 | `EN_AZ_NOKTA` | Dokusuz görüntü |
| Takip edilen < 10 | `EN_AZ_NOKTA` | Optik akış başarısız |
| RANSAC inlier < 10 | `EN_AZ_NOKTA` | Güvenilir arka plan eşleşmesi yok (sahne geçişi, kalabalık) |
| \|dx\| > %25 genişlik, \|dy\| > %25 yükseklik | `EN_FAZLA_KAYMA` | Mantıksız büyük kayma |
| \|açı\| > 5° | `EN_FAZLA_ACI` | Mantıksız dönme |
| \|zoom\| > %10 | `EN_FAZLA_ZOOM` | Mantıksız zoom (sahne geçişinde 1.24 ölçüldü) |

Güvenilmez geçişte hareket **0** (kamera durdu) kabul edilir ve yörünge orada parçalara bölünür. Grafikte bu
kareler gri kesikli çizgiyle gösterilir.

**Eşikler nasıl seçildi?** Test videolarında ölçüldü: Normal karelerde inlier sayısı genelde 120–260 (medyan),
en zor karelerde 22–26; sahne geçişinde 5. Sahne geçişinde tahmin edilen hareket de mantıksızdı (tek karede
1.24 ölçek). Bir kare içindeki gerçekçi en büyük hareketler sınırların çok altında.

**Sınırlama, eşik ödünleşimi:** Eşikler sabittir. Sahne geçişli test videosunda gerçekten büyük bir sarsıntı karesi
(21 px, −28 px) optik akışla iyi takip edilemedi ve yalnızca **9 inlier** ile eşiğin altında kaldı. Bu kare yanlışlıkla
güvenilmez sayıldı ve stabil videoda tek karelik bir sıçrama oluştu (TEST_SONUCLARI.md, senaryo 8). Eşik düşürülürse
böyle kareler kurtarılır ama sahne geçişleri kaçabilir. Ayrıca çok hızlı bir yayın pan'ı (kare başına > %25 genişlik)
yanlışlıkla güvenilmez sayılabilir; yumuşak geçişler (dissolve) ve yayın grafik animasyonları ise yakalanamaz.

---

## 18. Yan yana karşılaştırma ve grafikler

- `np.hstack([kare, stabil])`: İki 640×360 görüntüyü yan yana birleştirip 1280×360 kare yapar.
  `cv2.putText` ile "ORIJINAL" / "STABIL" yazılır (OpenCV'nin yazı tipi Türkçe karakter desteklemez; bu yüzden
  "ORİJİNAL" yerine "ORIJINAL").
- `grafik_kaydet()`: Matplotlib ile dört alt grafik çizer: X, Y, açı (derece), ölçek. Kırmızı = ham yörünge,
  yeşil = yumuşatılmış. İkisi arasındaki fark, her karede uygulanan düzeltmedir.

---

## 19. Projenin genel sınırlamaları (özet)

1. **Ön plan baskınsa** (görüntünün yarısından fazlası birlikte hareket eden nesne) RANSAC yanlış hareketi seçebilir.
2. **Dokusuz sahnede** (düz çim, gökyüzü) köşe bulunamaz; o kısımlar düzeltilmez.
3. **Gerçek zamanlı değildir**: Bütün videoyu iki kez okur.
4. **Perspektif** ve lens bozulması modellenmez (benzerlik dönüşümü).
5. **Hareket bulanıklığı** (motion blur) düzeltilmez: Titrek karedeki bulanıklık stabil videoda da kalır.
6. **Ses korunmaz**: OpenCV `VideoWriter` sadece görüntü yazar.
7. **Sabit grafikler** (skor bandı, logo) düzeltmeyle birlikte kayar; çünkü onlar da görüntünün bir parçasıdır.
8. **Kenarlar** kırpılır ve hafif çözünürlük kaybı olur.

---

## 20. Sözlü sınav için hızlı soru-cevap

| Soru | Kısa cevap |
|---|---|
| Ön plan nesnelerini nasıl ayırdınız? | RANSAC: Arka plan en büyük ortak hareket grubu, oyuncu noktaları outlier. |
| Neden köşe noktası? | Aperture problemi: Sadece köşede iki yönlü hareket ölçülebilir. |
| Shi-Tomasi ile LK'nin bağlantısı? | İkisi de aynı M (yapı tensörü) matrisini kullanır; LK'nin çözülebilmesi için iki özdeğer büyük olmalı. |
| Piramit neden? | Büyük hareketleri küçük görüntüde küçük harekete çevirmek için. |
| Neden benzerlik dönüşümü? | Pan/tilt/zoom/dönme = 4 parametre; daha fazlası gürültüye duyarlı. |
| Neden log(ölçek)? | Zoom çarpımsal birikir; log ile toplanabilir. |
| cumsum doğru mu? | Açı ve log ölçek için tam doğru, öteleme için yaklaşık; testte fark < 0.1 px. |
| Pan/zoom neden silinmiyor? | Sadece yörüngenin yüksek frekanslı kısmı (yumuşak − ham) düzeltiliyor. |
| Siyah kenarlar? | %8 merkezden zoom + BORDER_REPLICATE. |
| Sahne geçişi? | Inlier < 10 veya mantıksız hareket → güvenilmez → yörünge orada bölünür. |
| Nasıl doğruladınız? | Sentetik videoda gerçek kamera hareketi biliniyor; stabil kameranın istenen yoldan sapması ölçüldü. |
| Gerçek zamanlı olur mu? | Bu haliyle hayır; hareketli ortalama gelecekteki kareleri kullanıyor. Kalman filtresi gerekir. |

---

## 21. Yapay zekâ desteğinin kullanımı (dürüst beyan)

Bu projede **Anthropic Claude** yapay zekâ asistanı (Claude Code masaüstü uygulaması) kullanılmıştır.
Hangi aşamada ne yapıldığı:

| Aşama | Yapay zekânın rolü | Öğrencinin rolü |
|---|---|---|
| Konu ve gereksinimler | — | Hocanın verdiği konu ve teslim şartlarını iletti |
| Yöntem seçimi | Klasik stabilizasyon zincirini önerdi (Shi-Tomasi, LK, RANSAC, hareketli ortalama) | Kabul etti; derin öğrenme kullanılmamasını şart koştu |
| Kod (`stabilizer.py`, `main.py`) | Kodun tamamını yazdı | Arayüz görünümü ve sadelik konusunda yönlendirdi |
| Test videosu üretici ve test betiği | Yazdı ve çalıştırdı | Hangi senaryoların test edileceğini belirledi |
| Matematik kontrolü | cumsum yaklaşımını, dolgu hatasını, kenar zoom hatasını buldu ve düzeltti | Matematiksel doğruluk kontrolü istedi |
| Gerçek video | Açık lisanslı videoyu buldu; öğrencinin izniyle indirdi ve test etti | İndirmeye onay verdi |
| EXE | PyInstaller ile oluşturdu ve bu bilgisayarda çalıştırdı | — |
| Dokümanlar (README, bu dosya, TEST_SONUCLARI) | Yazdı | — |

**Öneriler:**
- Bu dosyadaki her bölümü kodla karşılaştırarak çalışın ve testleri kendiniz yeniden çalıştırın (`python testleri_calistir.py`).
- Dersin yapay zekâ kullanımı politikasını kontrol edin ve gerekirse bu beyanı raporunuza ekleyin.

---

## 22. Kaynaklar

- J. Shi, C. Tomasi, "Good Features to Track", CVPR 1994.
- B. D. Lucas, T. Kanade, "An Iterative Image Registration Technique with an Application to Stereo Vision", IJCAI 1981.
- J.-Y. Bouguet, "Pyramidal Implementation of the Lucas Kanade Feature Tracker", Intel, 2000.
- M. A. Fischler, R. C. Bolles, "Random Sample Consensus", Communications of the ACM, 1981.
- OpenCV dokümantasyonu: `goodFeaturesToTrack`, `calcOpticalFlowPyrLK`, `estimateAffinePartial2D`, `warpAffine`, `BorderTypes`.
- LearnOpenCV, "Video Stabilization Using Point Feature Matching in OpenCV" (klasik cumsum + hareketli ortalama örneği).
- R. C. Gonzalez, R. E. Woods, *Digital Image Processing* (gri tonlama, konvolüsyon, interpolasyon, uzaysal filtreleme).
