"""文档上传与资源 API。"""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, File, Form, UploadFile
from fastapi.responses import FileResponse

from app.api.deps import get_document_store, get_job_store, get_query_service, get_upload_service
from app.api.errors import ApiError
from app.config import JOBS_ROOT
from app.pipeline.kg_builder import ensure_kg_outputs

router = APIRouter(tags=["documents"])


def _job_bridge_dir(document_id: str, *, ensure_edges: bool = False) -> Path | None:
    store = get_document_store()
    meta = store.get(document_id)
    if not meta or not meta.get("latest_job_id"):
        return None
    bridge = JOBS_ROOT / meta["latest_job_id"] / "bridge"
    if not bridge.exists():
        return None
    if ensure_edges:
        stats, _rebuilt = ensure_kg_outputs(bridge)
        if stats:
            store.update(
                document_id,
                stats={
                    **(meta.get("stats") or {}),
                    "node_count": stats["node_count"],
                    "edge_count": stats["edge_count"],
                },
            )
    return bridge


@router.get("/api/v1/documents")
async def list_documents(status: str | None = None, limit: int = 20, offset: int = 0) -> dict:
    items, total = get_document_store().list_documents(status=status, limit=limit, offset=offset)
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.get("/api/v1/documents/{document_id}")
async def get_document(document_id: str) -> dict:
    meta = get_document_store().get(document_id)
    if not meta:
        raise ApiError("DOCUMENT_NOT_FOUND", f"文档不存在: {document_id}", 404)
    if meta.get("status") == "indexed":
        _job_bridge_dir(document_id, ensure_edges=True)
        meta = get_document_store().get(document_id) or meta
    return meta


@router.post("/api/v1/documents", status_code=202)
async def upload_document(
    file: UploadFile = File(...),
    model_version: str | None = Form(None),
    language: str | None = Form("ch"),
    enable_table: bool = Form(True),
    enable_formula: bool = Form(True),
    is_ocr: bool = Form(False),
    data_id: str | None = Form(None),
    auto_index: bool = Form(True),
) -> dict:
    if not file.filename:
        raise ApiError("INVALID_REQUEST", "缺少文件名", 400)
    content = await file.read()
    return get_upload_service().save_and_index(
        filename=file.filename,
        content=content,
        content_type=file.content_type,
        model_version=model_version,
        auto_index=auto_index,
    )


@router.post("/api/v1/documents/{document_id}/index", status_code=202)
async def reindex_document(document_id: str) -> dict:
    return get_upload_service().reindex(document_id, force=True)


@router.delete("/api/v1/documents/{document_id}")
async def delete_document(document_id: str) -> dict:
    return get_upload_service().delete_document(document_id)


@router.post("/api/v1/documents/{document_id}/delete")
async def delete_document_post(document_id: str) -> dict:
    """POST 别名：兼容部分环境对 DELETE 方法的限制。"""
    return get_upload_service().delete_document(document_id)


@router.get("/api/v1/documents/{document_id}/kg/nodes")
async def get_kg_nodes(document_id: str, label: str | None = None, q: str | None = None) -> list:
    bridge = _job_bridge_dir(document_id, ensure_edges=True)
    if not bridge:
        raise ApiError("DOCUMENT_NOT_INDEXED", "文档尚未完成索引", 409)
    nodes = json.loads((bridge / "nodes.json").read_text(encoding="utf-8"))
    if label:
        nodes = [n for n in nodes if n.get("label") == label]
    if q:
        ql = q.lower()
        nodes = [n for n in nodes if ql in n.get("name", "").lower()]
    return nodes


@router.get("/api/v1/documents/{document_id}/kg/edges")
async def get_kg_edges(document_id: str) -> list:
    bridge = _job_bridge_dir(document_id, ensure_edges=True)
    if not bridge:
        raise ApiError("DOCUMENT_NOT_INDEXED", "文档尚未完成索引", 409)
    return json.loads((bridge / "edges.json").read_text(encoding="utf-8"))


@router.get("/api/v1/documents/{document_id}/extractions")
async def get_extractions(document_id: str) -> dict:
    bridge = _job_bridge_dir(document_id, ensure_edges=True)
    if not bridge:
        raise ApiError("DOCUMENT_NOT_INDEXED", "文档尚未完成索引", 409)
    path = bridge / "extractions.jsonl"
    line = [l for l in path.read_text(encoding="utf-8").splitlines() if l.strip()][0]
    return json.loads(line)


@router.get("/api/v1/documents/{document_id}/blocks")
async def get_blocks(document_id: str, page_idx: int | None = None, q: str | None = None) -> dict:
    bridge = _job_bridge_dir(document_id, ensure_edges=True)
    if not bridge:
        raise ApiError("DOCUMENT_NOT_INDEXED", "文档尚未完成索引", 409)
    manifest = json.loads((bridge / "manifest.json").read_text(encoding="utf-8"))
    blocks = []
    for page in manifest.get("pages", []):
        if page_idx is not None and page.get("page_idx") != page_idx:
            continue
        for block in page.get("blocks", []):
            text = block.get("text", "")
            if q and q.lower() not in text.lower():
                continue
            blocks.append({
                "page_idx": page.get("page_idx", 0),
                "block_type": block.get("type", "paragraph"),
                "text": text,
                "bbox_norm": block.get("bbox_norm"),
                "source_file": block.get("source_file"),
            })
    meta = get_document_store().get(document_id)
    return {"document_id": document_id, "blocks": blocks, "bridge_document_id": meta.get("bridge_document_id") if meta else None}


@router.get("/api/v1/documents/{document_id}/content/markdown")
async def get_markdown(document_id: str, source: str = "mineru") -> dict:
    meta = get_document_store().get(document_id)
    if not meta:
        raise ApiError("DOCUMENT_NOT_FOUND", f"文档不存在: {document_id}", 404)
    job_id = meta.get("latest_job_id")
    if not job_id:
        raise ApiError("DOCUMENT_NOT_INDEXED", "文档尚未完成索引", 409)

    if source == "normalized":
        path = JOBS_ROOT / job_id / "bridge" / "lx_input.txt"
    else:
        mineru_dir = JOBS_ROOT / job_id / "mineru"
        md_files = list(mineru_dir.rglob("full.md"))
        path = md_files[0] if md_files else None

    if not path or not path.exists():
        raise ApiError("DOCUMENT_NOT_INDEXED", "Markdown 内容不存在", 409)
    return {"document_id": document_id, "source": source, "content": path.read_text(encoding="utf-8")}


@router.get("/api/v1/documents/{document_id}/file")
async def download_file(document_id: str) -> FileResponse:
    store = get_document_store()
    path = store.original_file_path(document_id)
    if not path or not path.exists():
        raise ApiError("DOCUMENT_NOT_FOUND", "原始文件不存在", 404)
    meta = store.get(document_id)
    filename = meta["original_filename"] if meta else path.name
    return FileResponse(path, filename=filename)
