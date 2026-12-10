"""Kalıcılık: kardan adamlar ve duran toplar ~/.config/desktop-snow/state.json'da."""
import json
import os
from pathlib import Path

STATE_PATH = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "desktop-snow" / "state.json"


def load(path: Path = STATE_PATH):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        return data.get("bodies", []) if isinstance(data, dict) else []
    except (OSError, ValueError):
        return []


def save(bodies, path: Path = STATE_PATH):
    """Yarım yazılmış dosya kalmasın diye önce geçici dosyaya yazar."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"version": 1, "bodies": bodies}, fh)
        os.replace(tmp, path)
    except OSError:
        pass
