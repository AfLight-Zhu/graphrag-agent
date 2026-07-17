"""Agentic-RAG 问答服务。"""

from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated, Any, Literal

from app.api.errors import ApiError
from app.config import JOBS_ROOT
from app.services.document_store import DocumentStore
from app.services.kg_index_builder import KGIndex


@dataclass
class KGBlock:
    page_idx: int
    block_type: str
    text: str
    bbox_norm: list
    source_file: str


def _load_kg_index(document_id: str, document_store: DocumentStore) -> KGIndex:
    meta = document_store.get(document_id)
    if not meta:
        raise ApiError("DOCUMENT_NOT_FOUND", f"文档不存在: {document_id}", 404)
    if meta.get("status") != "indexed":
        raise ApiError("DOCUMENT_NOT_INDEXED", "文档尚未完成索引", 409)

    job_id = meta.get("latest_job_id")
    if not job_id:
        raise ApiError("DOCUMENT_NOT_INDEXED", "文档无索引任务记录", 409)

    kg_path = JOBS_ROOT / job_id / "kg_index" / "kg_index.json"
    if not kg_path.exists():
        bridge_dir = JOBS_ROOT / job_id / "bridge"
        if bridge_dir.exists():
            from app.services.kg_index_builder import build_kg_index
            build_kg_index(bridge_dir, JOBS_ROOT / job_id / "kg_index")
        else:
            raise ApiError("DOCUMENT_NOT_INDEXED", "KG 索引不存在", 409)

    catalog = json.loads(kg_path.read_text(encoding="utf-8"))
    bridge_index_path = JOBS_ROOT / job_id / "bridge" / "bridge_index.json"
    bridge_index = json.loads(bridge_index_path.read_text(encoding="utf-8"))
    manifest_path = JOBS_ROOT / job_id / "bridge" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    lx_input_path = JOBS_ROOT / job_id / "bridge" / "lx_input.txt"

    from app.services.kg_index_builder import KGEntity
    entities = [
        KGEntity(
            node_id=e["id"],
            label=e["label"],
            name=e["name"],
            properties=e.get("properties") or {},
            provenance=e.get("provenance") or {},
        )
        for e in catalog.get("entities", [])
    ]
    blocks = [
        KGBlock(
            page_idx=b["page_idx"],
            block_type=b.get("block_type", "unknown"),
            text=b["text"],
            bbox_norm=b.get("bbox_norm") or [],
            source_file=b.get("source_file", ""),
        )
        for b in catalog.get("blocks", [])
    ]

    return KGIndex(
        bridge_index=bridge_index,
        manifest=manifest,
        lx_input=lx_input_path.read_text(encoding="utf-8") if lx_input_path.exists() else "",
        entities=entities,
        blocks=blocks,
        edges=catalog.get("edges", []),
        index_dir=kg_path.parent,
    )


def _tokenize(text: str) -> set[str]:
    return {t.lower() for t in re.findall(r"[\w\u4e00-\u9fff]+", text) if len(t) > 1}


def _search_entities(kg: KGIndex, query: str, top_k: int = 5) -> list[dict[str, Any]]:
    q_tokens = _tokenize(query)
    scored: list[tuple[float, Any]] = []
    for entity in kg.entities:
        haystack = " ".join([
            entity.name, entity.label,
            json.dumps(entity.properties, ensure_ascii=False),
        ]).lower()
        score = sum(1 for t in q_tokens if t in haystack)
        if query.lower() in entity.name.lower():
            score += 3
        if score > 0:
            scored.append((score, entity))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [
        {
            "node_id": e.node_id,
            "name": e.name,
            "label": e.label,
            "properties": e.properties,
            "provenance": e.provenance,
            "score": s,
        }
        for s, e in scored[:top_k]
    ]


def _search_blocks(kg: KGIndex, query: str, top_k: int = 5) -> list[dict[str, Any]]:
    q_tokens = _tokenize(query)
    scored: list[tuple[float, KGBlock]] = []
    for block in kg.blocks:
        haystack = block.text.lower()
        score = sum(1 for t in q_tokens if t in haystack)
        if query.lower() in haystack:
            score += 2
        if score > 0:
            scored.append((score, block))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [
        {
            "page_idx": b.page_idx,
            "block_type": b.block_type,
            "text": b.text,
            "bbox_norm": b.bbox_norm,
            "score": s,
        }
        for s, b in scored[:top_k]
    ]


def _build_citations(entities: list[dict], blocks: list[dict]) -> list[dict[str, Any]]:
    citations: list[dict[str, Any]] = []
    for item in entities:
        prov = item.get("provenance") or {}
        block = prov.get("block")
        citations.append({
            "node_id": item.get("node_id"),
            "name": item.get("name", ""),
            "document_id": prov.get("document_id"),
            "source_stem": prov.get("source_stem"),
            "char_interval": prov.get("char_interval"),
            "retrieval_source": "entity_search",
            "block": block,
        })
    for item in blocks[:2]:
        citations.append({
            "node_id": None,
            "name": item.get("text", "")[:80],
            "document_id": None,
            "source_stem": None,
            "char_interval": None,
            "retrieval_source": "block_search",
            "block": {
                "page_idx": item.get("page_idx"),
                "bbox_norm": item.get("bbox_norm"),
                "block_type": item.get("block_type"),
            },
        })
    return citations[:5]


