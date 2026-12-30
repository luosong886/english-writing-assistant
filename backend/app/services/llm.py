"""DeepSeek 批改服务：提示词、OpenAI 兼容调用、JSON 校验与后端算分。

参考官方文档：
- JSON Output: https://api-docs.deepseek.com/zh-cn/guides/json_mode/
  （response_format={"type": "json_object"}，prompt 需含 json 字样与样例，需处理空 content）
- 思考模式: https://api-docs.deepseek.com/zh-cn/guides/thinking_mode/
  （思考模式默认开启，OpenAI 格式通过请求体 {"thinking": {"type": "disabled"}} 关闭；
    思考模式下 temperature 不生效，因此批改使用非思考模式 + temperature 0.25）
"""
import json
import logging
import time
from dataclasses import dataclass, field

import httpx
from pydantic import ValidationError

from app.config import settings
from app.schemas import DIMENSION_SPECS, LLMResult

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 2  # 首次 + 解析/校验失败重试 1 次


class GradingError(Exception):
    """批改失败（调用失败或重试后仍无法解析/校验）。"""


class LLMHttpError(Exception):
    def __init__(self, status: int, body: str):
        super().__init__(f"HTTP {status}: {body[:200]}")
        self.status = status
        self.retryable = status == 429 or status >= 500


@dataclass
class GradedResult:
    dimensions: list[dict]
    total_score: float
    band: str
    overall_comment: str | None
    strengths: list[str]
    weaknesses: list[str]
    sentence_errors: list[dict]
    revised_essay: str | None
    raw_response: str = ""
    extra: dict = field(default_factory=dict)


def compute_band(total_score: float) -> str:
    if total_score >= 90:
        return "A"
    if total_score >= 75:
        return "B"
    if total_score >= 60:
        return "C"
    return "D"


_SYSTEM_PROMPT = """你是一位资深的英语写作教师，请按照固定的评分标准对学生的英语作文进行批改，并严格输出一个 json 对象（JSON 格式），不要输出 JSON 以外的任何文字。

评分维度固定为 5 项，满分 100：
- grammar（语法，满分 25）：时态、主谓一致、单复数、冠词、介词、句法是否正确。
- vocabulary（词汇，满分 20）：词汇的准确性、多样性与恰当程度。
- structure（结构，满分 20）：段落划分、篇章组织、开头结尾与逻辑层次。
- content（内容，满分 20）：是否切题、要点是否完整、论据是否充分。
- coherence（连贯，满分 15）：连接词、指代与句间衔接是否自然。

输出 JSON 的字段结构示例如下（请严格按此结构）：
{
  "total_score": 78,
  "band": "B",
  "dimensions": [
    {"key": "grammar", "name": "语法", "score": 18, "max_score": 25, "comment": "一句中文评语"},
    {"key": "vocabulary", "name": "词汇", "score": 15, "max_score": 20, "comment": "一句中文评语"},
    {"key": "structure", "name": "结构", "score": 16, "max_score": 20, "comment": "一句中文评语"},
    {"key": "content", "name": "内容", "score": 15, "max_score": 20, "comment": "一句中文评语"},
    {"key": "coherence", "name": "连贯", "score": 14, "max_score": 15, "comment": "一句中文评语"}
  ],
  "overall_comment": "整体评语，2～4 句，中文。",
  "strengths": ["优点1（中文）", "优点2（中文）"],
  "weaknesses": ["不足1（中文）", "不足2（中文）"],
  "sentence_errors": [
    {
      "sentence_index": 2,
      "original": "原句（英文）",
      "error_type": "grammar",
      "excerpt": "出错片段（英文）",
      "explanation": "中文解释",
      "suggestion": "修改建议（英文）",
      "revised_sentence": "修改后的完整句子（英文）"
    }
  ],
  "revised_essay": "按原文思路改写的完整英文范文",
  "word_count": 120
}

要求：
1. dimensions 必须恰好 5 项，键依次为 grammar、vocabulary、structure、content、coherence，max_score 必须分别为 25、20、20、20、15；每项 score 在 0 到 max_score 之间；total_score 为 5 项得分之和，等级 band 按总分 90 及以上 A、75～89 B、60～74 C、60 以下 D。
2. overall_comment、strengths、weaknesses、各维度 comment 与 explanation 使用中文；original、excerpt、suggestion、revised_sentence、revised_essay 使用英文。
3. sentence_errors 为逐句错误（句级）数组，sentence_index 从 1 开始对应作文中的第几句；没有错误时返回空数组 []；error_type 只能取 grammar、spelling、punctuation、word_choice、expression、structure、logic 之一。
4. strengths 与 weaknesses 各 2～4 条；revised_essay 为完整改写范文。"""


