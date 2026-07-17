"""LangExtract 抽取步骤：须在 langextract_src/.venv 中执行。"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

import langextract as lx
from langextract.providers.openai import OpenAILanguageModel

if sys.platform == "win32":
    import io

    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")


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
    langextract_src = Path(__file__).resolve().parent.parent / "langextract_src"
    load_dotenv(langextract_src / ".env")

    api_key = os.getenv("OPENAI_API_KEY")
    api_base = (
        os.getenv("OPENAI_BASE_URL")
        or os.getenv("OPENAI_API_BASE")
        or "https://api.deepseek.com"
    )
    if not api_key:
        raise RuntimeError("未配置 OPENAI_API_KEY，请检查 langextract_src/.env")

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
    parser = argparse.ArgumentParser(description="BridgePipeline LangExtract 抽取步骤")
    parser.add_argument("--input", required=True, help="lx_input.txt 路径")
    parser.add_argument("--config", required=True, help="extraction_config.json 路径")
    parser.add_argument("--output", required=True, help="输出 JSONL 路径")
    parser.add_argument("--document-id", default=None, help="覆盖 document_id")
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
