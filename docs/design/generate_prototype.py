#!/usr/bin/env python3
"""Generate GraphRAG Studio Pencil (.pen) prototype from GraphRAG_Studio_PRD_1.0.md."""

import json
from pathlib import Path

# Design tokens from PRD §8.2
VARIABLES = {
    "color.bg.base": {"type": "color", "value": "#0b1020"},
    "color.bg.elevated": {"type": "color", "value": "#141b2d"},
    "color.bg.overlay": {"type": "color", "value": "#1a2540"},
    "color.border": {"type": "color", "value": "#243049"},
    "color.text.primary": {"type": "color", "value": "#e8edf7"},
    "color.text.secondary": {"type": "color", "value": "#8b9bb8"},
    "color.text.muted": {"type": "color", "value": "#5c6b85"},
    "color.accent": {"type": "color", "value": "#4f8cff"},
    "color.success": {"type": "color", "value": "#3ecf8e"},
    "color.error": {"type": "color", "value": "#ff6b6b"},
    "color.warning": {"type": "color", "value": "#f5a623"},
    "radius.md": {"type": "number", "value": 10},
    "radius.lg": {"type": "number", "value": 12},
    "space.md": {"type": "number", "value": 16},
    "space.lg": {"type": "number", "value": 24},
}

W, H = 1440, 900
PAGE_GAP = 100


def text(tid, content, size=14, color="$color.text.primary", weight=None, width=None):
    node = {
        "id": tid,
        "type": "text",
        "content": content,
        "fill": color,
        "fontSize": size,
        "fontFamily": "PingFang SC",
    }
    if weight:
        node["fontWeight"] = weight
    if width:
        node["width"] = width
    return node


def rect(rid, w, h, fill, radius=0, stroke=None):
    node = {"id": rid, "type": "rectangle", "width": w, "height": h, "fill": fill}
    if radius:
        node["cornerRadius"] = radius
    if stroke:
        node["stroke"] = stroke
        node["strokeWidth"] = 1
    return node


def frame(fid, w, h, layout="vertical", fill=None, padding=None, gap=0, children=None, **kwargs):
    node = {
        "id": fid,
        "type": "frame",
        "width": w,
        "height": h,
        "layout": layout,
        "children": children or [],
    }
    if fill:
        node["fill"] = fill
    if padding is not None:
        node["padding"] = padding
    if gap:
        node["gap"] = gap
    node.update(kwargs)
    return node


def badge(bid, label, bg, fg):
    return frame(
        bid,
        "fit_content",
        24,
        layout="horizontal",
        fill=bg,
        padding=[4, 10],
        cornerRadius=6,
        alignItems="center",
        children=[text(f"{bid}-t", label, 12, fg)],
    )


def btn(bid, label, primary=True, w=120):
    bg = "$color.accent" if primary else "transparent"
    fg = "#ffffff" if primary else "$color.text.primary"
    return frame(
        bid,
        w,
        40,
        layout="horizontal",
        fill=bg,
        padding=[0, 16],
        cornerRadius=8,
        alignItems="center",
        justifyContent="center",
        stroke=None if primary else {"type": "color", "color": "#243049"},
        children=[text(f"{bid}-t", label, 14, fg, 600)],
    )


def topbar(tid, nav_active="文档库"):
    nav_items = ["文档库", "上传", "设置"]
    nav_children = []
    for i, item in enumerate(nav_items):
        color = "$color.accent" if item == nav_active else "$color.text.secondary"
        nav_children.append(text(f"{tid}-nav-{i}", item, 14, color))

    return frame(
        tid,
        W,
        56,
        layout="horizontal",
        fill="$color.bg.elevated",
        padding=[0, 24],
        alignItems="center",
        justifyContent="space_between",
        stroke={"type": "color", "color": "#243049"},
        strokeWidth=1,
        children=[
            frame(
                f"{tid}-brand",
                "fit_content",
                40,
                layout="horizontal",
                gap=12,
                alignItems="center",
                children=[
                    rect(f"{tid}-logo", 28, 28, "$color.accent", 6),
                    text(f"{tid}-title", "GraphRAG Studio", 16, "$color.text.primary", 600),
                ],
            ),
            frame(
                f"{tid}-nav",
                "fit_content",
                40,
                layout="horizontal",
                gap=24,
                alignItems="center",
                children=nav_children,
            ),
            frame(
                f"{tid}-right",
                "fit_content",
                40,
                layout="horizontal",
                gap=16,
                alignItems="center",
                children=[
                    btn(f"{tid}-upload", "上传文档", True, 100),
                    frame(
                        f"{tid}-health",
                        "fit_content",
                        24,
                        layout="horizontal",
                        gap=6,
                        alignItems="center",
                        children=[
                            rect(f"{tid}-dot", 8, 8, "$color.success", 4),
                            text(f"{tid}-health-t", "服务正常", 12, "$color.text.secondary"),
                        ],
                    ),
                ],
            ),
        ],
    )


