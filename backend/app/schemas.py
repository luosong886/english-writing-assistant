"""请求体/响应体 Pydantic 模型。"""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Level = Literal["CET4", "CET6", "考研", "IELTS"]
ModelName = Literal["deepseek-flash", "deepseek-v4-pro"]
ALLOWED_MODELS: list[str] = ["deepseek-flash", "deepseek-v4-pro"]


# ---------- 认证 ----------


class RegisterRequest(BaseModel):
    username: str = Field(min_length=1, max_length=32)
    password: str = Field(min_length=6, max_length=72)
    email: str | None = Field(default=None, max_length=255)

    @field_validator("password")
    @classmethod
    def password_bcrypt_limit(cls, v: str) -> str:
        # bcrypt 按 UTF-8 字节数限制 72 字节，避免多字节长密码导致 500
        if len(v.encode("utf-8")) > 72:
            raise ValueError("密码过长：UTF-8 编码不得超过 72 字节（约 24 个汉字）")
        return v

    @field_validator("username")
    @classmethod
    def username_no_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("用户名不能为空")
        return v

    @field_validator("email")
    @classmethod
    def email_basic_check(cls, v: str | None) -> str | None:
        if v is None:
            return None
        v = v.strip()
        if not v:
            return None
        if "@" not in v:
            raise ValueError("邮箱格式不正确")
        return v


class LoginRequest(BaseModel):
    username: str = Field(min_length=1)
    password: str = Field(min_length=1)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str | None
    display_name: str | None
    role: str
    created_at: str


class AuthResponse(BaseModel):
    token: str
    user: UserOut


# ---------- 题目 ----------


class TopicListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    prompt_summary: str
    level: str
    category: str | None
    min_words: int
    max_words: int
    is_answered: bool = False
    best_score: float | None = None


class TopicDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    prompt: str
    level: str
    category: str | None
    min_words: int
    max_words: int


class TopicListResponse(BaseModel):
    items: list[TopicListItem]
    total: int
    page: int
    page_size: int


class TopicBase(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    prompt: str = Field(min_length=1)
    level: Level
    category: str | None = Field(default=None, max_length=50)
    min_words: int = Field(default=80, ge=1, le=2000)
    max_words: int = Field(default=200, ge=1, le=2000)

    @field_validator("title", "prompt")
    @classmethod
    def not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("不能为空")
        return v

    @field_validator("category")
    @classmethod
    def category_strip(cls, v: str | None) -> str | None:
        if v is None:
            return None
        v = v.strip()
        return v or None

    @model_validator(mode="after")
    def min_le_max(self) -> "TopicBase":
        if self.min_words > self.max_words:
            raise ValueError("min_words 不能大于 max_words")
        return self


class TopicCreate(TopicBase):
    pass


class TopicUpdate(TopicBase):
    pass


class TopicAdminOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    prompt: str
    level: str
    category: str | None
    min_words: int
    max_words: int
    is_active: int
    created_at: str
    updated_at: str


# ---------- 全局设置 ----------


class SettingsOut(BaseModel):
    default_model: str
    allowed_models: list[str] = ALLOWED_MODELS


class SettingsUpdate(BaseModel):
    default_model: ModelName


# ---------- 作文与批改 ----------

ErrorType = Literal["grammar", "spelling", "punctuation", "word_choice", "expression", "structure", "logic"]

# 固定 5 维：key、中文名、满分
DIMENSION_SPECS: list[tuple[str, str, int]] = [
    ("grammar", "语法", 25),
    ("vocabulary", "词汇", 20),
    ("structure", "结构", 20),
    ("content", "内容", 20),
    ("coherence", "连贯", 15),
]


class LLMDimension(BaseModel):
    key: str
    name: str = ""
    score: float
    max_score: float
    comment: str | None = None


VALID_ERROR_TYPES = {"grammar", "spelling", "punctuation", "word_choice", "expression", "structure", "logic"}


class LLMSentenceError(BaseModel):
    sentence_index: int
    original: str
    error_type: str = "expression"
    excerpt: str | None = None
    explanation: str | None = None
    suggestion: str | None = None
    revised_sentence: str | None = None

    @field_validator("error_type", mode="before")
    @classmethod
    def normalize_error_type(cls, v):
        """模型偶尔返回枚举外的类型：归一为合法值，避免整次批改失败。"""
        if isinstance(v, str):
            key = v.strip().lower().replace("-", "_").replace(" ", "_")
            if key in VALID_ERROR_TYPES:
                return key
        return "expression"


class LLMResult(BaseModel):
    """模型返回的原始结构（仅用于解析校验；total_score/band 由后端重算）。"""

    dimensions: list[LLMDimension]
    overall_comment: str | None = None
    strengths: list[str] | None = None
    weaknesses: list[str] | None = None
    sentence_errors: list[LLMSentenceError] | None = None
    revised_essay: str | None = None

    @field_validator("strengths", "weaknesses", "sentence_errors", mode="before")
    @classmethod
    def none_to_empty_list(cls, v):
        return [] if v is None else v


class DimensionOut(BaseModel):
    key: str
    name: str
    score: float
    max_score: int
    comment: str | None = None


class SentenceErrorOut(BaseModel):
    sentence_index: int
    original: str
    error_type: str
    excerpt: str | None = None
    explanation: str | None = None
    suggestion: str | None = None
    revised_sentence: str | None = None


class CorrectionOut(BaseModel):
    id: int
    essay_id: int
    model: str
    total_score: float
    max_score: int = 100
    band: str | None = None
    dimensions: list[DimensionOut]
    overall_comment: str | None = None
    strengths: list[str] = []
    weaknesses: list[str] = []
    sentence_errors: list[SentenceErrorOut] = []
    revised_essay: str | None = None
    word_count: int
    duration_ms: int | None = None
    created_at: str


class EssayDraftCreate(BaseModel):
    topic_id: int
    content: str = ""


class EssayDraftUpdate(BaseModel):
    content: str = ""


class ReviseRequest(BaseModel):
    content: str = Field(min_length=1)


class EssayDraftOut(BaseModel):
    essay_id: int
    attempt_no: int
    status: str
    word_count: int


class EssaySummary(BaseModel):
    id: int
    topic_id: int
    topic_title: str
    attempt_no: int
    word_count: int
    status: str
    total_score: float | None = None
    band: str | None = None
    submitted_at: str | None = None
    created_at: str


class EssayListResponse(BaseModel):
    items: list[EssaySummary]
    total: int
    page: int
    page_size: int


class AttemptItem(BaseModel):
    essay_id: int
    attempt_no: int
    status: str
    total_score: float | None = None
    band: str | None = None


class EssayDetail(EssaySummary):
    content: str
    updated_at: str
    correction: CorrectionOut | None = None
    attempts: list[AttemptItem] = []


# ---------- 看板 ----------


class DashboardSummary(BaseModel):
    total_corrections: int
    avg_score: float
    max_score: float
    practice_days: int


class TrendPoint(BaseModel):
    date: str
    essay_id: int
    total_score: float


class DimensionAvg(BaseModel):
    dimension_key: str
    dimension_name: str
    avg_ratio: float


class ErrorTypeCount(BaseModel):
    error_type: str
    count: int


class RecentItem(BaseModel):
    essay_id: int
    correction_id: int
    topic_id: int
    topic_title: str
    attempt_no: int
    total_score: float
    band: str | None
    created_at: str
