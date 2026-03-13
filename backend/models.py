# ============================================================================
# models.py - 데이터베이스 테이블 정의 (SQLAlchemy ORM)
# ============================================================================

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base


# ============================================================================
# [테이블 1] Character - AI 캐릭터 (assistant) 설정
# ============================================================================
class Character(Base):
    __tablename__ = "characters"

    id = Column(Integer, primary_key=True, index=True)

    # --- 기본 정보 ---
    name = Column(String, nullable=False)

    # --- 캐릭터 세부 설정 ---
    personality      = Column(Text, nullable=True)
    backstory        = Column(Text, nullable=True)
    appearance       = Column(Text, nullable=True)
    speech_style     = Column(Text, nullable=True)
    user_relationship = Column(Text, nullable=True)   # assistant 시점에서 본 user와의 관계

    # --- 프롬프트 관련 ---
    system_prompt    = Column(Text, nullable=True)    # 자유 형식 추가 지침
    example_dialogue = Column(Text, nullable=True)    # Few-shot 예시 대화
    opening_message  = Column(Text, nullable=True)    # [NEW] 대화 첫 시작 시 캐릭터가 먼저 보내는 메시지

    # --- 메타데이터 ---
    created_at = Column(DateTime, default=datetime.utcnow)

    sessions = relationship("ChatSession", back_populates="character")


# ============================================================================
# [테이블 2] UserPersona - 유저 캐릭터 설정 [NEW]
# ============================================================================
# 롤플레이에서 {user} 쪽 캐릭터를 정의합니다.
# assistant의 Character와 대칭 구조로 설계되어 있습니다.
# 한 페르소나를 여러 세션에서 재사용할 수 있습니다.
# ============================================================================
class UserPersona(Base):
    __tablename__ = "user_personas"

    id = Column(Integer, primary_key=True, index=True)

    name         = Column(String, nullable=False)    # 유저 캐릭터 이름
    personality  = Column(Text, nullable=True)       # 성격
    backstory    = Column(Text, nullable=True)       # 배경/과거
    appearance   = Column(Text, nullable=True)       # 외모
    speech_style = Column(Text, nullable=True)       # 말투

    created_at = Column(DateTime, default=datetime.utcnow)

    sessions = relationship("ChatSession", back_populates="user_persona")


# ============================================================================
# [테이블 3] ChatSession - 채팅방 (대화 세션)
# ============================================================================
class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id           = Column(Integer, primary_key=True, index=True)
    character_id = Column(Integer, ForeignKey("characters.id"), nullable=False)
    session_name = Column(String, default="New Chat")
    created_at   = Column(DateTime, default=datetime.utcnow)

    # [NEW] 유저 페르소나 (선택사항 - 없어도 세션 시작 가능)
    user_persona_id = Column(Integer, ForeignKey("user_personas.id"), nullable=True)

    # --- 관계 ---
    character    = relationship("Character", back_populates="sessions")
    user_persona = relationship("UserPersona", back_populates="sessions")  # [NEW]
    messages     = relationship("Message", back_populates="session", order_by="Message.id")
    summaries    = relationship("ConversationSummary", back_populates="session", order_by="ConversationSummary.id")  # [NEW]


# ============================================================================
# [테이블 4] Message - 개별 메시지
# ============================================================================
class Message(Base):
    __tablename__ = "messages"

    id         = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("chat_sessions.id"), nullable=False)

    role    = Column(String, nullable=False)   # "user" 또는 "assistant"
    content = Column(Text, nullable=False)

    # --- ML Research 필드 ---
    feedback_score     = Column(Integer, nullable=True)   # 1(좋아요), -1(싫어요)
    model_name         = Column(String, nullable=True)    # 생성에 사용된 모델
    generation_time_ms = Column(Integer, nullable=True)   # 응답 생성 소요시간 (ms)
    is_edited          = Column(Integer, default=0)

    created_at = Column(DateTime, default=datetime.utcnow)

    session = relationship("ChatSession", back_populates="messages")


# ============================================================================
# [테이블 5] ConversationSummary - 과거 대화 압축 요약 [NEW]
# ============================================================================
# 3-Tier 메모리 아키텍처의 Tier 2 (Episode Memory).
# 워킹 메모리 토큰이 임계값을 초과하면, 오래된 대화를 LLM이 요약해서 저장.
# 이 요약들이 System Prompt에 삽입되어 AI가 과거 맥락을 '기억'하게 됩니다.
# ============================================================================
class ConversationSummary(Base):
    __tablename__ = "conversation_summaries"

    id              = Column(Integer, primary_key=True, index=True)
    session_id      = Column(Integer, ForeignKey("chat_sessions.id"), nullable=False)

    summary_text    = Column(Text, nullable=False)    # LLM이 생성한 요약 텍스트
    from_message_id = Column(Integer, nullable=False) # 요약 범위 시작 메시지 ID
    to_message_id   = Column(Integer, nullable=False) # 요약 범위 끝 메시지 ID
    turn_count      = Column(Integer, nullable=False) # 요약된 대화 턴 수

    created_at = Column(DateTime, default=datetime.utcnow)

    session = relationship("ChatSession", back_populates="summaries")
