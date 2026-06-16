"""Health check endpoint for service monitoring.

Provides a simple endpoint for Docker healthchecks, load balancers,
and monitoring systems to verify the service is running.
"""

from fastapi import APIRouter

router = APIRouter()


@router.get(
    "/health",
    tags=["Health"],
    summary="Health check",
    description="Returns the health status of the API service.",
    response_model=dict,
    responses={
        200: {
            "description": "Service is healthy",
            "content": {
                "application/json": {
                    "example": {"status": "healthy", "service": "device-onboarding-api"}
                }
            },
        }
    },
)
async def health_check():
    """Return the health status of the API service."""
    return {"status": "healthy", "service": "device-onboarding-api"}
