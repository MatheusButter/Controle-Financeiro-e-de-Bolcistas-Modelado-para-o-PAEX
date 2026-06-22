@echo off
chcp 65001 > nul
cd /d "%~dp0"
set "PYTHON_CMD="
where py > nul 2>&1 && set "PYTHON_CMD=py"
if not defined PYTHON_CMD where python > nul 2>&1 && set "PYTHON_CMD=python"

if not defined PYTHON_CMD (
    echo.
    echo ERRO: Python nao encontrado.
    echo Instale o Python em https://python.org e marque a opcao "Add Python to PATH".
    pause
    exit /b 1
)

%PYTHON_CMD% main.py
if errorlevel 1 (
    echo.
    echo ERRO ao iniciar o sistema.
    echo Verifique se o Python esta instalado e execute instalar.bat primeiro.
    pause
)
