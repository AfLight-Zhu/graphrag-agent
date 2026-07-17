"""文件上传与校验服务。"""

from __future__ import annotations

import mimetypes
import shutil
from pathlib import Path

from app.api.errors import ApiError
from app.config import ALLOWED_EXTENSIONS, MAX_UPLOAD_BYTES, resolve_model_version
from app.services.document_store import DocumentStore
from app.services.index_orchestrator import IndexOrchestrator


class UploadService:
    def __init__(self, document_store: DocumentStore, orchestrator: IndexOrchestrator) -> None:
        self.document_store = document_store
        self.orchestrator = orchestrator

    def validate_file(self, filename: str, size: int, model_version: str | None) -> str:
        ext = Path(filename).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise ApiError(
                "UNSUPPORTED_FORMAT",
                f"不支持的文件格式: {ext}",
                400,
                {"allowed_extensions": sorted(ALLOWED_EXTENSIONS)},
            )
        if size > MAX_UPLOAD_BYTES:
            raise ApiError("FILE_TOO_LARGE", "文件超过 200MB 限制", 400)

        resolved = resolve_model_version(filename, model_version)
        if ext in {".html", ".htm"} and resolved != "MinerU-HTML":
            raise ApiError(
                "INVALID_MODEL_VERSION",
                "HTML 文件必须使用 MinerU-HTML 模型",
                400,
            )
        return resolved

    def save_and_index(
        self,
        *,
        filename: str,
        content: bytes,
        content_type: str | None,
        model_version: str | None,
        auto_index: bool = True,
    ) -> dict:
        import os
        if not os.getenv("MINERU_API_TOKEN"):
            raise ApiError("MINERU_UNAVAILABLE", "MinerU Token 未配置", 503)

        resolved_mv = self.validate_file(filename, len(content), model_version)
        ext = Path(filename).suffix.lower()
        mime = content_type or mimetypes.guess_type(filename)[0] or "application/octet-stream"

        meta = self.document_store.create_document(
            original_filename=filename,
            content_type=mime,
            file_size_bytes=len(content),
            file_extension=ext,
            model_version=resolved_mv,
        )
        doc_id = meta["document_id"]
        dest = self.document_store.uploads_root / doc_id / f"original{ext}"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(content)

        job_id = None
        if auto_index:
            job_id = self.orchestrator.start_indexing(doc_id, dest)

        return {
            "document_id": doc_id,
            "job_id": job_id,
            "status": "running" if auto_index else "pending",
            "message": "文档已上传，Indexing 已启动" if auto_index else "文档已上传",
            "original_filename": filename,
            "file_extension": ext,
            "model_version": resolved_mv,
            "events_url": f"/api/v1/index/jobs/{job_id}/events" if job_id else None,
            "status_url": f"/api/v1/index/jobs/{job_id}" if job_id else None,
        }

    def reindex(self, document_id: str, *, force: bool = True) -> dict:
        import os
        if not os.getenv("MINERU_API_TOKEN"):
            raise ApiError("MINERU_UNAVAILABLE", "MinerU Token 未配置", 503)

        meta = self.document_store.get(document_id)
        if not meta:
            raise ApiError("DOCUMENT_NOT_FOUND", f"文档不存在: {document_id}", 404)

        original = self.document_store.original_file_path(document_id)
        if not original or not original.exists():
            raise ApiError("DOCUMENT_NOT_FOUND", "原始文件不存在", 404)

        self.document_store.update(document_id, status="running")
        job_id = self.orchestrator.start_indexing(document_id, original)
        return {
            "document_id": document_id,
            "job_id": job_id,
            "status": "running",
            "message": "重新索引已启动",
            "original_filename": meta["original_filename"],
            "file_extension": meta["file_extension"],
            "model_version": meta["model_version"],
            "events_url": f"/api/v1/index/jobs/{job_id}/events",
            "status_url": f"/api/v1/index/jobs/{job_id}",
        }

    def delete_document(self, document_id: str) -> dict:
        from app.config import JOBS_ROOT

        meta = self.document_store.get(document_id)
        if not meta:
            raise ApiError("DOCUMENT_NOT_FOUND", f"文档不存在: {document_id}", 404)

        if meta.get("status") == "running":
            raise ApiError("DOCUMENT_BUSY", "文档正在索引中，请稍后再删除", 409)

        job_id = meta.get("latest_job_id")
        deleted = self.document_store.delete(document_id)
        if not deleted:
            raise ApiError("DOCUMENT_NOT_FOUND", f"文档不存在: {document_id}", 404)

        job_deleted = False
        if job_id and not self.document_store.is_job_referenced(job_id):
            job_dir = JOBS_ROOT / job_id
            if job_dir.exists():
                shutil.rmtree(job_dir)
            job_deleted = self.orchestrator.job_store.delete(job_id)

        return {
            "document_id": document_id,
            "deleted": True,
            "job_id": job_id,
            "job_deleted": job_deleted,
        }
