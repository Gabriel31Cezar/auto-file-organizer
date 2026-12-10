import sys
from pathlib import Path


def get_resource_path(relative_path: str) -> Path:
    """Retorna o caminho absoluto do recurso tanto em desenvolvimento quanto no .exe (PyInstaller)."""
    base_path = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent.parent))
    return base_path / relative_path