def sidebar(tid):
    docs = [
        ("sample.pdf", "已索引", "$color.success"),
        ("report.docx", "索引中", "$color.accent"),
        ("scan.png", "失败", "$color.error"),
    ]
    doc_items = []
    for i, (name, status, sc) in enumerate(docs):
        doc_items.append(
            frame(
                f"{tid}-doc-{i}",
                208,
                56,
                layout="vertical",
                fill="rgba(255,255,255,0.03)" if i == 0 else "transparent",
                padding=[8, 12],
                cornerRadius=8,
                gap=4,
                children=[
                    text(f"{tid}-doc-{i}-n", name, 13, "$color.text.primary"),
                    text(f"{tid}-doc-{i}-s", status, 11, sc),
                ],
            )
        )

    return frame(
        tid,
        240,
        H - 56,
        layout="vertical",
        fill="$color.bg.elevated",
        padding=[16, 16],
        gap=8,
        stroke={"type": "color", "color": "#243049"},
        strokeWidth=1,
        children=[
            text(f"{tid}-h1", "全部文档", 12, "$color.text.muted", 600),
            text(f"{tid}-h2", "最近索引", 12, "$color.text.muted", 600),
            frame(f"{tid}-sep", 208, 1, fill="$color.border"),
            text(f"{tid}-h3", "文档列表", 12, "$color.text.muted", 600),
            *doc_items,
        ],
    )


def doc_card(cid, filename, status, stats, time_ago, indexed=True):
    status_colors = {
        "已索引": ("rgba(62,207,142,0.15)", "$color.success"),
        "索引中": ("rgba(79,140,255,0.2)", "$color.accent"),
        "失败": ("rgba(255,107,107,0.15)", "$color.error"),
    }
    bg, fg = status_colors.get(status, ("rgba(139,155,184,0.15)", "$color.text.muted"))

    return frame(
        cid,
        300,
        160,
        layout="vertical",
        fill="$color.bg.elevated",
        padding=[16, 16],
        cornerRadius=12,
        gap=12,
        stroke={"type": "color", "color": "#243049"},
        strokeWidth=1,
        children=[
            frame(
                f"{cid}-top",
                268,
                32,
                layout="horizontal",
                justifyContent="space_between",
                alignItems="center",
                children=[
                    frame(
                        f"{cid}-icon-row",
                        "fit_content",
                        32,
                        layout="horizontal",
                        gap=8,
                        alignItems="center",
                        children=[
                            text(f"{cid}-icon", "📄", 20),
                            text(f"{cid}-name", filename, 14, "$color.text.primary", 600),
                        ],
                    ),
                    badge(f"{cid}-badge", status, bg, fg),
                ],
            ),
            text(f"{cid}-stats", stats, 13, "$color.text.secondary"),
            text(f"{cid}-time", time_ago, 12, "$color.text.muted"),
        ],
    )


def page_p01(x):
    """P01 文档库首页"""
    return frame(
        "p01-root",
        W,
        H,
        x=x,
        y=0,
        layout="vertical",
        fill="$color.bg.base",
        children=[
            topbar("p01-topbar", "文档库"),
            frame(
                "p01-body",
                W,
                H - 56,
                layout="horizontal",
                children=[
                    sidebar("p01-sidebar"),
                    frame(
                        "p01-main",
                        W - 240,
                        H - 56,
                        layout="vertical",
                        padding=[32, 32],
                        gap=32,
                        children=[
                            frame(
                                "p01-hero",
                                W - 304,
                                120,
                                layout="vertical",
                                gap=16,
                                alignItems="center",
                                children=[
                                    text(
                                        "p01-slogan",
                                        "多模态 RAG 文档智能工作台",
                                        24,
                                        "$color.text.primary",
                                        600,
                                    ),
                                    text(
                                        "p01-sub",
                                        "上传文档，自动构建知识图谱，开启可溯源智能问答",
                                        14,
                                        "$color.text.secondary",
                                    ),
                                    btn("p01-cta", "上传文档", True, 140),
                                ],
                            ),
                            frame(
                                "p01-grid",
                                W - 304,
                                "fit_content",
                                layout="horizontal",
                                gap=16,
                                children=[
                                    doc_card("p01-c1", "sample.pdf", "已索引", "9 节点 · 8 块", "3 分钟前"),
                                    doc_card("p01-c2", "技术规范.docx", "已索引", "15 节点 · 12 块", "1 小时前"),
                                    doc_card("p01-c3", "扫描件.png", "索引中", "—", "刚刚"),
                                ],
                            ),
                        ],
                    ),
                ],
            ),
            text("p01-label", "P01 · 文档库首页", 11, "$color.text.muted"),
        ],
    )


