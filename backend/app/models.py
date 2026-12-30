"""SQLAlchemy 模型（见 docs/需求分析.md 第 5 章）。"""
from datetime import datetime, timezone

from sqlalchemy import Float, ForeignKey, Integer, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    email: Mapped[str | None] = mapped_column(Text, unique=True, nullable=True)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    display_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    role: Mapped[str] = mapped_column(Text, nullable=False, default="student", server_default="student")
    created_at: Mapped[str] = mapped_column(Text, nullable=False, default=utc_now_iso)


class Topic(Base):
    __tablename__ = "topics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    level: Mapped[str] = mapped_column(Text, nullable=False)  # CET4 / CET6 / 考研 / IELTS
    category: Mapped[str | None] = mapped_column(Text, nullable=True)
    min_words: Mapped[int] = mapped_column(Integer, nullable=False, default=80, server_default="80")
    max_words: Mapped[int] = mapped_column(Integer, nullable=False, default=200, server_default="200")
    is_active: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    created_at: Mapped[str] = mapped_column(Text, nullable=False, default=utc_now_iso)
    updated_at: Mapped[str] = mapped_column(Text, nullable=False, default=utc_now_iso)


class Setting(Base):
    __tablename__ = "settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    key: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    value: Mapped[str] = mapped_column(Text, nullable=False)
    updated_by: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    updated_at: Mapped[str] = mapped_column(Text, nullable=False, default=utc_now_iso)


class Essay(Base):
    """作文：同一用户对同一题目的每次提交为一稿，稿次递增、历史全保留。"""

    __tablename__ = "essays"
    __table_args__ = (UniqueConstraint("user_id", "topic_id", "attempt_no"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    topic_id: Mapped[int] = mapped_column(Integer, ForeignKey("topics.id"), nullable=False)
    attempt_no: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    content: Mapped[str] = mapped_column(Text, nullable=False)
    word_count: Mapped[int] = mapped_column(Integer, nullable=False)
    # draft / submitted / correcting / corrected / failed
    status: Mapped[str] = mapped_column(Text, nullable=False, default="draft")
    submitted_at: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, default=utc_now_iso)
    updated_at: Mapped[str] = mapped_column(Text, nullable=False, default=utc_now_iso)

    topic: Mapped["Topic"] = relationship("Topic")
    correction: Mapped["Correction | None"] = relationship(
        "Correction", back_populates="essay", uselist=False, cascade="all, delete-orphan"
    )


class Correction(Base):
    """批改结果：一稿一条成功批改。"""

    __tablename__ = "corrections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    essay_id: Mapped[int] = mapped_column(Integer, ForeignKey("essays.id"), unique=True, nullable=False)
    model: Mapped[str] = mapped_column(Text, nullable=False)
    total_score: Mapped[float] = mapped_column(Float, nullable=False)
    max_score: Mapped[int] = mapped_column(Integer, nullable=False, default=100, server_default="100")
    band: Mapped[str | None] = mapped_column(Text, nullable=True)
    overall_comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    revised_essay: Mapped[str | None] = mapped_column(Text, nullable=True)
    strengths: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON 数组字符串
    weaknesses: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON 数组字符串
    raw_response: Mapped[str | None] = mapped_column(Text, nullable=True)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, default=utc_now_iso)

    essay: Mapped["Essay"] = relationship("Essay", back_populates="correction")
    dimensions: Mapped[list["CorrectionDimension"]] = relationship(
        "CorrectionDimension",
        back_populates="correction",
        order_by="CorrectionDimension.sort_order",
        cascade="all, delete-orphan",
    )
    errors: Mapped[list["CorrectionError"]] = relationship(
        "CorrectionError", back_populates="correction", cascade="all, delete-orphan"
    )


class CorrectionDimension(Base):
    """维度得分：每条批改固定 5 行。"""

    __tablename__ = "correction_dimensions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    correction_id: Mapped[int] = mapped_column(Integer, ForeignKey("corrections.id"), nullable=False)
    dimension_key: Mapped[str] = mapped_column(Text, nullable=False)
    dimension_name: Mapped[str] = mapped_column(Text, nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    max_score: Mapped[int] = mapped_column(Integer, nullable=False)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False)

    correction: Mapped["Correction"] = relationship("Correction", back_populates="dimensions")


class CorrectionError(Base):
    """逐句错误（句级）。"""

    __tablename__ = "correction_errors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    correction_id: Mapped[int] = mapped_column(Integer, ForeignKey("corrections.id"), nullable=False)
    sentence_index: Mapped[int] = mapped_column(Integer, nullable=False)
    original: Mapped[str] = mapped_column(Text, nullable=False)
    error_type: Mapped[str] = mapped_column(Text, nullable=False)
    excerpt: Mapped[str | None] = mapped_column(Text, nullable=True)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    suggestion: Mapped[str | None] = mapped_column(Text, nullable=True)
    revised_sentence: Mapped[str | None] = mapped_column(Text, nullable=True)

    correction: Mapped["Correction"] = relationship("Correction", back_populates="errors")
