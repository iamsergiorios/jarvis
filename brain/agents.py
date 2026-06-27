"""
JARVIS Agent Factory
Each agent is a focused executor. Jarvis orchestrates them.
Agents run in threads and report back via the emit queue.
"""

import json
import threading
import subprocess
import os
from datetime import datetime

_emit_fn = None

def set_emit(fn):
    global _emit_fn
    _emit_fn = fn

def emit(msg: dict):
    if _emit_fn:
        _emit_fn(msg)

def agent_status(agent_id: str, status: str):
    emit({"type": "agent", "agent": agent_id, "status": status})

def think(text: str):
    emit({"type": "thinking", "text": text})


# ── BASE AGENT ────────────────────────────────────────────────────
class BaseAgent:
    id = "base"
    name = "Base Agent"

    def run(self, task: str, context: dict = None) -> str:
        raise NotImplementedError

    def execute(self, task: str, context: dict = None):
        """Run in background thread, report status."""
        def _run():
            agent_status(self.id, "running")
            think(f"Agent [{self.name}] starting: {task[:60]}")
            try:
                result = self.run(task, context or {})
                think(f"Agent [{self.name}] complete")
                agent_status(self.id, "done")
                # Log to Firebase
                try:
                    from brain.firebase_memory import save_agent_run
                    save_agent_run(self.id, task, result, "done")
                except Exception:
                    pass
                return result
            except Exception as e:
                think(f"Agent [{self.name}] error: {e}")
                agent_status(self.id, "error")
                return f"Error: {e}"
        t = threading.Thread(target=_run, daemon=True)
        t.start()


# ── RESEARCH AGENT ────────────────────────────────────────────────
class ResearchAgent(BaseAgent):
    id = "research"
    name = "Research"

    def run(self, task: str, context: dict = None) -> str:
        think("Searching the web...")
        try:
            import requests
            # Using DuckDuckGo instant answer API (free, no key)
            r = requests.get(
                "https://api.duckduckgo.com/",
                params={"q": task, "format": "json", "no_html": 1},
                timeout=10
            )
            data = r.json()
            abstract = data.get("AbstractText", "")
            related = [r["Text"] for r in data.get("RelatedTopics", [])[:3] if "Text" in r]
            result = abstract or "\n".join(related) or "No instant results found."
            think(f"Research result: {result[:100]}...")
            return result
        except Exception as e:
            return f"Research error: {e}"


# ── COMPUTER AGENT ────────────────────────────────────────────────
class ComputerAgent(BaseAgent):
    id = "computer"
    name = "Computer"

    def run(self, task: str, context: dict = None) -> str:
        think(f"Executing on computer: {task}")
        # AppleScript for Mac control
        if task.startswith("open:"):
            app = task.replace("open:", "").strip()
            subprocess.run(["open", "-a", app], check=False)
            return f"Opened {app}"
        elif task.startswith("script:"):
            script = task.replace("script:", "").strip()
            result = subprocess.run(
                ["osascript", "-e", script],
                capture_output=True, text=True
            )
            return result.stdout or result.stderr
        elif task.startswith("shell:"):
            cmd = task.replace("shell:", "").strip()
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
            return result.stdout or result.stderr
        return "Computer agent ready — specify open:AppName, script:AppleScript, or shell:command"


# ── CODE AGENT ────────────────────────────────────────────────────
class CodeAgent(BaseAgent):
    id = "code"
    name = "Code"

    def run(self, task: str, context: dict = None) -> str:
        think("Analyzing code task...")
        # Routes to Groq for code generation
        try:
            import requests
            api_key = os.environ.get("GROQ_API_KEY", "")
            if not api_key:
                return "No API key set"
            r = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "model": "llama-3.1-8b-instant",
                    "messages": [
                        {"role": "system", "content": "You are a code generation assistant. Return only clean, working code with minimal explanation."},
                        {"role": "user", "content": task}
                    ],
                    "max_tokens": 1000
                },
                timeout=20
            )
            return r.json()["choices"][0]["message"]["content"]
        except Exception as e:
            return f"Code agent error: {e}"


# ── FILE AGENT ────────────────────────────────────────────────────
class FileAgent(BaseAgent):
    id = "files"
    name = "Files"

    def run(self, task: str, context: dict = None) -> str:
        think(f"File operation: {task}")
        if task.startswith("read:"):
            path = task.replace("read:", "").strip()
            try:
                return open(os.path.expanduser(path)).read()[:2000]
            except Exception as e:
                return f"Read error: {e}"
        elif task.startswith("list:"):
            path = task.replace("list:", "").strip()
            try:
                files = os.listdir(os.path.expanduser(path))
                return "\n".join(files[:50])
            except Exception as e:
                return f"List error: {e}"
        elif task.startswith("find:"):
            query = task.replace("find:", "").strip()
            result = subprocess.run(
                ["find", os.path.expanduser("~"), "-name", f"*{query}*", "-maxdepth", "5"],
                capture_output=True, text=True, timeout=10
            )
            return result.stdout[:1000] or "Nothing found"
        return "File agent ready — use read:path, list:dir, find:filename"


# ── AGENT REGISTRY ────────────────────────────────────────────────
REGISTRY = {
    "research": ResearchAgent(),
    "computer": ComputerAgent(),
    "code":     CodeAgent(),
    "files":    FileAgent(),
}

def run_agent(agent_id: str, task: str, context: dict = None):
    agent = REGISTRY.get(agent_id)
    if agent:
        agent.execute(task, context)
    else:
        think(f"Unknown agent: {agent_id}")

def detect_and_dispatch(text: str) -> str | None:
    """
    Detect if a message needs an agent and dispatch it.
    Returns agent_id if dispatched, None if handled by LLM.
    """
    text_lower = text.lower()

    if any(w in text_lower for w in ["open ", "launch ", "start the app"]):
        app = text.split()[-1].title()
        run_agent("computer", f"open:{app}")
        return "computer"

    if any(w in text_lower for w in ["research ", "look up ", "search for ", "find info"]):
        run_agent("research", text)
        return "research"

    if any(w in text_lower for w in ["write code", "create a script", "build a function", "code that"]):
        run_agent("code", text)
        return "code"

    if any(w in text_lower for w in ["list my files", "find file", "read the file", "open file"]):
        run_agent("files", text)
        return "files"

    return None
