# ============================================================================
# main.py - FastAPI 메인 서버 (API 엔드포인트 정의)
# ============================================================================
# 프론트엔드와 백엔드를 연결하는 "교환원" 역할을 합니다.
# 프론트엔드가 HTTP 요청을 보내면, 이 파일의 함수가 실행되어
# DB에서 데이터를 꺼내오거나, AI에게 답변을 요청하거나, 결과를 돌려줍니다.
# ============================================================================

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

import models, schemas
from database import SessionLocal, engine
from chat_engine import ChatEngine

# ============================================================================
# 1. 앱 초기화
# ============================================================================

# DB 테이블 생성 (없으면 새로 만듦)
models.Base.metadata.create_all(bind=engine)

# FastAPI 앱 인스턴스
app = FastAPI(title="Zeta AI Research Platform")

# CORS 설정 (프론트엔드에서 백엔드에 접근할 수 있게 허용)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],       # 모든 출처 허용 (개발용, 배포 시 제한 필요)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ChatEngine 인스턴스 (LLM 추론 담당)
chat_engine = ChatEngine()

# DB 세션 의존성 주입 함수
# FastAPI의 Depends()에 넣으면, 매 요청마다 DB 세션을 자동으로 열고 닫아줍니다.
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ============================================================================
# 2. 캐릭터 정보 → 시스템 프롬프트 조립 함수
# ============================================================================
# [핵심] Character 테이블의 개별 필드들을 하나의 구조화된 프롬프트로 조립합니다.
# 이 함수가 있어야, 사용자가 캐릭터 생성 시 입력한 성격/과거/관계 등이
# 실제 AI 대화에 반영됩니다.
#
# 조립 결과 예시:
# ```
# # 캐릭터: 주태정
# ## 성격
# 냉철하고 카리스마 있는 카지노 사장. 하지만 성민 앞에서는...
# ## 과거/배경
# 마카오 최대 카지노 그룹의 젊은 사장...
# ## 외모
# 검은 정장, 날카로운 눈매, 시가를 자주 피움...
# ## 말투
# 낮고 굵은 목소리, "아가", "녀석" 같은 호칭...
# ## 사용자와의 관계
# 카지노 딜러로 고용한 21살 청년 성민을 보호하고 싶어함...
# ```
# ============================================================================
def build_system_prompt(character: models.Character) -> str:
    """
    Character 모델의 개별 필드들을 하나의 시스템 프롬프트로 조립합니다.
    None인 필드는 자동으로 건너뜁니다.
    """
    sections = []

    # 캐릭터 이름 (항상 포함)
    sections.append(f"# 캐릭터: {character.name}")

    # 각 필드를 섹션으로 추가 (값이 있는 것만)
    field_map = [
        ("personality", "## 성격"),
        ("backstory", "## 과거/배경"),
        ("appearance", "## 외모"),
        ("speech_style", "## 말투"),
        ("user_relationship", "## 사용자와의 관계"),
    ]

    for field_name, section_title in field_map:
        value = getattr(character, field_name, None)
        if value and value.strip():
            sections.append(f"{section_title}\n{value.strip()}")

    # 자유 형식 추가 지침 (있으면)
    if character.system_prompt and character.system_prompt.strip():
        sections.append(f"## 추가 설정\n{character.system_prompt.strip()}")

    return "\n\n".join(sections)


# ============================================================================
# 3. API 엔드포인트 - 캐릭터 관리
# ============================================================================

