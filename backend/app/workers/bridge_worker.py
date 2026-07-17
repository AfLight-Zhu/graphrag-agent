"""Bridge Worker（L1–L4：适配 → LangExtract → KG 构建）。"""

from __future__ import annotations

import json
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any

from app.config import EXTRACTION_CONFIG, langextract_python
from app.pipeline.kg_builder import build_bridge_index, build_kg_outputs
from app.pipeline.mineru_adapter import adapt_mineru_output

EmitFn = Callable[[str, dict[str, Any]], None]


def run_bridge_stages(
    mineru_output_dir: Path,
    stem: str,
    bridge_output_dir: Path,
    *,
    config_path: Path | None = None,
    emit: EmitFn | None = None,
) -> dict[str, Any]:
    config_path = config_path or EXTRACTION_CONFIG
    bridge_output_dir.mkdir(parents=True, exist_ok=True)

    if emit:
        emit("bridge_adapt_started", {"message": "读取 full.md，构建 manifest 与 lx_input.txt"})

    adapted = adapt_mineru_output(mineru_output_dir, bridge_output_dir, stem)
    manifest_path = adapted["manifest"]
    lx_input_path = adapted["lx_input"]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    document_id = f"{stem}_{manifest.get('mineru_uuid', 'unknown')}"

    if emit:
        emit("bridge_adapt_done", {
            "document_id": document_id,
            "mineru_uuid": manifest.get("mineru_uuid"),
            "page_count_v2": manifest.get("page_count_v2"),
        })

    extractions_path = bridge_output_dir / "extractions.jsonl"
    if emit:
        emit("langextract_started", {"model": "deepseek-chat", "message": "LangExtract 结构化抽取"})

    lx_python = langextract_python()
    if not lx_python.exists():
        raise FileNotFoundError(f"未找到 LangExtract 解释器: {lx_python}")

    extract_script = Path(__file__).resolve().parent.parent / "pipeline" / "bridge_extract.py"
    cmd = [
        str(lx_python),
        str(extract_script),
        "--input", str(lx_input_path),
        "--config", str(config_path),
        "--output", str(extractions_path),
        "--document-id", document_id,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(f"LangExtract 抽取失败\n{proc.stdout}\n{proc.stderr}")
    if emit and proc.stdout.strip():
        emit("langextract_log", {"line": proc.stdout.strip()})

    doc = json.loads(
        [line for line in extractions_path.read_text(encoding="utf-8").splitlines() if line.strip()][0]
    )
    if emit:
        emit("langextract_done", {"extraction_count": len(doc.get("extractions", []))})
        for item in doc.get("extractions", []):
            emit("extraction", {
                "extraction_class": item.get("extraction_class"),
                "extraction_text": item.get("extraction_text"),
                "attributes": item.get("attributes"),
                "char_interval": item.get("char_interval"),
                "alignment_status": item.get("alignment_status"),
            })

    if emit:
        emit("kg_build_started", {"message": "构建 nodes.json / edges.json / bridge_index.json"})

    kg_result = build_kg_outputs(extractions_path, manifest_path, bridge_output_dir)
    bridge_index_path = build_bridge_index(
        manifest_path,
        extractions_path,
        kg_result["stats"],
        bridge_output_dir,
        pipeline_meta={"config_path": str(config_path)},
    )

    if emit:
        emit("kg_done", kg_result["stats"])

    nodes = json.loads(kg_result["nodes_path"].read_text(encoding="utf-8"))
    edges = json.loads(kg_result["edges_path"].read_text(encoding="utf-8"))
    bridge_index = json.loads(bridge_index_path.read_text(encoding="utf-8"))

    return {
        "manifest_path": manifest_path,
        "extractions_path": extractions_path,
        "nodes": nodes,
        "edges": edges,
        "bridge_index": bridge_index,
        "bridge_index_path": bridge_index_path,
        "extraction_doc": doc,
        "kg_stats": kg_result["stats"],
        "block_count": manifest.get("page_count_v2", 0),
    }
