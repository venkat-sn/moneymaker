# Development Preferences

**Last Updated:** 2026-01-21

## Package Management

- **Use `uv` for all package management** (NOT pip, pip3, or venv)
- Virtual environment location: `.venv/` in project root
- Never use regular pip/venv - always use uv

### Common Commands
```bash
# Create venv
uv venv

# Install dependencies
uv pip install -r requirements.txt

# Install dev dependencies
uv pip install -r requirements-dev.txt

# Add new package
uv pip install <package>

# Activate venv
source .venv/bin/activate
```

## Python Environment

- Python 3.12+ preferred
- Use type hints
- Follow PEP 8 style guide

## Testing

- Framework: pytest
- Target coverage: 60%+

## Git

- Commit frequently with clear messages
- Never commit .env files (in .gitignore)
- Keep CONTEXT.md updated before major checkpoints
