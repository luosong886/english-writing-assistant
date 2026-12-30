"""启动预置数据：管理员账号、预置题目、全局默认设置。"""
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Setting, Topic, User, utc_now_iso
from app.services.security import hash_password

DEFAULT_MODEL = "deepseek-flash"

SEED_TOPICS: list[dict] = [
    {
        "title": "The Importance of Learning from Mistakes",
        "prompt": (
            "Directions: For this part, you are allowed 30 minutes to write an essay on "
            "\"The Importance of Learning from Mistakes\". You should write at least 120 words "
            "but no more than 180 words. In your essay, you should: 1) explain why learning from "
            "mistakes matters; 2) give one example from your own study or life; 3) state what you "
            "have learned from it."
        ),
        "level": "CET4",
        "category": "议论文",
        "min_words": 120,
        "max_words": 180,
    },
    {
        "title": "A Letter to a Friend About Choosing a Major",
        "prompt": (
            "Directions: Suppose your friend Li Ming is unsure about which major to choose at "
            "university. Write a letter to him to give your advice. You should write at least 100 "
            "words but no more than 150 words. In your letter, you should: 1) show your "
            "understanding of his situation; 2) give your suggestions with reasons; 3) offer your "
            "encouragement. Do not use your real name."
        ),
        "level": "CET4",
        "category": "书信",
        "min_words": 100,
        "max_words": 150,
    },
    {
        "title": "How to Stay Healthy in College",
        "prompt": (
            "Directions: For this part, you are allowed 30 minutes to write a short essay on "
            "\"How to Stay Healthy in College\". You should write at least 100 words but no more "
            "than 160 words. Your essay should cover at least three aspects such as diet, exercise "
            "and sleep, and give practical suggestions to college students."
        ),
        "level": "CET4",
        "category": "说明文",
        "min_words": 100,
        "max_words": 160,
    },
    {
        "title": "The Impact of Artificial Intelligence on Employment",
        "prompt": (
            "Directions: For this part, you are allowed 30 minutes to write an essay on \"The "
            "Impact of Artificial Intelligence on Employment\". You should write at least 150 "
            "words but no more than 200 words. In your essay, you should: 1) describe how AI is "
            "changing the job market; 2) discuss both positive and negative effects on workers; "
            "3) suggest how young people should prepare for these changes."
        ),
        "level": "CET6",
        "category": "议论文",
        "min_words": 150,
        "max_words": 200,
    },
    {
        "title": "Should University Students Take Part-time Jobs?",
        "prompt": (
            "Directions: For this part, you are allowed 30 minutes to write an essay on the "
            "topic \"Should University Students Take Part-time Jobs?\". You should write at least "
            "150 words but no more than 200 words. You should state your opinion clearly and "
            "support it with at least two reasons and one example."
        ),
        "level": "CET6",
        "category": "议论文",
        "min_words": 150,
        "max_words": 200,
    },
    {
        "title": "A Letter of Complaint About an Online Course",
        "prompt": (
            "Directions: Suppose you bought an online English course, but the videos often failed "
            "to play and the teacher did not answer your questions. Write a letter of complaint to "
            "the course platform. You should write at least 120 words but no more than 180 words. "
            "In your letter, you should: 1) state the problem clearly; 2) describe the "
            "inconvenience it caused you; 3) ask for a solution."
        ),
        "level": "CET6",
        "category": "应用文",
        "min_words": 120,
        "max_words": 180,
    },
    {
        "title": "College Students' Reading Habits (Chart Description)",
        "prompt": (
            "Directions: Write an essay based on the following chart. The chart shows that, in a "
            "survey of 1,000 college students, 62% read mainly on mobile phones, 28% prefer paper "
            "books, and 10% listen to audiobooks. In your essay, you should: 1) interpret the "
            "chart; 2) analyze the possible reasons for the change; 3) give your comments. You "
            "should write about 160-200 words."
        ),
        "level": "考研",
        "category": "图表描述",
        "min_words": 160,
        "max_words": 200,
    },
    {
        "title": "On Perseverance",
        "prompt": (
            "Directions: Write an essay of 160-200 words based on the following saying: \"Where "
            "there is a will, there is a way.\" In your essay, you should: 1) explain the meaning "
            "of the saying; 2) illustrate it with an example; 3) conclude with your own "
            "understanding of perseverance."
        ),
        "level": "考研",
        "category": "议论文",
        "min_words": 160,
        "max_words": 200,
    },
    {
        "title": "IELTS Task 1: International Students in Australia",
        "prompt": (
            "The line graph below shows the number of international students studying in "
            "Australia from 2010 to 2020, broken down by region: Asia, Europe and the Americas. "
            "Summarise the information by selecting and reporting the main features, and make "
            "comparisons where relevant. Write at least 150 words."
        ),
        "level": "IELTS",
        "category": "图表描述",
        "min_words": 150,
        "max_words": 220,
    },
    {
        "title": "IELTS Task 2: Online vs. Offline Shopping",
        "prompt": (
            "Some people believe that online shopping will completely replace traditional "
            "in-store shopping, while others think physical stores will always be needed. "
            "Discuss both views and give your own opinion. Give reasons for your answer and "
            "include any relevant examples from your own knowledge or experience. Write at least "
            "250 words."
        ),
        "level": "IELTS",
        "category": "议论文",
        "min_words": 250,
        "max_words": 320,
    },
]


def ensure_admin(db: Session) -> None:
    """按 .env 创建管理员；同名用户已存在则跳过。"""
    username = settings.admin_username.strip()
    password = settings.admin_password
    if not username or not password:
        return
    existing = db.query(User).filter(User.username == username).first()
    if existing is not None:
        return
    db.add(
        User(
            username=username,
            display_name=username,
            password_hash=hash_password(password),
            role="admin",
            created_at=utc_now_iso(),
        )
    )
    db.commit()


def ensure_topics(db: Session) -> None:
    """topics 表为空时写入预置题目。"""
    if db.query(func.count(Topic.id)).scalar() > 0:
        return
    now = utc_now_iso()
    for item in SEED_TOPICS:
        db.add(Topic(**item, is_active=1, created_at=now, updated_at=now))
    db.commit()


def ensure_default_settings(db: Session) -> None:
    """settings 表不存在 default_model 时写入 deepseek-flash。"""
    existing = db.query(Setting).filter(Setting.key == "default_model").first()
    if existing is not None:
        return
    db.add(Setting(key="default_model", value=DEFAULT_MODEL, updated_at=utc_now_iso()))
    db.commit()


def run_seed(db: Session) -> None:
    ensure_admin(db)
    ensure_topics(db)
    ensure_default_settings(db)
