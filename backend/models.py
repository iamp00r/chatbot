# ============================================================================
# models.py - 데이터베이스 테이블 정의 (SQLAlchemy ORM)
# ============================================================================
# 이 파일은 DB 테이블의 "설계도"입니다.
# Python 클래스 하나 = DB 테이블 하나.
# 클래스의 변수 하나 = 테이블의 컬럼 하나.
# ============================================================================

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base


# ============================================================================
# [테이블 1] Character - 캐릭터 설정 저장
# ============================================================================
# 사용자가 만든 AI 캐릭터의 모든 정보를 담는 테이블입니다.
# 각 필드가 ChatEngine의 system_prompt에 조립되어 LLM에 전달됩니다.
#
# [ML Research] 필드가 세분화되어 있으면:
#   1. 프롬프트 조립 시 구조를 강제할 수 있음 (품질 향상)
#   2. 나중에 "어떤 성격 설정이 좋은 대화를 만드는가" 분석 가능
#   3. 파인튜닝 데이터 생성 시 system 프롬프트를 일관되게 구성 가능
# ============================================================================
class Character(Base):
    __tablename__ = "characters"

    id = Column(Integer, primary_key=True, index=True)

    # --- 기본 정보 ---
    name = Column(String, nullable=False)                # 캐릭터 이름 (필수)

    # --- 캐릭터 세부 설정 (모두 선택사항) ---
    personality = Column(Text, nullable=True)            # 성격: 까칠, 츤데레, 따뜻함 등
    backstory = Column(Text, nullable=True)              # 과거/배경: 출신, 트라우마, 목표
    appearance = Column(Text, nullable=True)             # 외모: 생김새, 복장, 특징
    speech_style = Column(Text, nullable=True)           # 말투: 어투, 습관, 언어 스타일
    user_relationship = Column(Text, nullable=True)       # {user}와의 관계: 연인, 동료, 적 등

    # --- 프롬프트 관련 ---
    system_prompt = Column(Text, nullable=True)          # 자유 형식 추가 지침 (위 필드 외 보충)
    example_dialogue = Column(Text, nullable=True)       # Few-shot 예시 대화 (말투 학습용)

    # --- 메타데이터 ---
    created_at = Column(DateTime, default=datetime.utcnow)

    # --- 관계 (이 캐릭터로 생성된 채팅방들) ---
    sessions = relationship("ChatSession", back_populates="character")


# ============================================================================
# [테이블 2] ChatSession - 채팅방 (대화 세션)
# ============================================================================
# 하나의 캐릭터에 여러 채팅방을 만들 수 있습니다.
# 같은 캐릭터여도 대화 기록은 방마다 독립적으로 유지됩니다.
# ============================================================================
class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id = Column(Integer, primary_key=True, index=True)
    character_id = Column(Integer, ForeignKey("characters.id"), nullable=False)
    session_name = Column(String, default="New Chat")
    created_at = Column(DateTime, default=datetime.utcnow)

    # --- 관계 ---
    character = relationship("Character", back_populates="sessions")
    messages = relationship("Message", back_populates="session",
                           order_by="Message.id")  # 오래된 순 정렬


# ============================================================================
# [테이블 3] Message - 개별 메시지
# ============================================================================
# 모든 대화 메시지가 저장됩니다 (user + assistant 모두).
# [ML Research] feedback_score, model_name, generation_time_ms 필드는
# 나중에 RLHF, 모델 성능 비교, 파인튜닝 데이터 추출에 사용됩니다.
# ============================================================================
class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("chat_sessions.id"), nullable=False)

    role = Column(String, nullable=False)        # "user" 또는 "assistant"
    content = Column(Text, nullable=False)       # 메시지 본문

    # --- ML Research 필드 ---
    feedback_score = Column(Integer, nullable=True)     # 1(좋아요), -1(싫어요), None(미평가)
    model_name = Column(String, nullable=True)          # 어떤 모델이 생성했는지 (gpt-4o-mini 등)
    generation_time_ms = Column(Integer, nullable=True)  # 응답 생성 소요시간 (ms)
    is_edited = Column(Integer, default=0)               # 사용자가 수정했는지 여부

    created_at = Column(DateTime, default=datetime.utcnow)

    # --- 관계 ---
    session = relationship("ChatSession", back_populates="messages")
