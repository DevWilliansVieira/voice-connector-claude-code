"""
PreToolUse hook — descreve ONDE, POR QUÊ e o RISCO da operação (sem mostrar o comando bruto).
Pede permissão por voz apenas em comandos destrutivos.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import tts
import voice_pool

# ── Ferramentas silenciosas (leitura pura) ────────────────────────────────────
_SILENT_TOOLS = {
    "Read", "Grep", "Glob", "WebFetch", "WebSearch",
    "LS", "list_directory", "get_file_info",
    "mcp__ccd_session__mark_chapter",
}

# ── Padrões destrutivos ───────────────────────────────────────────────────────
_DESTRUCTIVE = re.compile(
    r"\b(rm\s+-[rf]|rmdir|del\s+/[sqf]|drop\s+(table|database|schema)|"
    r"delete\s+from|truncate\s+(table\s+)?|--force|--hard|"
    r"format\s+[a-z]:|\bDROP\b|\bDELETE\b|\bTRUNCATE\b)",
    re.IGNORECASE,
)

# ── Heurísticas de contexto/purpose ──────────────────────────────────────────
_PURPOSE_PATTERNS = [
    (re.compile(r"\bgit\b"),                          "controle de versão"),
    (re.compile(r"\bdotnet\b|\bmsbuild\b"),           "compilação ou execução do projeto"),
    (re.compile(r"\bnpm\b|\bnpx\b|\byarn\b"),         "gerenciamento de pacotes Node"),
    (re.compile(r"\bpip\b|\bpoetry\b|\buv\b"),        "gerenciamento de pacotes Python"),
    (re.compile(r"\bdocker\b|\bkubectl\b"),            "infraestrutura de containers"),
    (re.compile(r"\bpowershell\b|\bcmd\b"),            "execução de script de sistema"),
    (re.compile(r"\btest\b|\bspec\b|\bxunit\b"),       "execução de testes"),
    (re.compile(r"\bbuild\b|\bpublish\b"),             "build e publicação"),
    (re.compile(r"\bmigrat\b|\bef\b"),                 "migração de banco de dados"),
    (re.compile(r"\bscript\b|\bautomation\b"),         "automação"),
]

_APPROVE_WORDS = {"sim", "pode", "yes", "ok", "claro", "vai", "confirmo", "prossiga", "execute", "manda", "avança"}
_DENY_WORDS    = {"não", "nao", "no", "para", "cancela", "cancelar", "nega", "negar", "stop", "abort", "espera"}

_LISTEN_SECONDS = 6


def _get_purpose(text: str) -> str:
    low = text.lower()
    for pattern, purpose in _PURPOSE_PATTERNS:
        if pattern.search(low):
            return purpose
    return "operação de sistema"


def _get_risk(tool_name: str, tool_input: dict) -> str:
    raw = json.dumps(tool_input).lower()
    if _DESTRUCTIVE.search(raw):
        return "ALTO — pode remover dados ou arquivos permanentemente"
    if tool_name in ("Bash", "PowerShell", "computer"):
        return "MÉDIO — executa código no sistema"
    if tool_name == "Write":
        return "BAIXO — cria ou sobrescreve um arquivo"
    if tool_name == "Edit":
        return "BAIXO — modifica um arquivo existente"
    return "BAIXO"


def _get_location(tool_name: str, tool_input: dict) -> str:
    if tool_name == "Write":
        path = tool_input.get("file_path", "")
        return f"no arquivo {os.path.basename(path)} em {os.path.dirname(path) or 'diretório atual'}"
    if tool_name == "Edit":
        path = tool_input.get("file_path", "")
        return f"no arquivo {os.path.basename(path)}"
    if tool_name == "PowerShell":
        return "no PowerShell do Windows"
    if tool_name == "Bash":
        return "no terminal"
    if tool_name == "computer":
        return "na interface gráfica do computador"
    return f"via {tool_name}"


def _approve():
    print(json.dumps({"decision": "approve"}))


def _deny(reason: str):
    print(json.dumps({"decision": "deny", "reason": reason}))


def main():
    raw = sys.stdin.read()
    try:
        hook_data = json.loads(raw)
    except json.JSONDecodeError:
        sys.exit(0)

    session_id = hook_data.get("session_id", "default")
    tool_name  = hook_data.get("tool_name", "")
    tool_input = hook_data.get("tool_input", {})

    # 1. Ferramentas silenciosas
    if tool_name in _SILENT_TOOLS:
        _approve()
        return

    agent      = voice_pool.get_or_assign(session_id)
    agent_name = agent["name"]
    voice      = agent["voice"]

    raw_text   = json.dumps(tool_input)
    location   = _get_location(tool_name, tool_input)
    purpose    = _get_purpose(raw_text)
    risk       = _get_risk(tool_name, tool_input)
    destructive = "ALTO" in risk

    # 2. Comando destrutivo — fala contexto + risco + abre mic
    if destructive:
        phrase = (
            f"{agent_name} aqui. Vou fazer {purpose} {location}. "
            f"Risco: {risk}. "
            "Diga SIM para confirmar ou NÃO para cancelar."
        )
        try:
            import stt
            tts.speak(phrase, voice)
            transcription = stt.listen(_LISTEN_SECONDS).lower()
        except Exception as e:
            _deny(f"Erro no sistema de voz para comando destrutivo: {e}")
            return

        if any(w in transcription for w in _DENY_WORDS):
            try:
                tts.speak(f"{agent_name} aqui. Operação cancelada.", voice)
            except Exception:
                pass
            _deny(f"Usuário cancelou por voz: '{transcription}'")
            return

        if not any(w in transcription for w in _APPROVE_WORDS):
            try:
                tts.speak(f"{agent_name} aqui. Não entendi. Cancelando por segurança.", voice)
            except Exception:
                pass
            _deny("Confirmação explícita não detectada para comando destrutivo.")
            return

        _approve()
        return

    # 3. Operação normal — anuncia contexto e aprova
    phrase = f"{agent_name} aqui. Fazendo {purpose} {location}."
    try:
        tts.speak(phrase, voice)
    except Exception:
        pass
    _approve()


if __name__ == "__main__":
    main()
