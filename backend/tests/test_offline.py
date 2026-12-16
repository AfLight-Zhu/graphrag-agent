"""离线仓库一致性检查。

仅使用 Python 标准库：不导入 FastAPI / LangChain / dotenv，不需要 API Key、网络或外部服务。

运行方式：
    python -m unittest discover -s backend/tests -p "test_offline.py" -v
    python -m pytest backend/tests/test_offline.py -q        # 已安装 pytest 时
"""

from __future__ import annotations

import ast
import os
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = REPO_ROOT / "backend"
CONFIG_PY = BACKEND_ROOT / "app" / "config.py"
ENV_TEMPLATES = (
    BACKEND_ROOT / ".env.example",
    REPO_ROOT / "mineru-mvp" / ".env.example",
    REPO_ROOT / "langextract_src" / ".env.example",
)
SECRET_KEY_HINTS = ("KEY", "TOKEN", "SECRET", "PASSWORD")


def _read(relative_path: str) -> str:
    return (REPO_ROOT / relative_path).read_text(encoding="utf-8")


def _load_config_subset() -> dict:
    """抽取 config.py 中无第三方依赖的常量与纯函数并执行。

    直接使用 ast 提取而非 import app.config，是为了让测试在没有安装
    python-dotenv / FastAPI 的干净环境中也能运行。
    """
    tree = ast.parse(CONFIG_PY.read_text(encoding="utf-8"))
    function_names = {
        "_is_placeholder_secret",
        "resolve_llm_api_key",
        "resolve_model_version",
        "_venv_python",
    }
    constant_names = {"_PLACEHOLDER_KEY_MARKERS"}
    nodes = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in function_names:
            nodes.append(node)
        elif isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id in constant_names
            for target in node.targets
        ):
            nodes.append(node)

    module = ast.Module(body=nodes, type_ignores=[])
    ast.fix_missing_locations(module)
    namespace: dict = {"os": os, "sys": sys, "Path": Path}
    exec(compile(module, str(CONFIG_PY), "exec"), namespace)
    return namespace


class RepositoryStructureTests(unittest.TestCase):
    """校验交付文件存在且包含关键章节。"""

    REQUIRED_FILES = (
        "LICENSE",
        "README.md",
        "CONTRIBUTING.md",
        "CHANGELOG.md",
        "SECURITY.md",
        "ATTRIBUTIONS.md",
        "docs/ARCHITECTURE.md",
        "docs/demo/README.md",
        ".github/workflows/ci.yml",
        "backend/tests/test_offline.py",
    )

    def test_required_files_exist(self) -> None:
        for relative_path in self.REQUIRED_FILES:
            with self.subTest(path=relative_path):
                self.assertTrue(
                    (REPO_ROOT / relative_path).is_file(),
                    f"缺少交付文件: {relative_path}",
                )

    def test_license_is_mit_with_expected_holder(self) -> None:
        text = _read("LICENSE")
        self.assertIn("MIT License", text)
        self.assertIn("Copyright (c) 2026 ZGH", text)
        self.assertIn("THE SOFTWARE IS PROVIDED \"AS IS\"", text)

    def test_readme_has_badges_sections_and_license_link(self) -> None:
        text = _read("README.md")
        for badge in ("Python-3.12", "FastAPI-", "LangGraph-", "License-MIT"):
            with self.subTest(badge=badge):
                self.assertIn(badge, text)
        for section in ("## 测试", "## 演示材料", "## 致谢"):
            with self.subTest(section=section):
                self.assertIn(section, text)
        self.assertIn("GraphRAG Studio", text)
        self.assertIn("[LICENSE](LICENSE)", text)
        self.assertIn("MIT", text)
        self.assertNotIn("保留所有权利", text)

    def test_architecture_doc_has_both_diagrams_and_design_notes(self) -> None:
        text = _read("docs/ARCHITECTURE.md")
        self.assertIn("flowchart", text)
        self.assertIn("sequenceDiagram", text)
        for topic in ("三隔离", "文件契约", "SSE"):
            with self.subTest(topic=topic):
                self.assertIn(topic, text)
        for symbol in (
            "IndexOrchestrator",
            "JobStore",
            "kg_index.json",
            "mineru-mvp",
            "langextract_src",
        ):
            with self.subTest(symbol=symbol):
                self.assertIn(symbol, text)

    def test_demo_doc_has_real_routes_and_no_fake_screenshots(self) -> None:
        text = _read("docs/demo/README.md")
        for route in ("/documents", "/upload", "/documents/:documentId", "/jobs/:jobId"):
            with self.subTest(route=route):
                self.assertIn(route, text)
        self.assertIn("curl", text)
        self.assertIn("/api/v1/health", text)
        self.assertIn("待补真实截图", text)

    def test_ci_is_offline(self) -> None:
        text = _read(".github/workflows/ci.yml")
        self.assertIn("pull_request", text)
        self.assertIn("compileall", text)
        self.assertIn("test_offline.py", text)
        self.assertNotIn("pip install", text)

    def test_governance_docs_are_substantive(self) -> None:
        for relative_path in (
            "CONTRIBUTING.md",
            "CHANGELOG.md",
            "SECURITY.md",
            "ATTRIBUTIONS.md",
        ):
            with self.subTest(path=relative_path):
                text = _read(relative_path).strip()
                self.assertTrue(text.startswith("#"))
                self.assertGreater(len(text), 200)
        attributions = _read("ATTRIBUTIONS.md")
        for dependency in ("FastAPI", "LangGraph", "MinerU", "LangExtract", "React", "Vite"):
            with self.subTest(dependency=dependency):
                self.assertIn(dependency, attributions)


