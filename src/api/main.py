"""FastAPI application entry point."""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from src.config import settings
from src.api.routes import allergens, products, predictions, users, stats, health


# Rate limiter
limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan handler for startup/shutdown events."""
    # Startup
    print(f"Starting {settings.app_name} API...")
    print(f"Environment: {settings.app_env}")
    print(f"Debug mode: {settings.debug}")

    yield

    # Shutdown
    print("Shutting down API...")


# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    description="""
    ## Fragrance Allergen Prediction API

    Predict the presence and concentration of the 26 EU-regulated fragrance allergens
    in commercial perfumes using machine learning.

    ### Features
    - **Allergen Predictions**: Get allergen probability scores for any perfume
    - **Product Database**: Search 50,000+ perfumes with note pyramids
    - **Personalized Risk**: Calculate risk scores based on your allergy profile
    - **Historical Analysis**: Track allergen trends and reformulations over time

    ### Authentication
    - Free tier: 100 requests/hour (no API key required)
    - Premium tier: Unlimited requests (API key required)

    ### Contact
    - GitHub: https://github.com/JasperZG/scentallergy
    """,
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
)

# Add rate limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.is_development else ["https://scentallergy.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health.router, tags=["Health"])
app.include_router(allergens.router, prefix="/api/allergens", tags=["Allergens"])
app.include_router(products.router, prefix="/api/products", tags=["Products"])
app.include_router(predictions.router, prefix="/api/predictions", tags=["Predictions"])
app.include_router(users.router, prefix="/api/users", tags=["Users"])
app.include_router(stats.router, prefix="/api/stats", tags=["Statistics"])


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": settings.app_name,
        "version": "1.0.0",
        "description": "Fragrance Allergen Prediction API",
        "docs": "/docs",
        "health": "/health",
    }