def page_p02(x):
    """P02 上传与索引页"""
    steps = [
        ("MinerU 解析", True),
        ("Bridge 适配", True),
        ("LangExtract", True),
        ("KG 构建", False),
        ("查询索引", False),
    ]
    step_nodes = []
    for i, (label, done) in enumerate(steps):
        color = "$color.success" if done else ("$color.accent" if i == 3 else "$color.text.muted")
        step_nodes.append(
            frame(
                f"p02-step-{i}",
                "fit_content",
                32,
                layout="horizontal",
                gap=8,
                alignItems="center",
                children=[
                    rect(f"p02-dot-{i}", 10, 10, color, 5),
                    text(f"p02-step-t-{i}", label, 13, "$color.text.primary" if done or i == 3 else "$color.text.muted"),
                ],
            )
        )

    extractions = [
        ("component", "MinerU", "文档解析前端层"),
        ("concept", "GraphRAG", "图增强检索框架"),
        ("component", "LangExtract", "实体抽取引擎"),
    ]
    ext_cards = []
    type_colors = {
        "component": "#4f8cff",
        "concept": "#9b59b6",
        "configuration": "#f5a623",
    }
    for i, (cls, name, desc) in enumerate(extractions):
        ext_cards.append(
            frame(
                f"p02-ext-{i}",
                520,
                56,
                layout="horizontal",
                fill="rgba(255,255,255,0.03)",
                cornerRadius=8,
                gap=12,
                alignItems="center",
                padding=[0, 12],
                children=[
                    rect(f"p02-ext-bar-{i}", 3, 40, type_colors.get(cls, "#4f8cff"), 2),
                    frame(
                        f"p02-ext-content-{i}",
                        480,
                        40,
                        layout="vertical",
                        gap=2,
                        children=[
                            text(f"p02-ext-cls-{i}", cls.upper(), 10, "$color.text.muted"),
                            text(f"p02-ext-name-{i}", name, 14, "$color.text.primary", 600),
                            text(f"p02-ext-desc-{i}", desc, 12, "$color.text.secondary"),
                        ],
                    ),
                ],
            )
        )

    return frame(
        "p02-root",
        W,
        H,
        x=x,
        y=0,
        layout="vertical",
        fill="$color.bg.base",
        children=[
            topbar("p02-topbar", "上传"),
            frame(
                "p02-body",
                W,
                H - 56,
                layout="horizontal",
                padding=[24, 24],
                gap=24,
                children=[
                    frame(
                        "p02-left",
                        420,
                        H - 104,
                        layout="vertical",
                        fill="$color.bg.elevated",
                        padding=[24, 24],
                        cornerRadius=12,
                        gap=20,
                        stroke={"type": "color", "color": "#243049"},
                        strokeWidth=1,
                        children=[
                            text("p02-upload-title", "上传文档", 15, "$color.text.primary", 600),
                            frame(
                                "p02-upload-zone",
                                372,
                                180,
                                layout="vertical",
                                fill="rgba(79,140,255,0.08)",
                                cornerRadius=10,
                                gap=12,
                                alignItems="center",
                                justifyContent="center",
                                stroke={"type": "color", "color": "#4f8cff"},
                                strokeWidth=2,
                                children=[
                                    text("p02-upload-icon", "📁", 32),
                                    text("p02-upload-hint", "拖拽文件到此处，或点击选择", 14, "$color.text.primary"),
                                    text("p02-upload-file", "report.pdf · 2.4 MB", 13, "$color.accent"),
                                ],
                            ),
                            text("p02-formats-title", "支持格式", 13, "$color.text.secondary", 600),
                            text(
                                "p02-formats",
                                "PDF · Word · Excel · PPT · 图片 · HTML",
                                12,
                                "$color.text.muted",
                            ),
                            frame(
                                "p02-advanced",
                                372,
                                "fit_content",
                                layout="vertical",
                                gap=8,
                                children=[
                                    text("p02-adv-title", "▸ 高级选项", 13, "$color.text.secondary", 600),
                                    text("p02-adv-lang", "语言：auto", 12, "$color.text.muted"),
                                    text("p02-adv-ocr", "OCR：关闭", 12, "$color.text.muted"),
                                    text("p02-adv-table", "表格识别：开启", 12, "$color.text.muted"),
                                ],
                            ),
                            btn("p02-start", "开始上传", True, 372),
                        ],
                    ),
                    frame(
                        "p02-right",
                        W - 468,
                        H - 104,
                        layout="vertical",
                        gap=16,
                        children=[
                            frame(
                                "p02-progress-panel",
                                W - 468,
                                80,
                                layout="vertical",
                                fill="$color.bg.elevated",
                                padding=[16, 20],
                                cornerRadius=12,
                                gap=12,
                                stroke={"type": "color", "color": "#243049"},
                                strokeWidth=1,
                                children=[
                                    text("p02-progress-title", "索引进度", 15, "$color.text.primary", 600),
                                    frame(
                                        "p02-steps",
                                        W - 508,
                                        32,
                                        layout="horizontal",
                                        gap=16,
                                        alignItems="center",
                                        children=step_nodes,
                                    ),
                                ],
                            ),
                            frame(
                                "p02-log-panel",
                                W - 468,
                                200,
                                layout="vertical",
                                fill="$color.bg.elevated",
                                padding=[16, 20],
                                cornerRadius=12,
                                gap=8,
                                stroke={"type": "color", "color": "#243049"},
                                strokeWidth=1,
                                children=[
                                    text("p02-log-title", "实时日志", 15, "$color.text.primary", 600),
                                    text("p02-log-1", "[12:01:03] MinerU 解析完成", 12, "$color.text.muted", width=W - 548),
                                    text("p02-log-2", "[12:01:08] Bridge 适配开始...", 12, "$color.text.muted"),
                                    text("p02-log-3", "[12:01:12] LangExtract 抽取实体中", 12, "$color.accent"),
                                    text("p02-log-4", "[12:01:15] 发现 component: MinerU", 12, "$color.text.muted"),
                                ],
                            ),
                            frame(
                                "p02-ext-panel",
                                W - 468,
                                "fit_content",
                                layout="vertical",
                                fill="$color.bg.elevated",
                                padding=[16, 20],
                                cornerRadius=12,
                                gap=12,
                                stroke={"type": "color", "color": "#243049"},
                                strokeWidth=1,
                                children=[
                                    text("p02-ext-title", "实体抽取流", 15, "$color.text.primary", 600),
                                    *ext_cards,
                                ],
                            ),
                        ],
                    ),
                ],
            ),
            text("p02-label", "P02 · 上传与索引", 11, "$color.text.muted"),
        ],
    )


