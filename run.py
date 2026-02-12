#!/usr/bin/env python
"""
Run the ScentAllergy API server.

Usage:
    python run.py
    python run.py --reload  # Development mode with auto-reload
"""

import argparse
import uvicorn

from src.config import settings


def main():
    parser = argparse.ArgumentParser(description="Run ScentAllergy API")
    parser.add_argument(
        "--reload",
        action="store_true",
        help="Enable auto-reload for development",
    )
    parser.add_argument(
        "--host",
        default=settings.api_host,
        help=f"Host to bind to (default: {settings.api_host})",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=settings.api_port,
        help=f"Port to bind to (default: {settings.api_port})",
    )
    args = parser.parse_args()

    print("=" * 60)
    print("ScentAllergy - Fragrance Allergen Prediction API")
    print("=" * 60)
    print(f"Environment: {settings.app_env}")
    print(f"Debug mode: {settings.debug}")
    print(f"Starting server at http://{args.host}:{args.port}")
    print(f"API docs at http://{args.host}:{args.port}/docs")
    print("=" * 60)

    uvicorn.run(
        "src.api.main:app",
        host=args.host,
        port=args.port,
        reload=args.reload or settings.is_development,
        log_level=settings.log_level.lower(),
    )


if __name__ == "__main__":
    main()
