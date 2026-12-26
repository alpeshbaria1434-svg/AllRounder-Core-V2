import os
import json
import requests

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")

GEMINI_MODELS = [
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-2.0-flash"
]

def ask_ai(prompt: str, system_prompt: str = "", image_base64: str = "", mime_type: str = "image/jpeg", json_mode: bool = False):
    """ટેક્સ્ટ અને ઈમેજ (Vision) બંને માટે મુખ્ય AI એન્જિન."""
    last_err = ""

    # ૧. પહેલા Google Gemini ટ્રાય કરો
    if GEMINI_API_KEY:
        for model in GEMINI_MODELS:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEMINI_API_KEY}"
                parts = []
                if system_prompt:
                    parts.append({"text": f"System Instruction:\n{system_prompt}\n\n"})
                parts.append({"text": prompt})

                if image_base64:
                    parts.append({
                        "inline_data": {
                            "mime_type": mime_type,
                            "data": image_base64
                        }
                    })

                payload = {"contents": [{"role": "user", "parts": parts}]}
                if json_mode:
                    payload["generationConfig"] = {"responseMimeType": "application/json"}

                r = requests.post(url, json=payload, timeout=45)
                if r.status_code == 200:
                    data = r.json()
                    text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
                    return {"status": "ok", "reply": text, "model": f"gemini:{model}"}
                last_err = f"{model} ({r.status_code}): {r.text[:150]}"
            except Exception as e:
                last_err = f"{model}: {str(e)}"

    # ૨. ફોલબેક: OpenRouter Free (માત્ર ટેક્સ્ટ માટે)
    if OPENROUTER_API_KEY and not image_base64:
        try:
            url = "https://openrouter.ai/api/v1/chat/completions"
            headers = {
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "Content-Type": "application/json"
            }
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            r = requests.post(url, headers=headers, json={"model": "openrouter/free", "messages": messages}, timeout=45)
            if r.status_code == 200:
                text = r.json()["choices"][0]["message"]["content"].strip()
                return {"status": "ok", "reply": text, "model": "openrouter:free"}
            last_err = f"openrouter ({r.status_code}): {r.text[:150]}"
        except Exception as e:
            last_err = f"openrouter: {str(e)}"

    return {"status": "error", "reply": f"⚠️ AI એરર: {last_err}", "model": "none"}
