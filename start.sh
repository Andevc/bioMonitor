#!/bin/bash

echo ""
echo "========================================"
echo "BioMonitor IoT - Sistema de Inicio"
echo "========================================"
echo ""
echo "Selecciona una opción:"
echo ""
echo "1. Arranque Automático (RECOMENDADO)"
echo "2. Diagnóstico del Sistema"
echo "3. Generar Pacientes (primera vez)"
echo "4. Iniciar Simulador IoT"
echo "5. Iniciar Consumer"
echo "6. Iniciar Servidor Flask"
echo "7. Abrir Dashboard (requiere que el servidor esté corriendo)"
echo ""
read -p "Ingresa el número de opción (1-7): " choice

case $choice in
    1)
        echo ""
        echo "Iniciando Sistema Completo..."
        echo ""
        python3 run_all.py
        ;;
    2)
        echo ""
        echo "Ejecutando Diagnóstico..."
        echo ""
        python3 check_system.py
        ;;
    3)
        echo ""
        echo "Generando Pacientes..."
        echo ""
        python3 scripts/seed_patients.py
        ;;
    4)
        echo ""
        echo "Iniciando Simulador (Ctrl+C para detener)..."
        echo ""
        python3 scripts/start_simulator.py
        ;;
    5)
        echo ""
        echo "Iniciando Consumer (Ctrl+C para detener)..."
        echo ""
        python3 scripts/start_consumer.py
        ;;
    6)
        echo ""
        echo "Iniciando Servidor Flask (Ctrl+C para detener)..."
        echo ""
        python3 run.py
        ;;
    7)
        echo ""
        echo "Abriendo Dashboard en el navegador..."
        echo ""
        if [[ "$OSTYPE" == "darwin"* ]]; then
            open http://localhost:5000
        else
            xdg-open http://localhost:5000
        fi
        ;;
    *)
        echo "Opción inválida"
        ;;
esac
