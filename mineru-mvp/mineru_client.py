"""MinerU 云端精准解析 API v4 客户端。"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import requests

from config import (
    MINERU_BASE_URL,
    MINERU_DEFAULT_LANGUAGE,
    MINERU_MODEL_VERSION,
    MINERU_POLL_INTERVAL_SEC,
    MINERU_POLL_TIMEOUT_SEC,
)


class MinerUAPIError(Exception):
    def __init__(self, message: str, code: int | None = None, payload: dict | None = None):
        super().__init__(message)
        self.code = code
        self.payload = payload or {}


class MinerUClient:
    TERMINAL_STATES = {"done", "failed"}

    def __init__(self, token: str, base_url: str = MINERU_BASE_URL):
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            }
        )

    def _request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        response = self.session.request(method, url, timeout=kwargs.pop("timeout", 60), **kwargs)
        response.raise_for_status()
        body = response.json()
        if body.get("code") != 0:
            raise MinerUAPIError(body.get("msg", "MinerU API 请求失败"), body.get("code"), body)
        return body

    def apply_upload_urls(
        self,
        file_names: list[str],
        *,
        data_ids: list[str] | None = None,
        model_version: str = MINERU_MODEL_VERSION,
        language: str = MINERU_DEFAULT_LANGUAGE,
    ) -> tuple[str, list[str]]:
        files = []
        for index, name in enumerate(file_names):
            item: dict[str, str] = {"name": name}
            if data_ids and index < len(data_ids) and data_ids[index]:
                item["data_id"] = data_ids[index]
            files.append(item)

        body = self._request(
            "POST",
            "/api/v4/file-urls/batch",
            json={
                "files": files,
                "model_version": model_version,
                "language": language,
                "enable_formula": True,
                "enable_table": True,
            },
        )
        data = body["data"]
        return data["batch_id"], data["file_urls"]

    def upload_file(self, upload_url: str, file_path: Path) -> None:
        with file_path.open("rb") as file_obj:
            response = requests.put(upload_url, data=file_obj, timeout=120)
        response.raise_for_status()

    def submit_local_file(
        self,
        file_path: Path,
        *,
        data_id: str | None = None,
        model_version: str = MINERU_MODEL_VERSION,
    ) -> str:
        file_path = file_path.resolve()
        if not file_path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")

        batch_id, upload_urls = self.apply_upload_urls(
            [file_path.name],
            data_ids=[data_id] if data_id else None,
            model_version=model_version,
        )
        if not upload_urls:
            raise MinerUAPIError("未返回上传链接", payload={"batch_id": batch_id})

        self.upload_file(upload_urls[0], file_path)
        return batch_id

    def get_batch_result(self, batch_id: str) -> dict[str, Any]:
        body = self._request("GET", f"/api/v4/extract-results/batch/{batch_id}")
        return body["data"]

    def poll_batch_until_done(
        self,
        batch_id: str,
        *,
        poll_interval_sec: int = MINERU_POLL_INTERVAL_SEC,
        timeout_sec: int = MINERU_POLL_TIMEOUT_SEC,
    ) -> dict[str, Any]:
        deadline = time.time() + timeout_sec
        last_state = ""

        while time.time() < deadline:
            data = self.get_batch_result(batch_id)
            results = data.get("extract_result") or []
            if not results:
                time.sleep(poll_interval_sec)
                continue

            result = results[0]
            state = result.get("state", "")
            if state != last_state:
                progress = result.get("extract_progress") or {}
                if state == "running" and progress:
                    print(
                        f"[MinerU] 解析中: {progress.get('extracted_pages', 0)}/"
                        f"{progress.get('total_pages', '?')} 页"
                    )
                else:
                    print(f"[MinerU] 任务状态: {state}")
                last_state = state

            if state == "done":
                return result
            if state == "failed":
                raise MinerUAPIError(result.get("err_msg") or "解析失败", payload=result)

            time.sleep(poll_interval_sec)

        raise TimeoutError(f"轮询超时（{timeout_sec}s），batch_id={batch_id}")

    def download_zip(self, zip_url: str, dest_path: Path) -> Path:
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        with self.session.get(zip_url, stream=True, timeout=120) as response:
            response.raise_for_status()
            with dest_path.open("wb") as file_obj:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        file_obj.write(chunk)
        return dest_path
