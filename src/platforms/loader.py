"""
Platform Loader.
Creates and initializes trading platforms from configuration.
"""

from typing import List, Optional

from src.core.config import get_config
from src.core.logger import get_logger
from src.platforms.base import BaseTradingPlatform
from src.platforms.polymarket import PolymarketPlatform

logger = get_logger(__name__)


def load_trading_platforms(paper_trading: bool = True) -> List[BaseTradingPlatform]:
    """
    Load and initialize all enabled trading platforms from configuration.

    Args:
        paper_trading: If True, all platforms operate in paper trading mode

    Returns:
        List of initialized trading platforms
    """
    config = get_config()
    enabled_platforms_config = config.get_enabled_platforms()

    if not enabled_platforms_config:
        logger.error("No trading platforms are enabled in configuration")
        return []

    platforms: List[BaseTradingPlatform] = []

    for platform_name, platform_config in enabled_platforms_config:
        try:
            # Create platform instance
            platform = _create_platform(platform_name, platform_config, paper_trading)

            if platform:
                # Try to initialize
                logger.info(f"Initializing platform: {platform_name}")
                if platform.initialize():
                    platforms.append(platform)
                    logger.info(
                        f"✓ {platform_name} initialized successfully "
                        f"(priority {platform_config.get('priority')})"
                    )
                else:
                    logger.warning(
                        f"✗ {platform_name} failed to initialize"
                    )
            else:
                logger.warning(f"Unknown platform type: {platform_name}")

        except Exception as e:
            logger.error(f"Error creating platform {platform_name}: {e}")
            continue

    if not platforms:
        logger.warning("No trading platforms could be initialized")
        return []

    logger.info(
        f"Initialized {len(platforms)} platform(s): "
        f"{[p.get_name() for p in platforms]}"
    )

    return platforms


def _create_platform(
    platform_name: str,
    platform_config: dict,
    paper_trading: bool
) -> Optional[BaseTradingPlatform]:
    """
    Create a platform instance based on platform name.

    Args:
        platform_name: Name of the platform
        platform_config: Platform configuration
        paper_trading: Paper trading mode flag

    Returns:
        BaseTradingPlatform instance or None
    """
    # Map platform names to classes
    platform_classes = {
        'polymarket': PolymarketPlatform,
        # Future: 'robinhood': RobinhoodPlatform,
        # Future: 'kalshi': KalshiPlatform,
    }

    platform_class = platform_classes.get(platform_name)

    if not platform_class:
        logger.warning(f"Unknown platform: {platform_name}")
        return None

    return platform_class(platform_config, paper_trading=paper_trading)


# Global platforms instance
_platforms: Optional[List[BaseTradingPlatform]] = None


def get_trading_platforms(paper_trading: bool = True) -> List[BaseTradingPlatform]:
    """
    Get or create the global trading platforms list.

    Args:
        paper_trading: Paper trading mode flag

    Returns:
        List of initialized trading platforms
    """
    global _platforms

    if _platforms is None:
        _platforms = load_trading_platforms(paper_trading)

    return _platforms


def reload_trading_platforms(paper_trading: bool = True) -> List[BaseTradingPlatform]:
    """
    Force reload of all trading platforms.

    Args:
        paper_trading: Paper trading mode flag

    Returns:
        New list of trading platforms
    """
    global _platforms
    _platforms = load_trading_platforms(paper_trading)
    return _platforms
