@echo off
title Ben Xe Hue - Smart Gate AI Camera ^& Relay Simulator
echo ====================================================================
echo   HE THONG KIEM SOAT CONG BEN XE HUE - AI ALPR ^& USB RELAY COM13
echo ====================================================================
echo Dang khoi chay Camera Laptop va ket noi Module Relay...
python scripts\test_webcam_alpr.py
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Co loi xay ra khi chay chuong trinh.
    pause
)
