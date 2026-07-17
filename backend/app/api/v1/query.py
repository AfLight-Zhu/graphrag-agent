"""Agentic-RAG 问答 API。"""

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.api.deps import get_query_service

router = APIRouter(tags=["query"])


class QueryOptions(BaseModel):
    stream: bool = False
    include_trace: bool = True


class QueryRequest(BaseModel):
    document_id: str
    question: str
    job_id: str | None = None
    options: QueryOptions = Field(default_factory=QueryOptions)


@router.post("/api/v1/query")
async def query(req: QueryRequest) -> dict:
    return get_query_service().query(
        req.document_id,
        req.question,
        include_trace=req.options.include_trace,
    )
