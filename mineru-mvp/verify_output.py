"""校验 MinerU 解压结果是否符合 MVP 规范。"""

from __future__ import annotations

import json
from pathlib import Path


def _find_file(root: Path, pattern: str) -> Path | None:
    matches = list(root.rglob(pattern))
    return matches[0] if matches else None


def verify_extracted_output(output_dir: Path) -> dict:
    output_dir = output_dir.resolve()
    if not output_dir.exists():
        raise FileNotFoundError(f"输出目录不存在: {output_dir}")

    full_md = _find_file(output_dir, "full.md")
    content_list = next(output_dir.rglob("*_content_list.json"), None)
    content_list_v2 = next(output_dir.rglob("*_content_list_v2.json"), None)
    # 云端 Zip 中 middle.json 可能以 layout.json 或 *_middle.json 命名
    middle_json = next(output_dir.rglob("*_middle.json"), None)
    if middle_json is None:
        middle_json = output_dir / "layout.json" if (output_dir / "layout.json").exists() else None

    checks: list[tuple[str, bool, str]] = []

    if full_md and full_md.read_text(encoding="utf-8").strip():
        checks.append(("full.md", True, f"存在且非空 ({len(full_md.read_text(encoding='utf-8'))} 字符)"))
    else:
        checks.append(("full.md", False, "缺失或为空"))

    if content_list:
        blocks = json.loads(content_list.read_text(encoding="utf-8"))
        valid = (
            isinstance(blocks, list)
            and len(blocks) > 0
            and all("type" in block and "page_idx" in block and "bbox" in block for block in blocks)
        )
        checks.append(
            (
                "content_list.json",
                valid,
                f"块数量={len(blocks) if isinstance(blocks, list) else 0}",
            )
        )
    else:
        checks.append(("content_list.json", False, "未找到"))

    if content_list_v2:
        pages = json.loads(content_list_v2.read_text(encoding="utf-8"))
        valid = isinstance(pages, list) and len(pages) > 0 and isinstance(pages[0], list)
        checks.append(("content_list_v2.json", valid, f"页数={len(pages) if isinstance(pages, list) else 0}"))
    else:
        checks.append(("content_list_v2.json", False, "未找到"))

    if middle_json:
        middle = json.loads(middle_json.read_text(encoding="utf-8"))
        valid = all(key in middle for key in ("pdf_info", "_backend", "_version_name"))
        checks.append(
            (
                "middle.json / layout.json",
                valid,
                f"backend={middle.get('_backend')}, version={middle.get('_version_name')}",
            )
        )
    else:
        checks.append(("middle.json / layout.json", False, "未找到"))

    images_dir = next(output_dir.rglob("images"), None)
    if images_dir and images_dir.is_dir():
        image_count = len(list(images_dir.glob("*")))
        checks.append(("images/", True, f"图片数量={image_count}"))
    else:
        checks.append(("images/", True, "无图片目录（纯文本文档可接受）"))

    passed = all(item[1] for item in checks if item[0] != "images/")
    return {
        "passed": passed,
        "checks": [{"name": name, "ok": ok, "detail": detail} for name, ok, detail in checks],
        "paths": {
            "full_md": str(full_md) if full_md else None,
            "content_list": str(content_list) if content_list else None,
            "content_list_v2": str(content_list_v2) if content_list_v2 else None,
            "middle_json": str(middle_json) if middle_json else None,
        },
    }
