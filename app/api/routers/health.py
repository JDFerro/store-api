from fastapi import APIRouter, Depends, Response, status

from app.api.deps import get_container
from app.api.schemas import HealthOut
from app.container import Container

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("/live", response_model=HealthOut)
def live():
    """Liveness: the process is running."""
    return HealthOut(status="ok")


@router.get("/ready", response_model=HealthOut)
def ready(response: Response, container: Container = Depends(get_container)):
    """Readiness: the process can reach its database."""
    if container.db.ping():
        return HealthOut(status="ok")
    response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return HealthOut(status="database unavailable")
