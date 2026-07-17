"""GraphRAG Studio Backend — FastAPI 入口。"""

from __future__ import annotations

import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.errors import ApiError, api_error_handler
from app.api.legacy import router as legacy_router
from app.api.v1 import documents, health, index_jobs, query
from app.config import API_VERSION, CORS_ORIGINS, JOBS_ROOT, STORAGE_ROOT, UPLOADS_ROOT

app = FastAPI(
    title="GraphRAG Studio API",
    version=API_VERSION,
    description="多模态 RAG 后端服务 v1.0",
)

origins = [o.strip() for o in CORS_ORIGINS if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins if origins != ["*"] else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_exception_handler(ApiError, api_error_handler)


@app.middleware("http")
async def add_request_id(request: Request, call_next):
    request.state.request_id = uuid.uuid4().hex[:16]
    response = await call_next(request)
    response.headers["X-Request-Id"] = f"req_{request.state.request_id}"
    return response


@app.on_event("startup")
async def startup() -> None:
    STORAGE_ROOT.mkdir(parents=True, exist_ok=True)
    UPLOADS_ROOT.mkdir(parents=True, exist_ok=True)
    JOBS_ROOT.mkdir(parents=True, exist_ok=True)


app.include_router(health.router)
app.include_router(documents.router)
app.include_router(index_jobs.router)
app.include_router(query.router)
app.include_router(legacy_router)


@app.get("/")
async def root() -> dict:
    return {
        "service": "GraphRAG Studio API",
        "version": API_VERSION,
        "docs": "/docs",
        "health": "/api/v1/health",
    }
