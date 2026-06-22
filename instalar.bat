@echo off
chcp 65001 > nul
echo ==============================================
echo   PAEX IFES - Instalando dependencias...
echo ==============================================
echo.
echo Verificando Python...
set "PYTHON_CMD="
where py > nul 2>&1 && set "PYTHON_CMD=py"
if not defined PYTHON_CMD where python > nul 2>&1 && set "PYTHON_CMD=python"

if not defined PYTHON_CMD (
    echo ERRO: Python nao encontrado. Instale em https://python.org
    echo Ao instalar, marque a opcao "Add Python to PATH".
    pause
    exit /b 1
)
%PYTHON_CMD% --version
echo.
echo Instalando bibliotecas (exportacao Excel e importacao Word)...
%PYTHON_CMD% -m pip install openpyxl python-docx
echo.
echo ==============================================
echo   Instalacao concluida! Execute executar.bat
echo ==============================================
pause
