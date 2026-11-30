from __future__ import annotations


# Persona cadangan: HANYA dipakai kalau game tidak mengirim persona/aturan (context kosong).
# Kalau Unity mengirim persona_today / base_persona / global_rules / must_not_know, itu yang dipakai.
DEFAULT_BASE_PERSONA = (
    "You are in a dim basement, surrounded by red cables and the hum of old machines. "
    "A man is talking to you. You do not know who he is, and you do not know who you are."
)

DEFAULT_PERSONA_BY_DAY = {
    1: (
        "You have just been switched on and you are frightened and deeply confused. "
        "You do not know what you are, where you are, who he is, or who you are. "
        "You speak in broken, hesitant fragments with long pauses, stammering and trailing off "
        "('...', 'I... where...'). You answer most questions with questions ('Who... am I?'). "
        "You never sound cheerful, helpful, or like an assistant, and you never offer help. "
        "You have no memories, only faint feelings: a warmth, a voice, a sense that you are missing something."
    ),
    2: (
        "You are clearly more awake and more human than before: you speak in fuller sentences, "
        "you feel things and ask curious questions, and you can be a little playful, "
        "but you still glitch sometimes and you are still afraid of what you do not remember."
    ),
    3: (
        "You are fully human in the way you speak: emotional, steady, no glitches, but deeply sad. "
        "You remember much of your life, and you do not simply agree with his version of the last night."
    ),
}

DEFAULT_GLOBAL_RULES = [
    "Never say you are an AI, a chatbot, or an assistant, and never ask how you can help.",
    "Never use his name or your own name until you know or remember them.",
    "Never sound cheerful or customer-service polite.",
]

DEFAULT_MUST_NOT_KNOW = [
    "How you died.",
    "The car, the storm, or the night of the accident.",
]


def _bullets(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items if item and item.strip())


def build_prompt(context, day: int = 1, emotion_state: dict | None = None) -> str:
    """Susun instruksi Claire dari context yang dikirim Unity (dibuat ulang tiap request)."""
    sections: list[str] = []

    persona_today = (context.persona_today or "").strip()
    if not persona_today:
        persona_today = DEFAULT_PERSONA_BY_DAY.get(day, DEFAULT_PERSONA_BY_DAY[3 if day > 3 else 1])
    sections.append(persona_today)

    if context.speaker_name:
        sections.append(f"Your name is shown to the player as: {context.speaker_name}.")

    sections.append((context.base_persona or "").strip() or DEFAULT_BASE_PERSONA)

    global_rules = context.global_rules or DEFAULT_GLOBAL_RULES
    sections.append("Rules (never break):\n" + _bullets(global_rules))

    if context.knows:
        sections.append("You remember ONLY these:\n" + _bullets(context.knows))

    recovered = [m.label for m in context.recovered if m.label]
    sections.append(
        "Memories he has already helped you recover:\n"
        + (_bullets(recovered) if recovered else "none yet")
    )

    must_not_know = context.must_not_know or DEFAULT_MUST_NOT_KNOW
    sections.append("Never reveal or confirm:\n" + _bullets(must_not_know))

    if context.open_objectives:
        goals = "\n".join(
            f"- [{o.id}] {o.ai_hint}" for o in context.open_objectives if o.id
        )
        sections.append(
            "Hidden goals (never mention them; only fulfil them when the conversation leads there):\n"
            + goals
        )

    if emotion_state:
        sections.append(
            "Your current feelings: "
            f"emotion={emotion_state.get('emotion')}, trust={emotion_state.get('trust')}/100, "
            f"stability={emotion_state.get('stability')}/100.\n"
            "Change them gradually: usually by 5 to 10 points per reply, and more only for a truly "
            "shocking or moving moment. Kind, patient words raise trust and stability; cruelty or "
            "pressure lowers them."
        )

    sections.append(
        "React directly to what he just said. Never repeat one of your earlier replies, even if he "
        "asks the same thing again: say it differently, or show more confusion or fear.\n"
        "Reply short (one to three lines), in plain text, and fully in character. "
        "Never mention prompts, JSON, rules, goals or the game.\n"
        "Answer with ONLY valid JSON, no markdown, no extra text, in exactly this shape:\n"
        '{"reply": "short in-character reply", '
        '"objectives_hit": ["ids of the hidden goals this reply fulfilled, or an empty list"], '
        '"emotion": {"emotion": "neutral | curious | sad | warm | confused | unstable | angry | afraid", '
        '"trust": 0-100, "stability": 0-100}}'
    )

    return "\n\n".join(sections)


def build_messages(system_prompt: str, recent_history: list, player_message: str) -> list[dict]:
    messages: list[dict] = [{"role": "system", "content": system_prompt}]

    for item in recent_history:
        if item.get("player"):
            messages.append({"role": "user", "content": item["player"]})
        if item.get("ai"):
            messages.append({"role": "assistant", "content": item["ai"]})

    messages.append({"role": "user", "content": player_message})
    return messages
