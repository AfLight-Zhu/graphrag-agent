"""文档元数据存储（文件契约）。"""

from __future__ import annotations

import json
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class DocumentStore:
    def __init__(self, uploads_root: Path) -> None:
        self.uploads_root = uploads_root
        self.uploads_root.mkdir(parents=True, exist_ok=True)
        self._index_path = uploads_root / "documents_index.json"
        self._docs: dict[str, dict[str, Any]] = {}
        self._load()

    def _load(self) -> None:
        if self._index_path.exists():
            data = json.loads(self._index_path.read_text(encoding="utf-8"))
            self._docs = data.get("documents", {})
        else:
            for doc_dir in self.uploads_root.iterdir():
                if not doc_dir.is_dir() or doc_dir.name.startswith("."):
                    continue
                meta_path = doc_dir / "meta.json"
                if meta_path.exists():
                    meta = json.loads(meta_path.read_text(encoding="utf-8"))
                    self._docs[meta["document_id"]] = meta
            self._save_index()

    def _save_index(self) -> None:
        self._index_path.write_text(
            json.dumps({"documents": self._docs}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def _save_meta(self, meta: dict[str, Any]) -> None:
        doc_dir = self.uploads_root / meta["document_id"]
        doc_dir.mkdir(parents=True, exist_ok=True)
        (doc_dir / "meta.json").write_text(
            json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def create_document(
        self,
        *,
        original_filename: str,
        content_type: str,
        file_size_bytes: int,
        file_extension: str,
        model_version: str,
    ) -> dict[str, Any]:
        document_id = f"doc_{uuid.uuid4().hex[:12]}"
        source_stem = Path(original_filename).stem
        meta = {
            "document_id": document_id,
            "source_stem": source_stem,
            "original_filename": original_filename,
            "content_type": content_type,
            "file_size_bytes": file_size_bytes,
            "file_extension": file_extension.lower(),
            "model_version": model_version,
            "status": "pending",
            "created_at": _utc_now(),
            "indexed_at": None,
            "latest_job_id": None,
            "mineru_uuid": None,
            "bridge_document_id": None,
            "stats": {},
        }
        self._docs[document_id] = meta
        self._save_meta(meta)
        self._save_index()
        return meta

    def get(self, document_id: str) -> dict[str, Any] | None:
        return self._docs.get(document_id)

    def update(self, document_id: str, **fields: Any) -> dict[str, Any] | None:
        meta = self._docs.get(document_id)
        if not meta:
            return None
        meta.update(fields)
        self._save_meta(meta)
        self._save_index()
        return meta

    def is_job_referenced(self, job_id: str, *, exclude_document_id: str | None = None) -> bool:
        for doc_id, meta in self._docs.items():
            if exclude_document_id and doc_id == exclude_document_id:
                continue
            if meta.get("latest_job_id") == job_id:
                return True
        return False

    def delete(self, document_id: str) -> dict[str, Any] | None:
        meta = self._docs.pop(document_id, None)
        if not meta:
            return None

        doc_dir = self.uploads_root / document_id
        if doc_dir.exists():
            shutil.rmtree(doc_dir)

        self._save_index()
        return meta

    def list_documents(
        self,
        *,
        status: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        items = list(self._docs.values())
        if status:
            items = [d for d in items if d.get("status") == status]
        items.sort(key=lambda d: d.get("created_at", ""), reverse=True)
        total = len(items)
        return items[offset : offset + limit], total

    def original_file_path(self, document_id: str) -> Path | None:
        doc_dir = self.uploads_root / document_id
        if not doc_dir.exists():
            return None
        for path in doc_dir.iterdir():
            if path.name.startswith("original."):
                return path
        return None

    def job_artifacts_dir(self, document_id: str, job_id: str) -> Path | None:
        meta = self.get(document_id)
        if not meta or not meta.get("latest_job_id"):
            return None
        from app.config import JOBS_ROOT
        job_dir = JOBS_ROOT / job_id
        return job_dir if job_dir.exists() else None
