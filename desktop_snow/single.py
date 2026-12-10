"""Tek örnek: kilit dosyası + komut soketi. İkinci başlatma komutunu ilkine iletir."""
import fcntl
import os
import socket
from pathlib import Path

from gi.repository import GLib

RUNTIME = Path(os.environ.get("XDG_RUNTIME_DIR") or f"/tmp/desktop-snow-{os.getuid()}")
LOCK_PATH = RUNTIME / "desktop-snow.lock"
SOCK_PATH = RUNTIME / "desktop-snow.sock"


class Instance:
    def __init__(self):
        self._lock_fh = None
        self._sock = None

    def acquire(self) -> bool:
        """Kilidi alırsa birincil örnektir."""
        RUNTIME.mkdir(parents=True, exist_ok=True)
        fh = open(LOCK_PATH, "a+")
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            fh.close()
            return False
        fh.seek(0)
        fh.truncate()
        fh.write(str(os.getpid()))
        fh.flush()
        self._lock_fh = fh
        return True

    def listen(self, on_command):
        """Komut soketini ana döngüye bağlar."""
        try:
            SOCK_PATH.unlink()
        except FileNotFoundError:
            pass
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.bind(str(SOCK_PATH))
        os.chmod(SOCK_PATH, 0o600)
        s.listen(4)
        s.setblocking(False)
        self._sock = s

        def _accept(_fd, _cond):
            try:
                conn, _ = s.accept()
                conn.settimeout(0.5)
                data = conn.recv(256).decode("utf-8", "replace").strip()
                conn.close()
                for cmd in data.split():
                    on_command(cmd)
            except OSError:
                pass
            return True

        GLib.io_add_watch(s.fileno(), GLib.PRIORITY_DEFAULT, GLib.IOCondition.IN, _accept)

    def close(self):
        if self._sock is not None:
            self._sock.close()
            try:
                SOCK_PATH.unlink()
            except FileNotFoundError:
                pass


def send(commands) -> bool:
    """Çalışan örneğe komut gönderir."""
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(1.0)
        s.connect(str(SOCK_PATH))
        s.sendall((" ".join(commands) or "show").encode())
        s.close()
        return True
    except OSError:
        return False
