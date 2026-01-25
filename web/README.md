# PassiveFlow AI Trader - Web Dashboard

A real-time monitoring dashboard for the PassiveFlow AI prediction market trading system.

## Features

- **Live System Status**: Shows if backend is running
- **Real-time Logs**: View recent log entries with filtering by level (INFO, WARNING, ERROR)
- **Trading Signals**: Monitor generated trading signals in real-time
- **Auto-refresh**: Updates every 10 seconds automatically

## Running the Dashboard

### Option 1: Standalone (Development)
```bash
cd web
source ../.venv/bin/activate
python dashboard.py
```

Then open: http://localhost:5000

### Option 2: As Systemd Service (Production)
```bash
# Install services
./scripts/install_services.sh

# Start both backend and frontend
sudo systemctl start passiveflow-backend passiveflow-frontend

# Check status
sudo systemctl status passiveflow-frontend
```

Then open: http://localhost:5000

## API Endpoints

The dashboard exposes these REST API endpoints:

- `GET /api/status` - System status and health check
- `GET /api/logs` - Recent log entries (last 100)
- `GET /api/signals` - Recent trading signals (last 50)

## Port

The dashboard runs on port **5000** by default. Make sure this port is available.
