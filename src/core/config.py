"""
Configuration management for PassiveFlow AI Trader.
Loads YAML config and environment variables with validation.
"""

import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional
from dotenv import load_dotenv


class ConfigError(Exception):
    """Raised when configuration is invalid or missing."""
    pass


class Config:
    """
    Configuration manager for PassiveFlow AI Trader.

    Loads configuration from:
    1. config/config.yaml (base configuration)
    2. Environment variables (overrides)

    Usage:
        config = Config()
        mode = config.get('system.mode')
        llm_model = config.get('llm_providers.gemini.model')
    """

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize configuration manager.

        Args:
            config_path: Optional path to config file.
                        Defaults to config/config.yaml in project root.
        """
        # Load environment variables from .env file
        load_dotenv()

        # Determine project root
        self.project_root = Path(__file__).parent.parent.parent

        # Set config path
        if config_path is None:
            config_path = self.project_root / 'config' / 'config.yaml'
        else:
            config_path = Path(config_path)

        self.config_path = config_path
        self._config: Dict[str, Any] = {}

        # Load configuration
        self._load_config()
        self._apply_env_overrides()
        self._validate_config()

    def _load_config(self):
        """Load YAML configuration file."""
        if not self.config_path.exists():
            raise ConfigError(
                f"Configuration file not found: {self.config_path}\n"
                f"Copy config/config.example.yaml to config/config.yaml and customize it."
            )

        try:
            with open(self.config_path, 'r') as f:
                self._config = yaml.safe_load(f)
        except yaml.YAMLError as e:
            raise ConfigError(f"Error parsing config file: {e}")

        if not self._config:
            raise ConfigError(f"Config file is empty: {self.config_path}")

    def _apply_env_overrides(self):
        """Apply environment variable overrides to config."""
        # System overrides
        if mode := os.getenv('SYSTEM_MODE'):
            self._set_nested('system.mode', mode)
        if log_level := os.getenv('LOG_LEVEL'):
            self._set_nested('system.log_level', log_level)

        # Database overrides
        if db_path := os.getenv('DATABASE_PATH'):
            self._set_nested('database.path', db_path)

        # API Keys
        if polymarket_key := os.getenv('POLYMARKET_PRIVATE_KEY'):
            self._set_nested('platforms.polymarket.private_key', polymarket_key)
        if gemini_key := os.getenv('GEMINI_API_KEY'):
            self._set_nested('llm_providers.gemini.api_key', gemini_key)
        if openai_key := os.getenv('OPENAI_API_KEY'):
            self._set_nested('llm_providers.openai.api_key', openai_key)
        if anthropic_key := os.getenv('ANTHROPIC_API_KEY'):
            self._set_nested('llm_providers.anthropic.api_key', anthropic_key)

        # Ollama endpoints
        if ollama_endpoint := os.getenv('OLLAMA_ENDPOINT'):
            self._set_nested('llm_providers.local_rtx3060.endpoint', ollama_endpoint)
        if ollama_secondary := os.getenv('OLLAMA_SECONDARY_ENDPOINT'):
            self._set_nested('llm_providers.local_ryzen.endpoint', ollama_secondary)

        # Notification services
        if telegram_token := os.getenv('TELEGRAM_BOT_TOKEN'):
            self._set_nested('notifications.telegram.bot_token', telegram_token)
        if telegram_chat := os.getenv('TELEGRAM_CHAT_ID'):
            self._set_nested('notifications.telegram.chat_id', telegram_chat)

        # Flask configuration
        if flask_secret := os.getenv('FLASK_SECRET_KEY'):
            self._set_nested('dashboard.secret_key', flask_secret)
        if flask_debug := os.getenv('FLASK_DEBUG'):
            self._set_nested('dashboard.debug', flask_debug.lower() == 'true')

    def _validate_config(self):
        """Validate critical configuration values."""
        # Validate system mode
        mode = self.get('system.mode', 'paper')
        if mode not in ['paper', 'live']:
            raise ConfigError(f"Invalid system.mode: {mode}. Must be 'paper' or 'live'")

        # Warn if in live mode
        if mode == 'live':
            print("\n" + "="*70)
            print("⚠️  WARNING: System is configured for LIVE TRADING MODE")
            print("⚠️  Real trades will be executed with real money!")
            print("="*70 + "\n")

        # Validate log level
        log_level = self.get('system.log_level', 'INFO')
        valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if log_level not in valid_levels:
            raise ConfigError(
                f"Invalid log_level: {log_level}. Must be one of {valid_levels}"
            )

        # Validate paper trading config
        if mode == 'paper':
            if not self.get('paper_trading.enabled', True):
                raise ConfigError(
                    "system.mode is 'paper' but paper_trading.enabled is false"
                )

        # Validate at least one LLM provider is enabled
        providers = self.get('llm_providers', {})
        enabled_providers = [
            name for name, cfg in providers.items()
            if isinstance(cfg, dict) and cfg.get('enabled', False)
        ]
        if not enabled_providers:
            raise ConfigError("No LLM providers are enabled. Enable at least one.")

        # Validate at least one platform is enabled
        platforms = self.get('platforms', {})
        enabled_platforms = [
            name for name, cfg in platforms.items()
            if isinstance(cfg, dict) and cfg.get('enabled', False)
        ]
        if not enabled_platforms:
            raise ConfigError("No trading platforms are enabled. Enable at least one.")

    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value using dot notation.

        Args:
            key: Configuration key in dot notation (e.g., 'system.mode')
            default: Default value if key not found

        Returns:
            Configuration value or default

        Examples:
            config.get('system.mode')  # Returns 'paper' or 'live'
            config.get('llm_providers.gemini.model')  # Returns model name
        """
        keys = key.split('.')
        value = self._config

        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default

        return value

    def _set_nested(self, key: str, value: Any):
        """Set nested configuration value using dot notation."""
        keys = key.split('.')
        config = self._config

        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]

        config[keys[-1]] = value

    def get_enabled_llm_providers(self) -> list:
        """
        Get list of enabled LLM providers sorted by priority.

        Returns:
            List of (provider_name, provider_config) tuples sorted by priority
        """
        providers = self.get('llm_providers', {})
        enabled = []

        for name, cfg in providers.items():
            if isinstance(cfg, dict) and cfg.get('enabled', False):
                enabled.append((name, cfg))

        # Sort by priority (lower priority number = higher priority)
        enabled.sort(key=lambda x: x[1].get('priority', 999))
        return enabled

    def get_enabled_platforms(self) -> list:
        """
        Get list of enabled trading platforms sorted by priority.

        Returns:
            List of (platform_name, platform_config) tuples sorted by priority
        """
        platforms = self.get('platforms', {})
        enabled = []

        for name, cfg in platforms.items():
            if isinstance(cfg, dict) and cfg.get('enabled', False):
                enabled.append((name, cfg))

        # Sort by priority
        enabled.sort(key=lambda x: x[1].get('priority', 999))
        return enabled

    def get_enabled_strategies(self) -> list:
        """
        Get list of enabled trading strategies.

        Returns:
            List of (strategy_name, strategy_config) tuples
        """
        strategies = self.get('strategies', {})
        enabled = []

        for name, cfg in strategies.items():
            if isinstance(cfg, dict) and cfg.get('enabled', False):
                enabled.append((name, cfg))

        return enabled

    def is_paper_trading(self) -> bool:
        """Check if system is in paper trading mode."""
        return self.get('system.mode', 'paper') == 'paper'

    def is_live_trading(self) -> bool:
        """Check if system is in live trading mode."""
        return self.get('system.mode', 'paper') == 'live'

    def get_database_path(self) -> Path:
        """Get absolute path to database file."""
        db_path = self.get('database.path', 'database/passiveflow.db')
        if not os.path.isabs(db_path):
            db_path = self.project_root / db_path
        return Path(db_path)

    def get_log_level(self) -> str:
        """Get configured log level."""
        return self.get('system.log_level', 'INFO')

    def __repr__(self) -> str:
        """String representation of config."""
        mode = self.get('system.mode', 'unknown')
        providers = len(self.get_enabled_llm_providers())
        platforms = len(self.get_enabled_platforms())
        return (
            f"Config(mode={mode}, "
            f"providers={providers}, "
            f"platforms={platforms})"
        )


# Global config instance
_config: Optional[Config] = None


def get_config(config_path: Optional[str] = None) -> Config:
    """
    Get or create the global config instance.

    Args:
        config_path: Optional path to config file (only used on first call)

    Returns:
        Config: The configuration instance
    """
    global _config
    if _config is None:
        _config = Config(config_path)
    return _config


def reload_config(config_path: Optional[str] = None):
    """
    Force reload of configuration.

    Args:
        config_path: Optional path to config file
    """
    global _config
    _config = Config(config_path)
    return _config
