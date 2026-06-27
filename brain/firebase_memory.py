"""
JARVIS Firebase Memory — persistent memory via Firestore.
Stores conversations, facts, agent history across all devices.
"""

import os
import json
import time
from datetime import datetime

_db = None

def get_db():
    global _db
    if _db:
        return _db
    try:
        import firebase_admin
        from firebase_admin import credentials, firestore

        if not firebase_admin._apps:
            # Use service account if available, else application default
            sa_path = os.path.join(os.path.dirname(__file__), '..', 'firebase-service-account.json')
            if os.path.exists(sa_path):
                cred = credentials.Certificate(sa_path)
            else:
                cred = credentials.ApplicationDefault()
            firebase_admin.initialize_app(cred)

        _db = firestore.client()
        return _db
    except Exception as e:
        print(f"[Firebase] Not connected: {e}", flush=True)
        return None


def save_message(role: str, content: str, metadata: dict = None):
    """Save a conversation message to Firestore."""
    db = get_db()
    if not db:
        return
    try:
        db.collection('conversations').add({
            'role': role,
            'content': content,
            'timestamp': datetime.utcnow().isoformat(),
            'metadata': metadata or {}
        })
    except Exception as e:
        print(f"[Firebase] Save failed: {e}", flush=True)


def get_recent_messages(limit: int = 20) -> list:
    """Retrieve recent conversation history for context."""
    db = get_db()
    if not db:
        return []
    try:
        docs = (db.collection('conversations')
                  .order_by('timestamp', direction='DESCENDING')
                  .limit(limit)
                  .stream())
        msgs = [d.to_dict() for d in docs]
        msgs.reverse()
        return msgs
    except Exception as e:
        print(f"[Firebase] Fetch failed: {e}", flush=True)
        return []


def save_memory(key: str, value: str):
    """Save a long-term fact Jarvis should always remember."""
    db = get_db()
    if not db:
        return
    try:
        db.collection('memory').document(key).set({
            'value': value,
            'updated': datetime.utcnow().isoformat()
        })
    except Exception as e:
        print(f"[Firebase] Memory save failed: {e}", flush=True)


def get_all_memories() -> dict:
    """Load all long-term memories into context."""
    db = get_db()
    if not db:
        return {}
    try:
        docs = db.collection('memory').stream()
        return {d.id: d.to_dict()['value'] for d in docs}
    except Exception as e:
        print(f"[Firebase] Memory load failed: {e}", flush=True)
        return {}


def save_agent_run(agent_id: str, task: str, result: str, status: str):
    """Log every agent execution for audit + learning."""
    db = get_db()
    if not db:
        return
    try:
        db.collection('agent_runs').add({
            'agent': agent_id,
            'task': task,
            'result': result,
            'status': status,
            'timestamp': datetime.utcnow().isoformat()
        })
    except Exception as e:
        print(f"[Firebase] Agent log failed: {e}", flush=True)
