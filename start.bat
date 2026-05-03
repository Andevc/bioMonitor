@echo off
echo.
echo ========================================
echo BioMonitor IoT - Sistema de Inicio
echo ========================================
echo.
echo Selecciona una opcion:
echo.
echo 1. Arranque Automatico (RECOMENDADO)
echo 2. Diagnostico del Sistema
echo 3. Generar Pacientes (primera vez)
echo 4. Iniciar Simulador IoT
echo 5. Iniciar Consumer
echo 6. Iniciar Servidor Flask
echo 7. Abrir Dashboard (requiere que el servidor este corriendo)
echo.
set /p choice="Ingresa el numero de opcion (1-7): "

if "%choice%"=="1" (
    echo.
    echo Iniciando Sistema Completo...
    echo.
    python run_all.py
    goto end
)

if "%choice%"=="2" (
    echo.
    echo Ejecutando Diagnostico...
    echo.
    python check_system.py
    pause
    goto end
)

if "%choice%"=="3" (
    echo.
    echo Generando Pacientes...
    echo.
    python scripts/seed_patients.py
    pause
    goto end
)

if "%choice%"=="4" (
    echo.
    echo Iniciando Simulador (Ctrl+C para detener)...
    echo.
    python scripts/start_simulator.py
    goto end
)

if "%choice%"=="5" (
    echo.
    echo Iniciando Consumer (Ctrl+C para detener)...
    echo.
    python scripts/start_consumer.py
    goto end
)

if "%choice%"=="6" (
    echo.
    echo Iniciando Servidor Flask (Ctrl+C para detener)...
    echo.
    python run.py
    goto end
)

if "%choice%"=="7" (
    echo.
    echo Abriendo Dashboard en el navegador...
    echo.
    start http://localhost:5000
    goto end
)

echo Opcion invalida
pause

:end
