"""Kalıcılık: kardan adamlar ve duran toplar ~/.config/desktop-snow/state.json'da."""
import json
import os
from pathlib import Path

STATE_PATH = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "desktop-snow" / "state.json"


def _key(season):
    # kış eski biçimle uyumlu kalır ("bodies"); diğer mevsimler kendi anahtarında
    return "bodies" if season in (None, "winter") else season + "_bodies"


def _read(path):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def load(path: Path = STATE_PATH, season=None):
    data = _read(path).get(_key(season), [])
    return data if isinstance(data, list) else []


def save(bodies, path: Path = STATE_PATH, season=None):
    """Yarım yazılmış dosya kalmasın diye önce geçici dosyaya yazar; diğer mevsimler korunur."""
    try:
        data = _read(path)
        data["version"] = 1
        data.setdefault("bodies", [])
        data[_key(season)] = bodies
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        os.replace(tmp, path)
    except OSError:
        pass
