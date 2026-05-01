"""
Stop hook — agent says goodbye when the Claude Code session ends.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import tts
import voice_pool


def main():
    raw = sys.stdin.read()
    try:
        hook_data = json.loads(raw)
    except json.JSONDecodeError:
        sys.exit(0)

    session_id = hook_data.get("session_id", "default")
    agent = voice_pool.get_or_assign(session_id)
    agent_name = agent["name"]
    voice = agent["voice"]

    try:
        tts.speak(f"{agent_name} encerrando. Até mais!", voice)
    except Exception:
        pass

    voice_pool.clear_old_sessions()


if __name__ == "__main__":
    main()
