#!/usr/bin/env python3
"""MinerU 单次解析 CLI（供 BridgePipeline 子进程调用）。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pipeline import run_pipeline

if sys.platform == "win32":
    import io

    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="MinerU 单次 PDF 解析")
    parser.add_argument("--input", required=True, help="输入 PDF 路径")
    parser.add_argument("--output-dir", required=True, help="输出根目录")
    parser.add_argument("--data-id", default=None, help="业务追踪 ID")
    args = parser.parse_args()

    input_pdf = Path(args.input).resolve()
    output_root = Path(args.output_dir).resolve()
    output_root.mkdir(parents=True, exist_ok=True)

    result = run_pipeline(input_pdf, output_root, data_id=args.data_id)
    payload = {
        "input_pdf": str(result.input_pdf),
        "output_dir": str(result.output_dir),
        "batch_id": result.batch_id,
        "elapsed_sec": round(result.elapsed_sec, 2),
        "verification": result.verification,
    }
    print(json.dumps(payload, ensure_ascii=False))
    return 0 if result.verification.get("passed") else 1


if __name__ == "__main__":
    raise SystemExit(main())
