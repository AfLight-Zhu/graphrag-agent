"""Indexing 编排服务（L0–L5 全链路）。"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.config import JOBS_ROOT
from app.services.document_store import DocumentStore
from app.services.job_store import JobStore
from app.services.kg_index_builder import build_kg_index
from app.workers.bridge_worker import run_bridge_stages
from app.workers.mineru_worker import run_mineru_stage


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class IndexOrchestrator:
    def __init__(self, job_store: JobStore, document_store: DocumentStore) -> None:
        self.job_store = job_store
        self.document_store = document_store

    def start_indexing(
        self,
        document_id: str,
        input_file: Path,
        *,
        job_id: str | None = None,
    ) -> str:
        meta = self.document_store.get(document_id)
        if not meta:
            raise ValueError(f"文档不存在: {document_id}")

        record = self.job_store.create_job(document_id)
        if job_id:
            existing = self.job_store.get(job_id)
            if existing:
                record = existing

        jid = record.job_id
        self.document_store.update(document_id, status="running", latest_job_id=jid)
        self.job_store.set_status(jid, "running")

        thread = threading.Thread(
            target=self._run_pipeline,
            args=(jid, document_id, input_file),
            daemon=True,
        )
        thread.start()
        return jid

    def _run_pipeline(self, job_id: str, document_id: str, input_file: Path) -> None:
        started = time.time()
        meta = self.document_store.get(document_id) or {}
        stem = meta.get("source_stem") or input_file.stem

        def emit(event_type: str, data: dict[str, Any]) -> None:
            self.job_store.emit(job_id, event_type, data)

        try:
            mineru_parent = JOBS_ROOT / job_id / "mineru"
            bridge_output_dir = JOBS_ROOT / job_id / "bridge"
            kg_index_dir = JOBS_ROOT / job_id / "kg_index"

            mineru_started = time.time()
            mineru_output_dir = run_mineru_stage(
                input_file,
                mineru_parent,
                data_id=f"graphrag-{job_id}",
                model_version=meta.get("model_version"),
                emit=emit,
            )
            mineru_elapsed = time.time() - mineru_started

            bridge_started = time.time()
            bridge_result = run_bridge_stages(
                mineru_output_dir,
                stem,
                bridge_output_dir,
                emit=emit,
            )
            bridge_elapsed = time.time() - bridge_started

            if emit:
                emit("kg_index_ready", {
                    "entity_count": len(bridge_result["nodes"]),
                    "block_count": bridge_result.get("block_count", 0),
                })

            kg_summary = build_kg_index(bridge_output_dir, kg_index_dir)
            total_elapsed = time.time() - started

            extraction_doc = bridge_result["extraction_doc"]
            stats = {
                "total_elapsed_sec": round(total_elapsed, 2),
                "mineru_elapsed_sec": round(mineru_elapsed, 2),
                "bridge_elapsed_sec": round(bridge_elapsed, 2),
                "node_count": len(bridge_result["nodes"]),
                "edge_count": len(bridge_result["edges"]),
                "extraction_count": len(extraction_doc.get("extractions", [])),
                "block_count": kg_summary["block_count"],
            }

            result = {
                "schema_version": "1.0",
                "job_id": job_id,
                "document_id": document_id,
                "stage": "graphrag_query",
                "bridge_index": bridge_result["bridge_index"],
                "kg_index_summary": {
                    "index_strategy": "kg_keyword_only",
                    "entity_count": kg_summary["entity_count"],
                    "block_count": kg_summary["block_count"],
                    "edge_count": kg_summary["edge_count"],
                },
                "extractions": extraction_doc,
                "nodes": bridge_result["nodes"],
                "edges": bridge_result["edges"],
                "stats": stats,
                "files": {
                    "bridge_index": str(bridge_result["bridge_index_path"]),
                    "kg_index": str(kg_index_dir / "kg_index.json"),
                    "manifest": str(bridge_result["manifest_path"]),
                },
            }

            self.job_store.set_result(job_id, result)
            bridge_doc_id = bridge_result["bridge_index"].get("document_id")
            mineru_uuid = bridge_result["bridge_index"].get("mineru_uuid")

            self.document_store.update(
                document_id,
                status="indexed",
                indexed_at=_utc_now(),
                latest_job_id=job_id,
                bridge_document_id=bridge_doc_id,
                mineru_uuid=mineru_uuid,
                stats={
                    "node_count": stats["node_count"],
                    "edge_count": stats["edge_count"],
                    "block_count": stats["block_count"],
                },
            )

            emit("completed", {
                "job_id": job_id,
                "document_id": document_id,
                "elapsed_sec": stats["total_elapsed_sec"],
                "node_count": stats["node_count"],
            })
        except Exception as exc:
            self.job_store.set_error(job_id, str(exc))
            self.document_store.update(document_id, status="failed")
