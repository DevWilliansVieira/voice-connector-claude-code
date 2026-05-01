import json
import os

_POOL = [
    {"name": "Agente Alpha",   "voice": "pt-BR-AntonioNeural"},
    {"name": "Agente Beta",    "voice": "pt-BR-FranciscaNeural"},
    {"name": "Agente Gamma",   "voice": "pt-BR-ThalitaNeural"},
    {"name": "Agente Delta",   "voice": "en-US-GuyNeural"},
    {"name": "Agente Epsilon", "voice": "en-US-JennyNeural"},
]

_STATE_FILE = os.path.join(os.path.dirname(__file__), "session_voices.json")


def _load_state() -> dict:
    if os.path.exists(_STATE_FILE):
        try:
            with open(_STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"sessions": {}, "next_index": 0}


def _save_state(state: dict) -> None:
    with open(_STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def get_or_assign(session_id: str) -> dict:
    """Returns {name, voice} for the session, assigning one from the pool if new."""
    state = _load_state()
    if session_id not in state["sessions"]:
        idx = state["next_index"] % len(_POOL)
        state["sessions"][session_id] = _POOL[idx]
        state["next_index"] = idx + 1
        _save_state(state)
    return state["sessions"][session_id]


def clear_old_sessions(keep_last: int = 20) -> None:
    """Trim session_voices.json to avoid unbounded growth."""
    state = _load_state()
    sessions = state.get("sessions", {})
    if len(sessions) > keep_last:
        keys = list(sessions.keys())
        for k in keys[: len(keys) - keep_last]:
            del sessions[k]
        state["sessions"] = sessions
        _save_state(state)
