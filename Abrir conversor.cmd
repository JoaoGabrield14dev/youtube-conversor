@echo off
setlocal
cd /d "%~dp0"
set "SITE=http://127.0.0.1:8765/"

curl.exe --silent --fail --noproxy "*" --max-time 2 "%SITE%" >nul 2>&1
if not errorlevel 1 goto abrir

where python.exe >nul 2>&1
if errorlevel 1 (
    echo Python nao foi encontrado. Instale o Python e tente novamente.
    pause
    exit /b 1
)

start "Servidor do conversor" /min python.exe app.py
for /l %%i in (1,1,20) do (
    curl.exe --silent --fail --noproxy "*" --max-time 1 "%SITE%" >nul 2>&1
    if not errorlevel 1 goto abrir
    timeout /t 1 /nobreak >nul
)

echo Nao foi possivel iniciar o servidor. Confira a janela do servidor.
pause
exit /b 1

:abrir
start "" "%SITE%"
