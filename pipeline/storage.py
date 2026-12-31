import json
import os
import shutil
import tempfile
from datetime import datetime
from pathlib import Path


def _backup_revision(path: Path) -> None:
    """Save a timestamped copy inside a sibling history/ folder before overwriting."""
    if not path.exists():
        return
    history_dir = path.parent / "history"
    history_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = history_dir / f"{path.stem}_{stamp}{path.suffix}"
    shutil.copy2(path, backup)


def atomic_write_text(path: Path, content: str, keep_history: bool = False) -> None:
    """Write via a temp file + os.replace so crashes never corrupt your file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if keep_history:
        _backup_revision(path)

    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=".tmp_", suffix=path.suffix)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as tmp:
            tmp.write(content)
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.remove(tmp_name)
        raise


def atomic_write_json(path: Path, data, keep_history: bool = False) -> None:
    atomic_write_text(path, json.dumps(data, indent=2), keep_history=keep_history)


def read_json(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))