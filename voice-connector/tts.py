"""
TTS wrapper — edge-tts para gerar MP3 + MCI (Windows nativo) para reproduzir.
Não precisa de pygame, SDL ou WMP COM. Funciona em qualquer contexto Windows.
"""
import asyncio
import ctypes
import os
import sys
import tempfile

import edge_tts

_winmm = ctypes.windll.winmm


def _mci(cmd: str) -> int:
    return _winmm.mciSendStringW(cmd, None, 0, None)


async def _generate_mp3(text: str, voice: str) -> str:
    communicate = edge_tts.Communicate(text, voice)
    tmp = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
    tmp.close()
    await communicate.save(tmp.name)
    return tmp.name


def speak(text: str, voice: str) -> None:
    mp3_path = asyncio.run(_generate_mp3(text, voice))
    try:
        _mci(f'open "{mp3_path}" type mpegvideo alias vc_mp3')
        _mci("play vc_mp3 wait")
        _mci("close vc_mp3")
    finally:
        try:
            os.unlink(mp3_path)
        except OSError:
            pass


if __name__ == "__main__":
    print("Testando TTS...", file=sys.stderr)
    speak("Agente Alpha aqui. Teste de voz funcionando com sucesso.", "pt-BR-AntonioNeural")
    print("OK", file=sys.stderr)
