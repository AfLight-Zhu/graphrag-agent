#!/usr/bin/env python3
"""BridgePipeline MVP 入口。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from bridge_pipeline import run_bridge_pipeline

if sys.platform == "win32":
    import io

    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="BridgePipeline MVP：MinerU → LangExtract → KG")
    parser.add_argument(
        "--mineru-dir",
        default="../mineru-mvp/output/sample",
        help="MinerU 解压输出目录",
    )
    parser.add_argument(
        "--stem",
        default="sample",
        help="文档标识（用于输出目录命名）",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Bridge 输出目录，默认 bridge_src/output/{stem}",
    )
    parser.add_argument(
        "--config",
        default="extraction_config.json",
        help="LangExtract 抽取配置",
    )
    args = parser.parse_args()

    bridge_root = Path(__file__).resolve().parent
    mineru_dir = (bridge_root / args.mineru_dir).resolve()
    output_dir = Path(args.output).resolve() if args.output else None
    config_path = (bridge_root / args.config).resolve()

    print("=" * 70)
    print("  BridgePipeline MVP")
    print("=" * 70)
    print(f"MinerU 输入目录: {mineru_dir}")
    print(f"输出 stem: {args.stem}")

    try:
        result = run_bridge_pipeline(
            mineru_output_dir=mineru_dir,
            stem=args.stem,
            bridge_output_dir=output_dir,
            config_path=config_path,
        )
    except Exception as exc:
        print(f"[FAIL] {exc}")
        return 1

    print("\n[步骤完成] 适配层 → LangExtract → KG 构建")
    print(f"  manifest.json      : {result.manifest_path}")
    print(f"  lx_input.txt       : {result.lx_input_path}")
    print(f"  extractions.jsonl  : {result.extractions_path}")
    print(f"  nodes.json         : {result.nodes_path}")
    print(f"  edges.json         : {result.edges_path}")
    print(f"  bridge_index.json  : {result.bridge_index_path}")
    print(f"  耗时               : {result.elapsed_sec:.2f}s")
    print(f"  节点数             : {result.kg_stats['node_count']}")
    print(f"  边数               : {result.kg_stats['edge_count']}")
    print(f"  已溯源节点         : {result.kg_stats['grounded_node_count']}")

    print("\nbridge_index 摘要:")
    print(json.dumps(json.loads(result.bridge_index_path.read_text(encoding="utf-8")), ensure_ascii=False, indent=2))

    print("\n" + "=" * 70)
    print("  [SUCCESS] BridgePipeline MVP 完成")
    print("=" * 70)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
