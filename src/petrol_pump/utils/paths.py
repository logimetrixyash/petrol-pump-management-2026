"""Path resolution utilities."""

from pathlib import Path
from petrol_pump.config import PROJECT_ROOT


def resolve_project_path(path: str | Path) -> Path:
    """Resolve a path relative to the project root if it is not already absolute."""
    p = Path(path)
    if p.is_absolute():
        return p
    return (PROJECT_ROOT / p).resolve()