def _keyword_answer(kg: KGIndex, question: str, entities: list[dict], blocks: list[dict]) -> str:
    if entities:
        names = ", ".join(e["name"] for e in entities[:3])
        roles = []
        for e in entities[:3]:
            role = (e.get("properties") or {}).get("role")
            if role:
                roles.append(f"{e['name']}（{role}）")
        detail = "；".join(roles) if roles else names
        return f"根据文档知识图谱分析，与「{question}」相关的实体包括：{detail}。"
    if blocks:
        snippet = blocks[0].get("text", "")[:200]
        return f"根据文档内容：{snippet}"
    return "未在知识图谱中找到相关信息，请尝试换个问法。"


def _try_agentic_query(kg: KGIndex, question: str) -> dict[str, Any] | None:
    """尝试 LangGraph Agentic-RAG；失败时返回 None 以降级到关键词检索。"""
    from app.config import resolve_llm_api_key

    api_key = resolve_llm_api_key()
    if not api_key:
        return None
    try:
        from langchain.chat_models import init_chat_model
        from langchain.messages import HumanMessage
        from langchain.tools import tool
        from langgraph.graph import END, START, MessagesState, StateGraph
        from langgraph.prebuilt import ToolNode
        from pydantic import BaseModel, Field
    except ImportError:
        return None

    _kg = kg

    @tool
    def search_entities(query: str, label: str = "") -> str:
        """在知识图谱中按关键词搜索实体，可按 label 过滤类型。"""
        results = _search_entities(_kg, query, top_k=5)
        if label:
            results = [r for r in results if r.get("label") == label]
        return json.dumps(results, ensure_ascii=False)

    @tool
    def search_blocks(query: str, top_k: int = 5) -> str:
        """在文档布局块中按关键词搜索相关文本片段。"""
        return json.dumps(_search_blocks(_kg, query, top_k=top_k), ensure_ascii=False)

    @tool
    def get_kg_summary() -> str:
        """返回当前文档知识图谱的统计摘要。"""
        return json.dumps({
            "entity_count": len(_kg.entities),
            "block_count": len(_kg.blocks),
            "document_id": _kg.bridge_index.get("document_id"),
        }, ensure_ascii=False)

    tools = [search_entities, search_blocks, get_kg_summary]
    model = init_chat_model("deepseek:deepseek-chat", temperature=0.0)

    class AgentState(MessagesState):
        retrieval_attempts: Annotated[int, lambda _o, n: n]
        citations: Annotated[list, lambda o, n: o + n]

    def generate_query_or_respond(state: AgentState):
        response = model.bind_tools(tools).invoke(state["messages"])
        return {"messages": [response]}

    def generate_answer(state: AgentState):
        question = state["messages"][0].content
        context = state["messages"][-1].content
        prompt = (
            f"你是 GraphRAG 助手。仅根据检索上下文回答问题，简洁准确。\n"
            f"问题：{question}\n<context>\n{context}\n</context>"
        )
        response = model.invoke([{"role": "user", "content": prompt}])
        citations: list[dict] = []
        try:
            data = json.loads(context)
            items = data if isinstance(data, list) else [data]
            citations = _build_citations(
                [i for i in items if i.get("node_id")],
                [i for i in items if i.get("text")],
            )
        except json.JSONDecodeError:
            pass
        return {"messages": [response], "citations": citations}

    def route(state):
        last = state["messages"][-1]
        if getattr(last, "tool_calls", None):
            return "tools"
        return END

    try:
        workflow = StateGraph(AgentState)
        workflow.add_node("generate_query_or_respond", generate_query_or_respond)
        workflow.add_node("retrieve", ToolNode(tools))
        workflow.add_node("generate_answer", generate_answer)
        workflow.add_edge(START, "generate_query_or_respond")
        workflow.add_conditional_edges("generate_query_or_respond", route, {"tools": "retrieve", END: END})
        workflow.add_edge("retrieve", "generate_answer")
        workflow.add_edge("generate_answer", END)
        graph = workflow.compile()

        result = graph.invoke({
            "messages": [HumanMessage(content=question)],
            "retrieval_attempts": 0,
            "citations": [],
        })
        answer_msg = result["messages"][-1]
        answer = answer_msg.content if hasattr(answer_msg, "content") else str(answer_msg)
        return {
            "answer": answer,
            "citations": result.get("citations", []),
            "retrieval_trace": {
                "attempts": result.get("retrieval_attempts", 0),
                "message_count": len(result["messages"]),
                "tools_called": ["search_entities", "search_blocks"],
            },
        }
    except Exception:
        return None


class QueryService:
    def __init__(self, document_store: DocumentStore) -> None:
        self.document_store = document_store

    def query(
        self,
        document_id: str,
        question: str,
        *,
        include_trace: bool = True,
    ) -> dict[str, Any]:
        if not question.strip():
            raise ApiError("INVALID_REQUEST", "问题不能为空", 400)

        started = time.time()
        kg = _load_kg_index(document_id, self.document_store)

        agent_result = _try_agentic_query(kg, question)
        if agent_result:
            answer = agent_result["answer"]
            citations = agent_result["citations"]
            trace = agent_result.get("retrieval_trace") if include_trace else None
        else:
            entities = _search_entities(kg, question)
            blocks = _search_blocks(kg, question)
            answer = _keyword_answer(kg, question, entities, blocks)
            citations = _build_citations(entities, blocks)
            trace = {
                "attempts": 0,
                "message_count": 1,
                "tools_called": ["search_entities", "search_blocks"],
                "mode": "keyword_fallback",
            } if include_trace else None

        meta = self.document_store.get(document_id)
        job_id = meta.get("latest_job_id") if meta else None

        return {
            "schema_version": "1.0",
            "document_id": document_id,
            "job_id": job_id,
            "question": question,
            "answer": answer,
            "citations": citations,
            "retrieval_trace": trace,
            "elapsed_sec": round(time.time() - started, 2),
        }
