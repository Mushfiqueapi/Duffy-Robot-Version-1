import os
import tempfile
from pathlib import Path
from typing import Optional

import httpx
import edge_tts
from fastapi import FastAPI, UploadFile, File, Form, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

APP_TOKEN = os.getenv("APP_TOKEN", "").strip()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip()
WIT_AI_TOKEN = os.getenv("WIT_AI_TOKEN", "").strip()
EDGE_TTS_VOICE = os.getenv("EDGE_TTS_VOICE", "bn-BD-PradeepNeural").strip()
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()

app = FastAPI(title="Duffy Robot Version One API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=False,
    allow_methods=["*"], allow_headers=["*"],
)

def check_token(x_app_token: Optional[str]):
    if APP_TOKEN and x_app_token != APP_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid APP_TOKEN")

class ChatRequest(BaseModel):
    text: str

class TTSRequest(BaseModel):
    text: str
    voice: Optional[str] = None

class TelegramSendRequest(BaseModel):
    chat_id: str
    text: str

@app.get("/")
async def root():
    return {"project": "Duffy Robot Version One", "status": "running"}

@app.get("/health")
async def health():
    return {
        "status": "ok",
        "gemini_configured": bool(GEMINI_API_KEY),
        "wit_configured": bool(WIT_AI_TOKEN),
        "telegram_configured": bool(TELEGRAM_BOT_TOKEN),
    }

@app.post("/chat")
async def chat(payload: ChatRequest, x_app_token: Optional[str] = Header(default=None)):
    check_token(x_app_token)
    if not GEMINI_API_KEY:
        raise HTTPException(status_code=503, detail="GEMINI_API_KEY is not configured")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
    prompt = (
        "তুমি Duffy Robot-এর বাংলা সহকারী। সংক্ষিপ্ত, ভদ্র ও নিরাপদ উত্তর দাও। "
        "কোনো বিপজ্জনক কাজ বা অনিরাপদ মোটর নির্দেশ দেবে না। ব্যবহারকারীর কথার উত্তর দাও:\n"
        + payload.text[:4000]
    )
    async with httpx.AsyncClient(timeout=45) as client:
        response = await client.post(
            url, params={"key": GEMINI_API_KEY},
            json={"contents": [{"parts": [{"text": prompt}]}]},
        )
    if response.status_code >= 400:
        raise HTTPException(status_code=502, detail=f"Gemini API error: {response.text[:500]}")
    data = response.json()
    try:
        answer = data["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError, TypeError):
        raise HTTPException(status_code=502, detail="Gemini returned an unexpected response")
    return {"reply": answer}

@app.post("/stt")
async def stt(
    audio: UploadFile = File(...),
    x_app_token: Optional[str] = Header(default=None),
):
    check_token(x_app_token)
    if not WIT_AI_TOKEN:
        raise HTTPException(status_code=503, detail="WIT_AI_TOKEN is not configured")
    raw = await audio.read()
    if not raw or len(raw) > 8_000_000:
        raise HTTPException(status_code=400, detail="Audio is empty or larger than 8 MB")
    content_type = audio.content_type or "audio/wav"
    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.post(
            "https://api.wit.ai/speech",
            headers={
                "Authorization": f"Bearer {WIT_AI_TOKEN}",
                "Content-Type": content_type,
                "Accept": "application/vnd.wit.20170307+json",
            },
            content=raw,
        )
    if response.status_code >= 400:
        raise HTTPException(status_code=502, detail=f"Wit.ai error: {response.text[:500]}")
    # Wit.ai may return newline-delimited JSON; use the final JSON object.

    # Wit.ai may return newline-delimited JSON.
    import json

    text_value = ""

    for line in response.text.splitlines():
        try:
            obj = json.loads(line)

            # Wit.ai speech response commonly uses "_text"
            recognized = obj.get("_text") or obj.get("text") or ""

            if recognized.strip():
                text_value = recognized.strip()

        except json.JSONDecodeError:
            continue

    return {"text": text_value}

@app.post("/tts")
async def tts(
    payload: TTSRequest,
    x_app_token: Optional[str] = Header(default=None),
):
    check_token(x_app_token)
    text_value = payload.text.strip()
    if not text_value or len(text_value) > 1500:
        raise HTTPException(status_code=400, detail="Text must be 1-1500 characters")
    voice = (payload.voice or EDGE_TTS_VOICE).strip()
    fd, path = tempfile.mkstemp(suffix=".mp3")
    os.close(fd)
    try:
        communicator = edge_tts.Communicate(text_value, voice)
        await communicator.save(path)
        return FileResponse(path, media_type="audio/mpeg", filename="duffy-voice.mp3",
                            background=None)
    except Exception as exc:
        try:
            os.unlink(path)
        except OSError:
            pass
        raise HTTPException(status_code=502, detail=f"Edge-TTS failed: {str(exc)[:300]}")

@app.post("/telegram/send")
async def telegram_send(
    payload: TelegramSendRequest,
    x_app_token: Optional[str] = Header(default=None),
):
    check_token(x_app_token)
    if not TELEGRAM_BOT_TOKEN:
        raise HTTPException(status_code=503, detail="TELEGRAM_BOT_TOKEN is not configured")
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage",
            json={"chat_id": payload.chat_id, "text": payload.text[:4000]},
        )
    if response.status_code >= 400:
        raise HTTPException(status_code=502, detail=f"Telegram error: {response.text[:500]}")
    return response.json()

@app.get("/telegram/updates")
async def telegram_updates(
    offset: Optional[int] = None,
    x_app_token: Optional[str] = Header(default=None),
):
    check_token(x_app_token)
    if not TELEGRAM_BOT_TOKEN:
        raise HTTPException(status_code=503, detail="TELEGRAM_BOT_TOKEN is not configured")
    params = {"timeout": 0}
    if offset is not None:
        params["offset"] = offset
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.get(
            f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getUpdates",
            params=params,
        )
    if response.status_code >= 400:
        raise HTTPException(status_code=502, detail=f"Telegram error: {response.text[:500]}")
    return response.json()
