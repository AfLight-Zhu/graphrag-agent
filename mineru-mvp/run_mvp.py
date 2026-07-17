"""MinerU MVP 测试入口：本地 PDF → 云端解析 → 保存结果。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from config import DEFAULT_INPUT_PDF, DEFAULT_OUTPUT_DIR
from create_sample_pdf import create_sample_pdf
from pipeline import run_pipeline


def main() -> int:
    parser = argparse.ArgumentParser(description="MinerU 云端精准解析 MVP 测试")
    parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_INPUT_PDF,
        help="本地 PDF 文件路径（默认: samples/sample.pdf）",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="解析结果输出目录（默认: output/）",
    )
    parser.add_argument(
        "--data-id",
        default="graphrag-mvp-test",
        help="业务追踪 ID，可选",
    )
    parser.add_argument(
        "--model-version",
        default=None,
        help="MinerU 模型版本（vlm / pipeline / MinerU-HTML）",
    )
    parser.add_argument(
        "--ensure-sample",
        action="store_true",
        help="若 sample.pdf 不存在则自动生成",
    )
    args = parser.parse_args()

    input_file = args.input
    if args.ensure_sample or not input_file.exists():
        print(f"[MVP] 生成示例 PDF: {input_file}")
        create_sample_pdf(input_file)

    try:
        result = run_pipeline(
            input_file,
            args.output,
            data_id=args.data_id,
            model_version=args.model_version,
        )
    except Exception as exc:
        print(f"[MVP] 执行失败: {exc}", file=sys.stderr)
        return 1

    print("\n========== MVP 执行完成 ==========")
    print(f"输入文件:   {result.input_file}")
    print(f"batch_id:   {result.batch_id}")
    print(f"耗时:       {result.elapsed_sec:.1f}s")
    print(f"Zip 文件:   {result.zip_path}")
    print(f"解压目录:   {result.output_dir}")
    print(f"下载链接:   {result.full_zip_url}")

    print("\n---------- 输出校验 ----------")
    for check in result.verification["checks"]:
        status = "PASS" if check["ok"] else "FAIL"
        print(f"[{status}] {check['name']}: {check['detail']}")

    if result.verification["passed"]:
        print("\n[MVP] 全部必检项通过。")
        return 0

    full_md_ok = any(
        check["ok"] and check["name"] == "full.md"
        for check in result.verification["checks"]
    )
    if full_md_ok:
        print("\n[MVP] 核心产物 full.md 已通过，继续后续流程。")
        return 0

    print("\n[MVP] 部分必检项未通过，请检查输出目录。", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
