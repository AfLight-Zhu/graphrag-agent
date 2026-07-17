"""API 接口自动化测试。"""

from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import JOBS_ROOT, UPLOADS_ROOT
from app.main import app

client = TestClient(app)

SAMPLE_JOB_SRC = Path(__file__).resolve().parent.parent.parent / "bridge_src" / "jobs" / "f52948923aba"


@pytest.fixture(autouse=True)
def isolate_storage(tmp_path, monkeypatch):
    """每个测试使用独立 storage 目录。"""
    storage = tmp_path / "storage"
    uploads = storage / "uploads"
    jobs = storage / "jobs"
    uploads.mkdir(parents=True)
    jobs.mkdir(parents=True)
    monkeypatch.setattr("app.config.STORAGE_ROOT", storage)
    monkeypatch.setattr("app.config.UPLOADS_ROOT", uploads)
    monkeypatch.setattr("app.config.JOBS_ROOT", jobs)
    from app.api import deps
    deps.get_job_store.cache_clear()
    deps.get_document_store.cache_clear()
    deps.get_orchestrator.cache_clear()
    deps.get_upload_service.cache_clear()
    deps.get_query_service.cache_clear()
    yield


def test_health_endpoint():
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    data = res.json()
    assert "status" in data
    assert "version" in data
    assert "checks" in data
    assert "storage_writable" in data["checks"]


def test_root_endpoint():
    res = client.get("/")
    assert res.status_code == 200
    assert res.json()["service"] == "GraphRAG Studio API"


def test_list_documents_empty():
    res = client.get("/api/v1/documents")
    assert res.status_code == 200
    data = res.json()
    assert data["items"] == []
    assert data["total"] == 0


def test_upload_unsupported_format():
    res = client.post(
        "/api/v1/documents",
        files={"file": ("test.exe", b"fake", "application/octet-stream")},
    )
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "UNSUPPORTED_FORMAT"


def test_upload_file_too_large():
    big = b"x" * (201 * 1024 * 1024)
    res = client.post(
        "/api/v1/documents",
        files={"file": ("big.pdf", big, "application/pdf")},
    )
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "FILE_TOO_LARGE"


def test_document_not_found():
    res = client.get("/api/v1/documents/doc_nonexistent")
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "DOCUMENT_NOT_FOUND"


def test_job_not_found():
    res = client.get("/api/v1/index/jobs/nonexistent123")
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "JOB_NOT_FOUND"


