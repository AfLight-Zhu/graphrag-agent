"""索引任务 API。"""

from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter
from fastapi.responses import JSONResponse, StreamingResponse

from app.api.deps import get_job_store
from app.api.errors import ApiError

router = APIRouter(tags=["index-jobs"])


@router.get("/api/v1/index/jobs/{job_id}")
async def get_job(job_id: str) -> dict:
    record = get_job_store().get(job_id)
    if not record:
        raise ApiError("JOB_NOT_FOUND", f"索引任务不存在: {job_id}", 404)
    return record.to_status_dict()


@router.get("/api/v1/index/jobs/{job_id}/result")
async def get_job_result(job_id: str) -> dict:
    record = get_job_store().get(job_id)
    if not record:
        raise ApiError("JOB_NOT_FOUND", f"索引任务不存在: {job_id}", 404)
    if record.status != "completed" or not record.result:
        raise ApiError("JOB_NOT_COMPLETED", f"任务状态: {record.status}", 409)
    return record.result


@router.get("/api/v1/index/jobs/{job_id}/events")
async def stream_job_events(job_id: str) -> StreamingResponse:
    record = get_job_store().get(job_id)
    if not record:
        raise ApiError("JOB_NOT_FOUND", f"索引任务不存在: {job_id}", 404)

    async def event_generator():
        index = 0
        while True:
            rec = get_job_store().get(job_id)
            if not rec:
                break
            while index < len(rec.events):
                event = rec.events[index]
                index += 1
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
            if rec.status in {"completed", "failed"}:
                yield f"data: {json.dumps({'type': 'stream_end', 'data': {'status': rec.status}, 'ts': 0}, ensure_ascii=False)}\n\n"
                break
            await asyncio.sleep(0.4)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )
