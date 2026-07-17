#!/usr/bin/env python3
"""BridgePipeline 输出校验。"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def verify_bridge_output(output_dir: Path) -> dict:
    output_dir = output_dir.resolve()
    checks: list[tuple[str, bool, str]] = []

    required_files = [
        "manifest.json",
        "lx_input.txt",
        "extractions.jsonl",
        "nodes.json",
        "edges.json",
        "bridge_index.json",
    ]

    for name in required_files:
        path = output_dir / name
        ok = path.exists() and path.stat().st_size > 0
        size = path.stat().st_size if path.exists() else 0
        checks.append((name, ok, f"size={size}B"))

    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    checks.append(
        (
            "manifest.mineru_uuid",
            bool(manifest.get("mineru_uuid")),
            str(manifest.get("mineru_uuid")),
        )
    )

    doc = json.loads(
        [l for l in (output_dir / "extractions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()][0]
    )
    extraction_count = len(doc.get("extractions", []))
    checks.append(
        (
            "extractions.count",
            extraction_count > 0,
            f"count={extraction_count}",
        )
    )

    nodes = json.loads((output_dir / "nodes.json").read_text(encoding="utf-8"))
    checks.append(("nodes.count", len(nodes) > 0, f"count={len(nodes)}"))

    index = json.loads((output_dir / "bridge_index.json").read_text(encoding="utf-8"))
    checks.append(
        (
            "bridge_index.schema",
            index.get("schema_version") == "1.0" and index.get("stage") == "graphrag_index",
            f"stage={index.get('stage')}",
        )
    )

    passed = all(ok for _, ok, _ in checks)
    return {"passed": passed, "checks": checks}


def main() -> int:
    output_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("output/sample")
    result = verify_bridge_output(output_dir)
    print("BridgePipeline 输出校验")
    print("=" * 60)
    for name, ok, detail in result["checks"]:
        status = "[PASS]" if ok else "[FAIL]"
        print(f"{status} {name}: {detail}")
    print("=" * 60)
    print("[PASS] 全部通过" if result["passed"] else "[FAIL] 存在失败项")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
