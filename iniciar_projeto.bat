@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ===================================================
echo   Iniciando Sistema Conecta Servicos (Django)
echo ===================================================
if exist "venv\Scripts\python.exe" (
    echo [OK] Usando ambiente virtual local: venv\Scripts\python.exe
    venv\Scripts\python.exe manage.py runserver
) else (
    echo [INFO] Pasta venv nao encontrada nesta pasta, tentando Python global...
    python manage.py runserver
)
pause
