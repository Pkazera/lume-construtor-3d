@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ==========================================================
echo  Criando o programa que roda SEM instalar Python
echo  (faca isso no seu PC; pode demorar alguns minutos)
echo  Antes: confira que visualizador_lume.py, modo_construcao.py
echo  e este arquivo estao na MESMA pasta, e que sao os mais novos.
echo ==========================================================
echo.
set PY=py
where py >nul 2>nul || set PY=python
%PY% -m pip install --upgrade pyinstaller pyvista numpy pillow
if errorlevel 1 goto erro
%PY% -m PyInstaller --noconfirm --clean --onedir --name LumeConstrutor3D ^
  --collect-all pyvista --collect-all vtkmodules ^
  --hidden-import modo_construcao --hidden-import PIL.Image --hidden-import PIL.ImageDraw ^
  visualizador_lume.py
if errorlevel 1 goto erro

rem Atalhos dentro da pasta final
> "dist\LumeConstrutor3D\Abrir.bat" echo @echo off
>> "dist\LumeConstrutor3D\Abrir.bat" echo cd /d "%%~dp0"
>> "dist\LumeConstrutor3D\Abrir.bat" echo LumeConstrutor3D.exe --construir
>> "dist\LumeConstrutor3D\Abrir.bat" echo pause
> "dist\LumeConstrutor3D\Apresentar.bat" echo @echo off
>> "dist\LumeConstrutor3D\Apresentar.bat" echo cd /d "%%~dp0"
>> "dist\LumeConstrutor3D\Apresentar.bat" echo LumeConstrutor3D.exe --casa --tour
>> "dist\LumeConstrutor3D\Apresentar.bat" echo pause

echo.
echo ==========================================================
echo  PRONTO! A pasta  dist\LumeConstrutor3D  e o programa inteiro.
echo  Copie ELA TODA para o pendrive. No outro PC:
echo    - Abrir.bat       abre no MODO CONSTRUCAO, terreno vazio
echo    - Apresentar.bat  abre a casa modelo em MODO VISUALIZACAO e inicia o tour
echo    - LumeConstrutor3D.exe sozinho: modo visualizacao, terreno vazio
echo  Se a janela nao abrir, rode:  LumeConstrutor3D.exe --seguro
echo ==========================================================
pause
exit /b 0

:erro
echo.
echo Algo deu errado. Copie as mensagens acima e me envie.
pause
exit /b 1
