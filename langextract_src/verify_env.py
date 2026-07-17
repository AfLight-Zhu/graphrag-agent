#!/usr/bin/env python3
"""LangExtract 隔离环境验证脚本。"""

from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
SOURCE_ROOT = ROOT.parent.parent / "langextract"


def check_python_version() -> bool:
    print("=" * 60)
    print("检查 Python 版本...")
    version = sys.version_info
    print(f"  Python {version.major}.{version.minor}.{version.micro}")
    ok = version >= (3, 10)
    print("  [PASS]" if ok else "  [FAIL] 需要 Python 3.10+")
    return ok


def check_virtual_env() -> bool:
    print("\n" + "=" * 60)
    print("检查虚拟环境...")
    in_venv = hasattr(sys, "real_prefix") or (
        hasattr(sys, "base_prefix") and sys.base_prefix != sys.prefix
    )
    print(f"  解释器: {sys.executable}")
    if in_venv:
        print("  [PASS] 已处于虚拟环境中")
        return True
    print("  [WARN] 未检测到虚拟环境，请先激活 langextract_src/.venv")
    return False


def check_packages() -> bool:
    print("\n" + "=" * 60)
    print("检查 Python 依赖...")
    required = [
        ("langextract", "LangExtract 核心"),
        ("google.genai", "Google Generative AI SDK"),
        ("openai", "OpenAI SDK"),
        ("pydantic", "Pydantic"),
        ("pandas", "Pandas"),
        ("numpy", "NumPy"),
        ("pytest", "Pytest"),
        ("dotenv", "python-dotenv"),
    ]
    ok = True
    for module_name, label in required:
        try:
            importlib.import_module(module_name)
            print(f"  [PASS] {label} ({module_name})")
        except ImportError:
            print(f"  [FAIL] {label} ({module_name}) 未安装")
            ok = False
    return ok


def check_langextract_install() -> bool:
    print("\n" + "=" * 60)
    print("检查 LangExtract 安装...")
    try:
        import langextract as lx
        from langextract import extract
        from langextract.providers.gemini import GeminiLanguageModel
        from langextract.providers.openai import OpenAILanguageModel
        from langextract.providers.ollama import OllamaLanguageModel

        version = getattr(lx, "__version__", "unknown")
        print(f"  版本: {version}")
        print(f"  源码路径: {SOURCE_ROOT}")
        print("  [PASS] extract 与三大 Provider 可导入")
        return True
    except Exception as exc:
        print(f"  [FAIL] {exc}")
        return False


def check_env_file() -> bool:
    print("\n" + "=" * 60)
    print("检查环境变量配置...")
    env_file = ROOT / ".env"
    example_file = ROOT / ".env.example"
    if not env_file.exists():
        print("  [WARN] .env 不存在")
        if example_file.exists():
            print("  提示: copy .env.example .env 后填入 API Key")
        return False

    print("  [PASS] .env 已存在")
    content = env_file.read_text(encoding="utf-8")
    placeholders = (
        "your-gemini-api-key-here",
        "your-openai-api-key-here",
        "your-shared-api-key-here",
    )
    has_gemini = "GEMINI_API_KEY=" in content and not any(p in content for p in placeholders)
    has_openai = "OPENAI_API_KEY=" in content and "your-openai-api-key-here" not in content
    if has_gemini:
        print("  [PASS] GEMINI_API_KEY 已配置")
    else:
        print("  [WARN] GEMINI_API_KEY 未配置（Gemini Live 测试需要）")
    if has_openai:
        print("  [PASS] OPENAI_API_KEY 已配置")
    else:
        print("  [WARN] OPENAI_API_KEY 未配置（OpenAI Live 测试需要）")
    return True


def check_external_services() -> bool:
    print("\n" + "=" * 60)
    print("检查外部服务连通性...")
    all_ok = True

    ollama_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    try:
        with urlopen(f"{ollama_url.rstrip('/')}/api/tags", timeout=3) as resp:
            reachable = 200 <= resp.status < 300
    except (URLError, TimeoutError, OSError):
        reachable = False

    if reachable:
        print(f"  [PASS] Ollama 服务可达 ({ollama_url})")
    else:
        print(f"  [WARN] Ollama 未运行 ({ollama_url})")
        print("        本地模型测试需先安装 Ollama 并执行: ollama pull qwen2.5:7b")
        all_ok = False

    gemini_key = os.getenv("GEMINI_API_KEY") or os.getenv("LANGEXTRACT_API_KEY")
    openai_key = os.getenv("OPENAI_API_KEY")
    print("  [PASS] GEMINI_API_KEY 已设置" if gemini_key else "  [WARN] GEMINI_API_KEY 未设置")
    print("  [PASS] OPENAI_API_KEY 已设置" if openai_key else "  [WARN] OPENAI_API_KEY 未设置")

    if not gemini_key and not openai_key and not reachable:
        all_ok = False
    return all_ok


def main() -> int:
    print("LangExtract 环境验证")
    print(f"工作目录: {ROOT}")

    results = [
        check_python_version(),
        check_virtual_env(),
        check_packages(),
        check_langextract_install(),
    ]

    try:
        from dotenv import load_dotenv

        load_dotenv(ROOT / ".env")
    except ImportError:
        pass

    check_env_file()
    results.append(check_external_services())

    print("\n" + "=" * 60)
    print("验证总结")
    passed = sum(results)
    total = len(results)
    print(f"  通过 {passed}/{total} 项核心检查")
    if all(results[:4]):
        print("  环境依赖已就绪，可开始功能测试。")
        print("  下一步:")
        print("  1. 配置 .env 中的 API Key（云模型测试）")
        print("  2. 或启动 Ollama 服务（本地模型测试）")
        print("  3. 运行: python -m pytest ..\\..\\langextract\\tests -m \"not live_api\"")
        return 0
    print("  部分检查未通过，请根据上方提示修复。")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
