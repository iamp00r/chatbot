# 어떤 db 쓸지, 연결 엔진 생성, 세션 생성, 기존 클래스 준비

# 데이터베이스랑 python 코드를 연결해주는 파일
from sqlalchemy import create_engine
# 데이터베이스 테이블 클래스들이 상속받을 부모 클래스 생성
from sqlalchemy.ext.declarative import declarative_base
# 데이터베이스 세션 생성
from sqlalchemy.orm import sessionmaker

# 1. 데이터베이스 주소 (로컬 파일로 저장됨)
# 어떤 데이터베이스를 어디서 사용할지 지정
# 현재 실행 중인 디렉토리에 zeta_app.db 라는 파일 이름으로 데이터를 저장
SQLALCHEMY_DATABASE_URL = "sqlite:///./zeta_app.db"

# 2. 엔진 생성 (SQLite는 스레드 통신을 위해 check_same_thread=False 필요)
# 설정한 URL을 바탕으로 DB 연결 엔진을 생성으로, SQLite 전용 옵션
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)

# 3. 데이터베이스 세션 생성기
# 데이터베이스에 접속해 쿼리를 날릴 수 있는 세션 생성 도구
# autocommit=False: 우리가 직접 명령을 내릴 때까지 저장하지 않음 (db.commit을 호출해야 DB에 반영)
# autoflush=False: 우리가 직접 명령을 내릴 때까지 저장하지 않음
# bind=engine: 세션 도구가 위에서 만든 엔진을 통해 DB와 연결되도록 묶음
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 4. 모델들의 기본 조상 클래스
Base = declarative_base()