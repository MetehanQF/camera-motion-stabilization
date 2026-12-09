"""
Kamera Hareket Stabilizasyonu - Arayüz
Video seçilir, ayarlar yapılır ve "Stabilize Et" butonuna basılır.
Sonuç: <video>_stabil.mp4 ve <video>_yorunge.png

Arayüzsüz kullanım (EXE testi için):  KameraStabilizasyon.exe video.mp4
"""

import ctypes
import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import cv2

import stabilizer

# Renkler (mor koyu tema)
ARKA = "#16121f"       # pencere arka planı
KART = "#221b33"       # kart arka planı
GIRIS = "#30264a"      # giriş kutusu / kaydırıcı yolu
MOR = "#8b5cf6"        # ana vurgu rengi
MOR_ACIK = "#a78bfa"
MOR_KOYU = "#6d28d9"
YAZI = "#f3efff"
SOLUK = "#a197bd"      # açıklama yazıları

YAZI_TIPI = "Segoe UI"


class Uygulama:
    def __init__(self, pencere):
        self.pencere = pencere
        pencere.title("Kamera Hareket Stabilizasyonu")
        pencere.configure(bg=ARKA)
        pencere.resizable(False, False)

        # Pencere ikonu: mor kare
        ikon = tk.PhotoImage(width=16, height=16)
        ikon.put(MOR, to=(0, 0, 16, 16))
        pencere.iconphoto(True, ikon)
        self.ikon = ikon

        self.video_yolu = tk.StringVar()
        self.yaricap = tk.IntVar(value=30)
        self.kirpma = tk.DoubleVar(value=1.08)
        self.yan_yana = tk.BooleanVar(value=True)
        self.onizle = tk.BooleanVar(value=True)
        self.durum = tk.StringVar(value="Bir video seçin.")
        self.calisiyor = False       # işlem sürerken ikinci işlem başlatılmasın
        self.iptal = False           # İptal butonu / ESC ile True olur
        self.kapat_istendi = False
        pencere.protocol("WM_DELETE_WINDOW", self.kapat)

        self.stil_ayarla()

        ana = tk.Frame(pencere, bg=ARKA, padx=24, pady=20)
        ana.pack()

        # ---------- Başlık ----------
        tk.Label(ana, text="Kamera Stabilizasyonu", bg=ARKA, fg=YAZI,
                 font=(YAZI_TIPI, 18, "bold")).pack(anchor="w")
        tk.Label(ana, text="Pan · Tilt · Zoom içeren videolarda arka plan tabanlı titreme giderme",
                 bg=ARKA, fg=SOLUK, font=(YAZI_TIPI, 9)).pack(anchor="w", pady=(0, 14))

        # ---------- Video seçimi ----------
        kart = self.kart_olustur(ana, "VİDEO")
        satir = tk.Frame(kart, bg=KART)
        satir.pack(fill="x")
        tk.Entry(satir, textvariable=self.video_yolu, width=46, bg=GIRIS, fg=YAZI,
                 insertbackground=YAZI, relief="flat", font=(YAZI_TIPI, 10),
                 highlightthickness=1, highlightbackground=GIRIS,
                 highlightcolor=MOR).pack(side="left", ipady=6, padx=(0, 8))
        self.gozat = self.buton_olustur(satir, "Gözat...", self.video_sec, ikincil=True)
        self.gozat.pack(side="left")

        # ---------- Ayarlar ----------
        kart = self.kart_olustur(ana, "AYARLAR")
        self.kaydirici_olustur(
            kart, "Yumuşatma", self.yaricap, 5, 100, lambda d: f"{int(d)} kare",
            "Büyük değer = daha sabit görüntü, ama kamera hareketini daha geç takip eder.")
        self.kaydirici_olustur(
            kart, "Kenar zoom oranı", self.kirpma, 1.0, 1.3, lambda d: f"{d:.2f}x",
            "Düzeltme sonrası oluşan boş kenarları gizlemek için görüntüyü büyütür.")
        self.onay_olustur(kart, "Orijinal ve stabil videoyu yan yana kaydet", self.yan_yana)
        self.onay_olustur(kart, "İşlem sırasında önizleme göster (ESC = durdur)", self.onizle)

        # ---------- Başlat + ilerleme ----------
        self.buton = self.buton_olustur(ana, "Stabilize Et", self.baslat)
        self.buton.pack(fill="x", pady=(6, 12), ipady=4)

        self.cubuk = ttk.Progressbar(ana, maximum=100, style="Mor.Horizontal.TProgressbar",
                                     length=440)
        self.cubuk.pack(fill="x")
        tk.Label(ana, textvariable=self.durum, bg=ARKA, fg=SOLUK,
                 font=(YAZI_TIPI, 9)).pack(anchor="w", pady=(6, 0))

        self.koyu_baslik_cubugu()

    # ---------- Görünüm yardımcıları ----------
    def stil_ayarla(self):
        stil = ttk.Style()
        stil.theme_use("clam")  # renk verilebilen tema
        stil.configure("Mor.Horizontal.TProgressbar", troughcolor=GIRIS, background=MOR,
                       bordercolor=GIRIS, lightcolor=MOR, darkcolor=MOR, thickness=10)
        stil.configure("Mor.Horizontal.TScale", troughcolor=GIRIS, background=MOR,
                       bordercolor=KART, lightcolor=MOR, darkcolor=MOR)
        stil.map("Mor.Horizontal.TScale", background=[("active", MOR_ACIK)])

    def kart_olustur(self, ebeveyn, baslik):
        dis = tk.Frame(ebeveyn, bg=KART, padx=16, pady=12)
        dis.pack(fill="x", pady=(0, 12))
        tk.Label(dis, text=baslik, bg=KART, fg=MOR_ACIK,
                 font=(YAZI_TIPI, 8, "bold")).pack(anchor="w", pady=(0, 8))
        return dis

    def buton_olustur(self, ebeveyn, yazi, komut, ikincil=False):
        renk, uzerinde = (GIRIS, "#3d3160") if ikincil else (MOR, MOR_KOYU)
        b = tk.Button(ebeveyn, text=yazi, command=komut, bg=renk, fg=YAZI,
                      activebackground=uzerinde, activeforeground=YAZI, relief="flat",
                      bd=0, cursor="hand2", padx=14, pady=5,
                      font=(YAZI_TIPI, 10, "bold" if not ikincil else "normal"),
                      disabledforeground=SOLUK)
        b.bind("<Enter>", lambda e: b.config(bg=uzerinde) if b["state"] == "normal" else None)
        b.bind("<Leave>", lambda e: b.config(bg=renk))
        return b

    def kaydirici_olustur(self, ebeveyn, baslik, degisken, alt, ust, bicim, aciklama):
        kutu = tk.Frame(ebeveyn, bg=KART)
        kutu.pack(fill="x", pady=(0, 10))
        ust_satir = tk.Frame(kutu, bg=KART)
        ust_satir.pack(fill="x")
        tk.Label(ust_satir, text=baslik, bg=KART, fg=YAZI,
                 font=(YAZI_TIPI, 10)).pack(side="left")
        deger = tk.Label(ust_satir, text=bicim(degisken.get()), bg=KART, fg=MOR_ACIK,
                         font=(YAZI_TIPI, 10, "bold"))
        deger.pack(side="right")

        def degisti(d):
            d = float(d)
            if isinstance(degisken, tk.IntVar):
                d = round(d)
            else:
                d = round(d, 2)
            degisken.set(d)
            deger.config(text=bicim(d))

        ttk.Scale(kutu, from_=alt, to=ust, variable=degisken, command=degisti,
                  style="Mor.Horizontal.TScale").pack(fill="x", pady=(4, 2))
        tk.Label(kutu, text=aciklama, bg=KART, fg=SOLUK,
                 font=(YAZI_TIPI, 8)).pack(anchor="w")

    def onay_olustur(self, ebeveyn, yazi, degisken):
        tk.Checkbutton(ebeveyn, text=yazi, variable=degisken, bg=KART, fg=YAZI,
                       selectcolor=GIRIS, activebackground=KART, activeforeground=YAZI,
                       font=(YAZI_TIPI, 10), bd=0, highlightthickness=0,
                       cursor="hand2").pack(anchor="w", pady=1)

    def koyu_baslik_cubugu(self):
        # Windows 10/11'de başlık çubuğunu koyu yapar (desteklenmezse bir şey olmaz)
        try:
            self.pencere.update()
            hwnd = ctypes.windll.user32.GetParent(self.pencere.winfo_id())
            deger = ctypes.c_int(1)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(deger),
                                                       ctypes.sizeof(deger))
        except Exception:
            pass

    # ---------- İşlemler ----------
    def video_sec(self):
        yol = filedialog.askopenfilename(
            title="Video seç",
            filetypes=[("Video dosyaları", "*.mp4 *.avi *.mov *.mkv"), ("Tümü", "*.*")])
        if yol:
            self.video_yolu.set(yol)
            self.durum.set("Hazır.")

    def ilerleme(self, yuzde, mesaj):
        self.cubuk["value"] = yuzde
        self.durum.set(f"{mesaj}  %{yuzde:.0f}")
        self.pencere.update()        # pencere donmasın, İptal butonu çalışsın
        return not self.iptal        # False dönerse stabilizer işlemi durdurur

    def onizleme(self, kare):
        # Ekrana sığması için küçült
        olcek = min(1.0, 1280 / kare.shape[1])
        if olcek < 1.0:
            kare = cv2.resize(kare, None, fx=olcek, fy=olcek)
        cv2.imshow("Onizleme (ESC = durdur)", kare)
        if cv2.waitKey(1) == 27:
            self.iptal = True
        return not self.iptal

    def iptal_et(self):
        self.iptal = True
        self.durum.set("İptal ediliyor...")

    def kapat(self):
        # İşlem sürerken pencere kapatılırsa önce işlemi durdur
        if self.calisiyor:
            self.iptal = True
            self.kapat_istendi = True
        else:
            self.pencere.destroy()

    def baslat(self):
        if self.calisiyor:
            return
        giris = self.video_yolu.get()
        if not os.path.isfile(giris):
            messagebox.showerror("Hata", "Lütfen geçerli bir video dosyası seçin.")
            return
        cikis, grafik = cikis_yollari(giris)

        # İşlem sürerken: Stabilize Et butonu İptal butonuna dönüşür
        self.calisiyor = True
        self.iptal = False
        self.buton.config(text="İptal Et", command=self.iptal_et)
        self.gozat.config(state="disabled")
        try:
            sonuc = stabilizer.stabilize_et(
                giris, cikis,
                yaricap=self.yaricap.get(),
                kirpma=self.kirpma.get(),
                yan_yana=self.yan_yana.get(),
                ilerleme=self.ilerleme,
                onizleme=self.onizleme if self.onizle.get() else None)
            cv2.destroyAllWindows()
            if sonuc is None:
                self.cubuk["value"] = 0
                self.durum.set("İptal edildi. Yarım kalan çıktı dosyası silindi.")
            else:
                yorunge, yumusak, gecersizler = sonuc
                stabilizer.grafik_kaydet(yorunge, yumusak, grafik, gecersizler)
                self.durum.set("Tamamlandı.")
                mesaj = f"Stabil video:\n{cikis}\n\nYörünge grafiği:\n{grafik}"
                if gecersizler:
                    mesaj += (f"\n\nNot: {len(gecersizler)} kare geçişinde güvenilir kamera "
                              "hareketi bulunamadı (sahne geçişi veya dokusuz görüntü "
                              "olabilir). Bu kareler düzeltilmeden bırakıldı.")
                messagebox.showinfo("Tamamlandı", mesaj)
        except Exception as hata:
            cv2.destroyAllWindows()
            self.durum.set("Hata oluştu.")
            if not self.kapat_istendi:
                messagebox.showerror("Hata", str(hata))
        finally:
            self.calisiyor = False
            if self.kapat_istendi:
                self.pencere.destroy()
            else:
                self.buton.config(text="Stabilize Et", command=self.baslat)
                self.gozat.config(state="normal")


def cikis_yollari(giris):
    """Çıktılar giriş videosunun yanına kaydedilir."""
    kok = os.path.splitext(giris)[0]
    return kok + "_stabil.mp4", kok + "_yorunge.png"


def komut_satirindan_calistir(giris):
    """Arayüz açmadan, varsayılan ayarlarla çalışır. Başarılıysa 0, hata olursa 1 döner."""
    try:
        cikis, grafik = cikis_yollari(giris)
        yorunge, yumusak, gecersizler = stabilizer.stabilize_et(giris, cikis)
        stabilizer.grafik_kaydet(yorunge, yumusak, grafik, gecersizler)
        return 0
    except Exception:
        return 1


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sys.exit(komut_satirindan_calistir(sys.argv[1]))
    kok = tk.Tk()
    Uygulama(kok)
    kok.mainloop()
