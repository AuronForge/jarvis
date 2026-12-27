"""FastAPI REST + SSE server for ProductForge Engine."""

from .app import app, create_app, main

__all__ = ["app", "create_app", "main"]
