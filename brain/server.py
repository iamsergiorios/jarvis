"""
J.A.R.V.I.S. Brain — Python AI Engine
Reads JSON from stdin, writes JSON to stdout.
Electron main.js pipes messages in/out.
"""

import sys
import json
import os
import time

def emit(msg: dict):
    """Send a message to the Electron renderer."""
    print(json.dumps(msg), flush=True)

def think(text: str, highlight: bool = False):
    """Stream a thought to the UI."""
    emit({"type": "thinking", "text": text})

def respond(text: str):
    """Send a final response to the UI."""
    emit({"type": "response", "text": text})

def agent_update(agent_id: str, status: str):
    """Update an agent's status in the UI."""
    emit({"type": "agent", "agent": agent_id, "status": status})

# ── STARTUP ──────────────────────────────────────────────────────
think("Brain process starting...")
time.sleep(0.3)

# Try to import AI libraries
try:
    import requests
    think("HTTP client ready")
except ImportError:
    think("Install requests: pip3 install requests")

emit({"type": "ready", "text": "Brain online"})
think("Standing by for commands")

# ── MODEL ROUTER ─────────────────────────────────────────────────
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

def call_groq(text: str) -> str:
    """Call Groq free tier — Llama 3.1."""
    if not GROQ_API_KEY:
        return None
    try:
        import requests
        think("Routing to Groq · Llama 3.1...")
        r = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"},
            json={
                "model": "llama-3.1-8b-instant",
                "messages": [
                    {"role": "system", "content": "You are J.A.R.V.I.S., a highly intelligent AI assistant. Be concise, sharp, and helpful. Speak like Jarvis from Iron Man — confident, precise, with a subtle dry wit."},
                    {"role": "user", "content": text}
                ],
                "max_tokens": 500,
                "temperature": 0.7
            },
            timeout=15
        )
        if r.status_code == 200:
            return r.json()["choices"][0]["message"]["content"]
    except Exception as e:
        think(f"Groq error: {e}")
    return None

def call_gemini(text: str) -> str:
    """Call Gemini Flash free tier."""
    if not GEMINI_API_KEY:
        return None
    try:
        import requests
        think("Falling back to Gemini Flash...")
        r = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GEMINI_API_KEY}",
            json={"contents": [{"parts": [{"text": text}]}]},
            timeout=15
        )
        if r.status_code == 200:
            return r.json()["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        think(f"Gemini error: {e}")
    return None

def route_message(text: str) -> str:
    """Try free models first, inform user if no keys set."""
    think(f"Processing: \"{text[:60]}{'...' if len(text)>60 else ''}\"")
    time.sleep(0.1)

    # 1. Try Groq (fastest, free)
    result = call_groq(text)
    if result:
        think("Response from Groq · Llama 3.1", )
        return result

    # 2. Try Gemini
    result = call_gemini(text)
    if result:
        think("Response from Gemini Flash")
        return result

    # 3. No keys set — give instructions
    think("No API keys configured — running in offline mode")
    return (
        f"I received your message: \"{text}\"\n\n"
        "To activate my full intelligence, add your free API keys:\n"
        "• GROQ_API_KEY — get free at console.groq.com\n"
        "• GEMINI_API_KEY — get free at aistudio.google.com\n\n"
        "Once set, I'll route all queries through the cheapest capable model automatically."
    )

# ── MAIN LOOP ────────────────────────────────────────────────────
for line in sys.stdin:
    line = line.strip()
    if not line:
        continue
    try:
        msg = json.loads(line)
        if msg.get("type") == "message":
            text = msg.get("text", "")
            response = route_message(text)
            respond(response)
    except json.JSONDecodeError:
        think(f"Parse error: {line}")
    except Exception as e:
        emit({"type": "error", "text": str(e)})
