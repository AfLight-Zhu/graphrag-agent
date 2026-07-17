"""LangExtract 抽取步骤（独立子进程脚本）。"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

if sys.platform == "win32":
    import io

    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")


def _backend_root() -> Path:
    return Path(__file__).resolve().parent.parent.parent


sys.path.insert(0, str(_backend_root()))

from dotenv import load_dotenv

from app.config import resolve_llm_api_key

import langextract as lx
from langextract.providers.openai import OpenAILanguageModel


def _build_examples(config: dict) -> list[lx.data.ExampleData]:
    examples: list[lx.data.ExampleData] = []
    for item in config.get("examples", []):
        extractions = [
            lx.data.Extraction(
                extraction_class=e["extraction_class"],
                extraction_text=e["extraction_text"],
                attributes=e.get("attributes"),
            )
            for e in item.get("extractions", [])
        ]
        examples.append(lx.data.ExampleData(text=item["text"], extractions=extractions))
    return examples


def run_extraction(
    input_text_path: Path,
    config_path: Path,
    output_jsonl_path: Path,
    document_id: str | None = None,
) -> lx.data.AnnotatedDocument:
    load_dotenv(_backend_root() / ".env")

    api_key = resolve_llm_api_key()
    api_base = (
        os.getenv("OPENAI_BASE_URL")
        or os.getenv("OPENAI_API_BASE")
        or "https://api.deepseek.com"
    )
    if not api_key:
        raise RuntimeError(
            "未配置有效的 DEEPSEEK_API_KEY 或 OPENAI_API_KEY，"
            "请检查 backend/.env（占位符 your_deepseek_api_key 不会被使用）"
        )

    config = json.loads(config_path.read_text(encoding="utf-8"))
    text = input_text_path.read_text(encoding="utf-8")

    model = OpenAILanguageModel(
        model_id=config.get("model", os.getenv("DEEPSEEK_MODEL", "deepseek-chat")),
        api_key=api_key,
        base_url=api_base,
        temperature=config.get("temperature", 0.0),
        max_workers=config.get("max_workers", 1),
    )

    result = lx.extract(
        text_or_documents=text,
        prompt_description=config["prompt_description"],
        examples=_build_examples(config),
        model=model,
        fence_output=True,
        use_schema_constraints=False,
        max_char_buffer=config.get("max_char_buffer", 2000),
    )

    if document_id:
        result.document_id = document_id

    output_jsonl_path.parent.mkdir(parents=True, exist_ok=True)
    lx.io.save_annotated_documents(
        annotated_documents=[result],
        output_dir=str(output_jsonl_path.parent),
        output_name=output_jsonl_path.name,
        show_progress=False,
    )
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="GraphRAG LangExtract 抽取步骤")
    parser.add_argument("--input", required=True)
    parser.add_argument("--config", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--document-id", default=None)
    args = parser.parse_args()

    result = run_extraction(
        Path(args.input),
        Path(args.config),
        Path(args.output),
        document_id=args.document_id,
    )
    print(f"[PASS] 抽取完成: {len(result.extractions or [])} 个实体")
    print(f"[PASS] 输出文件: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
