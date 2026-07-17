"""KG 查询索引构建（L5）。"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class KGBlock:
    page_idx: int
    block_type: str
    text: str
    bbox_norm: list[int]
    source_file: str


@dataclass
class KGEntity:
    node_id: str
    label: str
    name: str
    properties: dict[str, Any]
    provenance: dict[str, Any]


@dataclass
class KGIndex:
    bridge_index: dict[str, Any]
    manifest: dict[str, Any]
    lx_input: str
    entities: list[KGEntity] = field(default_factory=list)
    blocks: list[KGBlock] = field(default_factory=list)
    edges: list[dict[str, Any]] = field(default_factory=list)
    index_dir: Path = field(default_factory=Path)

    @classmethod
    def from_bridge_outputs(cls, bridge_output_dir: Path, index_dir: Path) -> KGIndex:
        bridge_index_path = bridge_output_dir / "bridge_index.json"
        bridge_index = json.loads(bridge_index_path.read_text(encoding="utf-8"))
        files = bridge_index.get("files", {})
        manifest = json.loads(Path(files["manifest"]).read_text(encoding="utf-8"))
        lx_input = Path(files["lx_input"]).read_text(encoding="utf-8")
        nodes = json.loads(Path(files["nodes"]).read_text(encoding="utf-8"))
        edges = json.loads(Path(files["edges"]).read_text(encoding="utf-8"))

        entities = [
            KGEntity(
                node_id=n["id"],
                label=n["label"],
                name=n["name"],
                properties=n.get("properties") or {},
                provenance=n.get("provenance") or {},
            )
            for n in nodes
        ]

        blocks: list[KGBlock] = []
        for page in manifest.get("pages", []):
            for block in page.get("blocks", []):
                text = (block.get("text") or "").strip()
                if not text:
                    continue
                blocks.append(KGBlock(
                    page_idx=page.get("page_idx", 0),
                    block_type=block.get("type", "unknown"),
                    text=text,
                    bbox_norm=block.get("bbox_norm") or [],
                    source_file=block.get("source_file", ""),
                ))

        return cls(
            bridge_index=bridge_index,
            manifest=manifest,
            lx_input=lx_input,
            entities=entities,
            blocks=blocks,
            edges=edges,
            index_dir=index_dir,
        )

    def save(self) -> Path:
        self.index_dir.mkdir(parents=True, exist_ok=True)
        catalog = {
            "schema_version": "1.0",
            "pipeline": "AgenticRAG",
            "stage": "graphrag_query",
            "source_stem": self.bridge_index.get("source_stem"),
            "document_id": self.bridge_index.get("document_id"),
            "bridge_index_ref": str(self.bridge_index.get("files", {}).get("bridge_index", "")),
            "index_strategy": "kg_keyword_only",
            "index_summary": {
                "block_count": len(self.blocks),
                "entity_count": len(self.entities),
                "edge_count": len(self.edges),
                "embedding_model": None,
                "chunk_unit": "mineru_block",
            },
            "entities": [
                {
                    "id": e.node_id,
                    "label": e.label,
                    "name": e.name,
                    "properties": e.properties,
                    "provenance": e.provenance,
                }
                for e in self.entities
            ],
            "blocks": [
                {
                    "page_idx": b.page_idx,
                    "block_type": b.block_type,
                    "text": b.text,
                    "bbox_norm": b.bbox_norm,
                    "source_file": b.source_file,
                }
                for b in self.blocks
            ],
            "edges": self.edges,
        }
        out_path = self.index_dir / "kg_index.json"
        out_path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
        return out_path


def build_kg_index(bridge_output_dir: Path, kg_index_dir: Path) -> dict[str, Any]:
    kg = KGIndex.from_bridge_outputs(bridge_output_dir, kg_index_dir)
    path = kg.save()
    return {
        "kg_index_path": path,
        "entity_count": len(kg.entities),
        "block_count": len(kg.blocks),
        "edge_count": len(kg.edges),
    }
