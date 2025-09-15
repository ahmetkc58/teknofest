@echo off
echo ========================================
echo    Trafik Isigi Kalibrasyon Sistemi
echo ========================================
echo.
echo 1. Manuel Kalibrasyon (Tiklayarak)
echo 2. Otomatik Kalibrasyon (Model ile)
echo 3. Car Detection (car_detection.py)  
echo 4. SUMO Controller (sumo_car_controller.py)
echo 5. Koordinat Guncelle (koordinat_guncelle.py)
echo 6. Konfigurasyonu Goster (main_config.py)
echo 7. Cikis
echo.
set /p choice="Seciminizi yapin (1-7): "

if "%choice%"=="1" (
    echo.
    echo Manuel kalibrasyon baslatiliyor...
    echo Fare ile 4 trafik isiginin ortasina tiklayin!
    cd yeni_sistem
    python manual_calibration.py
    cd ..
    pause
) else if "%choice%"=="2" (
    echo.
    echo Otomatik kalibrasyon baslatiliyor...
    cd yeni_sistem
    python traffic_light_calibration.py
    cd ..
    pause
) else if "%choice%"=="3" (
    echo.
    echo Car Detection baslatiliyor...
    cd yeni_sistem
    python car_detection.py --log
    cd ..
    pause
) else if "%choice%"=="4" (
    echo.
    echo SUMO Controller baslatiliyor...
    cd yeni_sistem
    python sumo_car_controller.py
    cd ..
    pause
) else if "%choice%"=="5" (
    echo.
    echo Koordinat guncelleme aciliyor...
    cd yeni_sistem
    python koordinat_guncelle.py
    cd ..
    pause
) else if "%choice%"=="6" (
    echo.
    echo Mevcut konfigurasyon gosteriliyor...
    cd yeni_sistem
    python main_config.py
    cd ..
    pause
) else if "%choice%"=="7" (
    echo Cikis yapiliyor...
    exit
) else (
    echo Gecersiz secim!
    pause
)

goto :eof