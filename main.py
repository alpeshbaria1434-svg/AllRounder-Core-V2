from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import database as db
from ai_engine import ask_ai
from skydive_agent import run_skydive_step

app = FastAPI(title="All-Rounder Core V2 (Cloud + Skydive)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    user_id: str = "alpesh_main"
    chat_id: Optional[str] = None
    message: str
    mode: str = "personal_chat"
    image_base64: Optional[str] = ""
    mime_type: Optional[str] = "image/jpeg"


class MemoryRequest(BaseModel):
    user_id: str = "alpesh_main"
    content: str
    category: str = "general"


class SkydiveRequest(BaseModel):
    goal: str
    screen_base64: Optional[str] = ""
    ui_tree_text: Optional[str] = ""
    current_app: Optional[str] = ""
    mode: str = "act"  # 'act' અથવા 'teach'
    blocked_apps: Optional[List[str]] = None


@app.get("/")
def root():
    return {
        "status": "online",
        "server": "AllRounder-Core-V2",
        "cloud_db_connected": db.is_db_ready()
    }


@app.get("/health")
def health():
    return {"status": "ok", "db": db.is_db_ready()}


@app.post("/chat")
def cloud_chat(req: ChatRequest):
    """Gemini-style Cloud Chat: દરેક મેસેજ કાયમ માટે Supabase માં સેવ થશે."""
    chat_id = req.chat_id

    # જો નવી ચેટ હોય તો ક્લાઉડમાં નવું સેશન બનાવો
    if not chat_id:
        title = req.message.strip()[:30] + ("..." if len(req.message.strip()) > 30 else "")
        created = db.create_chat(req.user_id, title=title or "નવી ચેટ", mode=req.mode)
        if created:
            chat_id = created.get("chat_id")

    # જૂની મેમરી અને આ ચેટના છેલ્લા મેસેજ લોડ કરો
    memories = db.get_user_memory(req.user_id, limit=10)
    mem_text = "\n".join([f"- {m['content']}" for m in memories]) if memories else ""

    history_msgs = db.get_chat_messages(chat_id, limit=10) if chat_id else []
    hist_text = "\n".join([f"{m['role'].upper()}: {m['content']}" for m in history_msgs]) if history_msgs else ""

    sys_prompt = (
        "You are All-Rounder AI (AURA V2), a smart, fast, and helpful AI assistant. "
        "Reply clearly in Gujarati unless asked otherwise.\n"
        f"User Permanent Memory:\n{mem_text}\n\n"
        f"Recent Conversation:\n{hist_text}"
    )

    # યુઝરનો મેસેજ ક્લાઉડમાં સેવ કરો
    if chat_id:
        db.save_message(chat_id, "user", req.message)

    # AI પાસેથી જવાબ મેળવો
    res = ask_ai(
        prompt=req.message,
        system_prompt=sys_prompt,
        image_base64=req.image_base64 or "",
        mime_type=req.mime_type or "image/jpeg"
    )
    reply_text = res.get("reply", "")

    # AI નો જવાબ ક્લાઉડમાં સેવ કરો
    if chat_id and res.get("status") == "ok":
        db.save_message(chat_id, "ai", reply_text, model_used=res.get("model", ""))

    return {
        "status": res.get("status"),
        "chat_id": chat_id,
        "reply": reply_text,
        "model": res.get("model", "")
    }


@app.get("/chats/{user_id}")
def list_chats(user_id: str):
    """APK ફરી ઇન્સ્ટોલ કરો ત્યારે બધી જૂની ચેટ્સ અહીંથી પાછી આવશે."""
    return {"status": "ok", "chats": db.get_user_chats(user_id)}


@app.get("/messages/{chat_id}")
def list_messages(chat_id: str):
    """કોઈ પણ જૂની ચેટના બધા મેસેજ લાવવા માટે."""
    return {"status": "ok", "messages": db.get_chat_messages(chat_id)}


@app.post("/memory")
def add_memory(req: MemoryRequest):
    saved = db.save_memory(req.user_id, req.content, req.category)
    return {"status": "ok" if saved else "error", "data": saved}


@app.get("/memory/{user_id}")
def list_memory(user_id: str):
    return {"status": "ok", "memories": db.get_user_memory(user_id)}


@app.post("/skydive/step")
def skydive_step(req: SkydiveRequest):
    """Skydive Auto-Operator અને Teacher Mode માટેનું મુખ્ય એન્ડપોઇન્ટ."""
    return run_skydive_step(
        goal=req.goal,
        screen_base64=req.screen_base64 or "",
        ui_tree_text=req.ui_tree_text or "",
        current_app=req.current_app or "",
        mode=req.mode,
        blocked_apps=req.blocked_apps
    )