def page_p03(x):
    """P03 文档工作台"""
    chat_msgs = [
        ("user", "GraphRAG 使用了什么文档解析组件？"),
        (
            "assistant",
            "根据文档分析，GraphRAG 使用 **MinerU** 作为文档解析前端层，负责将 PDF、Office 等多格式文档转换为结构化 Markdown。[1][2]",
        ),
    ]
    msg_nodes = []
    for i, (role, content) in enumerate(chat_msgs):
        align = "flex_end" if role == "user" else "flex_start"
        bg = "rgba(79,140,255,0.15)" if role == "user" else "$color.bg.elevated"
        msg_nodes.append(
            frame(
                f"p03-msg-{i}",
                340 if role == "user" else 360,
                "fit_content",
                layout="vertical",
                fill=bg,
                padding=[12, 16],
                cornerRadius=12,
                alignSelf=align,
                children=[text(f"p03-msg-t-{i}", content, 13, "$color.text.primary", width=320 if role == "user" else 340)],
            )
        )

    return frame(
        "p03-root",
        W,
        H,
        x=x,
        y=0,
        layout="vertical",
        fill="$color.bg.base",
        children=[
            topbar("p03-topbar", "文档库"),
            frame(
                "p03-header",
                W,
                48,
                layout="horizontal",
                fill="$color.bg.elevated",
                padding=[0, 24],
                alignItems="center",
                justifyContent="space_between",
                stroke={"type": "color", "color": "#243049"},
                strokeWidth=1,
                children=[
                    frame(
                        "p03-doc-info",
                        "fit_content",
                        48,
                        layout="horizontal",
                        gap=12,
                        alignItems="center",
                        children=[
                            text("p03-doc-icon", "📄", 18),
                            text("p03-doc-name", "sample.pdf", 15, "$color.text.primary", 600),
                            badge("p03-status", "已索引", "rgba(62,207,142,0.15)", "$color.success"),
                            text("p03-stats", "9 节点 · 8 块 · 7 边", 12, "$color.text.secondary"),
                        ],
                    ),
                    frame(
                        "p03-actions",
                        "fit_content",
                        48,
                        layout="horizontal",
                        gap=12,
                        children=[
                            btn("p03-reindex", "重新索引", False, 90),
                            btn("p03-download", "下载", False, 70),
                        ],
                    ),
                ],
            ),
            frame(
                "p03-body",
                W,
                H - 104,
                layout="horizontal",
                children=[
                    frame(
                        "p03-left",
                        320,
                        H - 104,
                        layout="vertical",
                        fill="$color.bg.elevated",
                        padding=[16, 16],
                        gap=12,
                        stroke={"type": "color", "color": "#243049"},
                        strokeWidth=1,
                        children=[
                            frame(
                                "p03-left-tabs",
                                288,
                                36,
                                layout="horizontal",
                                gap=8,
                                children=[
                                    btn("p03-tab-pipe", "流程", True, 70),
                                    btn("p03-tab-entity", "实体", False, 70),
                                ],
                            ),
                            text("p03-pipe-title", "索引步骤", 13, "$color.text.secondary", 600),
                            text("p03-pipe-1", "✓ MinerU 解析", 12, "$color.success"),
                            text("p03-pipe-2", "✓ Bridge 适配", 12, "$color.success"),
                            text("p03-pipe-3", "✓ LangExtract", 12, "$color.success"),
                            text("p03-pipe-4", "✓ KG 构建", 12, "$color.success"),
                            text("p03-pipe-5", "✓ 查询索引", 12, "$color.success"),
                            frame("p03-left-sep", 288, 1, fill="$color.border"),
                            text("p03-entity-title", "实体列表", 13, "$color.text.secondary", 600),
                            text("p03-e1", "● MinerU (component)", 12, "#4f8cff"),
                            text("p03-e2", "● GraphRAG (concept)", 12, "#9b59b6"),
                            text("p03-e3", "● LangExtract (component)", 12, "#4f8cff"),
                        ],
                    ),
                    frame(
                        "p03-center",
                        W - 700,
                        H - 104,
                        layout="vertical",
                        fill="$color.bg.overlay",
                        padding=[16, 16],
                        gap=12,
                        children=[
                            frame(
                                "p03-center-tabs",
                                W - 732,
                                36,
                                layout="horizontal",
                                gap=8,
                                children=[
                                    btn("p03-tab-graph", "图谱", True, 70),
                                    btn("p03-tab-source", "原文", False, 70),
                                ],
                            ),
                            frame(
                                "p03-graph-area",
                                W - 732,
                                H - 180,
                                layout="vertical",
                                fill="$color.bg.elevated",
                                cornerRadius=12,
                                alignItems="center",
                                justifyContent="center",
                                stroke={"type": "color", "color": "#243049"},
                                strokeWidth=1,
                                children=[
                                    text("p03-graph-placeholder", "知识图谱视图 (vis-network)", 14, "$color.text.muted"),
                                    frame(
                                        "p03-legend",
                                        "fit_content",
                                        32,
                                        layout="horizontal",
                                        gap=16,
                                        children=[
                                            text("p03-l1", "● component", 11, "#4f8cff"),
                                            text("p03-l2", "● concept", 11, "#9b59b6"),
                                            text("p03-l3", "● configuration", 11, "#f5a623"),
                                            text("p03-l4", "● format", 11, "#3ecf8e"),
                                        ],
                                    ),
                                    frame(
                                        "p03-graph-nodes",
                                        400,
                                        200,
                                        layout="horizontal",
                                        gap=40,
                                        alignItems="center",
                                        justifyContent="center",
                                        children=[
                                            rect("p03-n1", 60, 60, "#4f8cff", 30),
                                            rect("p03-n2", 50, 50, "#9b59b6", 25),
                                            rect("p03-n3", 55, 55, "#4f8cff", 28),
                                        ],
                                    ),
                                ],
                            ),
                        ],
                    ),
                    frame(
                        "p03-right",
                        380,
                        H - 104,
                        layout="vertical",
                        fill="$color.bg.elevated",
                        padding=[16, 16],
                        gap=12,
                        stroke={"type": "color", "color": "#243049"},
                        strokeWidth=1,
                        children=[
                            text("p03-chat-title", "智能问答", 15, "$color.text.primary", 600),
                            frame(
                                "p03-messages",
                                348,
                                H - 260,
                                layout="vertical",
                                gap=12,
                                children=msg_nodes,
                            ),
                            frame(
                                "p03-citations",
                                348,
                                32,
                                layout="horizontal",
                                gap=8,
                                children=[
                                    badge("p03-cit-1", "[1] MinerU", "rgba(79,140,255,0.2)", "$color.accent"),
                                    badge("p03-cit-2", "[2] GraphRAG", "rgba(79,140,255,0.2)", "$color.accent"),
                                ],
                            ),
                            frame(
                                "p03-input-row",
                                348,
                                44,
                                layout="horizontal",
                                gap=8,
                                alignItems="center",
                                children=[
                                    frame(
                                        "p03-input",
                                        280,
                                        40,
                                        layout="horizontal",
                                        fill="rgba(255,255,255,0.05)",
                                        padding=[0, 12],
                                        cornerRadius=8,
                                        alignItems="center",
                                        stroke={"type": "color", "color": "#243049"},
                                        strokeWidth=1,
                                        children=[
                                            text("p03-input-ph", "输入问题...", 13, "$color.text.muted"),
                                        ],
                                    ),
                                    btn("p03-send", "发送", True, 60),
                                ],
                            ),
                        ],
                    ),
                ],
            ),
            text("p03-label", "P03 · 文档工作台", 11, "$color.text.muted"),
        ],
    )


