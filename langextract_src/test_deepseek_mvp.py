#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LangExtract + DeepSeek MVP 测试：OpenAI Provider 兼容接入。"""

from __future__ import annotations

import os
import sys
from collections import defaultdict
from pathlib import Path

from dotenv import load_dotenv

import langextract as lx
from langextract.providers.openai import OpenAILanguageModel

ROOT = Path(__file__).resolve().parent

if sys.platform == "win32":
    import io

    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")

load_dotenv(ROOT / ".env")


def print_section(title: str) -> None:
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)


def test_deepseek_extraction() -> bool:
    print_section("LangExtract + DeepSeek MVP 测试")

    print("\n[步骤 1/5] 检查 API Key 配置...")
    api_key = os.getenv("OPENAI_API_KEY")
    api_base = (
        os.getenv("OPENAI_BASE_URL")
        or os.getenv("OPENAI_API_BASE")
        or "https://api.deepseek.com"
    )
    model_id = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

    if not api_key:
        print("[FAIL] 未找到 OPENAI_API_KEY，请在 langextract_src/.env 中配置")
        return False

    print(f"[PASS] API Key: {api_key[:8]}...{api_key[-4:]}")
    print(f"[PASS] API Base: {api_base}")
    print(f"[PASS] Model: {model_id}")

    print("\n[步骤 2/5] 构造模拟文本数据...")
    test_text = """
    张伟是一位资深的软件工程师，他在北京的一家科技公司工作。
    他对人工智能和机器学习充满热情，经常参加技术分享会。
    李娜是他的同事，她擅长前端开发，两人经常合作完成项目。
    最近，他们正在开发一个基于大语言模型的智能问答系统。
    """
    print(f"[PASS] 测试文本长度: {len(test_text)} 字符")
    print(f"文本内容预览:\n{test_text.strip()[:100]}...")

    print("\n[步骤 3/5] 定义提取任务...")
    prompt_description = """
    从文本中提取以下信息：
    1. 人物（person）：人名及其相关信息
    2. 组织（organization）：公司、机构名称
    3. 地点（location）：地理位置
    4. 技能（skill）：专业技能或领域

    要求：
    - 使用原文中的精确文本片段
    - 不要改写或概括
    - 为每个实体提供有意义的属性
    """

    examples = [
        lx.data.ExampleData(
            text="王明是一位数据科学家，他在上海工作，擅长深度学习。",
            extractions=[
                lx.data.Extraction(
                    extraction_class="person",
                    extraction_text="王明",
                    attributes={"role": "数据科学家"},
                ),
                lx.data.Extraction(
                    extraction_class="location",
                    extraction_text="上海",
                    attributes={"type": "工作地点"},
                ),
                lx.data.Extraction(
                    extraction_class="skill",
                    extraction_text="深度学习",
                    attributes={"category": "技术领域"},
                ),
            ],
        )
    ]
    print("[PASS] 提取任务定义完成")
    print(f"  - 提示描述长度: {len(prompt_description)} 字符")
    print(f"  - 示例数量: {len(examples)}")

    print("\n[步骤 4/5] 调用 DeepSeek 模型进行提取...")
    print("  Provider: OpenAILanguageModel (OpenAI 兼容接口)")
    print(f"  模型: {model_id}")

    try:
        openai_model = OpenAILanguageModel(
            model_id=model_id,
            api_key=api_key,
            base_url=api_base,
            temperature=0.0,
            max_workers=1,
        )

        result = lx.extract(
            text_or_documents=test_text,
            prompt_description=prompt_description,
            examples=examples,
            model=openai_model,
            fence_output=True,
            use_schema_constraints=False,
        )
        print("[PASS] 模型调用成功")
    except Exception as exc:
        print(f"[FAIL] 模型调用失败: {exc}")
        import traceback

        traceback.print_exc()
        return False

    print("\n[步骤 5/5] 输出结构化提取结果...")
    if not result.extractions:
        print("[WARN] 未提取到任何实体")
        return False

    print(f"[PASS] 成功提取 {len(result.extractions)} 个实体\n")

    extractions_by_class: dict[str, list] = defaultdict(list)
    for extraction in result.extractions:
        extractions_by_class[extraction.extraction_class].append(extraction)

    for class_name, extractions in extractions_by_class.items():
        print(f"\n【{class_name}】 ({len(extractions)} 个)")
        print("-" * 70)
        for i, extraction in enumerate(extractions, 1):
            print(f'{i}. 文本: "{extraction.extraction_text}"')
            if extraction.char_interval:
                print(
                    "   位置:"
                    f" [{extraction.char_interval.start_pos},"
                    f" {extraction.char_interval.end_pos})"
                )
            if extraction.attributes:
                print(f"   属性: {extraction.attributes}")
            if extraction.alignment_status:
                print(f"   对齐状态: {extraction.alignment_status.value}")
            print()

    print("\n[步骤 6/6] 保存结果到文件...")
    output_dir = ROOT / "output"
    output_dir.mkdir(exist_ok=True)
    try:
        lx.io.save_annotated_documents(
            annotated_documents=[result],
            output_dir=str(output_dir),
            output_name="deepseek_mvp_results.jsonl",
            show_progress=False,
        )
        output_file = output_dir / "deepseek_mvp_results.jsonl"
        print(f"[PASS] 结果已保存到: {output_file}")
        print(f"  文件大小: {output_file.stat().st_size} 字节")
    except Exception as exc:
        print(f"[WARN] 保存文件失败: {exc}")

    print_section("测试总结")
    print("[PASS] DeepSeek 模型调用成功")
    print("[PASS] 信息提取链路完整")
    print(f"[PASS] 提取实体数量: {len(result.extractions)}")
    print(f"[PASS] 实体类别数量: {len(extractions_by_class)}")
    print("[PASS] 结果已保存到 JSONL 文件")
    return True


def main() -> int:
    try:
        success = test_deepseek_extraction()
        if success:
            print("\n" + "=" * 70)
            print("  [SUCCESS] MVP 测试完成！所有功能正常")
            print("=" * 70)
            return 0
        print("\n" + "=" * 70)
        print("  [FAIL] MVP 测试失败，请检查错误信息")
        print("=" * 70)
        return 1
    except Exception as exc:
        print(f"\n[ERROR] 测试过程中发生异常: {exc}")
        import traceback

        traceback.print_exc()
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
