"""Local FastAPI server package for SynapseTranslate (binds to 127.0.0.1)."""

from server.app import create_app

__all__ = ["create_app"]
