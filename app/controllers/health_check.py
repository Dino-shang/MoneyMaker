from fastapi import APIRouter, Request

router = APIRouter()

# health check
@router.get(
    "/health",
    tags=["Health Check"],
    description="Health check",
    response_description="OK",
)
def health_check(request: Request) -> str:
    return "OK"
