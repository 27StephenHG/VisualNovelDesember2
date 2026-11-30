from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class ObjectiveHint(BaseModel):
    id: str
    ai_hint: str = ""


class RecoveredMemory(BaseModel):
    day: Optional[int] = None
    id: str = ""
    label: str = ""


class ChatContext(BaseModel):
    speaker_name: str = ""
    day_title: str = ""
    base_persona: str = ""
    persona_today: str = ""
    global_rules: List[str] = Field(default_factory=list)
    knows: List[str] = Field(default_factory=list)
    must_not_know: List[str] = Field(default_factory=list)
    open_objectives: List[ObjectiveHint] = Field(default_factory=list)
    recovered: List[RecoveredMemory] = Field(default_factory=list)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    session_id: str = "default"
    day: int = 1
    messages_left: Optional[int] = None
    completed_objectives: List[str] = Field(default_factory=list)
    context: ChatContext = Field(default_factory=ChatContext)


class Analysis(BaseModel):
    intent: str
    important: bool


class EmotionState(BaseModel):
    trust: int
    stability: int
    emotion: str


class ChatResponse(BaseModel):
    reply: str
    analysis: Analysis
    emotion: EmotionState
    memory_saved: str
    current_day: int
    objectives_hit: List[str] = Field(default_factory=list)


class StateResponse(BaseModel):
    game_state: dict
    emotion_state: EmotionState