def page_p03_source(x):
    """P03 原文 Tab 状态"""
    return frame(
        "p03s-root",
        W,
        H,
        x=x,
        y=0,
        layout="vertical",
        fill="$color.bg.base",
        children=[
            topbar("p03s-topbar", "文档库"),
            frame(
                "p03s-header",
                W,
                48,
                layout="horizontal",
                fill="$color.bg.elevated",
                padding=[0, 24],
                alignItems="center",
                children=[
                    text("p03s-doc", "📄 sample.pdf · 引文溯源视图", 15, "$color.text.primary", 600),
                ],
            ),
            frame(
                "p03s-body",
                W,
                H - 104,
                layout="horizontal",
                children=[
                    frame("p03s-left", 320, H - 104, fill="$color.bg.elevated"),
                    frame(
                        "p03s-center",
                        W - 700,
                        H - 104,
                        layout="vertical",
                        padding=[16, 16],
                        gap=12,
                        children=[
                            frame(
                                "p03s-tabs",
                                W - 732,
                                36,
                                layout="horizontal",
                                gap=8,
                                children=[
                                    btn("p03s-tab-graph", "图谱", False, 70),
                                    btn("p03s-tab-source", "原文", True, 70),
                                ],
                            ),
                            frame(
                                "p03s-source",
                                W - 732,
                                H - 180,
                                layout="vertical",
                                fill="$color.bg.elevated",
                                padding=[24, 24],
                                cornerRadius=12,
                                gap=16,
                                stroke={"type": "color", "color": "#243049"},
                                strokeWidth=1,
                                children=[
                                    text("p03s-page", "第 1 页", 12, "$color.text.muted"),
                                    frame(
                                        "p03s-block-wrap",
                                        W - 780,
                                        300,
                                        layout="vertical",
                                        gap=8,
                                        children=[
                                            text(
                                                "p03s-text",
                                                "GraphRAG 是一个图增强检索框架，使用 MinerU 作为文档解析前端层，"
                                                "将多格式文档转换为结构化 Markdown 输出...",
                                                14,
                                                "$color.text.primary",
                                                width=W - 780,
                                            ),
                                            frame(
                                                "p03s-highlight",
                                                W - 780,
                                                48,
                                                layout="vertical",
                                                fill="rgba(79,140,255,0.25)",
                                                padding=[8, 12],
                                                cornerRadius=4,
                                                stroke={"type": "color", "color": "#4f8cff"},
                                                strokeWidth=2,
                                                children=[
                                                    text(
                                                        "p03s-hl-text",
                                                        "MinerU 负责 PDF/Office 文档解析与 OCR",
                                                        13,
                                                        "$color.accent",
                                                    ),
                                                ],
                                            ),
                                        ],
                                    ),
                                ],
                            ),
                        ],
                    ),
                    frame("p03s-right", 380, H - 104, fill="$color.bg.elevated"),
                ],
            ),
            text("p03s-label", "P03 · 原文预览（引文高亮）", 11, "$color.text.muted"),
        ],
    )