# --- 캐릭터 목록 조회 ---
@app.get("/characters/", response_model=list[schemas.Character])
def read_characters(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """등록된 캐릭터 전체 목록을 반환합니다."""
    characters = db.query(models.Character).offset(skip).limit(limit).all()
    return characters

# --- 캐릭터 생성 ---
@app.post("/characters/", response_model=schemas.Character)
def create_character(character: schemas.CharacterCreate, db: Session = Depends(get_db)):
    """
    새 캐릭터를 생성합니다.
    프론트엔드의 Create 페이지에서 호출됩니다.
    """
    db_character = models.Character(
        name=character.name,
        personality=character.personality,
        backstory=character.backstory,
        appearance=character.appearance,
        speech_style=character.speech_style,
        user_relationship=character.user_relationship,
        system_prompt=character.system_prompt,
        example_dialogue=character.example_dialogue,
    )
    db.add(db_character)
    db.commit()
    db.refresh(db_character)
    return db_character

# --- 캐릭터 상세 조회 ---
@app.get("/characters/{character_id}", response_model=schemas.Character)
def read_character(character_id: int, db: Session = Depends(get_db)):
    """특정 캐릭터의 상세 정보를 반환합니다."""
    character = db.query(models.Character).filter(models.Character.id == character_id).first()
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")
    return character


# ============================================================================
# 4. API 엔드포인트 - 채팅방 관리
# ============================================================================

# --- 채팅방 생성 ---
@app.post("/chats/", response_model=schemas.ChatSession)
def create_chat_session(session: schemas.ChatSessionCreate, db: Session = Depends(get_db)):
    """특정 캐릭터와의 새 대화방을 생성합니다."""
    # 캐릭터 존재 확인
    character = db.query(models.Character).filter(models.Character.id == session.character_id).first()
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")

    db_session = models.ChatSession(
        character_id=session.character_id,
        session_name=session.session_name,
    )
    db.add(db_session)
    db.commit()
    db.refresh(db_session)
    return db_session

# --- 채팅방 목록 조회 ---
@app.get("/chats/", response_model=list[schemas.ChatSession])
def read_chat_sessions(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """전체 채팅방 목록을 반환합니다."""
    sessions = db.query(models.ChatSession).offset(skip).limit(limit).all()
    return sessions

# --- 채팅방 상세 조회 (메시지 포함) ---
@app.get("/chats/{session_id}", response_model=schemas.ChatSession)
def read_chat_session(session_id: int, db: Session = Depends(get_db)):
    """
    특정 채팅방의 정보와 메시지 목록을 반환합니다.
    Chat.jsx가 방에 입장할 때 이 API를 호출하여 이전 대화를 불러옵니다.
    """
    session = db.query(models.ChatSession).filter(models.ChatSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")
    return session


# ============================================================================
# 5. API 엔드포인트 - 메시지 (대화의 핵심)
# ============================================================================

# --- 메시지 전송 (사용자 → AI 응답 생성) ---
@app.post("/chats/{session_id}/messages", response_model=schemas.Message)
def create_message(session_id: int, message: schemas.MessageCreate, db: Session = Depends(get_db)):
    """
    사용자 메시지를 저장하고, AI 캐릭터의 응답을 생성하여 돌려줍니다.

    흐름:
    1. 사용자 메시지 DB 저장
    2. 캐릭터 정보로 시스템 프롬프트 조립 (build_system_prompt)
    3. ChatEngine에 프롬프트 + 대화 기록 전달
    4. AI 응답 DB 저장 및 반환
    """
    # 세션 확인
    session = db.query(models.ChatSession).filter(models.ChatSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")

    # 1. 사용자 메시지 저장
    user_msg = models.Message(
        session_id=session_id,
        role="user",
        content=message.content
    )
    db.add(user_msg)
    db.commit()  # ID 생성을 위해 커밋

    # 2. 시스템 프롬프트 조립
    # [핵심] 캐릭터의 개별 필드(성격, 과거, 관계 등)를 구조화된 프롬프트로 변환
    system_prompt = build_system_prompt(session.character)
    example_dialogue = session.character.example_dialogue  # Few-shot 예시

    # 3. 대화 기록 가져오기
    history = session.messages

    # 4. AI 응답 생성
    ai_response_content = chat_engine.generate_response(
        system_prompt=system_prompt,
        history=history,
        user_input=message.content,
        example_dialogue=example_dialogue,
    )

    # 5. AI 메시지 저장
    ai_msg = models.Message(
        session_id=session_id,
        role="assistant",
        content=ai_response_content,
        model_name=chat_engine.model_name,  # 어떤 모델이 생성했는지 기록
    )
    db.add(ai_msg)
    db.commit()
    db.refresh(ai_msg)

    return ai_msg


# ============================================================================
# 6. API 엔드포인트 - 피드백 (RLHF 데이터 수집)
# ============================================================================
# [ML Research] 사용자의 좋아요/싫어요 데이터를 수집합니다.
# 이 데이터는 나중에 모델 파인튜닝(RLHF)에 직접 활용됩니다.
# ============================================================================

@app.post("/messages/{message_id}/feedback")
def update_feedback(message_id: int, feedback: schemas.MessageFeedback, db: Session = Depends(get_db)):
    """
    특정 AI 메시지에 대한 피드백(좋아요/싫어요)을 저장합니다.
    1: 좋아요, -1: 싫어요, 0: 취소
    """
    msg = db.query(models.Message).filter(models.Message.id == message_id).first()
    if not msg:
        raise HTTPException(status_code=404, detail="Message not found")

    msg.feedback_score = feedback.feedback_score
    db.commit()

    return {"status": "success", "message_id": message_id, "score": feedback.feedback_score}
