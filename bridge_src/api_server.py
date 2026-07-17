"""BridgePipeline Web API：PDF 上传、SSE 实时推送、图谱数据接口。"""

from __future__ import annotations

import asyncio
import json
import threading
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from full_pipeline import run_full_pipeline
from job_store import JobStore

BRIDGE_ROOT = Path(__file__).resolve().parent
JOBS_ROOT = BRIDGE_ROOT / "jobs"
UPLOADS_ROOT = BRIDGE_ROOT / "uploads"
WEB_ROOT = BRIDGE_ROOT / "web"

app = FastAPI(title="BridgePipeline Visualizer", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

job_store = JobStore(JOBS_ROOT)


def _run_pipeline_thread(job_id: str, pdf_path: Path) -> None:
    job_store.set_status(job_id, "running")

    def emit(event_type: str, data: dict) -> None:
        job_store.emit(job_id, event_type, data)

    try:
        result = run_full_pipeline(
            input_pdf=pdf_path,
            job_id=job_id,
            jobs_root=JOBS_ROOT,
            emit=emit,
        )
        payload = {
            "bridge_index": result.bridge_index,
            "extractions": result.extractions,
            "nodes": result.nodes,
            "edges": result.edges,
            "stats": {
                "total_elapsed_sec": round(result.total_elapsed_sec, 2),
                "mineru_elapsed_sec": round(result.mineru_elapsed_sec, 2),
                "node_count": len(result.nodes),
                "edge_count": len(result.edges),
                "extraction_count": len(result.extractions),
            },
        }
        job_store.set_result(job_id, payload)
    except Exception as exc:
        job_store.set_error(job_id, str(exc))


@app.post("/api/pipeline/upload")
async def upload_pdf(file: UploadFile = File(...)) -> dict:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="仅支持 PDF 文件上传")

    record = job_store.create_job()
    job_dir = UPLOADS_ROOT / record.job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = job_dir / f"{record.job_id}.pdf"

    content = await file.read()
    if len(content) > 200 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="文件超过 200MB 限制")
    pdf_path.write_bytes(content)

    job_store.emit(record.job_id, "uploaded", {"filename": file.filename, "size": len(content)})
    thread = threading.Thread(
        target=_run_pipeline_thread,
        args=(record.job_id, pdf_path),
        daemon=True,
    )
    thread.start()

    return {"job_id": record.job_id, "status": "running", "message": "Pipeline 已启动"}


@app.get("/api/pipeline/jobs/{job_id}")
async def get_job(job_id: str) -> dict:
    record = job_store.get(job_id)
    if not record:
        raise HTTPException(status_code=404, detail="任务不存在")
    return record.to_dict()


@app.get("/api/pipeline/jobs/{job_id}/result")
async def get_job_result(job_id: str) -> dict:
    record = job_store.get(job_id)
    if not record:
        raise HTTPException(status_code=404, detail="任务不存在")
    if record.status != "completed" or not record.result:
        raise HTTPException(status_code=409, detail=f"任务状态: {record.status}")
    return record.result


@app.get("/api/pipeline/jobs/{job_id}/events")
async def stream_job_events(job_id: str) -> StreamingResponse:
    record = job_store.get(job_id)
    if not record:
        raise HTTPException(status_code=404, detail="任务不存在")

    async def event_generator():
        index = 0
        while True:
            record = job_store.get(job_id)
            if not record:
                break
            while index < len(record.events):
                event = record.events[index]
                index += 1
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
            if record.status in {"completed", "failed"}:
                yield f"data: {json.dumps({'type': 'stream_end', 'data': {'status': record.status}, 'ts': 0}, ensure_ascii=False)}\n\n"
                break
            await asyncio.sleep(0.4)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )


@app.get("/")
async def index_page() -> FileResponse:
    return FileResponse(WEB_ROOT / "index.html")


if WEB_ROOT.exists():
    app.mount("/web", StaticFiles(directory=str(WEB_ROOT)), name="web")
