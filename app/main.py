"""
Grant Management Portal — Main Application Entry Point.

A secure, multi-user Grant Management Portal with Role-Based Access Control (RBAC),
JWT Authentication, Google OAuth2 Login, PostgreSQL database, Redis cache,
and Dockerized deployment.

Architecture: MVC with Repository-Service Pattern and Dependency Injection.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.middleware.error_handler import register_exception_handlers
from app.api.auth import router as auth_router
from app.api.users import router as users_router
from app.api.grants import router as grants_router
from app.api.applications import router as applications_router
from app.database.session import engine
from app.database.seed import run_seed
from app.utils.cache import close_redis_client

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.

    Handles startup tasks (database seeding) and shutdown cleanup (closing connections).
    """
    # Startup
    logger.info("Starting Grant Management Portal...")

    # Run database seeding
    try:
        await run_seed()
        logger.info("Database seeding completed.")
    except Exception as e:
        logger.error("Database seeding failed: %s", str(e))

    yield

    # Shutdown
    logger.info("Shutting down Grant Management Portal...")
    await close_redis_client()
    await engine.dispose()
    logger.info("Shutdown complete.")


def create_app() -> FastAPI:
    """
    Application factory.

    Creates and configures the FastAPI application with all routes,
    middleware, and exception handlers.

    Returns:
        Configured FastAPI application instance.
    """
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "A secure, multi-user Grant Management Portal with RBAC, "
            "JWT Authentication, OAuth2 Login, and comprehensive grant lifecycle management."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # CORS Middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register global exception handlers
    register_exception_handlers(app)

    # Include API routers
    app.include_router(auth_router)
    app.include_router(users_router)
    app.include_router(grants_router)
    app.include_router(applications_router)

    # Health check endpoint
    @app.get("/health", tags=["Health"])
    async def health_check():
        """Health check endpoint for Docker and load balancers."""
        return {"status": "healthy", "service": settings.APP_NAME}

    return app


# Create the application instance
app = create_app()
