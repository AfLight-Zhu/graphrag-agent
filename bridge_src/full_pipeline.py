"""BridgePipeline 全链路编排：PDF → MinerU → LangExtract → KG。"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from bridge_pipeline import _langextract_python
from kg_builder import build_bridge_index, build_kg_outputs
from mineru_adapter import adapt_mineru_output


EmitFn = Callable[[str, dict[str, Any]], None]


@dataclass
class FullPipelineResult:
    job_id: str
    mineru_output_dir: Path
    bridge_output_dir: Path
    bridge_index_path: Path
    mineru_elapsed_sec: float
    bridge_elapsed_sec: float
    total_elapsed_sec: float
    bridge_index: dict[str, Any]
    extractions: list[dict[str, Any]]
    nodes: list[dict[str, Any]]
    edges: list[dict[str, Any]]
    kg_stats: dict[str, Any]


def _project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _mineru_python() -> Path:
    root = _project_root()
    if sys.platform == "win32":
        return root / "mineru_mvp" / ".venv" / "Scripts" / "python.exe"
    return root / "mineru_mvp" / ".venv" / "bin" / "python"


def run_mineru_stage(
    input_pdf: Path,
    mineru_output_parent: Path,
    *,
    data_id: str | None = None,
    emit: EmitFn | None = None,
) -> Path:
    mineru_python = _mineru_python()
    if not mineru_python.exists():
        raise FileNotFoundError(f"未找到 MinerU 解释器: {mineru_python}")

    run_mvp = _project_root() / "mineru-mvp" / "run_mvp.py"
    mineru_output_parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(mineru_python),
        str(run_mvp),
        "--input",
        str(input_pdf.resolve()),
        "--output",
        str(mineru_output_parent.resolve()),
    ]
    if data_id:
        cmd.extend(["--data-id", data_id])

    if emit:
        emit("mineru_started", {"message": "MinerU 云端解析已启动", "pdf": str(input_pdf)})

    proc = subprocess.Popen(
        cmd,
        cwd=str(_project_root() / "mineru-mvp"),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    assert proc.stdout is not None
    for line in proc.stdout:
        line = line.rstrip()
        if line and emit:
            emit("mineru_log", {"line": line})
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"MinerU 解析失败，退出码 {proc.returncode}")

    mineru_output_dir = mineru_output_parent / input_pdf.stem
    if not (mineru_output_dir / "full.md").exists():
        raise FileNotFoundError(f"MinerU 输出不完整: {mineru_output_dir}")

    if emit:
        emit("mineru_done", {"mineru_output_dir": str(mineru_output_dir)})
    return mineru_output_dir


def run_bridge_stages(
    mineru_output_dir: Path,
    stem: str,
    bridge_output_dir: Path,
    *,
    config_path: Path | None = None,
    emit: EmitFn | None = None,
) -> tuple[Path, Path, Path, Path, Path, dict[str, Any]]:
    bridge_root = Path(__file__).resolve().parent
    config_path = config_path or (bridge_root / "extraction_config.json")
    bridge_output_dir.mkdir(parents=True, exist_ok=True)

    if emit:
        emit("bridge_adapt_started", {"message": "读取 full.md，构建 manifest 与 lx_input.txt"})

    adapted = adapt_mineru_output(mineru_output_dir, bridge_output_dir, stem)
    manifest_path = adapted["manifest"]
    lx_input_path = adapted["lx_input"]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    document_id = f"{stem}_{manifest.get('mineru_uuid', 'unknown')}"

    if emit:
        emit(
            "bridge_adapt_done",
            {
                "document_id": document_id,
                "mineru_uuid": manifest.get("mineru_uuid"),
                "page_count_v2": manifest.get("page_count_v2"),
                "full_md_chars_normalized": manifest.get("full_md_chars_normalized"),
                "lx_input_preview": manifest.get("normalized_text_preview", ""),
            },
        )

    extractions_path = bridge_output_dir / "extractions.jsonl"
    if emit:
        emit("langextract_started", {"message": "LangExtract + DeepSeek 结构化抽取", "model": "deepseek-chat"})

    lx_python = _langextract_python()
    extract_script = bridge_root / "bridge_extract.py"
    cmd = [
        str(lx_python),
        str(extract_script),
        "--input",
        str(lx_input_path),
        "--config",
        str(config_path),
        "--output",
        str(extractions_path),
        "--document-id",
        document_id,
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
            emit(
                "extraction",
                {
                    "extraction_class": item.get("extraction_class"),
                    "extraction_text": item.get("extraction_text"),
                    "attributes": item.get("attributes"),
                    "char_interval": item.get("char_interval"),
                    "alignment_status": item.get("alignment_status"),
                },
            )

    if emit:
        emit("kg_build_started", {"message": "构建 nodes.json / edges.json / bridge_index.json"})

    kg_result = build_kg_outputs(extractions_path, manifest_path, bridge_output_dir)
    bridge_index_path = build_bridge_index(
        manifest_path,
        extractions_path,
        kg_result["stats"],
        bridge_output_dir,
        pipeline_meta={"config_path": str(config_path), "langextract_python": str(lx_python)},
    )

    if emit:
        emit("kg_done", kg_result["stats"])

    return (
        manifest_path,
        extractions_path,
        kg_result["nodes_path"],
        kg_result["edges_path"],
        bridge_index_path,
        kg_result,
    )


def run_full_pipeline(
    input_pdf: Path,
    job_id: str,
    jobs_root: Path,
    *,
    emit: EmitFn | None = None,
    config_path: Path | None = None,
) -> FullPipelineResult:
    started = time.time()
    stem = input_pdf.stem
    mineru_parent = jobs_root / job_id / "mineru"
    bridge_output_dir = jobs_root / job_id / "bridge"

    mineru_started = time.time()
    mineru_output_dir = run_mineru_stage(
        input_pdf,
        mineru_parent,
        data_id=f"bridge-{job_id}",
        emit=emit,
    )
    mineru_elapsed = time.time() - mineru_started

    bridge_started = time.time()
    _, extractions_path, nodes_path, edges_path, bridge_index_path, kg_result = run_bridge_stages(
        mineru_output_dir,
        stem,
        bridge_output_dir,
        config_path=config_path,
        emit=emit,
    )
    bridge_elapsed = time.time() - bridge_started

    doc = json.loads(
        [line for line in extractions_path.read_text(encoding="utf-8").splitlines() if line.strip()][0]
    )
    extractions = doc.get("extractions", [])
    nodes = json.loads(nodes_path.read_text(encoding="utf-8"))
    edges = json.loads(edges_path.read_text(encoding="utf-8"))
    bridge_index = json.loads(bridge_index_path.read_text(encoding="utf-8"))
    total_elapsed = time.time() - started

    if emit:
        emit(
            "completed",
            {
                "job_id": job_id,
                "document_id": bridge_index.get("document_id"),
                "elapsed_sec": round(total_elapsed, 2),
                "mineru_elapsed_sec": round(mineru_elapsed, 2),
                "bridge_elapsed_sec": round(bridge_elapsed, 2),
                "node_count": len(nodes),
                "edge_count": len(edges),
            },
        )

    return FullPipelineResult(
        job_id=job_id,
        mineru_output_dir=mineru_output_dir,
        bridge_output_dir=bridge_output_dir,
        bridge_index_path=bridge_index_path,
        mineru_elapsed_sec=mineru_elapsed,
        bridge_elapsed_sec=bridge_elapsed,
        total_elapsed_sec=total_elapsed,
        bridge_index=bridge_index,
        extractions=extractions,
        nodes=nodes,
        edges=edges,
        kg_stats=kg_result["stats"],
    )
