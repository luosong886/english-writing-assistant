"""FastAPI 入口：建表、预置数据、CORS、路由注册、全局异常兜底、前端静态资源托管。"""
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

from app.config import BACKEND_DIR, settings
from app.database import Base, SessionLocal, engine
from app.routers import admin, auth, dashboard, essays, topics
from app.services.seed import run_seed

logger = logging.getLogger("app")


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        run_seed(db)
    yield


app = FastAPI(title="英语写作批改助手 API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """未预期异常统一返回 JSON 错误，避免 FastAPI 默认 500 纯文本。"""
    logger.exception("未处理异常: %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "服务器内部错误，请稍后重试"})


@app.get("/api/health")
def health():
    return {"status": "ok"}


app.include_router(auth.router)
app.include_router(topics.router)
app.include_router(admin.router)
app.include_router(essays.router)
app.include_router(dashboard.router)


# ---------- 前端静态资源与 SPA 回退（单服务同源部署时生效） ----------


def _resolve_frontend_dist() -> Path | None:
    raw = settings.frontend_dist.strip()
    if raw:
        p = Path(raw)
        if not p.is_absolute():
            p = (BACKEND_DIR / p).resolve()
        return p if (p / "index.html").is_file() else None
    default = BACKEND_DIR.parent / "fronted" / "dist"
    return default if (default / "index.html").is_file() else None


_frontend_dist = _resolve_frontend_dist()


@app.get("/{full_path:path}", include_in_schema=False)
async def spa_fallback(full_path: str):
    """非 API 路径：命中构建产物返回文件，否则回退 index.html（Vue Router history 模式）。"""
    if full_path == "api" or full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="接口不存在")
    if _frontend_dist is not None:
        root = _frontend_dist.resolve()
        target = (root / full_path).resolve()
        if root in target.parents and target.is_file():
            return FileResponse(target)
        return FileResponse(root / "index.html")
    raise HTTPException(status_code=404, detail="Not Found")
