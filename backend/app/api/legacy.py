"""兼容旧版 Pipeline API 别名。"""

from fastapi import APIRouter, File, UploadFile

from app.api.v1 import documents, index_jobs

router = APIRouter(tags=["legacy"])


@router.post("/api/pipeline/upload")
async def legacy_upload(file: UploadFile = File(...)) -> dict:
    return await documents.upload_document(file=file)


@router.get("/api/pipeline/jobs/{job_id}")
async def legacy_get_job(job_id: str) -> dict:
    return await index_jobs.get_job(job_id)


@router.get("/api/pipeline/jobs/{job_id}/result")
async def legacy_get_result(job_id: str) -> dict:
    return await index_jobs.get_job_result(job_id)


@router.get("/api/pipeline/jobs/{job_id}/events")
async def legacy_events(job_id: str):
    return await index_jobs.stream_job_events(job_id)