def page_p05(x):
    """P05 系统设置"""
    checks = [
        ("MinerU Token", True),
        ("DeepSeek API", True),
        ("Storage", True),
        ("Bridge Pipeline", False),
    ]
    check_rows = []
    for i, (name, ok) in enumerate(checks):
        check_rows.append(
            frame(
                f"p05-check-{i}",
                600,
                40,
                layout="horizontal",
                justifyContent="space_between",
                alignItems="center",
                children=[
                    text(f"p05-check-n-{i}", name, 14, "$color.text.primary"),
                    frame(
                        f"p05-check-s-{i}",
                        "fit_content",
                        24,
                        layout="horizontal",
                        gap=6,
                        alignItems="center",
                        children=[
                            rect(f"p05-check-dot-{i}", 8, 8, "$color.success" if ok else "$color.error", 4),
                            text(
                                f"p05-check-t-{i}",
                                "正常" if ok else "异常",
                                12,
                                "$color.success" if ok else "$color.error",
                            ),
                        ],
                    ),
                ],
            )
        )

    return frame(
        "p05-root",
        W,
        H,
        x=x,
        y=0,
        layout="vertical",
        fill="$color.bg.base",
        children=[
            topbar("p05-topbar", "设置"),
            frame(
                "p05-body",
                W,
                H - 56,
                layout="horizontal",
                children=[
                    sidebar("p05-sidebar"),
                    frame(
                        "p05-main",
                        W - 240,
                        H - 56,
                        layout="vertical",
                        padding=[32, 32],
                        gap=24,
                        children=[
                            text("p05-title", "系统设置", 20, "$color.text.primary", 600),
                            frame(
                                "p05-api-panel",
                                640,
                                "fit_content",
                                layout="vertical",
                                fill="$color.bg.elevated",
                                padding=[24, 24],
                                cornerRadius=12,
                                gap=16,
                                stroke={"type": "color", "color": "#243049"},
                                strokeWidth=1,
                                children=[
                                    text("p05-api-title", "API 配置", 15, "$color.text.primary", 600),
                                    text("p05-api-label", "API Base URL", 13, "$color.text.secondary"),
                                    frame(
                                        "p05-api-input",
                                        592,
                                        40,
                                        layout="horizontal",
                                        fill="rgba(255,255,255,0.05)",
                                        padding=[0, 12],
                                        cornerRadius=8,
                                        alignItems="center",
                                        stroke={"type": "color", "color": "#243049"},
                                        strokeWidth=1,
                                        children=[
                                            text("p05-api-val", "http://127.0.0.1:8780", 13, "$color.text.primary"),
                                        ],
                                    ),
                                    btn("p05-save", "保存配置", True, 120),
                                ],
                            ),
                            frame(
                                "p05-health-panel",
                                640,
                                "fit_content",
                                layout="vertical",
                                fill="$color.bg.elevated",
                                padding=[24, 24],
                                cornerRadius=12,
                                gap=12,
                                stroke={"type": "color", "color": "#243049"},
                                strokeWidth=1,
                                children=[
                                    text("p05-health-title", "健康检查", 15, "$color.text.primary", 600),
                                    *check_rows,
                                    btn("p05-refresh", "刷新状态", False, 120),
                                ],
                            ),
                            text("p05-version", "前端 v1.0.0 · 后端 v1.0.0", 12, "$color.text.muted"),
                        ],
                    ),
                ],
            ),
            text("p05-label", "P05 · 系统设置", 11, "$color.text.muted"),
        ],
    )


