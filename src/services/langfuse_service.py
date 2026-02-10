"""
Langfuse Service - Optional observability service for agent monitoring

This is a placeholder for Langfuse integration. Enable by setting LANGFUSE_ENABLED=true in .env
"""

import os

from src.utils.logger import get_logger

logger = get_logger(__name__)


class LangfuseService:
    """Service for managing Langfuse observability integration."""

    def __init__(self):
        self.enabled = os.getenv("LANGFUSE_ENABLED", "false").lower() == "true"
        self._handler = None

        if self.enabled:
            try:
                from langfuse.callback import CallbackHandler

                public_key = os.getenv("LANGFUSE_PUBLIC_KEY")
                secret_key = os.getenv("LANGFUSE_SECRET_KEY")
                host = os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com")

                if not public_key or not secret_key:
                    logger.warning("Langfuse keys not configured. Disabling Langfuse.")
                    self.enabled = False
                else:
                    self._handler = CallbackHandler(public_key=public_key, secret_key=secret_key, host=host)
                    logger.info("Langfuse service initialized")
            except ImportError:
                logger.warning("Langfuse not installed. Disabling Langfuse observability.")
                self.enabled = False
            except Exception as e:
                logger.error(f"Failed to initialize Langfuse: {e}")
                self.enabled = False
        else:
            logger.info("Langfuse service disabled")

    def get_handler(self) -> any | None:
        """Get the Langfuse callback handler if enabled."""
        return self._handler if self.enabled else None

    def flush(self):
        """Flush any pending traces to Langfuse."""
        if self.enabled and self._handler:
            try:
                self._handler.flush()
                logger.info("Langfuse traces flushed")
            except Exception as e:
                logger.error(f"Error flushing Langfuse: {e}")


# Global singleton instance
langfuse_service = LangfuseService()
