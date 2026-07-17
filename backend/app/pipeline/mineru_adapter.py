"""MinerU 输出适配器：生成 BridgePipeline 输入契约文件。"""

from __future__ import annotations

import json
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import Any


class _TableTextParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._rows: list[list[str]] = []
        self._current_row: list[str] = []
        self._cell_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "tr":
            self._current_row = []
        elif tag in ("td", "th"):
            self._cell_parts = []

    def handle_endtag(self, tag: str) -> None:
        if tag in ("td", "th"):
            self._current_row.append("".join(self._cell_parts).strip())
        elif tag == "tr" and self._current_row:
            self._rows.append(self._current_row)

    def handle_data(self, data: str) -> None:
        self._cell_parts.append(data)

    @property
    def rows(self) -> list[list[str]]:
        return self._rows


def _html_table_to_text(html: str) -> str:
    parser = _TableTextParser()
    parser.feed(html)
    if not parser.rows:
        return html
    lines = [" | ".join(row) for row in parser.rows]
    return "\n".join(lines)


def normalize_full_md_text(raw: str) -> str:
    """将 full.md 中的 HTML 表格转为纯文本，便于 LangExtract 抽取。"""
    def replacer(match: re.Match[str]) -> str:
        return _html_table_to_text(match.group(0))

    return re.sub(r"<table>.*?</table>", replacer, raw, flags=re.DOTALL | re.IGNORECASE)


def _find_uuid_prefix(output_dir: Path) -> str | None:
    for path in output_dir.glob("*_content_list.json"):
        return path.name.split("_content_list.json")[0]
    return None


def _extract_block_text(block: dict[str, Any]) -> str:
    block_type = block.get("type", "")
    content = block.get("content", {})

    if block_type == "title":
        parts = content.get("title_content", [])
    elif block_type == "paragraph":
        parts = content.get("paragraph_content", [])
    elif block_type == "table":
        return content.get("html", "")
    else:
        return json.dumps(content, ensure_ascii=False)

    texts: list[str] = []
    for part in parts:
        if isinstance(part, dict) and part.get("type") == "text":
            texts.append(str(part.get("content", "")))
    return " ".join(texts).strip()


def build_manifest(
    mineru_output_dir: Path,
    stem: str,
    input_strategy: str = "full_md",
) -> dict[str, Any]:
    mineru_output_dir = mineru_output_dir.resolve()
    full_md_path = mineru_output_dir / "full.md"
    if not full_md_path.exists():
        raise FileNotFoundError(f"缺少 full.md: {mineru_output_dir}")

    raw_text = full_md_path.read_text(encoding="utf-8")
    normalized_text = normalize_full_md_text(raw_text)
    uuid_prefix = _find_uuid_prefix(mineru_output_dir)

    content_list_path = (
        mineru_output_dir / f"{uuid_prefix}_content_list.json"
        if uuid_prefix
        else next(mineru_output_dir.glob("*_content_list.json"), None)
    )
    content_list_v2_path = (
        mineru_output_dir / f"{uuid_prefix}_content_list_v2.json"
        if uuid_prefix
        else next(mineru_output_dir.glob("*_content_list_v2.json"), None)
    )
    layout_path = mineru_output_dir / "layout.json"

    pages: list[dict[str, Any]] = []
    if content_list_v2_path and content_list_v2_path.exists():
        v2_pages = json.loads(content_list_v2_path.read_text(encoding="utf-8"))
        for page_idx, page_blocks in enumerate(v2_pages):
            blocks = []
            for block in page_blocks:
                blocks.append(
                    {
                        "type": block.get("type"),
                        "text": _extract_block_text(block),
                        "bbox_norm": block.get("bbox"),
                        "source_file": content_list_v2_path.name,
                    }
                )
            pages.append({"page_idx": page_idx, "blocks": blocks})

    layout_meta: dict[str, Any] = {}
    if layout_path.exists():
        layout = json.loads(layout_path.read_text(encoding="utf-8"))
        layout_meta = {
            "backend": layout.get("_backend"),
            "version_name": layout.get("_version_name"),
            "page_count": len(layout.get("pdf_info", [])),
            "page_sizes": [
                page.get("page_size")
                for page in layout.get("pdf_info", [])
                if page.get("page_size")
            ],
        }

    block_count_v1 = 0
    if content_list_path and content_list_path.exists():
        v1_blocks = json.loads(content_list_path.read_text(encoding="utf-8"))
        block_count_v1 = len(v1_blocks) if isinstance(v1_blocks, list) else 0

    images_dir = mineru_output_dir / "images"
    image_count = len(list(images_dir.glob("*"))) if images_dir.exists() else 0

    return {
        "schema_version": "1.0",
        "source_stem": stem,
        "mineru_output_dir": str(mineru_output_dir),
        "mineru_uuid": uuid_prefix,
        "input_strategy": input_strategy,
        "full_md_path": str(full_md_path),
        "full_md_chars_raw": len(raw_text),
        "full_md_chars_normalized": len(normalized_text),
        "content_list_file": content_list_path.name if content_list_path else None,
        "content_list_v2_file": content_list_v2_path.name if content_list_v2_path else None,
        "layout_file": layout_path.name if layout_path.exists() else None,
        "block_count_v1": block_count_v1,
        "page_count_v2": len(pages),
        "image_count": image_count,
        "layout_meta": layout_meta,
        "pages": pages,
        "normalized_text_preview": normalized_text[:200],
    }


def adapt_mineru_output(
    mineru_output_dir: Path,
    bridge_output_dir: Path,
    stem: str,
) -> dict[str, Path]:
    bridge_output_dir.mkdir(parents=True, exist_ok=True)

    manifest = build_manifest(mineru_output_dir, stem)
    raw_text = Path(manifest["full_md_path"]).read_text(encoding="utf-8")
    normalized_text = normalize_full_md_text(raw_text)

    lx_input_path = bridge_output_dir / "lx_input.txt"
    manifest_path = bridge_output_dir / "manifest.json"
    lx_input_path.write_text(normalized_text, encoding="utf-8")
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    manifest["lx_input_file"] = str(lx_input_path)
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    return {
        "manifest": manifest_path,
        "lx_input": lx_input_path,
    }