def page_p02_complete(x):
    """P02 索引完成态"""
    return frame(
        "p02c-root",
        W,
        H,
        x=x,
        y=0,
        layout="vertical",
        fill="$color.bg.base",
        children=[
            topbar("p02c-topbar", "上传"),
            frame(
                "p02c-body",
                W,
                H - 56,
                layout="horizontal",
                padding=[24, 24],
                gap=24,
                children=[
                    frame(
                        "p02c-left",
                        420,
                        H - 104,
                        layout="vertical",
                        fill="$color.bg.elevated",
                        padding=[24, 24],
                        cornerRadius=12,
                        gap=16,
                        stroke={"type": "color", "color": "#243049"},
                        strokeWidth=1,
                        children=[
                            text("p02c-file", "📄 report.pdf", 15, "$color.text.primary", 600),
                            text("p02c-done", "✓ 索引已完成", 14, "$color.success", 600),
                            text("p02c-stats", "9 节点 · 8 块 · 7 边", 13, "$color.text.secondary"),
                            text("p02c-time", "耗时 18 秒", 12, "$color.text.muted"),
                            btn("p02c-cta", "进入工作台", True, 372),
                        ],
                    ),
                    frame(
                        "p02c-right",
                        W - 468,
                        H - 104,
                        layout="vertical",
                        fill="$color.bg.elevated",
                        padding=[24, 24],
                        cornerRadius=12,
                        gap=12,
                        stroke={"type": "color", "color": "#243049"},
                        strokeWidth=1,
                        children=[
                            text("p02c-summary", "索引摘要", 15, "$color.text.primary", 600),
                            text("p02c-s1", "✓ MinerU 解析完成", 13, "$color.success"),
                            text("p02c-s2", "✓ Bridge 适配完成", 13, "$color.success"),
                            text("p02c-s3", "✓ LangExtract 抽取 9 个实体", 13, "$color.success"),
                            text("p02c-s4", "✓ 知识图谱构建完成", 13, "$color.success"),
                            text("p02c-s5", "✓ 查询索引就绪", 13, "$color.success"),
                        ],
                    ),
                ],
            ),
            text("p02c-label", "P02 · 索引完成", 11, "$color.text.muted"),
        ],
    )


def page_p02_failed(x):
    """P02 索引失败态"""
    return frame(
        "p02f-root",
        W,
        H,
        x=x,
        y=0,
        layout="vertical",
        fill="$color.bg.base",
        children=[
            topbar("p02f-topbar", "上传"),
            frame(
                "p02f-body",
                W,
                H - 56,
                layout="horizontal",
                padding=[24, 24],
                gap=24,
                children=[
                    frame(
                        "p02f-left",
                        420,
                        H - 104,
                        layout="vertical",
                        fill="$color.bg.elevated",
                        padding=[24, 24],
                        cornerRadius=12,
                        gap=16,
                        stroke={"type": "color", "color": "#243049"},
                        strokeWidth=1,
                        children=[
                            text("p02f-title", "索引失败", 15, "$color.error", 600),
                            text("p02f-msg", "LangExtract 服务不可用，请检查后端健康状态后重试。", 13, "$color.text.secondary", width=360),
                            btn("p02f-retry", "重新索引", True, 120),
                            btn("p02f-settings", "查看系统设置", False, 140),
                        ],
                    ),
                    frame(
                        "p02f-right",
                        W - 468,
                        H - 104,
                        layout="vertical",
                        fill="$color.bg.elevated",
                        padding=[24, 24],
                        cornerRadius=12,
                        gap=8,
                        stroke={"type": "color", "color": "#243049"},
                        strokeWidth=1,
                        children=[
                            text("p02f-log-title", "错误日志", 15, "$color.text.primary", 600),
                            text("p02f-log-1", "[12:05:01] MinerU 解析完成", 12, "$color.text.muted"),
                            text("p02f-log-2", "[12:05:08] Bridge 适配完成", 12, "$color.text.muted"),
                            text("p02f-log-3", "[12:05:12] LangExtract 启动...", 12, "$color.text.muted"),
                            text("p02f-log-4", "[12:05:15] ERROR: LLM_UNAVAILABLE", 12, "$color.error"),
                        ],
                    ),
                ],
            ),
            text("p02f-label", "P02 · 索引失败", 11, "$color.text.muted"),
        ],
    )


