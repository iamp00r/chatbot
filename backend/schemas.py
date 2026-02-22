# ============================================================================
# schemas.py - API 요청/응답 데이터 형식 정의 (Pydantic)
# ============================================================================
# Pydantic 스키마는 "우편 봉투"와 같습니다.
# - 클라이언트가 보내는 데이터의 형식을 검증 (Create 스키마)
# - 서버가 돌려주는 데이터의 형식을 정의 (Response 스키마)
# models.py가 "DB 테이블 설계도"라면, schemas.py는 "API 통신 규격서"입니다.
# ============================================================================

from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


# ============================================================================
# Character (캐릭터) 스키마
# ============================================================================

# --- 생성 요청용 (클라이언트 → 서버) ---
class CharacterCreate(BaseModel):
    name: str                                  # 캐릭터 이름 (필수)
    personality: Optional[str] = None          # 성격
    backstory: Optional[str] = None            # 과거/배경
    appearance: Optional[str] = None           # 외모
    speech_style: Optional[str] = None         # 말투
    user_relationship: Optional[str] = None     # {user}와의 관계
    system_prompt: Optional[str] = None        # 추가 자유 지침
    example_dialogue: Optional[str] = None     # Few-shot 예시 대화

# --- 응답용 (서버 → 클라이언트) ---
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
    created_at: datetime

    class Config:
        from_attributes = True  # SQLAlchemy 모델 → Pydantic 자동 변환 허용


# ============================================================================
# ChatSession (채팅방) 스키마
# ============================================================================

class ChatSessionCreate(BaseModel):
    character_id: int
    session_name: Optional[str] = "New Chat"

class ChatSession(BaseModel):
    id: int
    character_id: int
    session_name: Optional[str]
    created_at: datetime
    messages: List["Message"] = []  # 방에 속한 메시지 목록

    class Config:
        from_attributes = True


# ============================================================================
# Message (메시지) 스키마
# ============================================================================

class MessageCreate(BaseModel):
    content: str  # 사용자가 보내는 메시지 본문

class Message(BaseModel):
    id: int
    session_id: int
    role: str                                  # "user" 또는 "assistant"
    content: str
    feedback_score: Optional[int] = None       # 좋아요/싫어요
    model_name: Optional[str] = None           # 생성에 사용된 모델명
    created_at: datetime

    class Config:
        from_attributes = True


# ============================================================================
# MessageFeedback (피드백) 스키마
# ============================================================================
# [ML Research] RLHF 데이터 수집용.
# 사용자가 AI 답변에 좋아요(1) 또는 싫어요(-1)를 누를 때 사용됩니다.
# ============================================================================
class MessageFeedback(BaseModel):
    feedback_score: int  # 1: 좋아요, -1: 싫어요, 0: 취소
