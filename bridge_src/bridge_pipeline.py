"""BridgePipeline 编排：MinerU 输出 → LangExtract → GraphRAG 索引产物。"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from kg_builder import build_bridge_index, build_kg_outputs
from mineru_adapter import adapt_mineru_output


@dataclass
class BridgeResult:
    stem: str
    output_dir: Path
    manifest_path: Path
    lx_input_path: Path
    extractions_path: Path
    nodes_path: Path
    edges_path: Path
    bridge_index_path: Path
    elapsed_sec: float
    kg_stats: dict


def _project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _langextract_python() -> Path:
    root = _project_root()
    if sys.platform == "win32":
        return root / "langextract_src" / ".venv" / "Scripts" / "python.exe"
    return root / "langextract_src" / ".venv" / "bin" / "python"


def run_bridge_pipeline(
    mineru_output_dir: Path,
    stem: str,
    bridge_output_dir: Path | None = None,
    config_path: Path | None = None,
) -> BridgeResult:
    started = time.time()
    bridge_root = Path(__file__).resolve().parent
    bridge_output_dir = bridge_output_dir or (bridge_root / "output" / stem)
    config_path = config_path or (bridge_root / "extraction_config.json")

    # Step 1: MinerU → 适配层
    adapted = adapt_mineru_output(mineru_output_dir, bridge_output_dir, stem)
    manifest_path = adapted["manifest"]
    lx_input_path = adapted["lx_input"]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    document_id = f"{stem}_{manifest.get('mineru_uuid', 'unknown')}"

    # Step 2: LangExtract 抽取（子进程，使用 langextract_src/.venv）
    extractions_path = bridge_output_dir / "extractions.jsonl"
    lx_python = _langextract_python()
    if not lx_python.exists():
        raise FileNotFoundError(f"未找到 LangExtract 解释器: {lx_python}")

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
        raise RuntimeError(
            "LangExtract 抽取失败\n"
            f"stdout:\n{proc.stdout}\n"
            f"stderr:\n{proc.stderr}"
        )

    # Step 3: KG 构建 + bridge_index
    kg_result = build_kg_outputs(extractions_path, manifest_path, bridge_output_dir)
    elapsed = time.time() - started
    bridge_index_path = build_bridge_index(
        manifest_path,
        extractions_path,
        kg_result["stats"],
        bridge_output_dir,
        pipeline_meta={
            "elapsed_sec": round(elapsed, 2),
            "langextract_python": str(lx_python),
            "config_path": str(config_path),
        },
    )

    return BridgeResult(
        stem=stem,
        output_dir=bridge_output_dir,
        manifest_path=manifest_path,
        lx_input_path=lx_input_path,
        extractions_path=extractions_path,
        nodes_path=kg_result["nodes_path"],
        edges_path=kg_result["edges_path"],
        bridge_index_path=bridge_index_path,
        elapsed_sec=elapsed,
        kg_stats=kg_result["stats"],
    )