def page_p04(x):
    """P04 索引任务详情"""
    rows = [
        ("MinerU 块数", "24"),
        ("Bridge 适配", "完成"),
        ("节点数", "9"),
        ("边数", "7"),
        ("抽取实体", "9"),
    ]
    table_rows = []
    for i, (k, v) in enumerate(rows):
        table_rows.append(
            frame(
                f"p04-row-{i}",
                700,
                36,
                layout="horizontal",
                justifyContent="space_between",
                alignItems="center",
                children=[
                    text(f"p04-k-{i}", k, 13, "$color.text.secondary"),
                    text(f"p04-v-{i}", v, 13, "$color.text.primary", 600),
                ],
            )
        )

    return frame(
        "p04-root",
        W,
        H,
        x=x,
        y=0,
        layout="vertical",
        fill="$color.bg.base",
        children=[
            topbar("p04-topbar", "文档库"),
            frame(
                "p04-body",
                W,
                H - 56,
                layout="horizontal",
                children=[
                    sidebar("p04-sidebar"),
                    frame(
                        "p04-main",
                        W - 240,
                        H - 56,
                        layout="vertical",
                        padding=[32, 32],
                        gap=20,
                        children=[
                            text("p04-title", "索引任务详情", 20, "$color.text.primary", 600),
                            frame(
                                "p04-meta",
                                760,
                                "fit_content",
                                layout="vertical",
                                fill="$color.bg.elevated",
                                padding=[20, 24],
                                cornerRadius=12,
                                gap=8,
                                stroke={"type": "color", "color": "#243049"},
                                strokeWidth=1,
                                children=[
                                    text("p04-job", "job_id: job_a1b2c3d4", 13, "$color.text.primary"),
                                    text("p04-doc", "document_id: doc_9f8e7d6c", 13, "$color.text.secondary"),
                                    badge("p04-status", "已完成", "rgba(62,207,142,0.15)", "$color.success"),
                                    text("p04-elapsed", "耗时: 18.2 秒", 12, "$color.text.muted"),
                                ],
                            ),
                            frame(
                                "p04-stats",
                                760,
                                "fit_content",
                                layout="vertical",
                                fill="$color.bg.elevated",
                                padding=[20, 24],
                                cornerRadius=12,
                                gap=8,
                                stroke={"type": "color", "color": "#243049"},
                                strokeWidth=1,
                                children=[
                                    text("p04-stats-title", "统计信息", 15, "$color.text.primary", 600),
                                    *table_rows,
                                ],
                            ),
                            frame(
                                "p04-ext",
                                760,
                                "fit_content",
                                layout="vertical",
                                fill="$color.bg.elevated",
                                padding=[20, 24],
                                cornerRadius=12,
                                gap=8,
                                stroke={"type": "color", "color": "#243049"},
                                strokeWidth=1,
                                children=[
                                    text("p04-ext-title", "抽取实体（可筛选）", 15, "$color.text.primary", 600),
                                    text("p04-e1", "MinerU · component · 文档解析前端层", 12, "#4f8cff"),
                                    text("p04-e2", "GraphRAG · concept · 图增强检索框架", 12, "#9b59b6"),
                                    text("p04-e3", "LangExtract · component · 实体抽取引擎", 12, "#4f8cff"),
                                ],
                            ),
                            text("p04-json", "▸ 查看原始 result JSON", 12, "$color.text.muted"),
                        ],
                    ),
                ],
            ),
            text("p04-label", "P04 · 索引任务详情", 11, "$color.text.muted"),
        ],
    )


def page_p06(x):
    """P06 错误页"""
    return frame(
        "p06-root",
        W,
        H,
        x=x,
        y=0,
        layout="vertical",
        fill="$color.bg.base",
        children=[
            topbar("p06-topbar", "文档库"),
            frame(
                "p06-body",
                W,
                H - 56,
                layout="vertical",
                alignItems="center",
                justifyContent="center",
                gap=20,
                children=[
                    text("p06-code", "404", 64, "$color.text.muted", 600),
                    text("p06-title", "页面未找到", 22, "$color.text.primary", 600),
                    text("p06-desc", "您访问的页面不存在，或文档已被删除。", 14, "$color.text.secondary"),
                    frame(
                        "p06-actions",
                        "fit_content",
                        48,
                        layout="horizontal",
                        gap=12,
                        children=[
                            btn("p06-home", "返回文档库", True, 120),
                            btn("p06-upload", "上传文档", False, 120),
                        ],
                    ),
                ],
            ),
            text("p06-label", "P06 · 错误页", 11, "$color.text.muted"),
        ],
    )


def page_p01_empty(x):
    """P01 空状态"""
    return frame(
        "p01e-root",
        W,
        H,
        x=x,
        y=0,
        layout="vertical",
        fill="$color.bg.base",
        children=[
            topbar("p01e-topbar", "文档库"),
            frame(
                "p01e-body",
                W,
                H - 56,
                layout="horizontal",
                children=[
                    sidebar("p01e-sidebar"),
                    frame(
                        "p01e-main",
                        W - 240,
                        H - 56,
                        layout="vertical",
                        alignItems="center",
                        justifyContent="center",
                        gap=24,
                        children=[
                            text("p01e-icon", "📭", 48),
                            text("p01e-title", "暂无文档", 20, "$color.text.primary", 600),
                            text(
                                "p01e-desc",
                                "上传您的第一份文档，自动构建知识图谱并开始智能问答",
                                14,
                                "$color.text.secondary",
                            ),
                            text(
                                "p01e-formats",
                                "支持 PDF / Word / Excel / PPT / 图片 / HTML",
                                12,
                                "$color.text.muted",
                            ),
                            btn("p01e-cta", "上传文档", True, 140),
                        ],
                    ),
                ],
            ),
            text("p01e-label", "P01 · 空状态", 11, "$color.text.muted"),
        ],
    )


def main():
    gap = W + PAGE_GAP
    pages = [
        page_p01(0),
        page_p01_empty(gap),
        page_p02(2 * gap),
        page_p02_complete(3 * gap),
        page_p02_failed(4 * gap),
        page_p03(5 * gap),
        page_p03_source(6 * gap),
        page_p04(7 * gap),
        page_p05(8 * gap),
        page_p06(9 * gap),
    ]

    doc = {
        "version": "1",
        "name": "GraphRAG Studio 产品原型 v1.0（基于 GraphRAG_Studio_PRD_1.0）",
        "variables": VARIABLES,
        "children": pages,
    }

    out = Path(__file__).parent / "GraphRAG-Studio-prototype.pen"
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Generated: {out} ({len(pages)} screens)")


if __name__ == "__main__":
    main()
