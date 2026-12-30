# 后端（FastAPI + SQLite + SQLAlchemy）

功能范围：账户与 JWT、题目与管理员管理、全局默认模型、写作提交与 DeepSeek 多维度批改、同题多稿、批改结果、个人学习看板。

## 1. 安装依赖

项目根目录已有 `.venv`（Python 3.11），在项目根目录执行：

```bash
.venv/Scripts/python.exe -m pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -r backend/requirements.txt
```

## 2. 创建 .env

复制示例文件后按需修改（`.env` 已被 `backend/.gitignore` 忽略，不要提交）：

```bash
cp backend/.env.example backend/.env
```

| 键 | 说明 |
|----|------|
| `ADMIN_USERNAME` / `ADMIN_PASSWORD` | 管理员账号；首次启动时自动创建（role = admin），同名已存在则跳过 |
| `DEEPSEEK_API_KEY` | DeepSeek API Key（仅后端读取，绝不返回给前端） |
| `DEEPSEEK_BASE_URL` | 默认 `https://api.deepseek.com` |
| `DEEPSEEK_TIMEOUT` | 可选，单次调用超时秒数，默认 60 |
| `JWT_SECRET` | JWT 签名密钥，请改为随机长字符串 |
| `JWT_EXPIRE_DAYS` | 可选，默认 7 |
| `CORS_ORIGINS` | 允许跨域的前端地址，多个用英文逗号分隔，默认 `http://localhost:5173` |
| `DATABASE_URL` | 可选，默认 `backend/app.db` |

## 3. 启动

在 `backend/` 目录下执行（使用项目根的 `.venv`）：

```bash
cd backend
../.venv/Scripts/python.exe -m uvicorn app.main:app --reload --port 8000
```

或先激活 `.venv` 后：

```bash
uvicorn app.main:app --reload --port 8000
```

首次启动会自动建表（users、topics、settings、essays、corrections、correction_dimensions、correction_errors），创建管理员、写入 10 道预置题目与 `default_model = deepseek-flash`。接口文档：http://localhost:8000/docs

## 4. 接口一览

统一前缀 `/api`，JSON 请求/响应，错误格式 `{"detail": "错误说明"}`。登录返回 `{token, user}`，请求头带 `Authorization: Bearer <token>`（有效期 7 天）。未登录 401，非管理员访问 `/api/admin/*` 403。

### 认证与题目

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/health` | 健康检查 |
| POST | `/api/auth/register` | 注册（username、password、可选 email）→ `{token, user}`；重复 400 |
| POST | `/api/auth/login` | 登录 → `{token, user}`；失败 401 |
| GET | `/api/auth/me` | 当前用户信息 |
| GET | `/api/topics` | 学生端题目列表，仅上架；`?level=CET4\|CET6\|考研\|IELTS&page=1&page_size=20` → `{items,total,page,page_size}`；带 token 时每项附带 `is_answered`、`best_score` |
| GET | `/api/topics/{id}` | 题目详情（完整 prompt）；已下架 404 |

### 管理端 [admin]

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/admin/topics` | 全部题目（含下架），可选 `level`、`keyword`、`is_active` |
| POST | `/api/admin/topics` | 新增题目 |
| PUT | `/api/admin/topics/{id}` | 编辑题目 |
| POST | `/api/admin/topics/{id}/deactivate` | 下架 |
| POST | `/api/admin/topics/{id}/activate` | 上架 |
| GET | `/api/admin/settings` | `{default_model, allowed_models}` |
| PUT | `/api/admin/settings` | `{"default_model": "deepseek-flash" \| "deepseek-v4-pro"}`，非法值 422 |

### 作文与批改

字数按空白切分统计；提交时校验是否在该题 `min_words`～`max_words`，不满足返回 422。

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/topics/{id}/revise` | 基于上一稿新建下一稿并同步批改（`{"content": "..."}`），返回批改结果；批改失败返回 502 且带 `essay_id` |
| POST | `/api/essays` | 保存草稿（`topic_id`、`content`），同题草稿覆盖 |
| PUT | `/api/essays/{id}` | 更新草稿（仅 draft 状态） |
| POST | `/api/essays/{id}/submit` | 提交草稿并批改 |
| POST | `/api/essays/{id}/regrade` | 批改失败后重试；已批改成功返回 400 |
| GET | `/api/essays` | 当前用户作文列表，可选 `topic_id`、`page`、`page_size` |
| GET | `/api/essays/{id}` | 作文详情 + 批改结果 + 同题历史稿列表；非本人 404 |
| GET | `/api/corrections/{id}` | 单条批改结果；非本人 404 |

批改说明：读取 `settings.default_model`；调用 DeepSeek OpenAI 兼容 `chat/completions`，`response_format={"type":"json_object"}`、`temperature=0.25`、`thinking={"type":"disabled"}`（思考模式下 temperature 不生效，故批改使用非思考模式，参数见 DeepSeek 官方文档）；单次超时 60 秒；JSON 解析或结构校验失败自动重试 1 次，仍失败返回 502 并把该稿标为 `failed`（不写入任何批改记录）。后端严格校验 5 维（grammar 25 / vocabulary 20 / structure 20 / content 20 / coherence 15），总分由维度分相加得出、等级按 90+ A / 75–89 B / 60–74 C / <60 D 计算，不信任模型自报的总分与等级。

### 学习看板（仅当前用户数据）

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/dashboard/summary` | `{total_corrections, avg_score, max_score, practice_days}` |
| GET | `/api/dashboard/trend` | `[{date, essay_id, total_score}]`，可选 `topic_id` |
| GET | `/api/dashboard/dimensions` | 固定 5 项 `[{dimension_key, dimension_name, avg_ratio}]` |
| GET | `/api/dashboard/error-types` | `[{error_type, count}]` |
| GET | `/api/dashboard/recent` | 最近批改摘要，`?limit=5` |

## 5. 可选：单独执行种子脚本

```bash
cd backend
../.venv/Scripts/python.exe -m app.seed
```

## 6. 目录结构

```
backend/
├── app/
│   ├── main.py          # 入口：建表、seed、CORS、路由注册、/api/health
│   ├── config.py        # 读取 .env
│   ├── database.py      # engine / SessionLocal / Base
│   ├── models.py        # users、topics、settings、essays、corrections、correction_dimensions、correction_errors
│   ├── schemas.py       # Pydantic 请求/响应与 LLM 结果校验模型
│   ├── deps.py          # 当前用户 / 可选用户 / 管理员校验依赖
│   ├── seed.py          # 单独执行种子脚本入口
│   ├── routers/         # auth.py、topics.py、admin.py、essays.py、dashboard.py
│   └── services/        # security.py、seed.py、llm.py、grading.py、text.py
├── requirements.txt
├── .env.example
└── .gitignore
```
