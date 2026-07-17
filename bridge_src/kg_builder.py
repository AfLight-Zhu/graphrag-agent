"""将 LangExtract JSONL + manifest 转为 GraphRAG 索引阶段产物。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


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

        if cls == "relationship" and attributes.get("source") and attributes.get("target"):
            edges.append(
                {
                    "source": attributes["source"],
                    "target": attributes["target"],
                    "type": attributes.get("type", "related_to"),
                    "properties": {k: v for k, v in attributes.items() if k not in {"source", "target", "type"}},
                    "provenance": provenance,
                }
            )
            continue

        node_id = f"{cls}:{name}"
        if node_id in node_index:
            continue
        node_index[node_id] = node_id
        nodes.append(
            {
                "id": node_id,
                "label": cls,
                "name": name,
                "properties": attributes,
                "provenance": provenance,
            }
        )

    nodes_path = output_dir / "nodes.json"
    edges_path = output_dir / "edges.json"
    nodes_path.write_text(json.dumps(nodes, ensure_ascii=False, indent=2), encoding="utf-8")
    edges_path.write_text(json.dumps(edges, ensure_ascii=False, indent=2), encoding="utf-8")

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
    }
    return {
        "nodes_path": nodes_path,
        "edges_path": edges_path,
        "stats": stats,
        "document": doc,
    }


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
