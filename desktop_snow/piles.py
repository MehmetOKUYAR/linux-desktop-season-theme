"""Kar yığınları: bir yüzeyin (pencere üst kenarı ya da ekran altı) yükseklik haritası."""
import math
import random

import numpy as np


class Pile:
    """Yatay bir yüzey üstündeki kar. h[i] = i. kolondaki kar yüksekliği (px).

    Yüzey çizgisi y'dedir; karın üst kenarı y - h[i]'dir.
    """

    def __init__(self, x: int, y: int, width: int, col_w: int, max_h: float, is_floor=False):
        self.x = x
        self.y = y
        self.width = width
        self.col_w = col_w
        self.max_h = max_h
        self.is_floor = is_floor
        self.n = max(1, math.ceil(width / col_w))
        self.h = np.zeros(self.n, dtype=np.float32)
        self.visible = np.ones(self.n, dtype=bool)
        self.shown = True       # etkin çalışma alanında ve küçültülmemiş mi
        self.dirty = True       # yeniden çizim gerekiyor mu
        self.occluders = []     # bu yığını örten pencere dikdörtgenleri (x, y, w, h)
        self.seed = random.randrange(1 << 16)   # yaprak/petal dokusunun sabit deseni

    # --- geometri ---------------------------------------------------------
    def bounds(self):
        """Çizim için kapsayan dikdörtgen (x, y, w, h)."""
        top = int(self.y - self.max_h - 3)
        return (int(self.x) - 2, top, int(self.width) + 4, int(self.max_h) + 6)

    def cols_for(self, xs):
        return ((xs - self.x) / self.col_w).astype(np.int32)

    def move_to(self, x: int, y: int):
        self.x, self.y = x, y
        self.dirty = True

    def resize(self, width: int):
        """Genişlik değişince yığını yeni kolon sayısına yeniden örnekler."""
        new_n = max(1, math.ceil(width / self.col_w))
        if new_n != self.n:
            old = np.linspace(0, 1, self.n)
            new = np.linspace(0, 1, new_n)
            self.h = np.interp(new, old, self.h).astype(np.float32)
            self.visible = np.ones(new_n, dtype=bool)
            self.n = new_n
        self.width = width
        self.dirty = True

    # --- fizik ------------------------------------------------------------
    def deposit(self, cols, masses):
        """Kütleyi (px²) kolona ve iki komşusuna yayar."""
        if len(cols) == 0:
            return
        dh = np.asarray(masses, np.float32) / self.col_w
        # 5 kolona yumuşak çan dağılımı: tek tek tanelerden sivri tepe oluşmaz
        for off, wgt in ((-2, 0.1), (-1, 0.2), (0, 0.4), (1, 0.2), (2, 0.1)):
            np.add.at(self.h, np.clip(cols + off, 0, self.n - 1), dh * wgt)
        np.minimum(self.h, self.max_h, out=self.h)
        self.dirty = True

    def take(self, cx: float, radius: float, frac: float) -> float:
        """cx çevresindeki kolonlardan karın bir kısmını alır; alınan kütleyi (px²) döndürür."""
        c = int((cx - self.x) / self.col_w)
        rad = max(1, int(radius / self.col_w))
        lo, hi = max(0, c - rad), min(self.n, c + rad + 1)
        if lo >= hi:
            return 0.0
        w = 1.0 - np.abs(np.arange(lo, hi) - c) / (rad + 1)
        t = self.h[lo:hi] * np.clip(frac * (0.4 + 0.6 * w), 0.0, 1.0) * self.visible[lo:hi]
        self.h[lo:hi] -= t.astype(np.float32)
        self.dirty = True
        return float(t.sum()) * self.col_w

    def relax(self, slope: float, iterations: int = 2):
        """Dik farkları komşu kolona kaydırır (doğal eğim)."""
        if self.n < 2:
            return
        h = self.h
        for _ in range(iterations):
            d = h[:-1] - h[1:]
            excess = np.where(np.abs(d) > slope, (d - np.sign(d) * slope) * 0.25, 0.0)
            if not excess.any():
                break
            h[:-1] -= excess
            h[1:] += excess
            self.dirty = True
        h *= self.visible

    def melt(self, dt: float, base: float, extra: float):
        if not self.h.any():
            return
        rate = base + extra * (self.h / self.max_h) ** 2
        np.maximum(self.h - rate * dt, 0.0, out=self.h)
        self.dirty = True

    def set_visible(self, mask):
        """Örtülen kolonlarda kar tutulmaz."""
        self.visible = mask
        if (self.h * ~mask).any():
            self.h *= mask
            self.dirty = True

    def total_mass(self) -> float:
        return float(self.h.sum()) * self.col_w

    def clear(self):
        self.h[:] = 0
        self.dirty = True

    def spill_samples(self, rng, max_chunks: int = 140, chunk_mass: float = 3.0):
        """Yığını parçacıklara çevirir: (xs, ys, kütle_her_biri). Yığın sıfırlanır."""
        total = self.total_mass()
        if total < 1.0:
            self.clear()
            return None
        n = int(min(max_chunks, max(1, total / chunk_mass)))
        p = self.h / self.h.sum()
        cols = rng.choice(self.n, size=n, p=p)
        xs = self.x + (cols + rng.random(n)) * self.col_w
        ys = self.y - rng.random(n) * self.h[cols]
        self.clear()
        return xs, ys, total / n

    def edge_overflow(self, keep: float):
        """Uçlarda tutunamayan karı döndürür: [(x, y, kütle), ...]."""
        out = []
        if self.is_floor:
            return out
        for idx, ex in ((0, self.x - 1), (self.n - 1, self.x + self.width + 1)):
            if self.visible[idx] and self.h[idx] > keep:
                m = (self.h[idx] - keep) * self.col_w
                self.h[idx] = keep
                out.append((ex, self.y - keep, m))
                self.dirty = True
        return out
