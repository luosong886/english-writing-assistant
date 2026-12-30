"""作文、批改与提交接口（见 docs/需求分析.md 6.4 / 6.5）。"""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import JSONResponse
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Correction, Essay, Topic, User, utc_now_iso
from app.schemas import (
    AttemptItem,
    CorrectionOut,
    EssayDetail,
    EssayDraftCreate,
    EssayDraftOut,
    EssayDraftUpdate,
    EssayListResponse,
    EssaySummary,
    ReviseRequest,
)
from app.services.grading import correction_to_out, grade_and_save
from app.services.llm import GradingError
from app.services.text import count_words

router = APIRouter(prefix="/api", tags=["essays"])


def _validate_words(content: str, topic: Topic) -> int:
    n = count_words(content)
    if n < topic.min_words or n > topic.max_words:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"字数需在 {topic.min_words}～{topic.max_words} 词之间，当前为 {n} 词",
        )
    return n


def _get_owned_essay(db: Session, essay_id: int, user: User) -> Essay:
    essay = db.get(Essay, essay_id)
    if essay is None or essay.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="作文不存在")
    return essay


def _next_attempt_no(db: Session, user_id: int, topic_id: int) -> int:
    current = (
        db.query(func.max(Essay.attempt_no))
        .filter(Essay.user_id == user_id, Essay.topic_id == topic_id, Essay.status != "draft")
        .scalar()
    )
    return (current or 0) + 1


def _attempts(db: Session, user_id: int, topic_id: int, exclude_essay_id: int | None = None) -> list[AttemptItem]:
    rows = (
        db.query(Essay)
        .filter(Essay.user_id == user_id, Essay.topic_id == topic_id)
        .order_by(Essay.attempt_no.asc())
        .all()
    )
    items: list[AttemptItem] = []
    for e in rows:
        if exclude_essay_id is not None and e.id == exclude_essay_id:
            continue
        if e.status == "draft":
            continue
        items.append(
            AttemptItem(
                essay_id=e.id,
                attempt_no=e.attempt_no,
                status=e.status,
                total_score=e.correction.total_score if e.correction else None,
                band=e.correction.band if e.correction else None,
            )
        )
    return items


def _summary(essay: Essay) -> EssaySummary:
    return EssaySummary(
        id=essay.id,
        topic_id=essay.topic_id,
        topic_title=essay.topic.title if essay.topic else "",
        attempt_no=essay.attempt_no,
        word_count=essay.word_count,
        status=essay.status,
        total_score=essay.correction.total_score if essay.correction else None,
        band=essay.correction.band if essay.correction else None,
        submitted_at=essay.submitted_at,
        created_at=essay.created_at,
    )


def _detail(db: Session, essay: Essay, user: User) -> EssayDetail:
    base = _summary(essay)
    correction = (
        correction_to_out(essay.correction, essay) if essay.correction is not None else None
    )
    return EssayDetail(
        **base.model_dump(),
        content=essay.content,
        updated_at=essay.updated_at,
        correction=correction,
        attempts=_attempts(db, user.id, essay.topic_id),
    )


def _fail_response(essay: Essay, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_502_BAD_GATEWAY,
        content={"detail": message, "essay_id": essay.id},
    )


# ---------- 草稿 ----------


@router.post("/essays", response_model=EssayDraftOut)
def save_draft(
    body: EssayDraftCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    topic = db.get(Topic, body.topic_id)
    if topic is None or topic.is_active != 1:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="题目不存在或已下架")
    word_count = count_words(body.content)
    now = utc_now_iso()
    draft = (
        db.query(Essay)
        .filter(
            Essay.user_id == user.id,
            Essay.topic_id == topic.id,
            Essay.status == "draft",
        )
        .order_by(Essay.id.desc())
        .first()
    )
    if draft is not None:
        draft.content = body.content
        draft.word_count = word_count
        draft.updated_at = now
    else:
        draft = Essay(
            user_id=user.id,
            topic_id=topic.id,
            attempt_no=_next_attempt_no(db, user.id, topic.id),
            content=body.content,
            word_count=word_count,
            status="draft",
            created_at=now,
            updated_at=now,
        )
        db.add(draft)
    db.commit()
    db.refresh(draft)
    return EssayDraftOut(
        essay_id=draft.id, attempt_no=draft.attempt_no, status=draft.status, word_count=draft.word_count
    )


@router.put("/essays/{essay_id}", response_model=EssayDraftOut)
def update_draft(
    essay_id: int,
    body: EssayDraftUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    essay = _get_owned_essay(db, essay_id, user)
    if essay.status != "draft":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="仅草稿状态可修改")
    essay.content = body.content
    essay.word_count = count_words(body.content)
    essay.updated_at = utc_now_iso()
    db.commit()
    return EssayDraftOut(
        essay_id=essay.id, attempt_no=essay.attempt_no, status=essay.status, word_count=essay.word_count
    )


