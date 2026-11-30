from __future__ import annotations

from save_manager import load_json, save_json

EMOTION_FILE = "emotion_state.json"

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


def clamp(value: int, minimum: int = 0, maximum: int = 100) -> int:
    return max(minimum, min(maximum, value))


def _load_all_emotions() -> dict:
    data = load_json(EMOTION_FILE)
    if not isinstance(data, dict):
        return {}
    # format lama: satu emotion global -> jadi session "default"
    if "trust" in data or "stability" in data:
        return {"default": data}
    return data


def get_emotion_state(session_id: str = "default") -> dict:
    state = _load_all_emotions().get(session_id, {})

    return {
        "trust": clamp(int(state.get("trust", 10))),
        "stability": clamp(int(state.get("stability", 70))),
        "emotion": state.get("emotion", "confused")
        if state.get("emotion", "confused") in ALLOWED_EMOTIONS
        else "confused",
    }


#perubahan emosi ditentukan oleh LLM
def apply_emotion_change(change: dict, session_id: str = "default") -> dict:

    state = get_emotion_state(session_id)

    trust_change = change.get("trust", 0)
    stability_change = change.get("stability", 0)
    new_emotion = change.get("emotion", state["emotion"])

    if not isinstance(trust_change, int):
        trust_change = 0
    if not isinstance(stability_change, int):
        stability_change = 0
    if new_emotion not in ALLOWED_EMOTIONS:
        new_emotion = state["emotion"]

    state["trust"] = clamp(state["trust"] + trust_change)
    state["stability"] = clamp(state["stability"] + stability_change)
    state["emotion"] = new_emotion

    all_states = _load_all_emotions()
    all_states[session_id] = state
    save_json(EMOTION_FILE, all_states)
    return state


#emosi absolut dari LLM (trust/stability 0-100), disimpan per session
def set_emotion_state(session_id: str, new_state: dict) -> dict:
    state = get_emotion_state(session_id)

    for key in ("trust", "stability"):
        value = new_state.get(key)
        if isinstance(value, int) and not isinstance(value, bool):
            state[key] = clamp(value)
    if new_state.get("emotion") in ALLOWED_EMOTIONS:
        state["emotion"] = new_state["emotion"]

    all_states = _load_all_emotions()
    all_states[session_id] = state
    save_json(EMOTION_FILE, all_states)
    return state
