# ============================================================================
# main.py - FastAPI 메인 서버 v2 (3-Tier 메모리 + UserPersona + Async)
# ============================================================================

from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

import models, schemas
from database import SessionLocal, engine
from chat_engine import ChatEngine, SUMMARY_CHUNK_TURNS

# ============================================================================
# 1. 앱 초기화
# ============================================================================

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Zeta AI Research Platform v2")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

chat_engine = ChatEngine()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ============================================================================
# 2. 시스템 프롬프트 조립 함수 (assistant + user persona)
# ============================================================================

def build_system_prompt(
    character: models.Character,
    user_persona: models.UserPersona = None,
) -> str:
    """
    1) assistant 캐릭터 설정
    2) user 페르소나 설정 (있으면 추가)
    을 하나의 시스템 프롬프트로 조립.
    """
    sections = []

    # --- Assistant 캐릭터 ---
    sections.append(f"# 당신 (캐릭터): {character.name}")
    field_map = [
        ("personality",      "## 성격"),
        ("backstory",        "## 과거/배경"),
        ("appearance",       "## 외모"),
        ("speech_style",     "## 말투"),
        ("user_relationship","## 상대방과의 관계"),
    ]
    for field_name, title in field_map:
        value = getattr(character, field_name, None)
        if value and value.strip():
            sections.append(f"{title}\n{value.strip()}")
    if character.system_prompt and character.system_prompt.strip():
        sections.append(f"## 추가 설정\n{character.system_prompt.strip()}")

    # --- User 페르소나 (있을 때만) ---
    if user_persona:
        sections.append(f"# 상대방 (당신이 대화하는 사람): {user_persona.name}")
        user_field_map = [
            ("personality",  "## 상대방 성격"),
            ("backstory",    "## 상대방 배경/과거"),
            ("appearance",   "## 상대방 외모"),
            ("speech_style", "## 상대방 말투"),
        ]
        for field_name, title in user_field_map:
            value = getattr(user_persona, field_name, None)
            if value and value.strip():
                sections.append(f"{title}\n{value.strip()}")

    return "\n\n".join(sections)


# ============================================================================
# 3. 백그라운드: 비동기 요약 트리거
# ============================================================================

async def maybe_summarize(session_id: int):
    """
    응답 반환 후 백그라운드에서 실행.
    미요약 메시지 토큰이 임계값 초과 시, 가장 오래된 10턴을 요약 → DB 저장.
    """
    db = SessionLocal()
    try:
        # 마지막 요약이 커버한 message_id 찾기
        last_summary = (
            db.query(models.ConversationSummary)
            .filter_by(session_id=session_id)
            .order_by(models.ConversationSummary.to_message_id.desc())
            .first()
        )
        last_covered_id = last_summary.to_message_id if last_summary else 0

        # 아직 요약되지 않은 메시지
        unsummarized = (
            db.query(models.Message)
            .filter(
                models.Message.session_id == session_id,
                models.Message.id > last_covered_id,
            )
            .order_by(models.Message.id)
            .all()
        )

        if not chat_engine.needs_summarization(unsummarized):
            return

        # 가장 오래된 SUMMARY_CHUNK_TURNS*2 개 메시지를 요약 대상으로
        chunk = unsummarized[: SUMMARY_CHUNK_TURNS * 2]

        # 세션 → 캐릭터/페르소나 이름 조회
        session = db.query(models.ChatSession).filter_by(id=session_id).first()
        assistant_name = session.character.name if session and session.character else "캐릭터"
        user_name = session.user_persona.name if session and session.user_persona else "사용자"

        # 대화 텍스트 조립
        conv_text = "\n".join(
            f"{'상대방' if m.role == 'user' else assistant_name}: {m.content}"
            for m in chunk
        )

        # LLM 요약 호출
        summary_text = await chat_engine.summarize(conv_text, assistant_name, user_name)
        if not summary_text:
            return

        # DB 저장
        db_summary = models.ConversationSummary(
            session_id=session_id,
            summary_text=summary_text,
            from_message_id=chunk[0].id,
            to_message_id=chunk[-1].id,
            turn_count=len(chunk) // 2,
        )
        db.add(db_summary)
        db.commit()
        print(f"[Summarizer] Session {session_id}: summarized {len(chunk)} msgs → turn {db_summary.turn_count}")

    except Exception as e:
        print(f"[Summarizer] Error: {e}")
    finally:
        db.close()


