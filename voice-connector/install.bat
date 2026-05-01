@echo off
setlocal enabledelayedexpansion

echo ============================================
echo   Voice Connector para Claude Code
echo   Instalacao automatica
echo ============================================
echo.

where python >nul 2>&1
if %errorlevel% neq 0 (
    echo ERRO: Python nao encontrado. Instale Python 3.11+ e tente novamente.
    pause
    exit /b 1
)

echo [1/3] Instalando dependencias Python...
python -m pip install --upgrade pip >nul
python -m pip install -r "%~dp0requirements.txt"
if %errorlevel% neq 0 (
    echo ERRO: Falha ao instalar dependencias.
    pause
    exit /b 1
)

echo.
echo [2/3] Baixando modelo Whisper (base, ~150MB)...
python -c "from faster_whisper import WhisperModel; WhisperModel('base', device='cpu', compute_type='int8'); print('Modelo OK')"
if %errorlevel% neq 0 (
    echo ERRO: Falha ao baixar modelo Whisper.
    pause
    exit /b 1
)

echo.
echo [3/3] Testando TTS...
python "%~dp0tts.py"
if %errorlevel% neq 0 (
    echo AVISO: Teste de TTS falhou. Verifique sua conexao com internet e caixas de som.
)

echo.
echo ============================================
echo   Instalacao concluida!
echo.
echo   Proximos passos:
echo   1. Reinicie o Claude Code para carregar o
echo      conector de voz (MCP server).
echo   2. Diga qualquer comando ao Claude e ele
echo      pedira permissao por voz.
echo ============================================
pause
