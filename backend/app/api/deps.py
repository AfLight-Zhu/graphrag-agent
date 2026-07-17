"""FastAPI 依赖注入。"""

from __future__ import annotations

from functools import lru_cache

from app import config
from app.services.document_store import DocumentStore
from app.services.index_orchestrator import IndexOrchestrator
from app.services.job_store import JobStore
from app.services.query_service import QueryService
from app.services.upload_service import UploadService


@lru_cache
def get_job_store() -> JobStore:
    return JobStore(config.JOBS_ROOT)


@lru_cache
def get_document_store() -> DocumentStore:
    return DocumentStore(config.UPLOADS_ROOT)


@lru_cache
def get_orchestrator() -> IndexOrchestrator:
    return IndexOrchestrator(get_job_store(), get_document_store())


@lru_cache
def get_upload_service() -> UploadService:
    return UploadService(get_document_store(), get_orchestrator())


@lru_cache
def get_query_service() -> QueryService:
    return QueryService(get_document_store())
