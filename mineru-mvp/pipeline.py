"""MinerU 本地文档 → 云端解析 → 本地保存 Pipeline。"""

from __future__ import annotations

import shutil
import time
import zipfile
from dataclasses import dataclass
from pathlib import Path

from config import DEFAULT_OUTPUT_DIR, MINERU_MODEL_VERSION, validate_config
from mineru_client import MinerUClient
from verify_output import verify_extracted_output

SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".doc",
    ".docx",
    ".ppt",
    ".pptx",
    ".xls",
    ".xlsx",
    ".png",
    ".jpg",
    ".jpeg",
    ".jp2",
    ".webp",
    ".gif",
    ".bmp",
    ".html",
    ".htm",
}


@dataclass
class PipelineResult:
    input_file: Path
    output_dir: Path
    batch_id: str
    zip_path: Path
    full_zip_url: str
    elapsed_sec: float
    verification: dict


def _extract_zip(zip_path: Path, output_dir: Path) -> None:
    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as archive:
        archive.extractall(output_dir)


def run_pipeline(
    input_file: Path,
    output_dir: Path | None = None,
    *,
    data_id: str | None = None,
    model_version: str | None = None,
) -> PipelineResult:
    validate_config()
    input_file = input_file.resolve()
    output_dir = (output_dir or DEFAULT_OUTPUT_DIR).resolve()
    resolved_model = model_version or MINERU_MODEL_VERSION

    if not input_file.exists():
        raise FileNotFoundError(f"输入文件不存在: {input_file}")

    suffix = input_file.suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise ValueError(f"不支持的文件格式: {suffix}，支持: {supported}")

    client = MinerUClient(token=__import__("config").MINERU_API_TOKEN)
    started = time.time()

    print(f"[Pipeline] 加载本地文件: {input_file}")
    print(f"[Pipeline] 模型版本: {resolved_model}")
    print("[Pipeline] 申请上传链接并提交解析任务...")
    batch_id = client.submit_local_file(
        input_file,
        data_id=data_id,
        model_version=resolved_model,
    )
    print(f"[Pipeline] batch_id: {batch_id}")

    print("[Pipeline] 轮询解析结果...")
    task_result = client.poll_batch_until_done(batch_id)
    full_zip_url = task_result["full_zip_url"]

    zip_path = output_dir.parent / f"{input_file.stem}_result.zip"
    print(f"[Pipeline] 下载结果 Zip: {zip_path}")
    client.download_zip(full_zip_url, zip_path)

    extract_dir = output_dir / input_file.stem
    print(f"[Pipeline] 解压到: {extract_dir}")
    _extract_zip(zip_path, extract_dir)

    verification = verify_extracted_output(extract_dir)
    elapsed = time.time() - started

    return PipelineResult(
        input_file=input_file,
        output_dir=extract_dir,
        batch_id=batch_id,
        zip_path=zip_path,
        full_zip_url=full_zip_url,
        elapsed_sec=elapsed,
        verification=verification,
    )