def _seed_indexed_document() -> str:
    """从 MVP 样本 Job 种子数据，用于只读 API 测试。"""
    if not SAMPLE_JOB_SRC.exists():
        pytest.skip("MVP 样本 Job 不存在，跳过种子测试")

    doc_id = f"doc_{uuid.uuid4().hex[:12]}"
    job_id = "f52948923aba"

    doc_store = __import__("app.api.deps", fromlist=["get_document_store"]).get_document_store()
    job_store = __import__("app.api.deps", fromlist=["get_job_store"]).get_job_store()

    meta = {
        "document_id": doc_id,
        "source_stem": "sample",
        "original_filename": "sample.pdf",
        "content_type": "application/pdf",
        "file_size_bytes": 1024,
        "file_extension": ".pdf",
        "model_version": "vlm",
        "status": "indexed",
        "created_at": "2026-07-09T05:30:00Z",
        "indexed_at": "2026-07-09T05:30:18Z",
        "latest_job_id": job_id,
        "mineru_uuid": "790efced-6053-41e5-b9bf-75c7d820026a",
        "bridge_document_id": "sample_790efced-6053-41e5-b9bf-75c7d820026a",
        "stats": {"node_count": 9, "block_count": 8, "edge_count": 0},
    }
    doc_dir = UPLOADS_ROOT / doc_id
    doc_dir.mkdir(parents=True)
    (doc_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    (doc_dir / "original.pdf").write_bytes(b"%PDF-1.4 sample")
    doc_store._docs[doc_id] = meta
    doc_store._save_index()

    job_dest = JOBS_ROOT / job_id
    if job_dest.exists():
        shutil.rmtree(job_dest)
    shutil.copytree(SAMPLE_JOB_SRC, job_dest)

    result_path = job_dest / "result.json"
    if result_path.exists():
        result = json.loads(result_path.read_text(encoding="utf-8"))
    else:
        bridge = job_dest / "bridge"
        result = {
            "schema_version": "1.0",
            "job_id": job_id,
            "document_id": doc_id,
            "stage": "graphrag_query",
            "stats": {"node_count": 9, "edge_count": 0, "block_count": 8},
        }
    job_store._jobs[job_id] = __import__("app.services.job_store", fromlist=["JobRecord"]).JobRecord(
        job_id=job_id,
        document_id=doc_id,
        status="completed",
        stage="graphrag_query",
        result=result,
    )
    (job_dest / "job_meta.json").write_text(json.dumps({
        "job_id": job_id,
        "document_id": doc_id,
        "status": "completed",
        "stage": "graphrag_query",
    }, ensure_ascii=False), encoding="utf-8")

    kg_dir = job_dest / "kg_index"
    if not (kg_dir / "kg_index.json").exists() and (job_dest / "bridge").exists():
        from app.services.kg_index_builder import build_kg_index
        build_kg_index(job_dest / "bridge", kg_dir)

    return doc_id


def test_delete_document():
    doc_id = _seed_indexed_document()

    res = client.post(f"/api/v1/documents/{doc_id}/delete")
    assert res.status_code == 200
    body = res.json()
    assert body["deleted"] is True
    assert body["document_id"] == doc_id

    res = client.get(f"/api/v1/documents/{doc_id}")
    assert res.status_code == 404

    items = client.get("/api/v1/documents").json()["items"]
    assert all(item["document_id"] != doc_id for item in items)


def test_delete_document_via_http_delete():
    doc_id = _seed_indexed_document()

    res = client.delete(f"/api/v1/documents/{doc_id}")
    assert res.status_code == 200
    assert res.json()["deleted"] is True


def test_delete_document_not_found():
    res = client.post("/api/v1/documents/doc_nonexistent/delete")
    assert res.status_code == 404


def test_indexed_document_apis():
    doc_id = _seed_indexed_document()

    res = client.get(f"/api/v1/documents/{doc_id}")
    assert res.status_code == 200
    assert res.json()["status"] == "indexed"

    res = client.get(f"/api/v1/documents/{doc_id}/kg/nodes")
    assert res.status_code == 200
    nodes = res.json()
    assert isinstance(nodes, list)
    assert len(nodes) > 0

    res = client.get(f"/api/v1/documents/{doc_id}/kg/edges")
    assert res.status_code == 200
    edges = res.json()
    assert isinstance(edges, list)
    assert len(edges) > 0

    meta = client.get(f"/api/v1/documents/{doc_id}").json()
    assert meta["stats"]["edge_count"] > 0

    res = client.get(f"/api/v1/documents/{doc_id}/extractions")
    assert res.status_code == 200
    assert "extractions" in res.json()

    res = client.get(f"/api/v1/documents/{doc_id}/blocks")
    assert res.status_code == 200
    assert "blocks" in res.json()

    res = client.get(f"/api/v1/index/jobs/f52948923aba")
    assert res.status_code == 200
    assert res.json()["status"] == "completed"

    res = client.get(f"/api/v1/index/jobs/f52948923aba/result")
    assert res.status_code == 200


def test_query_indexed_document():
    doc_id = _seed_indexed_document()
    res = client.post("/api/v1/query", json={
        "document_id": doc_id,
        "question": "GraphRAG 使用了什么文档解析组件？",
        "options": {"include_trace": True},
    })
    assert res.status_code == 200
    data = res.json()
    assert "answer" in data
    assert "citations" in data
    assert data["document_id"] == doc_id


def test_legacy_pipeline_alias():
    res = client.get("/api/pipeline/jobs/nonexistent123")
    assert res.status_code == 404
