"""
Database connection manager for PassiveFlow AI Trader.
Handles SQLite database initialization and session management.
"""

import os
from contextlib import contextmanager
from typing import Generator
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

from src.core.models import Base


class DatabaseManager:
    """Manages database connections and sessions."""

    def __init__(self, db_path: str = None):
        """
        Initialize database manager.

        Args:
            db_path: Path to SQLite database file. Defaults to database/passiveflow.db
        """
        if db_path is None:
            # Default to project root/database/passiveflow.db
            project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            db_dir = os.path.join(project_root, 'database')
            os.makedirs(db_dir, exist_ok=True)
            db_path = os.path.join(db_dir, 'passiveflow.db')

        self.db_path = db_path
        self.engine = None
        self.SessionLocal = None
        self._initialize_engine()

    def _initialize_engine(self):
        """Create database engine and session factory."""
        # Enable WAL mode for better concurrency
        database_url = f'sqlite:///{self.db_path}'

        # Create engine with appropriate settings
        self.engine = create_engine(
            database_url,
            connect_args={
                'check_same_thread': False,  # Allow multi-threaded access
                'timeout': 30  # 30 second timeout for lock acquisition
            },
            poolclass=StaticPool,  # Use static pool for SQLite
            echo=False  # Set to True for SQL debugging
        )

        # Enable foreign keys for SQLite
        @event.listens_for(Engine, "connect")
        def set_sqlite_pragma(dbapi_conn, connection_record):
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA journal_mode=WAL")  # Write-Ahead Logging
            cursor.close()

        # Create session factory
        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine
        )

    def create_all_tables(self):
        """Create all database tables if they don't exist."""
        Base.metadata.create_all(bind=self.engine)

    def drop_all_tables(self):
        """Drop all database tables. USE WITH CAUTION!"""
        Base.metadata.drop_all(bind=self.engine)

    @contextmanager
    def get_session(self) -> Generator[Session, None, None]:
        """
        Context manager for database sessions.

        Usage:
            with db_manager.get_session() as session:
                # Use session here
                session.add(obj)
                session.commit()

        Yields:
            Session: SQLAlchemy database session
        """
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def get_db_size_mb(self) -> float:
        """Get current database file size in MB."""
        if os.path.exists(self.db_path):
            size_bytes = os.path.getsize(self.db_path)
            return size_bytes / (1024 * 1024)
        return 0.0

    def backup_database(self, backup_path: str = None) -> str:
        """
        Create a backup copy of the database.

        Args:
            backup_path: Optional custom backup path. If not provided,
                        creates timestamped backup in backups/ directory.

        Returns:
            str: Path to the backup file
        """
        import shutil
        from datetime import datetime

        if backup_path is None:
            # Create timestamped backup
            project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            backup_dir = os.path.join(project_root, 'backups')
            os.makedirs(backup_dir, exist_ok=True)

            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_path = os.path.join(backup_dir, f'passiveflow_backup_{timestamp}.db')

        # Copy database file
        shutil.copy2(self.db_path, backup_path)
        return backup_path

    def vacuum(self):
        """Optimize database by reclaiming unused space."""
        with self.engine.connect() as conn:
            conn.execute("VACUUM")


# Global database manager instance
_db_manager = None


def get_db_manager(db_path: str = None) -> DatabaseManager:
    """
    Get or create the global database manager instance.

    Args:
        db_path: Optional database path (only used on first call)

    Returns:
        DatabaseManager: The database manager instance
    """
    global _db_manager
    if _db_manager is None:
        _db_manager = DatabaseManager(db_path)
    return _db_manager
