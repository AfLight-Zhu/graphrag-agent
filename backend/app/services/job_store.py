"""任务状态存储（内存 + 文件持久化）。"""

from __future__ import annotations

import json
import shutil
import threading
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class JobRecord:
    job_id: str
    document_id: str
    status: str = "pending"
    stage: str | None = None
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    events: list[dict[str, Any]] = field(default_factory=list)
    result: dict[str, Any] | None = None
    error: str | None = None
    stats: dict[str, Any] | None = None

    def touch(self) -> None:
        self.updated_at = time.time()

    def to_status_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "document_id": self.document_id,
            "status": self.status,
            "stage": self.stage,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "event_count": len(self.events),
            "error": self.error,
            "stats": self.stats,
        }


class JobStore:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)
        self._jobs: dict[str, JobRecord] = {}
        self._lock = threading.Lock()
        self._load_existing()

    def _load_existing(self) -> None:
        for job_dir in self.root.iterdir():
            if not job_dir.is_dir():
                continue
            meta_path = job_dir / "job_meta.json"
            if not meta_path.exists():
                continue
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            record = JobRecord(
                job_id=meta["job_id"],
                document_id=meta["document_id"],
                status=meta.get("status", "pending"),
                stage=meta.get("stage"),
                created_at=meta.get("created_at", time.time()),
                updated_at=meta.get("updated_at", time.time()),
                error=meta.get("error"),
                stats=meta.get("stats"),
            )
            events_path = job_dir / "events.jsonl"
            if events_path.exists():
                record.events = [
                    json.loads(line)
                    for line in events_path.read_text(encoding="utf-8").splitlines()
                    if line.strip()
                ]
            result_path = job_dir / "result.json"
            if result_path.exists():
                record.result = json.loads(result_path.read_text(encoding="utf-8"))
            self._jobs[record.job_id] = record

    def _persist_meta(self, record: JobRecord) -> None:
        job_dir = self.root / record.job_id
        job_dir.mkdir(parents=True, exist_ok=True)
        meta = {
            "job_id": record.job_id,
            "document_id": record.document_id,
            "status": record.status,
            "stage": record.stage,
            "created_at": record.created_at,
            "updated_at": record.updated_at,
            "error": record.error,
            "stats": record.stats,
        }
        (job_dir / "job_meta.json").write_text(
            json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def create_job(self, document_id: str) -> JobRecord:
        job_id = uuid.uuid4().hex[:12]
        record = JobRecord(job_id=job_id, document_id=document_id)
        with self._lock:
            self._jobs[job_id] = record
        (self.root / job_id).mkdir(parents=True, exist_ok=True)
        self._persist_meta(record)
        return record

    def get(self, job_id: str) -> JobRecord | None:
        with self._lock:
            return self._jobs.get(job_id)

    def emit(self, job_id: str, event_type: str, data: dict[str, Any]) -> None:
        event = {"type": event_type, "data": data, "ts": time.time()}
        with self._lock:
            record = self._jobs.get(job_id)
            if not record:
                return
            record.events.append(event)
            record.touch()
        event_file = self.root / job_id / "events.jsonl"
        with event_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(event, ensure_ascii=False) + "\n")

    def set_status(self, job_id: str, status: str) -> None:
        with self._lock:
            record = self._jobs.get(job_id)
            if record:
                record.status = status
                record.touch()
        self._persist_meta(self._jobs[job_id])

    def set_stage(self, job_id: str, stage: str | None) -> None:
        with self._lock:
            record = self._jobs.get(job_id)
            if record:
                record.stage = stage
                record.touch()
        if job_id in self._jobs:
            self._persist_meta(self._jobs[job_id])

    def set_stats(self, job_id: str, stats: dict[str, Any]) -> None:
        with self._lock:
            record = self._jobs.get(job_id)
            if record:
                record.stats = stats
                record.touch()
        if job_id in self._jobs:
            self._persist_meta(self._jobs[job_id])

    def set_result(self, job_id: str, result: dict[str, Any]) -> None:
        with self._lock:
            record = self._jobs.get(job_id)
            if record:
                record.result = result
                record.status = "completed"
                record.stage = result.get("stage", "graphrag_query")
                record.stats = result.get("stats")
                record.touch()
        result_path = self.root / job_id / "result.json"
        result_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        if job_id in self._jobs:
            self._persist_meta(self._jobs[job_id])

    def set_error(self, job_id: str, error: str, code: str = "INTERNAL_ERROR") -> None:
        with self._lock:
            record = self._jobs.get(job_id)
            if record:
                record.error = error
                record.status = "failed"
                record.touch()
        self.emit(job_id, "error", {"message": error, "code": code})
        if job_id in self._jobs:
            self._persist_meta(self._jobs[job_id])

    def list_by_document(self, document_id: str) -> list[JobRecord]:
        with self._lock:
            return [r for r in self._jobs.values() if r.document_id == document_id]

    def delete(self, job_id: str) -> bool:
        with self._lock:
            record = self._jobs.pop(job_id, None)
        if not record:
            return False
        job_dir = self.root / job_id
        if job_dir.exists():
            shutil.rmtree(job_dir)
        return True
