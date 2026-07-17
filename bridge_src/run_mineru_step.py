"""MinerU 解析步骤：须在 mineru_mvp/.venv 中执行。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

MINERU_MVP = Path(__file__).resolve().parent.parent / "mineru-mvp"
sys.path.insert(0, str(MINERU_MVP))

from pipeline import run_pipeline  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="BridgePipeline MinerU 步骤")
    parser.add_argument("--input", required=True, help="输入 PDF 路径")
    parser.add_argument("--output", required=True, help="MinerU 输出根目录")
    parser.add_argument("--data-id", default=None, help="业务追踪 ID")
    args = parser.parse_args()

    input_pdf = Path(args.input).resolve()
    output_root = Path(args.output).resolve()
    output_root.mkdir(parents=True, exist_ok=True)

    result = run_pipeline(input_pdf, output_root, data_id=args.data_id)
    payload = {
        "event": "mineru_done",
        "output_dir": str(result.output_dir),
        "batch_id": result.batch_id,
        "elapsed_sec": round(result.elapsed_sec, 2),
        "verification": result.verification,
        "stem": input_pdf.stem,
    }
    print(json.dumps(payload, ensure_ascii=False))
    return 0 if result.verification.get("passed") else 1


if __name__ == "__main__":
    raise SystemExit(main())
