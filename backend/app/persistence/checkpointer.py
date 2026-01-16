"""
Checkpointer Implementation

Provides checkpoint persistence for LangGraph workflows:
- Memory-based (development)
- SQLite-based (local production)
"""

from typing import Any

import structlog
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver

from app.config import get_settings

logger = structlog.get_logger(__name__)


class CheckpointManager:
    """
    Manages checkpoint persistence for workflows.
    
    Supports multiple backends:
    - memory: Fast, ephemeral (for development)
    - sqlite: Persistent, local (for production)
    """
    
    def __init__(self) -> None:
        self._settings = get_settings()
        self._checkpointer: BaseCheckpointSaver | None = None
    
    def get_checkpointer(self) -> BaseCheckpointSaver:
        """
        Get or create the checkpointer.
        
        Returns:
            Configured BaseCheckpointSaver instance
        """
        if self._checkpointer is None:
            storage_type = self._settings.checkpoint.checkpoint_storage
            
            if storage_type == "memory":
                self._checkpointer = self._create_memory_checkpointer()
            elif storage_type == "sqlite":
                self._checkpointer = self._create_sqlite_checkpointer()
            else:
                logger.warning(f"Unknown storage type: {storage_type}, using memory")
                self._checkpointer = self._create_memory_checkpointer()
        
        return self._checkpointer
    
    def _create_memory_checkpointer(self) -> MemorySaver:
        """Create in-memory checkpointer."""
        logger.info("Using memory checkpointer")
        return MemorySaver()
    
    def _create_sqlite_checkpointer(self) -> BaseCheckpointSaver:
        """Create SQLite-based checkpointer."""
        try:
            from langgraph.checkpoint.sqlite import SqliteSaver
            
            path = self._settings.checkpoint.sqlite_checkpoint_path
            logger.info(f"Using SQLite checkpointer: {path}")
            
            return SqliteSaver.from_conn_string(path)
        except ImportError:
            logger.warning("SQLite saver not available, falling back to memory")
            return self._create_memory_checkpointer()


# Singleton
_checkpoint_manager: CheckpointManager | None = None


def get_checkpoint_manager() -> CheckpointManager:
    """Get singleton checkpoint manager."""
    global _checkpoint_manager
    if _checkpoint_manager is None:
        _checkpoint_manager = CheckpointManager()
    return _checkpoint_manager


def get_checkpointer() -> BaseCheckpointSaver:
    """Get the checkpointer instance."""
    return get_checkpoint_manager().get_checkpointer()
