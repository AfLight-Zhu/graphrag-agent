"""Live API integration checks against running server."""

from __future__ import annotations

import sys

import httpx

BASE = "http://127.0.0.1:8780"


def main() -> int:
    results: list[tuple[str, bool, str]] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        results.append((name, ok, detail))
        status = "PASS" if ok else "FAIL"
        suffix = f" - {detail}" if detail else ""
        print(f"[{status}] {name}{suffix}")

    with httpx.Client(timeout=60.0) as client:
        r = client.get(f"{BASE}/api/v1/health")
        check("GET /api/v1/health", r.status_code == 200, f"status={r.json().get('status')}")

        r = client.get(f"{BASE}/")
        check("GET /", r.status_code == 200 and r.json().get("service") == "GraphRAG Studio API")

        r = client.get(f"{BASE}/api/v1/documents")
        check("GET /api/v1/documents", r.status_code == 200, f"total={r.json().get('total')}")

        r = client.post(
            f"{BASE}/api/v1/documents",
            files={"file": ("bad.exe", b"x", "application/octet-stream")},
        )
        check(
            "POST /api/v1/documents (bad format)",
            r.status_code == 400 and r.json()["error"]["code"] == "UNSUPPORTED_FORMAT",
        )

        r = client.get(f"{BASE}/api/v1/documents/doc_notexist")
        check("GET /api/v1/documents/{id} 404", r.status_code == 404)

        r = client.get(f"{BASE}/api/v1/index/jobs/notexist1234")
        check("GET /api/v1/index/jobs/{id} 404", r.status_code == 404)

        r = client.get(f"{BASE}/api/pipeline/jobs/notexist1234")
        check("GET /api/pipeline/jobs/{id} legacy", r.status_code == 404)

        docs = client.get(f"{BASE}/api/v1/documents").json().get("items", [])
        indexed = [d for d in docs if d.get("status") == "indexed"]
        if indexed:
            doc_id = indexed[0]["document_id"]
            r = client.get(f"{BASE}/api/v1/documents/{doc_id}/kg/nodes")
            check("GET kg/nodes (indexed)", r.status_code == 200, f"nodes={len(r.json())}")

            r = client.post(
                f"{BASE}/api/v1/query",
                json={
                    "document_id": doc_id,
                    "question": "GraphRAG 使用了什么文档解析组件？",
                    "options": {"include_trace": True},
                },
            )
            ok = r.status_code == 200 and "answer" in r.json()
            detail = (
                f"citations={len(r.json().get('citations', []))}"
                if ok
                else r.text[:200]
            )
            check("POST /api/v1/query (indexed)", ok, detail)
        else:
            check("GET kg/nodes (indexed)", True, "skip - no indexed docs")
            check("POST /api/v1/query (indexed)", True, "skip - no indexed docs")

    failed = [x for x in results if not x[1]]
    print("\n--- Summary ---")
    print(f"Total: {len(results)}, Passed: {len(results) - len(failed)}, Failed: {len(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
