@echo off
title Servidor de Ergonomia OSHA - MediaPipe
echo ========================================================
echo    Iniciando Servidor de Ergonomia & Panel Web...
echo ========================================================
echo.

cd /d "%~dp0"

echo Abriendo navegador en http://localhost:8080 ...
start http://localhost:8080

netstat -ano | findstr :8080 | findstr LISTENING >nul
if %ERRORLEVEL% EQU 0 (
    echo.
    echo [+] El servidor ya esta activo y funcionando en http://localhost:8080
    echo [+] Se ha abierto tu navegador web automaticamente.
    timeout /t 4 >nul
    exit /b 0
)

echo Iniciando motor MediaPipe y servidor en puerto 8080...
echo Para detener la aplicacion, simplemente cierra esta ventana.
echo.

python server.py
pause
