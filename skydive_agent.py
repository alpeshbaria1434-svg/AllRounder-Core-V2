import json
from ai_engine import ask_ai

# સુરક્ષા માટે આ એપ્સમાં Skydive ક્યારેય ઓટો-ક્લિક નહીં કરે
DEFAULT_BLOCKED_APPS = [
    "gpay", "phonepe", "paytm", "bhim", "sbi", "hdfc", "icici", "bank", "upi", "settings"
]

def run_skydive_step(
    goal: str,
    screen_base64: str = "",
    ui_tree_text: str = "",
    current_app: str = "",
    mode: str = "act",  # 'act' (જાતે કામ કરે) અથવા 'teach' (Teacher Mode)
    blocked_apps: list = None
):
    """સ્ક્રીન જોઈને આગળનું એક્શન (click, type, scroll, draw_circle) નક્કી કરે છે."""
    blocked = [b.lower() for b in (blocked_apps or DEFAULT_BLOCKED_APPS)]
    app_lower = (current_app or "").lower()

    # ૧. Safety Gate: બ્લોક કરેલી એપ હોય તો તરત રોકી દેશે
    if any(b in app_lower for b in blocked):
        return {
            "status": "blocked",
            "action": "stop",
            "requires_confirmation": True,
            "guide_text": f"🛡️ સુરક્ષા એલર્ટ: '{current_app}' બ્લોક કરેલી એપ છે. Skydive અહીં કામ નહીં કરે."
        }

    # ૨. મોડ પ્રમાણે સિસ્ટમ પ્રોમ્પ્ટ
    if mode == "teach":
        sys_prompt = (
            "You are AURA Skydive Teacher Mode for Android. "
            "Do NOT execute actions directly; instead guide the user step-by-step in simple Gujarati. "
            "Return ONLY valid JSON with keys: "
            '{"action": "draw_circle" or "done", "x": 0-1000, "y": 0-1000, '
            '"guide_text": "short clear instruction in Gujarati", "requires_confirmation": false}'
        )
    else:
        sys_prompt = (
            "You are AURA Skydive Autonomous Android Operator. "
            "Analyze the screen/UI tree and decide the single best next action. "
            "If the action involves payment, deleting data, or sending a message, set requires_confirmation to true. "
            "Return ONLY valid JSON with keys: "
            '{"action": "click" or "type" or "scroll_down" or "scroll_up" or "back" or "home" or "open_app" or "done", '
            '"x": 0-1000, "y": 0-1000, "text": "text to type or app name", '
            '"guide_text": "short status in Gujarati", "requires_confirmation": true or false}'
        )

    user_prompt = f"User Goal: {goal}\nCurrent App: {current_app}\nUI Elements:\n{ui_tree_text[:3000]}"
    res = ask_ai(user_prompt, system_prompt=sys_prompt, image_base64=screen_base64, json_mode=True)

    if res["status"] != "ok":
        return {"status": "error", "action": "stop", "guide_text": res["reply"]}

    try:
        raw = res["reply"].strip()
        if raw.startswith("```"):
            raw = raw.strip("`").replace("json", "", 1).strip()
        parsed = json.loads(raw)
        parsed["status"] = "ok"
        parsed["model"] = res["model"]
        return parsed
    except Exception:
        return {
            "status": "ok",
            "action": "done",
            "guide_text": res["reply"],
            "requires_confirmation": False
        }
