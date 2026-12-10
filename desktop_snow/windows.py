"""Pencere takibi (Wnck): görünür kenar geometrisi, yığılma sırası, tam ekran durumu."""
import subprocess
from dataclasses import dataclass

import gi

gi.require_version("Wnck", "3.0")
from gi.repository import Wnck  # noqa: E402

ACCEPTED_TYPES = {
    Wnck.WindowType.NORMAL,
    Wnck.WindowType.DIALOG,
    Wnck.WindowType.UTILITY,
}


@dataclass
class WinInfo:
    xid: int
    x: int
    y: int
    w: int
    h: int
    shown: bool         # etkin çalışma alanında görünür ve küçültülmemiş
    minimized: bool
    fullscreen: bool


class WindowTracker:
    """Pencereleri alttan üste sırayla verir; Wnck olay döngüsüyle güncel kalır."""

    def __init__(self):
        self.screen = Wnck.Screen.get_default()
        self.screen.force_update()
        # (xid, istemci genişliği, yüksekliği) -> _GTK_FRAME_EXTENTS (sol, sağ, üst, alt)
        self._extent_cache = {}

    def _gtk_extents(self, win, cw, ch):
        """CSD pencerelerinin görünmez gölge payı. Boyut değişmedikçe önbellekten."""
        key = (win.get_xid(), cw, ch)
        if key in self._extent_cache:
            return self._extent_cache[key]
        ext = (0, 0, 0, 0)
        try:
            out = subprocess.run(
                ["xprop", "-id", str(win.get_xid()), "_GTK_FRAME_EXTENTS"],
                capture_output=True, text=True, timeout=0.5,
            ).stdout
            if "=" in out:
                vals = [int(v) for v in out.split("=", 1)[1].split(",")]
                if len(vals) == 4:
                    ext = tuple(vals)
        except Exception:
            pass
        # Aynı pencerenin eski boyut kayıtlarını at
        self._extent_cache = {k: v for k, v in self._extent_cache.items() if k[0] != key[0]}
        self._extent_cache[key] = ext
        return ext

    def visible_rect(self, win):
        """Görünür dış kenar: SSD'de çerçeve dahil, CSD'de gölge hariç.

        libwnck 3.32+ get_geometry() zaten _NET_FRAME_EXTENTS'i ekler ve
        _GTK_FRAME_EXTENTS'i düşer. Eski sürümde (geometri == istemci geometrisi
        ve gölge payı varsa) payı burada kendimiz düşeriz.
        """
        x, y, w, h = win.get_geometry()
        cx, cy, cw, ch = win.get_client_window_geometry()
        if (x, y, w, h) == (cx, cy, cw, ch):
            left, right, top, bottom = self._gtk_extents(win, cw, ch)
            if left or right or top or bottom:
                x, y = x + left, y + top
                w, h = w - left - right, h - top - bottom
        return x, y, w, h

    def _covers_screen(self, rect):
        sw, sh = self.screen.get_width(), self.screen.get_height()
        x, y, w, h = rect
        return x <= 0 and y <= 0 and x + w >= sw and y + h >= sh

    def snapshot(self):
        """Kabul edilen pencereler, alttan üste. Masaüstü, dock, panel ve menüler hariç."""
        ws = self.screen.get_active_workspace()
        result = []
        for win in self.screen.get_windows_stacked() or []:
            try:
                if win.get_window_type() not in ACCEPTED_TYPES:
                    continue
                if win.is_skip_tasklist() and win.get_window_type() == Wnck.WindowType.NORMAL:
                    # görev çubuğunda olmayan normal pencereler (örn. masaüstü simgeleri) atlanır
                    continue
                minimized = win.is_minimized()
                on_ws = ws is None or win.is_on_workspace(ws)
                x, y, w, h = self.visible_rect(win)
                fullscreen = win.is_fullscreen()
                if fullscreen:
                    # Bazı uygulamalar (örn. RustDesk) tam ekran durumunu taşırken
                    # istemci penceresini küçük tutar; gerçekten ekranı kaplıyor mu bak.
                    client = tuple(win.get_client_window_geometry())
                    if not self._covers_screen(client):
                        fullscreen = False
                        x, y, w, h = client
                result.append(WinInfo(
                    xid=win.get_xid(), x=x, y=y, w=w, h=h,
                    shown=on_ws and not minimized,
                    minimized=minimized,
                    fullscreen=fullscreen,
                ))
            except Exception:
                continue
        return result


def is_desktop_point(px, py, window_rects, workarea):
    """Nokta boş masaüstünde mi: çalışma alanı içinde ve hiçbir uygulama penceresinin üstünde değil.

    Üst panel ve dock çalışma alanının dışında kalır, onlar da masaüstü sayılmaz.
    """
    wx, wy, ww, wh = workarea
    if not (wx <= px < wx + ww and wy <= py < wy + wh):
        return False
    return not any(x <= px < x + w and y <= py < y + h for x, y, w, h in window_rects)
