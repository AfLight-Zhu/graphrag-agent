"""将 LangExtract JSONL + manifest 转为 GraphRAG 索引阶段产物。"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

KG_BUILD_VERSION = 2
KG_BUILD_META_FILE = ".kg_build_meta.json"


def _load_jsonl(path: Path) -> dict[str, Any]:
    lines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not lines:
        raise ValueError(f"JSONL 为空: {path}")
    return json.loads(lines[0])


def _find_block_provenance(manifest: dict[str, Any], text: str) -> dict[str, Any] | None:
    for page in manifest.get("pages", []):
        for block in page.get("blocks", []):
            block_text = block.get("text") or ""
            if text and text in block_text:
                return {
                    "page_idx": page.get("page_idx"),
                    "bbox_norm": block.get("bbox_norm"),
                    "block_type": block.get("type"),
                    "source_file": block.get("source_file"),
                }
    return None


def _edge_key(source: str, target: str, rel_type: str) -> tuple[str, str, str]:
    return (source, target, rel_type)


def _append_edge(
    edges: list[dict[str, Any]],
    seen: set[tuple[str, str, str]],
    source_id: str,
    target_id: str,
    rel_type: str,
    *,
    provenance: dict[str, Any] | None = None,
    properties: dict[str, Any] | None = None,
) -> None:
    if not source_id or not target_id or source_id == target_id:
        return
    key = _edge_key(source_id, target_id, rel_type)
    if key in seen:
        return
    seen.add(key)
    edges.append(
        {
            "source": source_id,
            "target": target_id,
            "type": rel_type,
            "properties": properties or {},
            "provenance": provenance or {"inferred": True},
        }
    )


def _resolve_node_id(name: str, name_to_id: dict[str, str]) -> str | None:
    if not name:
        return None
    name = name.strip()
    if name in name_to_id:
        return name_to_id[name]
    for node_name, node_id in name_to_id.items():
        if node_name in name or name in node_name:
            return node_id
    return None


def _guess_relation_type(a: dict[str, Any], b: dict[str, Any], block_text: str) -> str | None:
    a_name, b_name = a["name"], b["name"]
    if f"{a_name}与{b_name}合作" in block_text or f"{b_name}与{a_name}合作" in block_text:
        return "cooperates_with"
    if "合作开发" in block_text and a_name in block_text and b_name in block_text:
        return "cooperates_with"
    if "联合发布" in block_text and a_name in block_text and b_name in block_text:
        return "co_publish"
    if "利用" in block_text and a_name in block_text and b_name in block_text:
        return "uses"
    if "基于" in block_text and a_name in block_text and b_name in block_text:
        return "based_on"
    if "负责维护" in block_text or "负责" in block_text:
        if a_name in block_text and b_name in block_text:
            return "maintains"
    if "研究方向" in block_text or "研究" in block_text:
        if a["label"] in {"component", "organization"} and b["label"] == "concept":
            return "researches"
        if b["label"] in {"component", "organization"} and a["label"] == "concept":
            return "researches"
    if a["label"] == "concept" and b["label"] == "component":
        return "applied_in"
    if a["label"] == "component" and b["label"] == "concept":
        return "includes"
    if a["label"] == "configuration" and b["label"] in {"concept", "component"}:
        return "occurs_in"
    return "related_to"


def _directed_pair(a: dict[str, Any], b: dict[str, Any], rel_type: str, block_text: str) -> tuple[str, str]:
    a_name, b_name = a["name"], b["name"]
    if rel_type == "researches":
        if a["label"] in {"component", "organization"}:
            return a_name, b_name
        return b_name, a_name
    if rel_type == "applied_in":
        if a["label"] == "concept":
            return a_name, b_name
        return b_name, a_name
    if rel_type == "includes":
        if a["label"] == "component":
            return a_name, b_name
        return b_name, a_name
    if rel_type == "uses" and "利用" in block_text:
        idx_use = block_text.find("利用")
        idx_a = block_text.find(a_name)
        idx_b = block_text.find(b_name)
        if idx_a != -1 and idx_b != -1:
            if idx_a < idx_use < idx_b:
                return a_name, b_name
            if idx_b < idx_use < idx_a:
                return b_name, a_name
    if block_text.find(a_name) <= block_text.find(b_name):
        return a_name, b_name
    return b_name, a_name


def _infer_edges_from_text(
    text: str,
    nodes: list[dict[str, Any]],
    name_to_id: dict[str, str],
    *,
    provenance: dict[str, Any],
) -> list[dict[str, Any]]:
    if not text.strip():
        return []

    edges: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()
    present = [n for n in nodes if n["name"] in text]
    if len(present) < 2:
        return edges

    for i, a in enumerate(present):
        for b in present[i + 1 :]:
            rel_type = _guess_relation_type(a, b, text)
            if not rel_type:
                continue
            src_name, tgt_name = _directed_pair(a, b, rel_type, text)
            src_id = name_to_id.get(src_name)
            tgt_id = name_to_id.get(tgt_name)
            _append_edge(edges, seen, src_id, tgt_id, rel_type, provenance=provenance)

    for match in re.finditer(
        r"([\u4e00-\u9fffA-Za-z0-9·]+)与([\u4e00-\u9fffA-Za-z0-9·]+)合作",
        text,
    ):
        src_id = _resolve_node_id(match.group(1), name_to_id)
        tgt_id = _resolve_node_id(match.group(2), name_to_id)
        _append_edge(edges, seen, src_id, tgt_id, "cooperates_with", provenance=provenance)

    for match in re.finditer(
        r"([\u4e00-\u9fffA-Za-z0-9·]+)进入([\u4e00-\u9fffA-Za-z0-9·]+)",
        text,
    ):
        src_id = _resolve_node_id(match.group(1), name_to_id)
        tgt_id = _resolve_node_id(match.group(2), name_to_id)
        _append_edge(edges, seen, src_id, tgt_id, "studies_at", provenance=provenance)

    return edges


def _infer_edges_from_blocks(
    manifest: dict[str, Any],
    nodes: list[dict[str, Any]],
    name_to_id: dict[str, str],
) -> list[dict[str, Any]]:
    edges: list[dict[str, Any]] = []

    for page in manifest.get("pages", []):
        for block in page.get("blocks", []):
            block_text = block.get("text") or ""
            if not block_text.strip():
                continue

            provenance = {
                "page_idx": page.get("page_idx"),
                "block_type": block.get("type"),
                "source_file": block.get("source_file"),
                "inferred": "cooccurrence",
            }
            edges.extend(
                _infer_edges_from_text(block_text, nodes, name_to_id, provenance=provenance),
            )

    return edges


def _infer_edges_from_source_text(
    source_text: str,
    nodes: list[dict[str, Any]],
    name_to_id: dict[str, str],
) -> list[dict[str, Any]]:
    edges: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()
    provenance = {"inferred": "source_text"}

    chunks = [chunk.strip() for chunk in re.split(r"[\n。！？!?；;]+", source_text) if chunk.strip()]
    for chunk in chunks:
        for edge in _infer_edges_from_text(chunk, nodes, name_to_id, provenance=provenance):
            key = _edge_key(edge["source"], edge["target"], edge["type"])
            if key not in seen:
                seen.add(key)
                edges.append(edge)

    if not edges:
        edges.extend(
            _infer_edges_from_text(source_text, nodes, name_to_id, provenance=provenance),
        )

    return edges


def _fallback_related_edges(
    nodes: list[dict[str, Any]],
    name_to_id: dict[str, str],
    source_text: str,
) -> list[dict[str, Any]]:
    """当无法从文本推断关系时，至少建立文档级关联，避免孤立节点图谱。"""
    if len(nodes) < 2:
        return []

    edges: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()
    provenance = {"inferred": "document_fallback"}

    ranked = sorted(
        nodes,
        key=lambda n: (
            -(source_text.count(n["name"]) if n["name"] in source_text else 0),
            n["name"],
        ),
    )
    hub = ranked[0]
    hub_id = name_to_id.get(hub["name"])
    if not hub_id:
        return []

    for node in ranked[1:]:
        node_id = name_to_id.get(node["name"])
        rel_type = _guess_relation_type(hub, node, source_text) or "related_to"
        src_name, tgt_name = _directed_pair(hub, node, rel_type, source_text)
        _append_edge(
            edges,
            seen,
            name_to_id.get(src_name),
            name_to_id.get(tgt_name),
            rel_type,
            provenance=provenance,
        )

    if len(edges) < len(nodes) - 1:
        for i, a in enumerate(nodes):
            for b in nodes[i + 1 :]:
                rel_type = _guess_relation_type(a, b, source_text) or "related_to"
                src_name, tgt_name = _directed_pair(a, b, rel_type, source_text)
                _append_edge(
                    edges,
                    seen,
                    name_to_id.get(src_name),
                    name_to_id.get(tgt_name),
                    rel_type,
                    provenance=provenance,
                )

    return edges


def build_kg_outputs(
    extractions_jsonl: Path,
    manifest_path: Path,
    output_dir: Path,
) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    doc = _load_jsonl(extractions_jsonl)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    source_text = doc.get("text", "")

    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    node_index: dict[str, str] = {}
    name_to_id: dict[str, str] = {}
    edge_seen: set[tuple[str, str, str]] = set()

    for extraction in doc.get("extractions", []):
        cls = extraction.get("extraction_class", "entity")
        name = extraction.get("extraction_text", "")
        if not name:
            continue

        provenance = {
            "document_id": doc.get("document_id"),
            "mineru_uuid": manifest.get("mineru_uuid"),
            "source_stem": manifest.get("source_stem"),
            "char_interval": extraction.get("char_interval"),
            "alignment_status": extraction.get("alignment_status"),
        }

        block_prov = _find_block_provenance(manifest, name)
        if block_prov:
            provenance["block"] = block_prov
        elif name in source_text:
            provenance["grounding"] = "substring_match"
        else:
            provenance["grounding"] = "ungrounded"

        attributes = extraction.get("attributes") or {}

        if cls == "relationship":
            src_name = attributes.get("source") or attributes.get("subject")
            tgt_name = attributes.get("target") or attributes.get("object")
            rel_type = attributes.get("type") or attributes.get("relation") or "related_to"
            if src_name and tgt_name:
                src_id = _resolve_node_id(str(src_name), name_to_id)
                tgt_id = _resolve_node_id(str(tgt_name), name_to_id)
                _append_edge(
                    edges,
                    edge_seen,
                    src_id or str(src_name),
                    tgt_id or str(tgt_name),
                    str(rel_type),
                    provenance=provenance,
                    properties={k: v for k, v in attributes.items() if k not in {"source", "target", "subject", "object", "type", "relation"}},
                )
            continue

        node_id = f"{cls}:{name}"
        if node_id in node_index:
            continue
        node_index[node_id] = node_id
        name_to_id[name] = node_id
        nodes.append(
            {
                "id": node_id,
                "label": cls,
                "name": name,
                "properties": attributes,
                "provenance": provenance,
            }
        )

    inferred = _infer_edges_from_blocks(manifest, nodes, name_to_id)
    for edge in inferred:
        key = _edge_key(edge["source"], edge["target"], edge["type"])
        if key not in edge_seen:
            edge_seen.add(key)
            edges.append(edge)

    source_inferred = _infer_edges_from_source_text(source_text, nodes, name_to_id)
    for edge in source_inferred:
        key = _edge_key(edge["source"], edge["target"], edge["type"])
        if key not in edge_seen:
            edge_seen.add(key)
            edges.append(edge)

    if len(nodes) >= 2 and not edges:
        for edge in _fallback_related_edges(nodes, name_to_id, source_text):
            key = _edge_key(edge["source"], edge["target"], edge["type"])
            if key not in edge_seen:
                edge_seen.add(key)
                edges.append(edge)

    nodes_path = output_dir / "nodes.json"
    edges_path = output_dir / "edges.json"
    nodes_path.write_text(json.dumps(nodes, ensure_ascii=False, indent=2), encoding="utf-8")
    edges_path.write_text(json.dumps(edges, ensure_ascii=False, indent=2), encoding="utf-8")
    (output_dir / KG_BUILD_META_FILE).write_text(
        json.dumps({"version": KG_BUILD_VERSION}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    grounded_count = sum(
        1
        for n in nodes
        if n["provenance"].get("grounding") == "substring_match"
        or n["provenance"].get("block")
    )

    stats = {
        "node_count": len(nodes),
        "edge_count": len(edges),
        "extraction_count": len(doc.get("extractions", [])),
        "grounded_node_count": grounded_count,
        "ungrounded_node_count": len(nodes) - grounded_count,
        "extraction_classes": sorted({n["label"] for n in nodes}),
        "relation_types": sorted({e["type"] for e in edges}),
    }
    return {
        "nodes_path": nodes_path,
        "edges_path": edges_path,
        "stats": stats,
        "document": doc,
    }


def _load_kg_stats(bridge_dir: Path) -> dict[str, Any] | None:
    nodes_path = bridge_dir / "nodes.json"
    edges_path = bridge_dir / "edges.json"
    if not nodes_path.exists() or not edges_path.exists():
        return None
    nodes = json.loads(nodes_path.read_text(encoding="utf-8"))
    edges = json.loads(edges_path.read_text(encoding="utf-8"))
    return {
        "node_count": len(nodes),
        "edge_count": len(edges),
        "relation_types": sorted({e["type"] for e in edges}),
    }


def _needs_kg_rebuild(bridge_dir: Path) -> bool:
    extractions_path = bridge_dir / "extractions.jsonl"
    manifest_path = bridge_dir / "manifest.json"
    edges_path = bridge_dir / "edges.json"
    meta_path = bridge_dir / KG_BUILD_META_FILE
    if not extractions_path.exists() or not manifest_path.exists():
        return False
    if not edges_path.exists():
        return True
    existing = json.loads(edges_path.read_text(encoding="utf-8"))
    if not existing:
        return True
    if not meta_path.exists():
        return True
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    return meta.get("version") != KG_BUILD_VERSION


def _sync_kg_artifacts(bridge_dir: Path, stats: dict[str, Any]) -> None:
    bridge_index_path = bridge_dir / "bridge_index.json"
    if bridge_index_path.exists():
        bridge_index = json.loads(bridge_index_path.read_text(encoding="utf-8"))
        bridge_index["kg_summary"] = stats
        bridge_index_path.write_text(json.dumps(bridge_index, ensure_ascii=False, indent=2), encoding="utf-8")

    job_dir = bridge_dir.parent
    kg_index_dir = job_dir / "kg_index"
    if kg_index_dir.exists():
        from app.services.kg_index_builder import build_kg_index

        build_kg_index(bridge_dir, kg_index_dir)

    result_path = job_dir / "result.json"
    if result_path.exists():
        result_doc = json.loads(result_path.read_text(encoding="utf-8"))
        nodes = json.loads((bridge_dir / "nodes.json").read_text(encoding="utf-8"))
        edges = json.loads((bridge_dir / "edges.json").read_text(encoding="utf-8"))
        result_doc["nodes"] = nodes
        result_doc["edges"] = edges
        if "stats" in result_doc:
            result_doc["stats"].update(stats)
        if "bridge_index" in result_doc and isinstance(result_doc["bridge_index"], dict):
            result_doc["bridge_index"]["kg_summary"] = stats
        result_path.write_text(json.dumps(result_doc, ensure_ascii=False, indent=2), encoding="utf-8")


def ensure_kg_outputs(bridge_dir: Path) -> tuple[dict[str, Any] | None, bool]:
    """确保 KG 产物存在且为最新构建版本。返回 (stats, rebuilt)。"""
    if not _needs_kg_rebuild(bridge_dir):
        stats = _load_kg_stats(bridge_dir)
        return stats, False

    extractions_path = bridge_dir / "extractions.jsonl"
    manifest_path = bridge_dir / "manifest.json"
    if not extractions_path.exists() or not manifest_path.exists():
        return None, False

    result = build_kg_outputs(extractions_path, manifest_path, bridge_dir)
    stats = result["stats"]
    _sync_kg_artifacts(bridge_dir, stats)
    return stats, True


def rebuild_kg_if_needed(bridge_dir: Path) -> bool:
    """兼容旧调用：若 edges 为空或版本过旧则重新构建 KG。"""
    stats, rebuilt = ensure_kg_outputs(bridge_dir)
    return rebuilt and stats is not None


def build_bridge_index(
    manifest_path: Path,
    extractions_jsonl: Path,
    kg_stats: dict[str, Any],
    output_dir: Path,
    pipeline_meta: dict[str, Any],
) -> Path:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    doc = _load_jsonl(extractions_jsonl)

    bridge_index = {
        "schema_version": "1.0",
        "pipeline": "BridgePipeline",
        "stage": "graphrag_index",
        "source_stem": manifest.get("source_stem"),
        "document_id": doc.get("document_id"),
        "mineru_uuid": manifest.get("mineru_uuid"),
        "input_strategy": manifest.get("input_strategy"),
        "files": {
            "manifest": str(manifest_path),
            "lx_input": manifest.get("lx_input_file"),
            "extractions_jsonl": str(extractions_jsonl),
            "nodes": str(output_dir / "nodes.json"),
            "edges": str(output_dir / "edges.json"),
            "bridge_index": str(output_dir / "bridge_index.json"),
        },
        "mineru_summary": {
            "backend": manifest.get("layout_meta", {}).get("backend"),
            "version_name": manifest.get("layout_meta", {}).get("version_name"),
            "page_count_v2": manifest.get("page_count_v2"),
            "block_count_v1": manifest.get("block_count_v1"),
            "full_md_chars_normalized": manifest.get("full_md_chars_normalized"),
        },
        "langextract_summary": {
            "extraction_count": len(doc.get("extractions", [])),
            "text_chars": len(doc.get("text", "")),
        },
        "kg_summary": kg_stats,
        "pipeline_meta": pipeline_meta,
    }

    index_path = output_dir / "bridge_index.json"
    index_path.write_text(json.dumps(bridge_index, ensure_ascii=False, indent=2), encoding="utf-8")
    return index_path
