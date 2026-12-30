"""管理员接口：题目管理与全局设置（均需 admin 角色）。"""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_admin
from app.models import Setting, Topic, User, utc_now_iso
from app.schemas import (
    ALLOWED_MODELS,
    SettingsOut,
    SettingsUpdate,
    TopicAdminOut,
    TopicCreate,
    TopicUpdate,
)

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(require_admin)])


# ---------- 题目管理 ----------


@router.get("/topics", response_model=list[TopicAdminOut])
def admin_list_topics(
    level: str | None = Query(default=None),
    keyword: str | None = Query(default=None),
    is_active: int | None = Query(default=None, ge=0, le=1),
    db: Session = Depends(get_db),
):
    query = db.query(Topic)
    if level:
        query = query.filter(Topic.level == level)
    if keyword:
        like = f"%{keyword}%"
        query = query.filter(Topic.title.ilike(like) | Topic.prompt.ilike(like))
    if is_active is not None:
        query = query.filter(Topic.is_active == is_active)
    return query.order_by(Topic.id.asc()).all()


@router.post("/topics", response_model=TopicAdminOut, status_code=status.HTTP_201_CREATED)
def admin_create_topic(body: TopicCreate, db: Session = Depends(get_db)):
    now = utc_now_iso()
    topic = Topic(
        **body.model_dump(),
        is_active=1,
        created_at=now,
        updated_at=now,
    )
    db.add(topic)
    db.commit()
    db.refresh(topic)
    return topic


@router.put("/topics/{topic_id}", response_model=TopicAdminOut)
def admin_update_topic(topic_id: int, body: TopicUpdate, db: Session = Depends(get_db)):
    topic = db.get(Topic, topic_id)
    if topic is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="题目不存在")
    for field, value in body.model_dump().items():
        setattr(topic, field, value)
    topic.updated_at = utc_now_iso()
    db.commit()
    db.refresh(topic)
    return topic


@router.post("/topics/{topic_id}/deactivate", response_model=TopicAdminOut)
def admin_deactivate_topic(topic_id: int, db: Session = Depends(get_db)):
    topic = db.get(Topic, topic_id)
    if topic is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="题目不存在")
    topic.is_active = 0
    topic.updated_at = utc_now_iso()
    db.commit()
    db.refresh(topic)
    return topic


@router.post("/topics/{topic_id}/activate", response_model=TopicAdminOut)
def admin_activate_topic(topic_id: int, db: Session = Depends(get_db)):
    topic = db.get(Topic, topic_id)
    if topic is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="题目不存在")
    topic.is_active = 1
    topic.updated_at = utc_now_iso()
    db.commit()
    db.refresh(topic)
    return topic


# ---------- 全局设置 ----------


def _get_default_model(db: Session) -> str:
    row = db.query(Setting).filter(Setting.key == "default_model").first()
    return row.value if row else "deepseek-flash"


@router.get("/settings", response_model=SettingsOut)
def admin_get_settings(db: Session = Depends(get_db)):
    return SettingsOut(default_model=_get_default_model(db), allowed_models=ALLOWED_MODELS)


@router.put("/settings", response_model=SettingsOut)
def admin_update_settings(
    body: SettingsUpdate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    row = db.query(Setting).filter(Setting.key == "default_model").first()
    now = utc_now_iso()
    if row is None:
        row = Setting(key="default_model", value=body.default_model, updated_at=now)
        db.add(row)
    else:
        row.value = body.default_model
        row.updated_at = now
    row.updated_by = current_admin.id
    db.commit()
    return SettingsOut(default_model=row.value, allowed_models=ALLOWED_MODELS)
