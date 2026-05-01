"""
Notification hook — agent introduces itself when a new Claude Code session starts.
Only speaks on the first event for a given session_id.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import tts
import voice_pool

_ANNOUNCED_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "announced.json")


def _already_announced(session_id: str) -> bool:
    if not os.path.exists(_ANNOUNCED_FILE):
        return False
    try:
        with open(_ANNOUNCED_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return session_id in data
    except Exception:
        return False


def _mark_announced(session_id: str) -> None:
    data = {}
    if os.path.exists(_ANNOUNCED_FILE):
        try:
            with open(_ANNOUNCED_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            pass
    data[session_id] = True
    # Keep only last 30 sessions
    if len(data) > 30:
        keys = list(data.keys())
        for k in keys[: len(keys) - 30]:
            del data[k]
    with open(_ANNOUNCED_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f)


def main():
    raw = sys.stdin.read()
    try:
        hook_data = json.loads(raw)
    except json.JSONDecodeError:
        sys.exit(0)

    session_id = hook_data.get("session_id", "default")

    if _already_announced(session_id):
        sys.exit(0)

    agent = voice_pool.get_or_assign(session_id)
    agent_name = agent["name"]
    voice = agent["voice"]

    _mark_announced(session_id)

    try:
        tts.speak(f"{agent_name} aqui. Pronto para trabalhar.", voice)
    except Exception:
        pass


if __name__ == "__main__":
    main()
