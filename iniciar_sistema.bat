@echo off
title Sistema SemiJoias - Servidor FastAPI
color 0A

echo ===============================================================
echo     🚀 INICIANDO SISTEMA SEMIJOIAS
echo ===============================================================
echo.

:: Caminho da venv (ajuste se necessário)
set VENV_PATH=C:\Users\AgenteRF03\Documents\SistemaJoias\venv

:: Caminho do projeto
cd /d C:\Users\AgenteRF03\Documents\SistemaJoias

if not exist "%VENV_PATH%\Scripts\activate" (
    echo ❌ ERRO: Ambiente virtual nao encontrado em "%VENV_PATH%"
    pause
    exit /b
)

:: Ativa ambiente virtual
call "%VENV_PATH%\Scripts\activate"

:: Descobre o IP local automaticamente
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr "IPv4" ^| findstr 192.168.') do set LOCAL_IP=%%a
set LOCAL_IP=%LOCAL_IP: =%

:: Mostra IP detectado
echo 🌐 IP Local detectado: %LOCAL_IP%
echo.

:: Aguarda alguns segundos e abre o navegador no IP local
timeout /t 3 >nul
start http://%LOCAL_IP%:8000/login

:: Inicia servidor FastAPI acessível na rede
call "%VENV_PATH%\Scripts\python.exe" -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

echo.
echo ===============================================================
echo 💡 Servidor encerrado. Pressione qualquer tecla para sair.
echo ===============================================================
pause
