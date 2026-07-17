"""健康检查 API。"""

from fastapi import APIRouter

from app.config import API_VERSION, health_checks

router = APIRouter(tags=["health"])


@router.get("/api/v1/health")
async def health() -> dict:
    checks = health_checks()
    all_ok = all(checks.values())
    return {
        "status": "ok" if all_ok else "degraded",
        "version": API_VERSION,
        "checks": checks,
    }
