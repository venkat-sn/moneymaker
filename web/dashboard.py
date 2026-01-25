#!/usr/bin/env python3
"""
Simple web dashboard for monitoring PassiveFlow AI Trader.
Displays logs, trading signals, and system status.
"""
import os
import sys
from pathlib import Path
from datetime import datetime
from flask import Flask, render_template, jsonify
import json

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

app = Flask(__name__)

# Paths
PROJECT_ROOT = Path(__file__).parent.parent
LOG_DIR = PROJECT_ROOT / "logs"
CONFIG_PATH = PROJECT_ROOT / "config" / "config.yaml"


@app.route('/')
def index():
    """Main dashboard page."""
    return render_template('dashboard.html')


@app.route('/api/status')
def get_status():
    """Get current system status."""
    try:
        # Check if backend is running (look for recent log activity)
        latest_log = get_latest_log_file()
        if latest_log:
            # Check if log was updated in last 5 minutes
            mtime = os.path.getmtime(latest_log)
            age_seconds = datetime.now().timestamp() - mtime
            backend_running = age_seconds < 300  # 5 minutes
        else:
            backend_running = False

        return jsonify({
            'status': 'running' if backend_running else 'stopped',
            'timestamp': datetime.utcnow().isoformat(),
            'log_dir': str(LOG_DIR),
            'latest_log': str(latest_log) if latest_log else None
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/logs')
def get_logs():
    """Get recent log entries."""
    try:
        latest_log = get_latest_log_file()
        if not latest_log:
            return jsonify({'logs': []})

        # Read last 100 lines
        with open(latest_log, 'r') as f:
            lines = f.readlines()
            recent_lines = lines[-100:]

        # Parse JSON log lines
        logs = []
        for line in recent_lines:
            try:
                log_entry = json.loads(line.strip())
                logs.append(log_entry)
            except:
                # Non-JSON line, skip
                pass

        return jsonify({'logs': logs})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/signals')
def get_signals():
    """Get recent trading signals from logs."""
    try:
        latest_log = get_latest_log_file()
        if not latest_log:
            return jsonify({'signals': []})

        signals = []
        with open(latest_log, 'r') as f:
            for line in f:
                try:
                    log_entry = json.loads(line.strip())
                    # Look for signal-related log messages
                    if 'signal' in log_entry.get('message', '').lower():
                        signals.append(log_entry)
                except:
                    pass

        return jsonify({'signals': signals[-50:]})  # Last 50 signals
    except Exception as e:
        return jsonify({'error': str(e)}), 500


def get_latest_log_file():
    """Find the most recent log file."""
    if not LOG_DIR.exists():
        return None

    log_files = list(LOG_DIR.glob('*.log'))
    if not log_files:
        return None

    # Return most recently modified
    return max(log_files, key=lambda p: p.stat().st_mtime)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
