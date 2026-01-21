"""
Structured logging framework for PassiveFlow AI Trader.
Provides JSON-formatted logs with database integration.
"""

import logging
import sys
import os
from pathlib import Path
from datetime import datetime
from typing import Optional
from pythonjsonlogger import jsonlogger


class CustomJsonFormatter(jsonlogger.JsonFormatter):
    """Custom JSON formatter with additional fields."""

    def add_fields(self, log_record, record, message_dict):
        """Add custom fields to log record."""
        super(CustomJsonFormatter, self).add_fields(log_record, record, message_dict)

        # Add timestamp in ISO format
        log_record['timestamp'] = datetime.utcnow().isoformat() + 'Z'

        # Add log level
        log_record['level'] = record.levelname

        # Add component (logger name)
        log_record['component'] = record.name

        # Add file and line number for debugging
        if record.levelno >= logging.WARNING:
            log_record['file'] = record.filename
            log_record['line'] = record.lineno
            log_record['function'] = record.funcName


class DatabaseLogHandler(logging.Handler):
    """
    Custom log handler that writes critical logs to database.
    Only logs WARNING and above to avoid database spam.
    """

    def __init__(self, level=logging.WARNING):
        """Initialize database log handler."""
        super().__init__(level)
        self._db_manager = None

    def _get_db_manager(self):
        """Lazy load database manager to avoid circular imports."""
        if self._db_manager is None:
            from src.core.database import get_db_manager
            self._db_manager = get_db_manager()
        return self._db_manager

    def emit(self, record):
        """Write log record to database."""
        try:
            from src.core.models import SystemLog, LogLevel

            # Map logging level to our enum
            level_map = {
                'INFO': LogLevel.INFO,
                'WARNING': LogLevel.WARNING,
                'ERROR': LogLevel.ERROR,
                'CRITICAL': LogLevel.CRITICAL
            }

            log_level = level_map.get(record.levelname, LogLevel.INFO)

            # Get database manager
            db_manager = self._get_db_manager()

            # Create log entry
            with db_manager.get_session() as session:
                log_entry = SystemLog(
                    level=log_level,
                    component=record.name,
                    message=self.format(record),
                    timestamp=datetime.utcnow()
                )
                session.add(log_entry)
                session.commit()

        except Exception as e:
            # Don't crash if database logging fails
            print(f"Failed to log to database: {e}", file=sys.stderr)


class LoggerManager:
    """
    Manages application logging configuration.

    Sets up:
    - Console handler (stdout) with colored output
    - File handler (JSON format) for all logs
    - Database handler for WARNING+ logs
    """

    def __init__(
        self,
        log_level: str = 'INFO',
        log_dir: Optional[Path] = None,
        enable_database_logging: bool = True
    ):
        """
        Initialize logger manager.

        Args:
            log_level: Minimum log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            log_dir: Directory for log files (defaults to project_root/logs)
            enable_database_logging: If True, logs WARNING+ to database
        """
        self.log_level = getattr(logging, log_level.upper())

        # Determine log directory
        if log_dir is None:
            project_root = Path(__file__).parent.parent.parent
            log_dir = project_root / 'logs'

        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)

        self.enable_database_logging = enable_database_logging

        # Configure root logger
        self._configure_root_logger()

    def _configure_root_logger(self):
        """Configure the root logger with handlers."""
        root_logger = logging.getLogger()
        root_logger.setLevel(self.log_level)

        # Remove any existing handlers
        root_logger.handlers.clear()

        # 1. Console Handler (human-readable format)
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(self.log_level)
        console_format = logging.Formatter(
            '%(asctime)s [%(levelname)s] %(name)s: %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(console_format)
        root_logger.addHandler(console_handler)

        # 2. File Handler (JSON format for machine parsing)
        log_file = self.log_dir / f"passiveflow_{datetime.now().strftime('%Y%m%d')}.log"
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(self.log_level)
        json_formatter = CustomJsonFormatter(
            '%(timestamp)s %(level)s %(component)s %(message)s'
        )
        file_handler.setFormatter(json_formatter)
        root_logger.addHandler(file_handler)

        # 3. Database Handler (WARNING and above)
        if self.enable_database_logging:
            try:
                db_handler = DatabaseLogHandler(level=logging.WARNING)
                db_handler.setFormatter(console_format)  # Use simple format for DB
                root_logger.addHandler(db_handler)
            except Exception as e:
                # Database logging is optional, don't crash if it fails
                root_logger.warning(
                    f"Database logging disabled due to error: {e}"
                )

        root_logger.info(
            f"Logging initialized (level={logging.getLevelName(self.log_level)}, "
            f"log_dir={self.log_dir})"
        )

    def get_logger(self, name: str) -> logging.Logger:
        """
        Get a logger for a specific component.

        Args:
            name: Logger name (typically module name)

        Returns:
            Logger instance
        """
        return logging.getLogger(name)

    def rotate_logs(self, keep_days: int = 30):
        """
        Delete log files older than keep_days.

        Args:
            keep_days: Number of days of logs to keep
        """
        cutoff_time = datetime.now().timestamp() - (keep_days * 86400)

        deleted_count = 0
        for log_file in self.log_dir.glob('passiveflow_*.log'):
            if log_file.stat().st_mtime < cutoff_time:
                log_file.unlink()
                deleted_count += 1

        if deleted_count > 0:
            logging.info(f"Rotated {deleted_count} old log files")


# Global logger manager instance
_logger_manager: Optional[LoggerManager] = None


def setup_logging(
    log_level: str = 'INFO',
    log_dir: Optional[Path] = None,
    enable_database_logging: bool = True
) -> LoggerManager:
    """
    Set up application logging.

    This should be called once at application startup.

    Args:
        log_level: Minimum log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_dir: Directory for log files (defaults to project_root/logs)
        enable_database_logging: If True, logs WARNING+ to database

    Returns:
        LoggerManager instance
    """
    global _logger_manager
    _logger_manager = LoggerManager(
        log_level=log_level,
        log_dir=log_dir,
        enable_database_logging=enable_database_logging
    )
    return _logger_manager


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger for a specific component.

    Args:
        name: Logger name (typically __name__ in calling module)

    Returns:
        Logger instance

    Usage:
        logger = get_logger(__name__)
        logger.info("Starting data ingestion")
        logger.error("Failed to fetch market data", exc_info=True)
    """
    if _logger_manager is None:
        # Auto-initialize with defaults if not already set up
        setup_logging()

    return logging.getLogger(name)


def log_exception(logger: logging.Logger, message: str):
    """
    Log an exception with full traceback.

    Args:
        logger: Logger instance
        message: Error message

    Usage:
        try:
            risky_operation()
        except Exception as e:
            log_exception(logger, "Failed to execute trade")
    """
    logger.error(message, exc_info=True)
