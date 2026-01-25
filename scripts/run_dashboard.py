#!/usr/bin/env python3
"""
Run the PassiveFlow AI Trader Dashboard.
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.dashboard.app import run_dashboard

if __name__ == '__main__':
    run_dashboard()
