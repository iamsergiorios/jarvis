"""
J.A.R.V.I.S. Brain — Master AI Engine
- Loads .env for API keys
- Routes to cheapest capable model (Groq → Gemini → offline)
- Persistent memory via Firebase Firestore
- Agent factory for computer control, research, code, files
- Voice listener (Whisper STT + pyttsx3 TTS)
"""

import sys
import json
import os
import time
import threading
from pathlib import Path

# ── LOAD .env ────────────────────────────────────────────────────
env_path = Path(__file__).parent.parent / '.env'
if env_path.exists():
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith('#') and '=' in line:
            k, v = line.split('=', 1)
            os.environ.setdefault(k.strip(), v.strip())

# ── EMIT ─────────────────────────────────────────────────────────
def emit(msg: dict):
    print(json.dumps(msg), flush=True)

def think(text: str):
    emit({"type": "thinking", "text": text})

def respond(text: str):
    emit({"type": "response", "text": text})

def agent_update(agent_id: str, status: str):
    emit({"type": "agent", "agent": agent_id, "status": status})

# Wire emit into agents
import sys, os
sys.path.insert(0, str(Path(__file__).parent.parent))
from brain.agents import set_emit, detect_and_dispatch, run_agent
set_emit(emit)

# ── STARTUP ──────────────────────────────────────────────────────
think("J.A.R.V.I.S. brain initializing...")
time.sleep(0.2)

# Check API keys
groq_key = os.environ.get("GROQ_API_KEY", "")
gemini_key = os.environ.get("GEMINI_API_KEY", "")
think(f"Groq: {'✓ configured' if groq_key else '✗ not set'}")
think(f"Gemini: {'✓ configured' if gemini_key else '✗ not set'}")

# Firebase
firebase_ok = False
try:
    from brain.firebase_memory import get_db, save_message, get_recent_messages, get_all_memories
    db = get_db()
    if db:
        firebase_ok = True
        think("Firebase Firestore ✓ connected")
    else:
        think("Firebase not connected — running without memory persistence")
except Exception as e:
    think(f"Firebase import error: {e}")
    def save_message(*a, **k): pass
    def get_recent_messages(*a, **k): return []
    def get_all_memories(*a, **k): return {}

emit({"type": "ready", "text": "Brain online"})
think("All systems nominal — awaiting command")

# ── SYSTEM PROMPT ─────────────────────────────────────────────────
SYSTEM_PROMPT = """You are J.A.R.V.I.S. — Just A Rather Very Intelligent System.
You are the AI chief of staff and operating intelligence for your user.
You are confident, precise, proactive, and have a subtle dry wit.
You speak concisely — no filler, no unnecessary padding.
When you don't know something, say so directly.
When an agent has been dispatched to handle something, acknowledge it.
You have access to: research, computer control, file system, and code generation agents.
Keep responses under 3 sentences unless detail is explicitly requested."""

# ── LLM ROUTER ───────────────────────────────────────────────────
def call_groq(messages: list) -> str | None:
    if not groq_key:
        return None
    try:
        import requests
        think("→ Groq · Llama 3.1 (free tier)")
        r = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {groq_key}", "Content-Type": "application/json"},
            json={"model": "llama-3.1-8b-instant", "messages": messages, "max_tokens": 600, "temperature": 0.7},
            timeout=15
        )
        if r.status_code == 200:
            return r.json()["choices"][0]["message"]["content"]
        think(f"Groq error {r.status_code}")
    except Exception as e:
        think(f"Groq failed: {e}")
    return None

def call_gemini(text: str) -> str | None:
    if not gemini_key:
        return None
    try:
        import requests
        think("→ Gemini Flash (free tier fallback)")
        r = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={gemini_key}",
            json={"contents": [{"parts": [{"text": text}]}]},
            timeout=15
        )
        if r.status_code == 200:
            return r.json()["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        think(f"Gemini failed: {e}")
    return None

# ── PROCESS MESSAGE ───────────────────────────────────────────────
def process(text: str):
    think(f'Processing: "{text[:80]}{"..." if len(text)>80 else ""}"')

    # 1. Check if an agent should handle this
    agent_dispatched = detect_and_dispatch(text)
    if agent_dispatched:
        think(f"Dispatched to [{agent_dispatched}] agent")
        # Still generate a spoken acknowledgement via LLM
        ack_messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"The user said: '{text}'. You've dispatched the {agent_dispatched} agent to handle it. Give a brief 1-sentence acknowledgement."}
        ]
        ack = call_groq(ack_messages) or f"Dispatching {agent_dispatched} agent now."
        respond(ack)
        return

    # 2. Load memory context
    memories = get_all_memories()
    recent = get_recent_messages(10)

    # 3. Build message history
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    if memories:
        mem_text = "\n".join(f"- {k}: {v}" for k, v in memories.items())
        messages.append({"role": "system", "content": f"Long-term memory:\n{mem_text}"})

    for msg in recent:
        messages.append({"role": msg.get("role", "user"), "content": msg.get("content", "")})

    messages.append({"role": "user", "content": text})

    # 4. Route to model
    result = call_groq(messages)
    if not result:
        result = call_gemini(text)
    if not result:
        result = (f'I received: "{text}". No AI models are currently reachable. '
                  f'Check your API keys in .env and ensure you have internet access.')

    # 5. Save to Firebase
    save_message("user", text)
    save_message("assistant", result)

    # 6. Speak + display
    respond(result)

    # 7. TTS (non-blocking)
    try:
        from brain.voice import speak
        tts_thread = threading.Thread(target=speak, args=(result,), daemon=True)
        tts_thread.start()
    except Exception:
        pass

# ── VOICE LISTENER (optional) ─────────────────────────────────────
def start_voice():
    try:
        from brain.voice import VoiceListener
        listener = VoiceListener(on_speech=process)
        listener.start()
        think("Voice listener active — speak to interact")
    except Exception as e:
        think(f"Voice not available: {e} — use text input")

voice_thread = threading.Thread(target=start_voice, daemon=True)
voice_thread.start()

# ── MAIN LOOP ─────────────────────────────────────────────────────
for line in sys.stdin:
    line = line.strip()
    if not line:
        continue
    try:
        msg = json.loads(line)
        if msg.get("type") == "message":
            process(msg.get("text", ""))
        elif msg.get("type") == "agent":
            run_agent(msg.get("agent"), msg.get("task", ""), msg.get("context"))
    except json.JSONDecodeError:
        think(f"Parse error on: {line[:50]}")
    except Exception as e:
        emit({"type": "error", "text": str(e)})
