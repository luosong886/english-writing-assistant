"""学习看板接口：仅统计当前登录用户自己的数据（见 docs/需求分析.md 6.6）。"""
from collections import defaultdict

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Correction, CorrectionDimension, CorrectionError, Essay, Topic, User
from app.schemas import (
    DIMENSION_SPECS,
    DashboardSummary,
    DimensionAvg,
    ErrorTypeCount,
    RecentItem,
    TrendPoint,
)

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


def _user_corrections(db: Session, user_id: int, topic_id: int | None = None):
    query = (
        db.query(Correction, Essay)
        .join(Essay, Correction.essay_id == Essay.id)
        .filter(Essay.user_id == user_id)
    )
    if topic_id is not None:
        query = query.filter(Essay.topic_id == topic_id)
    return query


@router.get("/summary", response_model=DashboardSummary)
def summary(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = (
        db.query(Correction.total_score, Correction.created_at)
        .join(Essay, Correction.essay_id == Essay.id)
        .filter(Essay.user_id == user.id)
        .all()
    )
    count = len(rows)
    if count == 0:
        return DashboardSummary(total_corrections=0, avg_score=0, max_score=0, practice_days=0)
    scores = [r[0] for r in rows]
    days = {r[1][:10] for r in rows if r[1]}
    return DashboardSummary(
        total_corrections=count,
        avg_score=round(sum(scores) / count, 1),
        max_score=max(scores),
        practice_days=len(days),
    )


@router.get("/trend", response_model=list[TrendPoint])
def trend(
    topic_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    rows = (
        _user_corrections(db, user.id, topic_id)
        .order_by(Correction.created_at.asc(), Correction.id.asc())
        .all()
    )
    return [
        TrendPoint(
            date=(c.created_at or "")[:10],
            essay_id=e.id,
            total_score=c.total_score,
        )
        for c, e in rows
    ]


@router.get("/dimensions", response_model=list[DimensionAvg])
def dimensions(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = (
        db.query(CorrectionDimension.dimension_key, CorrectionDimension.score, CorrectionDimension.max_score)
        .join(Correction, CorrectionDimension.correction_id == Correction.id)
        .join(Essay, Correction.essay_id == Essay.id)
        .filter(Essay.user_id == user.id)
        .all()
    )
    buckets: dict[str, list[float]] = defaultdict(list)
    for key, score, max_score in rows:
        if max_score:
            buckets[key].append(score / max_score)
    result: list[DimensionAvg] = []
    for key, name, _ in DIMENSION_SPECS:
        ratios = buckets.get(key, [])
        avg_ratio = round(sum(ratios) / len(ratios), 4) if ratios else 0
        result.append(DimensionAvg(dimension_key=key, dimension_name=name, avg_ratio=avg_ratio))
    return result


@router.get("/error-types", response_model=list[ErrorTypeCount])
def error_types(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = (
        db.query(CorrectionError.error_type, func.count(CorrectionError.id))
        .join(Correction, CorrectionError.correction_id == Correction.id)
        .join(Essay, Correction.essay_id == Essay.id)
        .filter(Essay.user_id == user.id)
        .group_by(CorrectionError.error_type)
        .order_by(func.count(CorrectionError.id).desc())
        .all()
    )
    return [ErrorTypeCount(error_type=t, count=c) for t, c in rows]


@router.get("/recent", response_model=list[RecentItem])
def recent(
    limit: int = Query(default=5, ge=1, le=20),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    rows = (
        db.query(Correction, Essay, Topic)
        .join(Essay, Correction.essay_id == Essay.id)
        .join(Topic, Essay.topic_id == Topic.id)
        .filter(Essay.user_id == user.id)
        .order_by(Correction.created_at.desc(), Correction.id.desc())
        .limit(limit)
        .all()
    )
    return [
        RecentItem(
            essay_id=e.id,
            correction_id=c.id,
            topic_id=t.id,
            topic_title=t.title,
            attempt_no=e.attempt_no,
            total_score=c.total_score,
            band=c.band,
            created_at=c.created_at,
        )
        for c, e, t in rows
    ]
