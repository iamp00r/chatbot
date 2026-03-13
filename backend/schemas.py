# ============================================================================
# schemas.py - API 요청/응답 데이터 형식 정의 (Pydantic)
# ============================================================================

from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


# ============================================================================
# Character (assistant 캐릭터) 스키마
# ============================================================================

class CharacterCreate(BaseModel):
    name: str
    personality: Optional[str] = None
    backstory: Optional[str] = None
    appearance: Optional[str] = None
    speech_style: Optional[str] = None
    user_relationship: Optional[str] = None
    system_prompt: Optional[str] = None
    example_dialogue: Optional[str] = None
    opening_message: Optional[str] = None   # 대화 첫 시작 시 캐릭터가 먼저 보내는 메시지 [NEW]

class Character(BaseModel):
    id: int
    name: str
    personality: Optional[str] = None
    backstory: Optional[str] = None
    appearance: Optional[str] = None
    speech_style: Optional[str] = None
    user_relationship: Optional[str] = None
    system_prompt: Optional[str] = None
    example_dialogue: Optional[str] = None
    opening_message: Optional[str] = None   # [NEW]
    created_at: datetime

    class Config:
        from_attributes = True


# ============================================================================
# UserPersona (유저 캐릭터) 스키마 [NEW]
# ============================================================================

class UserPersonaCreate(BaseModel):
    name: str
    personality: Optional[str] = None
    backstory: Optional[str] = None
    appearance: Optional[str] = None
    speech_style: Optional[str] = None

class UserPersona(BaseModel):
    id: int
    name: str
    personality: Optional[str] = None
    backstory: Optional[str] = None
    appearance: Optional[str] = None
    speech_style: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ============================================================================
# ChatSession (채팅방) 스키마
# ============================================================================

class ChatSessionCreate(BaseModel):
    character_id: int
    session_name: Optional[str] = "New Chat"
    user_persona_id: Optional[int] = None   # [NEW] 유저 페르소나 (선택)

class ChatSession(BaseModel):
    id: int
    character_id: int
    session_name: Optional[str]
    user_persona_id: Optional[int] = None   # [NEW]
    created_at: datetime
    messages: List["Message"] = []

    class Config:
        from_attributes = True


# ============================================================================
# Message (메시지) 스키마
# ============================================================================

class MessageCreate(BaseModel):
    content: str

class Message(BaseModel):
    id: int
    session_id: int
    role: str
    content: str
    feedback_score: Optional[int] = None
    model_name: Optional[str] = None
    generation_time_ms: Optional[int] = None   # [NEW] 응답 생성 소요시간
    created_at: datetime

    class Config:
        from_attributes = True


# ============================================================================
# MessageFeedback (피드백) 스키마 - RLHF 데이터 수집용
# ============================================================================

class MessageFeedback(BaseModel):
    feedback_score: int   # 1: 좋아요, -1: 싫어요, 0: 취소


# ============================================================================
# ConversationSummary (대화 요약) 스키마 [NEW]
# ============================================================================

class ConversationSummary(BaseModel):
    id: int
    session_id: int
    summary_text: str
    from_message_id: int
    to_message_id: int
    turn_count: int
    created_at: datetime

    class Config:
        from_attributes = True
