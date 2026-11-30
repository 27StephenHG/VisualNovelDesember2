from __future__ import annotations

import requests
from fastapi import FastAPI, HTTPException

from emotion_manager import apply_emotion_change, get_emotion_state, set_emotion_state
from json_parser import parse_llm_json
from memory_manager import (
    add_history,
    get_memories,
    get_recent_history,
    save_memory,
    summarize_day_simple,
)
from profanity_filter import check_profanity
from prompt_builder import build_messages, build_prompt
from save_manager import DEFAULT_FILES, ensure_data_files, load_json, save_json
from schemas import ChatRequest, ChatResponse, StateResponse

app = FastAPI(title="Bini Clanker")

from dotenv import load_dotenv
load_dotenv()

import os
import random

BLOCKED_REPLIES = [
    "I... I don't understand those words. They feel sharp.",
    "Why are you saying that? My head hurts when you shout like this.",
    "Please... I don't know that word, but it sounds angry.",
]

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "openai/gpt-oss-120b"


def ask_llm(messages: list) -> str:
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY belum diset di environment.")

    payload = {
        "model": GROQ_MODEL,
        "messages": messages,
        "temperature": 0.7,
        "max_tokens": 500,
        "response_format": {"type": "json_object"},
    }
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}

    try:
        response = requests.post(GROQ_URL, json=payload, headers=headers, timeout=30)
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]
    except requests.exceptions.Timeout:
        raise RuntimeError("LLM took too long to respond.")
    except requests.exceptions.RequestException as exc:
        # termasuk 429 kalau kuota harian habis
        raise RuntimeError(f"LLM request failed: {exc}")


#memastikan file json tersedia saat start API
@app.on_event("startup")
def startup() -> None:
    ensure_data_files()

#endpoint untuk mengecek backend aktif/ndak
@app.get("/")
def root() -> dict:
    return {
        "message": "Bini Clanker is running.",
        "docs": "/docs",
    }

#basically untuk chat: menerima pesan dari player -> mengirim ke phi3 -> update memory/emotion -> dibalikin dengan respon AI
@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> dict:
    session_id = request.session_id or "default"

    # Filter kata kasar: tidak dikirim ke LLM, tidak masuk history/memory
    if check_profanity(request.message)["flagged"]:
        blocked_emotion = apply_emotion_change(
            {"trust": -1, "stability": 0, "emotion": "sad"}, session_id
        )
        return {
            "reply": random.choice(BLOCKED_REPLIES),
            "analysis": {"intent": "hostile", "important": False},
            "emotion": blocked_emotion,
            "memory_saved": "",
            "current_day": request.day,
            "objectives_hit": [],
        }

    emotion_state = get_emotion_state(session_id)
    recent_history = get_recent_history(limit=20, session_id=session_id)

    system_prompt = build_prompt(request.context, request.day, emotion_state)
    messages = build_messages(system_prompt, recent_history, request.message)

    try:
        raw_output = ask_llm(messages)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    open_ids = [obj.id for obj in request.context.open_objectives]
    parsed = parse_llm_json(raw_output, open_ids)

    if parsed["emotion"]:
        updated_emotion = set_emotion_state(session_id, parsed["emotion"])
    else:
        updated_emotion = emotion_state

    add_history(
        player_message=request.message,
        ai_reply=parsed["reply"],
        analysis=parsed["analysis"],
        emotion=updated_emotion,
        session_id=session_id,
    )

    return {
        "reply": parsed["reply"],
        "analysis": parsed["analysis"],
        "emotion": updated_emotion,
        "memory_saved": "",
        "current_day": request.day,
        "objectives_hit": parsed["objectives_hit"],
    }


#endpoint untuk cek emotion/game_state
@app.get("/state", response_model=StateResponse)
def get_state(session_id: str = "default") -> dict:
    return {
        "game_state": load_json("game_state.json"),
        "emotion_state": get_emotion_state(session_id),
    }


#endpoint untuk melihat percakapan terakhir/history chat
@app.get("/history")
def history(session_id: str = "default") -> dict:
    return {
        "history": get_recent_history(limit=20, session_id=session_id),
    }


#endpoint untuk melihat memory yang sudah disimpan
@app.get("/memories")
def memories() -> dict:
    return {
        "memories": get_memories(limit=50),
    }


#Endpoint untuk mengakhiri hari dan pindah ke hari selanjutnya, membuat summary + menaikkan hari
@app.post("/reset_day")
def reset_day() -> dict:
    game_state = load_json("game_state.json")

    saved_summary = summarize_day_simple()

    current_day = int(game_state.get("current_day", 1))
    game_state["current_day"] = current_day + 1
    game_state["story_stage"] = f"day_{current_day + 1}"

    if game_state["current_day"] >= 4:
        game_state["identity_stage"] = "questioning_identity"
    elif game_state["current_day"] >= 2:
        game_state["identity_stage"] = "learning_past_self"

    save_json("game_state.json", game_state)

    return {
        "message": "Day reset complete.",
        "current_day": game_state["current_day"],
        "story_stage": game_state["story_stage"],
        "identity_stage": game_state.get("identity_stage", "empty_shell"),
        "summary_saved": saved_summary,
    }


#endpoint untuk mereset semua data json ke kondisi awal
@app.post("/reset_all")
def reset_all() -> dict:
    for filename, default_data in DEFAULT_FILES.items():
        save_json(filename, default_data)

    return {"message": "All JSON save data has been reset."}
