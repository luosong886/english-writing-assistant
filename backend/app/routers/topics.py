"""学生端题目接口：列表（仅上架、可按难度筛选、分页）与详情。"""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_optional_user
from app.models import Correction, Essay, Topic, User
from app.schemas import Level, TopicDetail, TopicListItem, TopicListResponse

router = APIRouter(prefix="/api/topics", tags=["topics"])

SUMMARY_LEN = 100


def _summary(prompt: str) -> str:
    text = " ".join(prompt.split())
    return text if len(text) <= SUMMARY_LEN else text[:SUMMARY_LEN] + "…"


@router.get("", response_model=TopicListResponse)
def list_topics(
    level: Level | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
):
    query = db.query(Topic).filter(Topic.is_active == 1)
    if level is not None:
        query = query.filter(Topic.level == level)

    total = query.with_entities(func.count(Topic.id)).scalar() or 0
    topics = (
        query.order_by(Topic.id.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    # 当前用户各题最高分（仅统计已成功批改的稿）
    best_scores: dict[int, float] = {}
    if user is not None and topics:
        topic_ids = [t.id for t in topics]
        rows = (
            db.query(Essay.topic_id, func.max(Correction.total_score))
            .join(Correction, Correction.essay_id == Essay.id)
            .filter(Essay.user_id == user.id, Essay.topic_id.in_(topic_ids))
            .group_by(Essay.topic_id)
            .all()
        )
        best_scores = {tid: score for tid, score in rows if score is not None}

    items = [
        TopicListItem(
            id=t.id,
            title=t.title,
            prompt_summary=_summary(t.prompt),
            level=t.level,
            category=t.category,
            min_words=t.min_words,
            max_words=t.max_words,
            is_answered=t.id in best_scores,
            best_score=best_scores.get(t.id),
        )
        for t in topics
    ]
    return TopicListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/{topic_id}", response_model=TopicDetail)
def get_topic(topic_id: int, db: Session = Depends(get_db)):
    topic = db.query(Topic).filter(Topic.id == topic_id, Topic.is_active == 1).first()
    if topic is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="题目不存在或已下架")
    return topic
