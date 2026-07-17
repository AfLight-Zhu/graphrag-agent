"""任务状态存储（内存 + 文件持久化）。"""

from __future__ import annotations

import json
import threading
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class JobRecord:
    job_id: str
    status: str = "pending"
    created_at: float = field(default_factory=time.time)
    events: list[dict[str, Any]] = field(default_factory=list)
    result: dict[str, Any] | None = None
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "status": self.status,
            "created_at": self.created_at,
            "event_count": len(self.events),
            "result": self.result,
            "error": self.error,
        }


class JobStore:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)
        self._jobs: dict[str, JobRecord] = {}
        self._lock = threading.Lock()
        self._listeners: dict[str, list[threading.Event]] = {}

    def create_job(self) -> JobRecord:
        job_id = uuid.uuid4().hex[:12]
        record = JobRecord(job_id=job_id)
        with self._lock:
            self._jobs[job_id] = record
            self._listeners[job_id] = []
        (self.root / job_id).mkdir(parents=True, exist_ok=True)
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
            for listener in self._listeners.get(job_id, []):
                listener.set()

        event_file = self.root / job_id / "events.jsonl"
        with event_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(event, ensure_ascii=False) + "\n")

    def set_status(self, job_id: str, status: str) -> None:
        with self._lock:
            if job_id in self._jobs:
                self._jobs[job_id].status = status

    def set_result(self, job_id: str, result: dict[str, Any]) -> None:
        with self._lock:
            if job_id in self._jobs:
                self._jobs[job_id].result = result
                self._jobs[job_id].status = "completed"
        result_path = self.root / job_id / "result.json"
        result_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    def set_error(self, job_id: str, error: str) -> None:
        with self._lock:
            if job_id in self._jobs:
                self._jobs[job_id].error = error
                self._jobs[job_id].status = "failed"
        self.emit(job_id, "error", {"message": error})

    def wait_for_events(self, job_id: str, after_index: int, timeout: float = 30.0) -> None:
        event = threading.Event()
        with self._lock:
            self._listeners.setdefault(job_id, []).append(event)
        event.wait(timeout=timeout)
        with self._lock:
            listeners = self._listeners.get(job_id, [])
            if event in listeners:
                listeners.remove(event)