# ============================================================================
# 4. UserPersona CRUD 엔드포인트 [NEW]
# ============================================================================

@app.get("/personas/", response_model=list[schemas.UserPersona])
def read_personas(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """등록된 유저 페르소나 목록 반환"""
    return db.query(models.UserPersona).offset(skip).limit(limit).all()


@app.post("/personas/", response_model=schemas.UserPersona)
def create_persona(persona: schemas.UserPersonaCreate, db: Session = Depends(get_db)):
    """새 유저 페르소나 생성"""
    db_persona = models.UserPersona(
        name=persona.name,
        personality=persona.personality,
        backstory=persona.backstory,
        appearance=persona.appearance,
        speech_style=persona.speech_style,
    )
    db.add(db_persona)
    db.commit()
    db.refresh(db_persona)
    return db_persona


@app.get("/personas/{persona_id}", response_model=schemas.UserPersona)
def read_persona(persona_id: int, db: Session = Depends(get_db)):
    persona = db.query(models.UserPersona).filter(models.UserPersona.id == persona_id).first()
    if not persona:
        raise HTTPException(status_code=404, detail="Persona not found")
    return persona


@app.delete("/personas/{persona_id}")
def delete_persona(persona_id: int, db: Session = Depends(get_db)):
    persona = db.query(models.UserPersona).filter(models.UserPersona.id == persona_id).first()
    if not persona:
        raise HTTPException(status_code=404, detail="Persona not found")
    db.delete(persona)
    db.commit()
    return {"status": "deleted", "persona_id": persona_id}


# ============================================================================
# 5. Character CRUD 엔드포인트
# ============================================================================

@app.get("/characters/", response_model=list[schemas.Character])
def read_characters(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return db.query(models.Character).offset(skip).limit(limit).all()


@app.post("/characters/", response_model=schemas.Character)
def create_character(character: schemas.CharacterCreate, db: Session = Depends(get_db)):
    db_character = models.Character(
        name=character.name,
        personality=character.personality,
        backstory=character.backstory,
        appearance=character.appearance,
        speech_style=character.speech_style,
        user_relationship=character.user_relationship,
        system_prompt=character.system_prompt,
        example_dialogue=character.example_dialogue,
        opening_message=character.opening_message,   # [NEW]
    )
    db.add(db_character)
    db.commit()
    db.refresh(db_character)
    return db_character


@app.get("/characters/{character_id}", response_model=schemas.Character)
def read_character(character_id: int, db: Session = Depends(get_db)):
    character = db.query(models.Character).filter(models.Character.id == character_id).first()
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")
    return character


# ============================================================================
# 6. ChatSession 엔드포인트
# ============================================================================

@app.post("/chats/", response_model=schemas.ChatSession)
def create_chat_session(session: schemas.ChatSessionCreate, db: Session = Depends(get_db)):
    character = db.query(models.Character).filter(models.Character.id == session.character_id).first()
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")

    # 유저 페르소나 존재 확인 (선택사항)
    if session.user_persona_id:
        persona = db.query(models.UserPersona).filter(models.UserPersona.id == session.user_persona_id).first()
        if not persona:
            raise HTTPException(status_code=404, detail="UserPersona not found")

    db_session = models.ChatSession(
        character_id=session.character_id,
        session_name=session.session_name,
        user_persona_id=session.user_persona_id,
    )
    db.add(db_session)
    db.commit()
    db.refresh(db_session)

    # [NEW] 오프닝 메시지: 캐릭터에 설정된 경우, 첫 메시지로 자동 삽입
    # 채팅방이 생성되자마자 캐릭터가 먼저 말을 겁니다.
    if character.opening_message and character.opening_message.strip():
        opening_msg = models.Message(
            session_id=db_session.id,
            role="assistant",
            content=character.opening_message.strip(),
            model_name="static",   # LLM 생성이 아닌 정적 메시지임을 표시
        )
        db.add(opening_msg)
        db.commit()
        db.refresh(db_session)   # messages 관계 갱신

    return db_session


@app.get("/chats/", response_model=list[schemas.ChatSession])
def read_chat_sessions(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return db.query(models.ChatSession).offset(skip).limit(limit).all()


@app.get("/chats/{session_id}", response_model=schemas.ChatSession)
def read_chat_session(session_id: int, db: Session = Depends(get_db)):
    session = db.query(models.ChatSession).filter(models.ChatSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")
    return session


# ============================================================================
# 7. 메시지 전송 (핵심 엔드포인트) - 3-Tier 컨텍스트 조립
# ============================================================================

@app.post("/chats/{session_id}/messages", response_model=schemas.Message)
async def create_message(
    session_id: int,
    message: schemas.MessageCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """
    사용자 메시지 저장 → 3-Tier 컨텍스트 조립 → AI 응답 생성 → 저장 → 반환.
    응답 반환 후 백그라운드에서 요약 트리거 실행.

    컨텍스트 조립:
        Tier 2 (과거 요약) → Tier 1 (워킹 메모리) → 현재 입력
    """
    session = db.query(models.ChatSession).filter(models.ChatSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")

    # 1. 사용자 메시지 저장
    user_msg = models.Message(session_id=session_id, role="user", content=message.content)
    db.add(user_msg)
    db.commit()

    # 2. 시스템 프롬프트 조립 (assistant + user persona)
    system_prompt = build_system_prompt(session.character, session.user_persona)

    # 3. 이름 추출 (플레이스홀더 치환용)
    assistant_name = session.character.name
    user_name = session.user_persona.name if session.user_persona else "사용자"

    # 4. Tier 2: 과거 에피소드 요약 수집
    past_summaries_objs = (
        db.query(models.ConversationSummary)
        .filter_by(session_id=session_id)
        .order_by(models.ConversationSummary.id)
        .all()
    )
    past_summaries = [s.summary_text for s in past_summaries_objs]

    # 5. Tier 1: 워킹 메모리 소스 (전체 메시지 전달 → engine 내부에서 토큰 기반 트런케이션)
    history = session.messages

    # 6. AI 응답 생성 (비동기)
    ai_content, elapsed_ms = await chat_engine.generate_response(
        system_prompt=system_prompt,
        history=history,
        user_input=message.content,
        past_summaries=past_summaries if past_summaries else None,
        example_dialogue=session.character.example_dialogue,
        assistant_name=assistant_name,
        user_name=user_name,
    )

    # 7. AI 메시지 저장 (generation_time_ms 포함)
    ai_msg = models.Message(
        session_id=session_id,
        role="assistant",
        content=ai_content,
        model_name=chat_engine.model_name,
        generation_time_ms=elapsed_ms,
    )
    db.add(ai_msg)
    db.commit()
    db.refresh(ai_msg)

    # 8. 백그라운드: 요약 트리거 (응답 반환 후 실행)
    background_tasks.add_task(maybe_summarize, session_id)

    return ai_msg


# ============================================================================
# 8. 피드백 엔드포인트 (RLHF 데이터 수집)
# ============================================================================

@app.post("/messages/{message_id}/feedback")
def update_feedback(message_id: int, feedback: schemas.MessageFeedback, db: Session = Depends(get_db)):
    """AI 메시지에 좋아요(1) / 싫어요(-1) / 취소(0) 기록"""
    msg = db.query(models.Message).filter(models.Message.id == message_id).first()
    if not msg:
        raise HTTPException(status_code=404, detail="Message not found")
    msg.feedback_score = feedback.feedback_score
    db.commit()
    return {"status": "success", "message_id": message_id, "score": feedback.feedback_score}
