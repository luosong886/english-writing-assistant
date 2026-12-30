"""单独执行种子脚本：python -m app.seed"""
from app.database import Base, SessionLocal, engine
from app.services.seed import run_seed


def main() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        run_seed(db)


if __name__ == "__main__":
    main()
