"""Kar taneleri ve dökülen kar parçacıkları: numpy dizileriyle vektörel fizik."""
import numpy as np

KIND_FLAKE = 0      # gökten yağan tane: salınımlı, yavaş
KIND_CHUNK = 1      # dökülen/savrulan kar: yerçekimli, hızlı

GRAVITY = 520.0
CHUNK_TERMINAL = 380.0


class FlakeField:
    """Tüm hareketli kar parçalarını sütun dizilerinde tutar."""

    FIELDS = ("x", "y", "vx", "vy", "r", "a", "term", "amp", "freq", "phase", "mass", "kind")

    def __init__(self, rng: np.random.Generator):
        self.rng = rng
        for name in self.FIELDS:
            setattr(self, name, np.zeros(0, dtype=np.float32))
        self.prev_y = np.zeros(0, dtype=np.float32)
        self.prev_x = np.zeros(0, dtype=np.float32)
        self.wind = 0.0
        self._wind_target = 0.0
        self._wind_timer = 0.0

    def __len__(self):
        return self.x.shape[0]

    def count_kind(self, kind: int) -> int:
        return int(np.count_nonzero(self.kind == kind))

    def _append(self, **cols):
        n = len(cols["x"])
        if n == 0:
            return
        for name in self.FIELDS:
            arr = np.asarray(cols[name], dtype=np.float32)
            if arr.ndim == 0:
                arr = np.full(n, arr, dtype=np.float32)
            setattr(self, name, np.concatenate([getattr(self, name), arr]))
        self.prev_x = np.concatenate([self.prev_x, np.asarray(cols["x"], np.float32)])
        self.prev_y = np.concatenate([self.prev_y, np.asarray(cols["y"], np.float32)])

    def spawn_flakes(self, n: int, width: int, settings):
        """Ekranın üstünden n yeni tane doğurur. Küçük taneler daha sık."""
        if n <= 0:
            return
        rng = self.rng
        # Küçük boyutlara ağırlık veren dağılım
        u = rng.random(n) ** 1.8
        r = settings.flake_min_r + u * (settings.flake_max_r - settings.flake_min_r)
        self._append(
            x=rng.uniform(-40, width + 40, n),
            y=rng.uniform(-30, -6, n),
            vx=np.zeros(n),
            vy=rng.uniform(15, 40, n),
            r=r,
            a=rng.uniform(0.55, 0.95, n),
            term=22 + r * 15 + rng.uniform(-6, 6, n),
            amp=rng.uniform(8, 28, n),
            freq=rng.uniform(0.25, 0.9, n),
            phase=rng.uniform(0, 2 * np.pi, n),
            mass=(r * r) * settings.deposit_scale * 2.2,
            kind=KIND_FLAKE,
        )

    def spawn_chunks(self, xs, ys, vxs, vys, mass_each, max_total: int):
        """Dökülen/savrulan kar parçacıkları ekler (tavanı aşmadan)."""
        room = max_total - self.count_kind(KIND_CHUNK)
        n = min(len(xs), max(0, room))
        if n <= 0:
            return
        rng = self.rng
        r = rng.uniform(1.0, 2.1, n)
        self._append(
            x=np.asarray(xs[:n]), y=np.asarray(ys[:n]),
            vx=np.asarray(vxs[:n]), vy=np.asarray(vys[:n]),
            r=r, a=rng.uniform(0.75, 0.95, n),
            term=CHUNK_TERMINAL, amp=0.0, freq=0.0, phase=0.0,
            mass=np.full(n, mass_each, np.float32) if np.ndim(mass_each) == 0 else np.asarray(mass_each[:n]),
            kind=KIND_CHUNK,
        )

    def update(self, dt: float):
        if len(self) == 0:
            self._update_wind(dt)
            return
        self._update_wind(dt)
        self.prev_x = self.x.copy()
        self.prev_y = self.y.copy()
        flake = self.kind == KIND_FLAKE
        chunk = ~flake

        # Taneler: sarkaç benzeri salınım + yavaş rüzgâr, dikey hız terminale yaklaşır
        self.phase += self.freq * (2 * np.pi) * dt
        sway = self.amp * np.cos(self.phase) * self.freq * 2.0
        target_vx = self.wind * (0.6 + self.r * 0.25) + sway
        self.vx = np.where(flake, self.vx + (target_vx - self.vx) * min(1.0, 3.0 * dt), self.vx)
        self.vy = np.where(flake, self.vy + (self.term - self.vy) * min(1.0, 2.0 * dt), self.vy)

        # Parçacıklar: yerçekimi ve hava sürtünmesi
        self.vy = np.where(chunk, np.minimum(self.vy + GRAVITY * dt, self.term), self.vy)
        self.vx = np.where(chunk, self.vx * (1.0 - min(1.0, 1.2 * dt)), self.vx)

        self.x += self.vx * dt
        self.y += self.vy * dt

    def _update_wind(self, dt):
        self._wind_timer -= dt
        if self._wind_timer <= 0:
            self._wind_target = float(self.rng.normal(4.0, 10.0))
            self._wind_timer = float(self.rng.uniform(6, 14))
        self.wind += (self._wind_target - self.wind) * min(1.0, 0.25 * dt)

    def keep(self, mask):
        """Yalnız mask=True olanları tutar."""
        for name in self.FIELDS:
            setattr(self, name, getattr(self, name)[mask])
        self.prev_x = self.prev_x[mask]
        self.prev_y = self.prev_y[mask]
