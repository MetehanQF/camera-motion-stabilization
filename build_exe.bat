@echo off
REM KameraStabilizasyon.exe dosyasini kaynak koddan olusturur.
REM Gereken: Python 3 (python.org) kurulu olmali.
cd /d "%~dp0"

echo [1/2] Gerekli kutuphaneler kuruluyor...
python -m pip install -r requirements.txt
if errorlevel 1 goto hata

echo [2/2] EXE olusturuluyor (birkac dakika surebilir)...
python -m PyInstaller --noconfirm KameraStabilizasyon.spec
if errorlevel 1 goto hata

echo.
echo Tamamlandi: dist\KameraStabilizasyon.exe
pause
exit /b 0

:hata
echo.
echo HATA: Islem tamamlanamadi. Yukaridaki mesajlari kontrol edin.
pause
exit /b 1
