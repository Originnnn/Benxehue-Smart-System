@echo off
chcp 65001 >nul
title Fix Loi Driver CH340 COM13 (PermissionError 31) - Ben Xe Hue

:: Kiem tra quyen Administrator
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo ====================================================================
    echo   DANG YEU CAU QUYEN QUAN TRI VIEN (ADMINISTRATOR)...
    echo ====================================================================
    powershell -Command "Start-Process cmd -ArgumentList '/c \"\"%~f0\"\"' -Verb RunAs"
    exit /b
)

echo ====================================================================
echo   HE THONG KIEM SOAT CONG BEN XE HUE - FIX DRIVER USB RELAY CH340
echo ====================================================================
echo.
echo [1/3] Dang go bo driver loi v3.9 (oem72.inf gay loi Code 31)...
pnputil /delete-driver oem72.inf /uninstall /force
echo.
echo [2/3] Dang cai dat driver CH340 on dinh v3.4 (WHQL Certified)...
pnputil /add-driver "%~dp0scripts\ch341_pilinux\CH341SER-master\CH341SER.INF" /install
echo.
echo [3/3] Quet lai phan cung USB-Serial...
pnputil /scan-devices
echo.
echo ====================================================================
echo [HOAN TAT] Da cai dat driver thanh cong!
echo Vui long:
echo 1. Rut USB Relay ra khoi may tinh roi cam lai vao cong USB.
echo 2. Nhan mot phim bat ky de chay thu lenh test Relay.
echo ====================================================================
pause
python "%~dp0scripts\test_relay.py" --port COM13 --action pulse
pause