class EnvTemplateTests(unittest.TestCase):
    """确保提交的模板中不含真实凭据。"""

    def test_templates_exist(self) -> None:
        for path in ENV_TEMPLATES:
            with self.subTest(path=path):
                self.assertTrue(path.is_file())

    def test_secret_values_are_placeholders_or_empty(self) -> None:
        for path in ENV_TEMPLATES:
            for line in path.read_text(encoding="utf-8").splitlines():
                stripped = line.strip()
                if not stripped or stripped.startswith("#") or "=" not in stripped:
                    continue
                key, _, value = stripped.partition("=")
                key = key.strip().upper()
                value = value.strip().strip('"').strip("'")
                if not any(hint in key for hint in SECRET_KEY_HINTS):
                    continue
                with self.subTest(path=path.name, key=key):
                    self.assertTrue(
                        not value or value.lower().startswith("your"),
                        f"{path.name}: {key} 疑似包含真实密钥，请改用占位符",
                    )


class ConfigPureFunctionTests(unittest.TestCase):
    """测试 config.py 的纯函数，不触发 dotenv 或外部服务。"""

    @classmethod
    def setUpClass(cls) -> None:
        cls.config = _load_config_subset()

    def test_placeholder_detection(self) -> None:
        marker_check = self.config["_is_placeholder_secret"]
        for value in (None, "", "   ", "your_deepseek_api_key", "your-api-key", "YOUR_TOKEN"):
            with self.subTest(value=value):
                self.assertTrue(marker_check(value))
        self.assertFalse(marker_check("sk-offline-test-value"))

    def test_resolve_model_version(self) -> None:
        resolve = self.config["resolve_model_version"]
        previous = os.environ.get("MINERU_MODEL_VERSION")
        try:
            os.environ.pop("MINERU_MODEL_VERSION", None)
            self.assertEqual(resolve("sample.pdf"), "vlm")
            self.assertEqual(resolve("sample.HTML"), "MinerU-HTML")
            self.assertEqual(resolve("sample.pdf", "explicit-model"), "explicit-model")
            os.environ["MINERU_MODEL_VERSION"] = "env-model"
            self.assertEqual(resolve("sample.pdf"), "env-model")
            self.assertEqual(resolve("sample.htm"), "MinerU-HTML")
        finally:
            if previous is None:
                os.environ.pop("MINERU_MODEL_VERSION", None)
            else:
                os.environ["MINERU_MODEL_VERSION"] = previous

    def test_resolve_llm_api_key_skips_placeholders(self) -> None:
        resolve = self.config["resolve_llm_api_key"]
        names = ("DEEPSEEK_API_KEY", "OPENAI_API_KEY")
        previous = {name: os.environ.get(name) for name in names}
        try:
            os.environ["DEEPSEEK_API_KEY"] = "your_deepseek_api_key"
            os.environ["OPENAI_API_KEY"] = ""
            self.assertIsNone(resolve())
            os.environ["OPENAI_API_KEY"] = "sk-offline-test-value"
            self.assertEqual(resolve(), "sk-offline-test-value")
        finally:
            for name, value in previous.items():
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value

    def test_venv_python_layout(self) -> None:
        venv_python = self.config["_venv_python"]
        base = Path("sample-venv")
        expected = (
            base / "Scripts" / "python.exe"
            if sys.platform == "win32"
            else base / "bin" / "python"
        )
        self.assertEqual(venv_python(base), expected)


if __name__ == "__main__":
    unittest.main(verbosity=2)