# ---------- 提交与批改 ----------


@router.post(
    "/essays/{essay_id}/submit",
    response_model=CorrectionOut,
    responses={502: {"description": "批改失败"}},
)
async def submit_essay(
    essay_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    essay = _get_owned_essay(db, essay_id, user)
    if essay.status != "draft":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该稿已提交")
    topic = db.get(Topic, essay.topic_id)
    if topic is None or topic.is_active != 1:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="题目已下架，无法提交")
    word_count = _validate_words(essay.content, topic)
    now = utc_now_iso()
    # 原子占位：仅当仍为 draft 时才置为 correcting，防止并发重复提交
    claimed = (
        db.query(Essay)
        .filter(Essay.id == essay.id, Essay.user_id == user.id, Essay.status == "draft")
        .update(
            {
                Essay.status: "correcting",
                Essay.word_count: word_count,
                Essay.submitted_at: now,
                Essay.updated_at: now,
            },
            synchronize_session=False,
        )
    )
    db.commit()
    if claimed != 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="该稿已提交或正在批改中，请勿重复提交"
        )
    db.refresh(essay)
    try:
        correction = await grade_and_save(db, essay, topic)
    except GradingError as exc:
        return _fail_response(essay, f"批改失败，请重试：{exc}")
    return correction_to_out(correction, essay)


@router.post(
    "/topics/{topic_id}/revise",
    response_model=CorrectionOut,
    responses={502: {"description": "批改失败"}},
)
async def revise(
    topic_id: int,
    body: ReviseRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """基于上一稿新建下一稿（无上一稿时等同首稿）并直接提交批改。"""
    topic = db.get(Topic, topic_id)
    if topic is None or topic.is_active != 1:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="题目不存在或已下架")
    word_count = _validate_words(body.content, topic)

    content = body.content.strip()
    now = utc_now_iso()
    essay = Essay(
        user_id=user.id,
        topic_id=topic.id,
        attempt_no=_next_attempt_no(db, user.id, topic.id),
        content=content,
        word_count=word_count,
        status="correcting",
        submitted_at=now,
        created_at=now,
        updated_at=now,
    )
    db.add(essay)
    db.commit()
    db.refresh(essay)

    try:
        correction = await grade_and_save(db, essay, topic)
    except GradingError as exc:
        return _fail_response(essay, f"批改失败，请重试：{exc}")
    db.refresh(essay)
    return correction_to_out(correction, essay)


@router.post(
    "/essays/{essay_id}/regrade",
    response_model=CorrectionOut,
    responses={502: {"description": "批改失败"}},
)
async def regrade(
    essay_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    essay = _get_owned_essay(db, essay_id, user)
    if essay.status == "corrected":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该稿已批改成功，无需重试")
    if essay.status != "failed":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="仅批改失败的作文可重试")
    topic = db.get(Topic, essay.topic_id)
    if topic is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="题目不存在")
    # 原子占位：仅 failed 稿可被置为 correcting，防止并发重复批改
    claimed = (
        db.query(Essay)
        .filter(Essay.id == essay.id, Essay.user_id == user.id, Essay.status == "failed")
        .update({Essay.status: "correcting", Essay.updated_at: utc_now_iso()}, synchronize_session=False)
    )
    db.commit()
    if claimed != 1:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该稿正在批改中，请勿重复操作")
    db.refresh(essay)
    try:
        correction = await grade_and_save(db, essay, topic)
    except GradingError as exc:
        return _fail_response(essay, f"批改失败，请重试：{exc}")
    return correction_to_out(correction, essay)


# ---------- 查询 ----------


@router.get("/essays", response_model=EssayListResponse)
def list_essays(
    topic_id: int | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = db.query(Essay).filter(Essay.user_id == user.id, Essay.status != "draft")
    if topic_id is not None:
        query = query.filter(Essay.topic_id == topic_id)
    total = query.with_entities(func.count(Essay.id)).scalar() or 0
    rows = (
        query.order_by(Essay.created_at.desc(), Essay.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return EssayListResponse(
        items=[_summary(e) for e in rows], total=total, page=page, page_size=page_size
    )


@router.get("/essays/{essay_id}", response_model=EssayDetail)
def get_essay(
    essay_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    essay = _get_owned_essay(db, essay_id, user)
    return _detail(db, essay, user)


@router.get("/corrections/{correction_id}", response_model=CorrectionOut)
def get_correction(
    correction_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    correction = db.get(Correction, correction_id)
    if correction is None or correction.essay is None or correction.essay.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="批改结果不存在")
    return correction_to_out(correction, correction.essay)
