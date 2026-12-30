"""批改编排：读取默认模型、调用 LLM、持久化批改结果。"""
import json
import logging
import time

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import (
    Correction,
    CorrectionDimension,
    CorrectionError,
    Essay,
    Setting,
    Topic,
    utc_now_iso,
)
from app.schemas import (
    CorrectionOut,
    DimensionOut,
    SentenceErrorOut,
)
from app.services import llm

logger = logging.getLogger(__name__)


def get_default_model(db: Session) -> str:
    row = db.query(Setting).filter(Setting.key == "default_model").first()
    return row.value if row else "deepseek-flash"


async def grade_and_save(db: Session, essay: Essay, topic: Topic) -> Correction:
    """对一稿执行批改并入库。成功返回 Correction；失败置 failed 并抛出 GradingError。"""
    model = get_default_model(db)
    now = utc_now_iso()
    essay.status = "correcting"
    if not essay.submitted_at:
        essay.submitted_at = now
    essay.updated_at = now
    db.commit()

    started = time.perf_counter()
    try:
        result = await llm.grade(topic, essay.content, model)
    except llm.GradingError:
        essay.status = "failed"
        essay.updated_at = utc_now_iso()
        db.commit()
        raise
    except Exception as exc:  # 兜底：任何意外异常都把稿件置为 failed，避免永久停在 correcting
        logger.exception("批改过程出现未预期异常: %s", exc)
        db.rollback()
        essay = db.get(Essay, essay.id)
        if essay is not None:
            essay.status = "failed"
            essay.updated_at = utc_now_iso()
            db.commit()
        raise llm.GradingError("批改过程出现异常，请重试") from exc
    duration_ms = int((time.perf_counter() - started) * 1000)

    correction = Correction(
        essay_id=essay.id,
        model=model,
        total_score=result.total_score,
        max_score=100,
        band=result.band,
        overall_comment=result.overall_comment,
        revised_essay=result.revised_essay,
        strengths=json.dumps(result.strengths, ensure_ascii=False),
        weaknesses=json.dumps(result.weaknesses, ensure_ascii=False),
        raw_response=result.raw_response,
        duration_ms=duration_ms,
        created_at=utc_now_iso(),
    )
    db.add(correction)
    db.flush()
    for order, dim in enumerate(result.dimensions, start=1):
        db.add(
            CorrectionDimension(
                correction_id=correction.id,
                dimension_key=dim["key"],
                dimension_name=dim["name"],
                score=dim["score"],
                max_score=dim["max_score"],
                comment=dim["comment"],
                sort_order=order,
            )
        )
    for err in result.sentence_errors:
        db.add(CorrectionError(correction_id=correction.id, **err))

    essay.status = "corrected"
    essay.updated_at = utc_now_iso()
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        logger.warning("批改结果写入冲突（可能并发重复提交）: %s", exc)
        current = db.get(Essay, essay.id)
        if current is not None and current.status == "correcting":
            current.status = "failed"
            current.updated_at = utc_now_iso()
            db.commit()
        raise llm.GradingError("该稿正在批改中或已批改，请刷新查看") from exc
    db.refresh(correction)
    return correction


def correction_to_out(correction: Correction, essay: Essay) -> CorrectionOut:
    try:
        strengths = json.loads(correction.strengths) if correction.strengths else []
    except ValueError:
        strengths = []
    try:
        weaknesses = json.loads(correction.weaknesses) if correction.weaknesses else []
    except ValueError:
        weaknesses = []
    return CorrectionOut(
        id=correction.id,
        essay_id=essay.id,
        model=correction.model,
        total_score=correction.total_score,
        max_score=correction.max_score or 100,
        band=correction.band,
        dimensions=[
            DimensionOut(
                key=d.dimension_key,
                name=d.dimension_name,
                score=d.score,
                max_score=d.max_score,
                comment=d.comment,
            )
            for d in correction.dimensions
        ],
        overall_comment=correction.overall_comment,
        strengths=strengths,
        weaknesses=weaknesses,
        sentence_errors=[
            SentenceErrorOut(
                sentence_index=e.sentence_index,
                original=e.original,
                error_type=e.error_type,
                excerpt=e.excerpt,
                explanation=e.explanation,
                suggestion=e.suggestion,
                revised_sentence=e.revised_sentence,
            )
            for e in correction.errors
        ],
        revised_essay=correction.revised_essay,
        word_count=essay.word_count,
        duration_ms=correction.duration_ms,
        created_at=correction.created_at,
    )
