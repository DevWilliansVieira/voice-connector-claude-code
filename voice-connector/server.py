"""
Voice Connector — MCP stdio server for Claude Code.
Exposes: voice_speak, voice_listen, voice_get_agent, voice_announce
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

import stt
import tts
import voice_pool

_TOOLS = [
    {
        "name": "voice_speak",
        "description": "Speaks text aloud using the current session agent's voice.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Text to speak"},
            },
            "required": ["text"],
        },
    },
    {
        "name": "voice_listen",
        "description": "Speaks a prompt, then records and transcribes the user's voice response. Returns the transcription.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "prompt": {"type": "string", "description": "Text to speak before listening"},
                "timeout_seconds": {"type": "integer", "description": "How many seconds to listen (default 6)", "default": 6},
            },
            "required": ["prompt"],
        },
    },
    {
        "name": "voice_get_agent",
        "description": "Returns the name and voice of the agent assigned to the current session.",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "voice_announce",
        "description": "Agent introduces itself for the first time in a session.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "custom_greeting": {"type": "string", "description": "Optional custom greeting (otherwise a default is used)"},
            },
            "required": [],
        },
    },
]


def _get_session_id() -> str:
    return os.environ.get("CLAUDE_SESSION_ID", os.environ.get("SESSION_ID", "default"))


def _handle_tool(name: str, args: dict) -> str:
    session_id = _get_session_id()
    agent = voice_pool.get_or_assign(session_id)
    agent_name = agent["name"]
    voice = agent["voice"]

    if name == "voice_speak":
        tts.speak(args["text"], voice)
        return f"Falado: {args['text']}"

    if name == "voice_listen":
        prompt = args["prompt"]
        seconds = args.get("timeout_seconds", 6)
        tts.speak(prompt, voice)
        transcription = stt.listen(seconds)
        return transcription if transcription else "(sem resposta detectada)"

    if name == "voice_get_agent":
        return json.dumps({"agent_name": agent_name, "voice": voice, "session_id": session_id})

    if name == "voice_announce":
        greeting = args.get("custom_greeting") or f"{agent_name} aqui. Pronto para trabalhar."
        tts.speak(greeting, voice)
        return f"Anunciado: {greeting}"

    return f"Ferramenta desconhecida: {name}"


def _respond(request_id, result: str):
    response = {
        "jsonrpc": "2.0",
        "id": request_id,
        "result": {
            "content": [{"type": "text", "text": result}],
            "isError": False,
        },
    }
    sys.stdout.write(json.dumps(response) + "\n")
    sys.stdout.flush()


def _respond_error(request_id, message: str):
    response = {
        "jsonrpc": "2.0",
        "id": request_id,
        "error": {"code": -32603, "message": message},
    }
    sys.stdout.write(json.dumps(response) + "\n")
    sys.stdout.flush()


def _handle_initialize(request_id, params: dict):
    response = {
        "jsonrpc": "2.0",
        "id": request_id,
        "result": {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "voice-connector", "version": "1.0.0"},
        },
    }
    sys.stdout.write(json.dumps(response) + "\n")
    sys.stdout.flush()


def _handle_tools_list(request_id):
    response = {
        "jsonrpc": "2.0",
        "id": request_id,
        "result": {"tools": _TOOLS},
    }
    sys.stdout.write(json.dumps(response) + "\n")
    sys.stdout.flush()


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue

        req_id = req.get("id")
        method = req.get("method", "")

        if method == "initialize":
            _handle_initialize(req_id, req.get("params", {}))
        elif method == "initialized":
            pass
        elif method == "tools/list":
            _handle_tools_list(req_id)
        elif method == "tools/call":
            params = req.get("params", {})
            tool_name = params.get("name", "")
            tool_args = params.get("arguments", {})
            try:
                result = _handle_tool(tool_name, tool_args)
                _respond(req_id, result)
            except Exception as e:
                _respond_error(req_id, str(e))
        else:
            if req_id is not None:
                _respond_error(req_id, f"Method not found: {method}")


if __name__ == "__main__":
    main()
