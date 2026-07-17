"""MinerU 子进程 Worker（L0 文档解析）。"""

from __future__ import annotations

import os
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any

from app.config import mineru_python, mineru_script_dir

EmitFn = Callable[[str, dict[str, Any]], None]


def run_mineru_stage(
    input_file: Path,
    mineru_output_parent: Path,
    *,
    data_id: str | None = None,
    model_version: str | None = None,
    emit: EmitFn | None = None,
) -> Path:
    py = mineru_python()
    if not py.exists():
        raise FileNotFoundError(f"未找到 MinerU 解释器: {py}")

    script_dir = mineru_script_dir()
    run_mvp = script_dir / "run_mvp.py"
    if not run_mvp.exists():
        raise FileNotFoundError(f"未找到 MinerU 脚本: {run_mvp}")

    mineru_output_parent.mkdir(parents=True, exist_ok=True)
    resolved_model = model_version or "vlm"
    cmd = [
        str(py),
        str(run_mvp),
        "--input",
        str(input_file.resolve()),
        "--output",
        str(mineru_output_parent.resolve()),
        "--model-version",
        resolved_model,
    ]
    if data_id:
        cmd.extend(["--data-id", data_id])

    if emit:
        emit("mineru_started", {
            "message": "MinerU 云端解析已启动",
            "file": str(input_file),
            "model_version": resolved_model,
        })

    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"

    proc = subprocess.Popen(
        cmd,
        cwd=str(script_dir),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )
    assert proc.stdout is not None
    log_lines: list[str] = []
    for line in proc.stdout:
        line = line.rstrip()
        if line:
            log_lines.append(line)
            if emit:
                emit("mineru_log", {"line": line})
    proc.wait()
    if proc.returncode != 0:
        detail = "\n".join(log_lines[-20:]) if log_lines else "无日志输出"
        raise RuntimeError(f"MinerU 解析失败，退出码 {proc.returncode}\n{detail}")

    mineru_output_dir = mineru_output_parent / input_file.stem
    if not (mineru_output_dir / "full.md").exists():
        raise FileNotFoundError(f"MinerU 输出不完整: {mineru_output_dir}")

    if emit:
        emit("mineru_done", {"mineru_output_dir": str(mineru_output_dir)})
    return mineru_output_dir
