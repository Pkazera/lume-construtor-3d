@echo off
chcp 65001 >nul
echo Instalando as bibliotecas do Construtor 3D (precisa de internet)...
set PY=py
where py >nul 2>nul || set PY=python
%PY% -m pip install --upgrade pyvista numpy pillow
echo.
echo Pronto. Agora abra o iniciar_lume.bat
pause
