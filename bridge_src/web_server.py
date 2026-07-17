"""BridgePipeline Web 服务：PDF 上传 + SSE 实时进度 + 知识图谱 API。"""

from __future__ import annotations

import asyncio
import json
import queue
import threading
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from full_pipeline import run_full_pipeline

BRIDGE_ROOT = Path(__file__).resolve().parent
UPLOAD_DIR = BRIDGE_ROOT / "uploads"
STATIC_DIR = BRIDGE_ROOT / "static"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
STATIC_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="BridgePipeline Visualizer", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_jobs: dict[str, dict[str, Any]] = {}


def _run_job(job_id: str, pdf_path: Path, stem: str) -> None:
    event_queue: queue.Queue = _jobs[job_id]["queue"]

    def on_event(payload: dict[str, Any]) -> None:
        event_queue.put(payload)

    try:
        result = run_full_pipeline(
            pdf_path,
            stem=stem,
            data_id=f"web-{job_id[:8]}",
            on_event=on_event,
        )
        _jobs[job_id]["result"] = result
        _jobs[job_id]["status"] = "done"
    except Exception as exc:
        _jobs[job_id]["status"] = "error"
        _jobs[job_id]["error"] = str(exc)
        event_queue.put({
            "stage": "error",
            "status": "error",
            "message": str(exc),
            "progress": 0,
        })
    finally:
        event_queue.put(None)


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.post("/api/upload")
async def upload_pdf(file: UploadFile = File(...)) -> dict[str, str]:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="仅支持 PDF 文件")

    job_id = uuid.uuid4().hex
    stem = Path(file.filename).stem
    save_path = UPLOAD_DIR / f"{job_id}_{file.filename}"

    content = await file.read()
    save_path.write_bytes(content)

    _jobs[job_id] = {
        "status": "running",
        "stem": stem,
        "pdf_path": str(save_path),
        "queue": queue.Queue(),
        "result": None,
        "error": None,
    }

    thread = threading.Thread(
        target=_run_job,
        args=(job_id, save_path, stem),
        daemon=True,
    )
    thread.start()

    return {"job_id": job_id, "stem": stem, "filename": file.filename}


@app.get("/api/jobs/{job_id}/events")
async def job_events(job_id: str) -> StreamingResponse:
    if job_id not in _jobs:
        raise HTTPException(status_code=404, detail="任务不存在")

    job = _jobs[job_id]
    event_queue: queue.Queue = job["queue"]

    async def event_stream():
        while True:
            try:
                item = await asyncio.to_thread(event_queue.get, timeout=120)
            except queue.Empty:
                yield f"data: {json.dumps({'stage': 'heartbeat', 'status': 'running', 'message': '处理中…'}, ensure_ascii=False)}\n\n"
                continue
            if item is None:
                break
            yield f"data: {json.dumps(item, ensure_ascii=False)}\n\n"
        final = {
            "stage": "stream_end",
            "status": job["status"],
            "error": job.get("error"),
        }
        yield f"data: {json.dumps(final, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/api/jobs/{job_id}/result")
async def job_result(job_id: str) -> dict[str, Any]:
    if job_id not in _jobs:
        raise HTTPException(status_code=404, detail="任务不存在")
    job = _jobs[job_id]
    if job["status"] == "running":
        raise HTTPException(status_code=202, detail="任务仍在运行")
    if job["status"] == "error":
        raise HTTPException(status_code=500, detail=job.get("error", "未知错误"))
    return job["result"]


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("web_server:app", host="0.0.0.0", port=8765, reload=False)
