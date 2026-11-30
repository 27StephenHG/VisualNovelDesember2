from __future__ import annotations

import json
from typing import Any

FALLBACK_RESPONSE = {
    "reply": "I heard you, but my memory is unstable. Please tell me again.",
    "analysis": {
        "intent": "unknown",
        "important": False,
    },
    "emotion": None,
    "objectives_hit": [],
}

ALLOWED_INTENTS = {
    "memory",
    "emotion",
    "question",
    "identity",
    "correction",
    "hostile",
    "unrelated",
    "unknown",
}

ALLOWED_EMOTIONS = {
    "neutral",
    "curious",
    "sad",
    "warm",
    "confused",
    "unstable",
    "angry",
    "afraid",
}


# Cari JSON
def _extract_json(raw_text: str) -> dict[str, Any] | None:
    try:
        return json.loads(raw_text)
    except json.JSONDecodeError:
        pass

    start = raw_text.find("{")
    end = raw_text.rfind("}")

    if start == -1 or end == -1 or end <= start:
        return None

    try:
        return json.loads(raw_text[start : end + 1])
    except json.JSONDecodeError:
        return None


#LLM Return invalid JSON = pakai teks mentah sebagai reply daripada crash
def parse_llm_json(raw_text: str, open_ids: list[str] | None = None) -> dict[str, Any]:

    if not raw_text or not isinstance(raw_text, str) or raw_text.strip() == "":
        return FALLBACK_RESPONSE.copy()

    parsed = _extract_json(raw_text)
    if not isinstance(parsed, dict):
        return {
            "reply": raw_text.strip(),
            "analysis": {"intent": "unknown", "important": False},
            "emotion": None,
            "objectives_hit": [],
        }

    reply = parsed.get("reply")
    emotion = parsed.get("emotion")
    objectives_hit = parsed.get("objectives_hit", [])
    analysis = parsed.get("analysis")

    if not isinstance(reply, str) or reply.strip() == "":
        reply = FALLBACK_RESPONSE["reply"]

    # Hanya simpan id objective yang memang ada di open_objectives
    if not isinstance(objectives_hit, list):
        objectives_hit = []
    allowed_ids = set(open_ids or [])
    objectives_hit = [
        obj_id for obj_id in objectives_hit if isinstance(obj_id, str) and obj_id in allowed_ids
    ]

    intent = "unknown"
    important = False
    if isinstance(analysis, dict):
        if analysis.get("intent") in ALLOWED_INTENTS:
            intent = analysis["intent"]
        if isinstance(analysis.get("important"), bool):
            important = analysis["important"]

    clean_emotion = None
    if isinstance(emotion, dict):
        clean_emotion = {}
        for key in ("trust", "stability"):
            value = emotion.get(key)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                clean_emotion[key] = max(0, min(100, int(value)))
        if emotion.get("emotion") in ALLOWED_EMOTIONS:
            clean_emotion["emotion"] = emotion["emotion"]

    return {
        "reply": reply.strip(),
        "analysis": {"intent": intent, "important": important},
        "emotion": clean_emotion,
        "objectives_hit": objectives_hit,
    }
