import os
import requests

SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")

def _headers():
    return {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "return=representation"
    }

def is_db_ready() -> bool:
    return bool(SUPABASE_URL and SUPABASE_KEY)

def create_chat(user_id: str, title: str = "નવી ચેટ", mode: str = "personal_chat"):
    if not is_db_ready():
        return None
    url = f"{SUPABASE_URL}/rest/v1/chats"
    payload = {"user_id": user_id, "title": title[:40], "mode": mode}
    r = requests.post(url, headers=_headers(), json=payload, timeout=15)
    if r.status_code in (200, 201) and r.json():
        return r.json()[0]
    return None

def get_user_chats(user_id: str, limit: int = 30):
    if not is_db_ready():
        return []
    url = f"{SUPABASE_URL}/rest/v1/chats?user_id=eq.{user_id}&order=updated_at.desc&limit={limit}"
    r = requests.get(url, headers=_headers(), timeout=15)
    return r.json() if r.status_code == 200 else []

def save_message(chat_id: str, role: str, content: str, model_used: str = ""):
    if not is_db_ready() or not chat_id:
        return None
    url = f"{SUPABASE_URL}/rest/v1/messages"
    payload = {
        "chat_id": chat_id,
        "role": role,
        "content": content,
        "model_used": model_used
    }
    r = requests.post(url, headers=_headers(), json=payload, timeout=15)
    return r.json()[0] if r.status_code in (200, 201) and r.json() else None

def get_chat_messages(chat_id: str, limit: int = 50):
    if not is_db_ready() or not chat_id:
        return []
    url = f"{SUPABASE_URL}/rest/v1/messages?chat_id=eq.{chat_id}&order=created_at.asc&limit={limit}"
    r = requests.get(url, headers=_headers(), timeout=15)
    return r.json() if r.status_code == 200 else []

def save_memory(user_id: str, content: str, category: str = "general"):
    if not is_db_ready():
        return None
    url = f"{SUPABASE_URL}/rest/v1/user_memory"
    payload = {"user_id": user_id, "category": category, "content": content}
    r = requests.post(url, headers=_headers(), json=payload, timeout=15)
    return r.json()[0] if r.status_code in (200, 201) and r.json() else None

def get_user_memory(user_id: str, limit: int = 20):
    if not is_db_ready():
        return []
    url = f"{SUPABASE_URL}/rest/v1/user_memory?user_id=eq.{user_id}&order=created_at.desc&limit={limit}"
    r = requests.get(url, headers=_headers(), timeout=15)
    return r.json() if r.status_code == 200 else []
