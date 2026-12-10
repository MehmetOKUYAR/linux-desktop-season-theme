"""Kullanıcı ayarları (~/.config/desktop-snow/settings.json) ve .desktop dosyaları."""
import json
import os
from pathlib import Path

from .state import STATE_PATH

CONFIG_DIR = STATE_PATH.parent
SETTINGS_PATH = CONFIG_DIR / "settings.json"
REPO_DIR = Path(__file__).resolve().parent.parent
# .deb ile kurulduysa (/usr altında) sistem başlatıcısı ve tema ikonu kullanılır
INSTALLED = str(REPO_DIR).startswith("/usr/")
LAUNCHER = "desktop-snow" if INSTALLED else str(REPO_DIR / "desktop-snow")
ICON = "desktop-snow" if INSTALLED else str(REPO_DIR / "data" / "desktop-snow.svg")
AUTOSTART_PATH = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "autostart" / "desktop-snow.desktop"
APP_ENTRY_PATH = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "applications" / "desktop-snow.desktop"

DEFAULTS = {"enabled": True, "paused": False, "season": "winter", "santa_interval": 3, "intensity": 1.0, "autostart": True, "plow_interval": 2,
            "plow_on_heavy": True, "plow_smash": True,
            "wind": "light", "wind_dir": "auto", "lights": True, "lights_style": "multi"}
INTENSITY_LEVELS = (("low", 0.5), ("medium", 1.0), ("high", 1.8))
PLOW_INTERVALS = ((1, 1), (2, 2), (5, 5), ("off", 0))   # dakika


def load():
    data = dict(DEFAULTS)
    try:
        with open(SETTINGS_PATH, encoding="utf-8") as fh:
            stored = json.load(fh)
        if isinstance(stored, dict):
            data.update({k: stored[k] for k in DEFAULTS if k in stored})
    except (OSError, ValueError):
        pass
    return data


def save(data):
    try:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        tmp = SETTINGS_PATH.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=1)
        os.replace(tmp, SETTINGS_PATH)
    except OSError:
        pass


def _entry(extra=""):
    return (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=Desktop Snow\n"
        "Name[tr]=Masaüstü Karı\n"
        "Comment=Interactive snowfall for your desktop\n"
        "Comment[tr]=Masaüstünde etkileşimli kar yağışı\n"
        f"Exec={LAUNCHER}\n"
        f"Icon={ICON}\n"
        "Terminal=false\n"
        "Categories=Utility;Amusement;\n"
        "StartupNotify=false\n"
        + extra
    )


def write_autostart(enabled: bool):
    """Açılışta başlatma: dosya kalır, yalnız etkin/pasif bayrağı değişir."""
    try:
        AUTOSTART_PATH.parent.mkdir(parents=True, exist_ok=True)
        flag = "true" if enabled else "false"
        AUTOSTART_PATH.write_text(_entry(
            f"X-GNOME-Autostart-enabled={flag}\nX-GNOME-Autostart-Delay=8\n"), encoding="utf-8")
    except OSError:
        pass


def write_app_entry():
    """Kaynaktan çalışırken uygulama menüsünde görünmesi için (paket kendi dosyasını kurar)."""
    if INSTALLED:
        return
    try:
        APP_ENTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
        content = _entry()
        if not APP_ENTRY_PATH.exists() or APP_ENTRY_PATH.read_text(encoding="utf-8") != content:
            APP_ENTRY_PATH.write_text(content, encoding="utf-8")
    except OSError:
        pass