def build_messages(topic, essay_text: str) -> list[dict]:
    user_prompt = (
        f"请批改下面这篇英语作文，并以 json 格式返回批改结果。\n\n"
        f"【题目标题】{topic.title}\n"
        f"【题目要求】{topic.prompt}\n"
        f"【难度与分类】{topic.level} {topic.category or ''}\n"
        f"【期望字数范围】{topic.min_words}～{topic.max_words} 词\n\n"
        f"【学生作文】\n<essay>\n{essay_text}\n</essay>"
    )
    return [
        {"role": "system", "content": _SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]


async def _chat_completion(model: str, messages: list[dict], timeout: float) -> str:
    """调用 DeepSeek OpenAI 兼容 chat/completions，返回 message.content。"""
    if not settings.deepseek_api_key:
        raise GradingError("后端未配置 DEEPSEEK_API_KEY")
    url = settings.deepseek_base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "messages": messages,
        "response_format": {"type": "json_object"},
        "temperature": 0.25,
        "max_tokens": 4096,
        "stream": False,
        "thinking": {"type": "disabled"},
    }
    timeout_cfg = httpx.Timeout(max(timeout, 1.0), connect=min(15.0, max(timeout, 1.0)))
    async with httpx.AsyncClient(timeout=timeout_cfg) as client:
        resp = await client.post(
            url,
            headers={
                "Authorization": f"Bearer {settings.deepseek_api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
        )
    if resp.status_code != 200:
        raise LLMHttpError(resp.status_code, resp.text)
    try:
        data = resp.json()
        content = data["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise ValueError(f"接口响应结构异常: {resp.text[:300]}") from exc
    return content or ""


def validate_and_score(raw_content: str) -> GradedResult:
    """解析模型返回的 JSON、严格校验 5 维，并由后端重算总分与等级。"""
    text = (raw_content or "").strip()
    if not text:
        raise ValueError("模型返回内容为空")
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("模型返回不是 JSON 对象")
    parsed = LLMResult.model_validate(data)

    dims_in = parsed.dimensions
    if len(dims_in) != 5:
        raise ValueError(f"dimensions 必须恰好 5 项，实际为 {len(dims_in)} 项")
    by_key = {d.key: d for d in dims_in}
    expected_keys = {k for k, _, _ in DIMENSION_SPECS}
    if set(by_key) != expected_keys or len(by_key) != 5:
        raise ValueError(f"dimensions 的 key 必须为 {sorted(expected_keys)}")

    dimensions: list[dict] = []
    total = 0.0
    for key, name, max_score in DIMENSION_SPECS:
        d = by_key[key]
        if abs(float(d.max_score) - max_score) > 1e-6:
            raise ValueError(f"维度 {key} 的 max_score 应为 {max_score}，实际为 {d.max_score}")
        score = float(d.score)
        if score < 0 or score > max_score:
            raise ValueError(f"维度 {key} 的 score={score} 超出 0～{max_score}")
        score = round(score, 1)
        total += score
        comment = (d.comment or "").strip() or None
        dimensions.append(
            {"key": key, "name": name, "score": score, "max_score": max_score, "comment": comment}
        )

    total_score = round(min(max(total, 0.0), 100.0), 1)
    sentence_errors = []
    for err in parsed.sentence_errors or []:
        sentence_errors.append(
            {
                "sentence_index": max(1, int(err.sentence_index)),
                "original": err.original,
                "error_type": err.error_type,
                "excerpt": (err.excerpt or "").strip() or None,
                "explanation": (err.explanation or "").strip() or None,
                "suggestion": (err.suggestion or "").strip() or None,
                "revised_sentence": (err.revised_sentence or "").strip() or None,
            }
        )

    return GradedResult(
        dimensions=dimensions,
        total_score=total_score,
        band=compute_band(total_score),
        overall_comment=(parsed.overall_comment or "").strip() or None,
        strengths=[s for s in (parsed.strengths or []) if s and s.strip()],
        weaknesses=[w for w in (parsed.weaknesses or []) if w and w.strip()],
        sentence_errors=sentence_errors,
        revised_essay=(parsed.revised_essay or "").strip() or None,
        raw_response=text,
    )


async def grade(topic, essay_text: str, model: str) -> GradedResult:
    """调用模型批改。

    整个批改过程共用 settings.deepseek_timeout（60 秒）的总预算，保证不超出前端超时；
    只有「解析/校验失败」才在剩余预算内重试 1 次；网络错误、超时、HTTP 错误直接失败。
    """
    messages = build_messages(topic, essay_text)
    last_reason = "批改失败"
    started = time.monotonic()
    total_budget = settings.deepseek_timeout

    for attempt in range(1, MAX_ATTEMPTS + 1):
        remaining = total_budget - (time.monotonic() - started)
        if remaining <= 3:
            last_reason = "批改超时（超过 60 秒）"
            break
        try:
            raw = await _chat_completion(model, messages, remaining)
        except GradingError:
            raise
        except LLMHttpError as exc:
            logger.warning("DeepSeek 调用失败（第 %s/%s 次）：%s", attempt, MAX_ATTEMPTS, exc)
            if exc.retryable:
                raise GradingError(f"DeepSeek 服务暂时不可用（HTTP {exc.status}），请稍后重试") from exc
            raise GradingError(f"DeepSeek 接口错误（HTTP {exc.status}）") from exc
        except httpx.HTTPError as exc:
            logger.warning("DeepSeek 网络异常（第 %s/%s 次）：%r", attempt, MAX_ATTEMPTS, exc)
            raise GradingError("DeepSeek 请求超时或网络异常，请稍后重试") from exc
        except Exception as exc:  # 响应结构异常等
            logger.warning("DeepSeek 响应异常（第 %s/%s 次）：%s", attempt, MAX_ATTEMPTS, exc)
            raise GradingError("DeepSeek 响应格式异常") from exc

        try:
            return validate_and_score(raw)
        except (ValueError, ValidationError, TypeError) as exc:
            logger.warning(
                "批改返回解析/校验失败（第 %s/%s 次）：%s；原始返回片段：%s",
                attempt,
                MAX_ATTEMPTS,
                exc,
                raw[:500],
            )
            last_reason = "批改结果格式异常"

    raise GradingError(last_reason)
