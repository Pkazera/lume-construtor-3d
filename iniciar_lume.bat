@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Iniciando o Construtor 3D da Lume...
where py >nul 2>nul && (py visualizador_lume.py %*) || (python visualizador_lume.py %*)
echo.
echo O programa terminou. Se houve erro, ele esta salvo em erro_lume.txt
pause
