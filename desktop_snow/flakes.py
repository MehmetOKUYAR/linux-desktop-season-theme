"""Kar taneleri ve dökülen kar parçacıkları: numpy dizileriyle vektörel fizik."""
import numpy as np

KIND_FLAKE = 0      # gökten yağan tane: salınımlı, yavaş
KIND_CHUNK = 1      # dökülen/savrulan kar: yerçekimli, hızlı

GRAVITY = 520.0
CHUNK_TERMINAL = 380.0


class FlakeField:
    """Tüm hareketli kar parçalarını sütun dizilerinde tutar."""

    # rot/spin/var/drift yalnız yaprak ve petallerde kullanılır (karda sıfır)
    # wk: rüzgârdan etkilenme katsayısı (iri kar biraz daha, petal en çok sürüklenir)
    FIELDS = ("x", "y", "vx", "vy", "r", "a", "term", "amp", "freq", "phase", "mass", "kind",
              "rot", "spin", "var", "drift", "wk")

    def __init__(self, rng: np.random.Generator):
        self.rng = rng
        for name in self.FIELDS:
            setattr(self, name, np.zeros(0, dtype=np.float32))
        self.prev_y = np.zeros(0, dtype=np.float32)
        self.prev_x = np.zeros(0, dtype=np.float32)
        self.wind = 0.0                     # yatay rüzgâr (px/s); World her karede Wind'den yazar
        self.chunk_term = CHUNK_TERMINAL    # mevsime göre: yapraklar daha yavaş düşer
        self.chunk_drag = 1.2
        self.n_var = 1                      # dökülen parçalara verilecek görünüm çeşidi sayısı

    def __len__(self):
        return self.x.shape[0]

    def count_kind(self, kind: int) -> int:
        return int(np.count_nonzero(self.kind == kind))

    def _append(self, **cols):
        n = len(cols["x"])
        if n == 0:
            return
        for name in ("rot", "spin", "var", "drift"):
            cols.setdefault(name, 0.0)
        cols.setdefault("wk", 1.0)
        for name in self.FIELDS:
            arr = np.asarray(cols[name], dtype=np.float32)
            if arr.ndim == 0:
                arr = np.full(n, arr, dtype=np.float32)
            setattr(self, name, np.concatenate([getattr(self, name), arr]))
        self.prev_x = np.concatenate([self.prev_x, np.asarray(cols["x"], np.float32)])
        self.prev_y = np.concatenate([self.prev_y, np.asarray(cols["y"], np.float32)])

    def _entry(self, n, width, height, mean_vy, y0=-30, y1=-6):
        """Doğum noktaları: çoğu üst kenardan; rüzgâr eserken bir kısmı rüzgârın geldiği
        yan kenardan girer (yoksa o taraf boş kalır)."""
        rng = self.rng
        x = rng.uniform(-40, width + 40, n)
        y = rng.uniform(y0, y1, n)
        w = abs(self.wind)
        if w > 1.0 and height > 0:
            frac = w * height / (w * height + mean_vy * width)
            side = rng.random(n) < frac
            k = int(side.sum())
            if k:
                x[side] = -30.0 if self.wind > 0 else width + 30.0
                y[side] = rng.uniform(0, height * 0.85, k)
        return x, y

    def spawn_flakes(self, n: int, width: int, settings, height: int = 0):
        """Ekranın üstünden n yeni tane doğurur. Küçük taneler daha sık."""
        if n <= 0:
            return
        rng = self.rng
        x, y = self._entry(n, width, height, 40.0)
        # Küçük boyutlara ağırlık veren dağılım
        u = rng.random(n) ** 1.8
        r = settings.flake_min_r + u * (settings.flake_max_r - settings.flake_min_r)
        self._append(
            x=x,
            y=y,
            vx=np.full(n, self.wind, np.float32),
            vy=rng.uniform(15, 40, n),
            r=r,
            a=rng.uniform(0.55, 0.95, n),
            term=22 + r * 15 + rng.uniform(-6, 6, n),
            amp=rng.uniform(8, 28, n),
            freq=rng.uniform(0.25, 0.9, n),
            phase=rng.uniform(0, 2 * np.pi, n),
            mass=(r * r) * settings.deposit_scale * 2.2,
            kind=KIND_FLAKE,
            wk=0.6 + r * 0.25,
        )

    def spawn_leaves(self, n: int, width: int, n_var: int, height: int = 0):
        """Sonbahar yaprakları: iri, seyrek, dönerek ve sarkaç gibi salınarak düşer."""
        if n <= 0:
            return
        rng = self.rng
        r = rng.uniform(4.5, 8.0, n)
        x, y = self._entry(n, width, height, 45.0, -30, -10)
        self._append(
            x=x, y=y,
            vx=np.full(n, self.wind, np.float32), vy=rng.uniform(10, 25, n), r=r,
            a=rng.uniform(0.85, 1.0, n), term=rng.uniform(32, 58, n),
            amp=rng.uniform(30, 70, n), freq=rng.uniform(0.18, 0.4, n),
            phase=rng.uniform(0, 2 * np.pi, n), mass=rng.uniform(10, 16, n),
            kind=KIND_FLAKE, rot=rng.uniform(0, 2 * np.pi, n),
            spin=rng.normal(0, 1.6, n), var=rng.integers(0, n_var, n),
            wk=rng.uniform(1.1, 1.4, n),
        )

    def spawn_petals(self, xs, ys, n_var: int, drift=-12.0):
        """İlkbahar petalleri: hafif, rüzgârla yatay sürüklenerek döner (çoğu sürüklenme
        rüzgârdan gelir; hafif rüzgârda eski sola akışa yakın kalır)."""
        n = len(xs)
        if n == 0:
            return
        rng = self.rng
        self._append(
            x=np.asarray(xs), y=np.asarray(ys),
            vx=rng.uniform(-20, 0, n), vy=rng.uniform(5, 20, n),
            r=rng.uniform(2.0, 3.6, n), a=rng.uniform(0.8, 1.0, n),
            term=rng.uniform(18, 34, n), amp=rng.uniform(14, 34, n),
            freq=rng.uniform(0.25, 0.6, n), phase=rng.uniform(0, 2 * np.pi, n),
            mass=rng.uniform(4.0, 6.5, n), kind=KIND_FLAKE,
            rot=rng.uniform(0, 2 * np.pi, n), spin=rng.normal(0, 2.4, n),
            # çoğu tek petal (çift sıra), az bir kısmı minik beş yapraklı çiçek (tek sıra)
            var=rng.integers(0, n_var // 2, n) * 2 + (rng.random(n) < 0.15),
            drift=drift + rng.normal(0, 12, n),
            wk=rng.uniform(2.0, 2.6, n),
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
            term=self.chunk_term, amp=0.0, freq=0.0, phase=0.0,
            mass=np.full(n, mass_each, np.float32) if np.ndim(mass_each) == 0 else np.asarray(mass_each[:n]),
            kind=KIND_CHUNK,
            **({} if self.n_var <= 1 else {
                "rot": rng.uniform(0, 2 * np.pi, n), "spin": rng.normal(0, 4.0, n),
                "var": rng.integers(0, self.n_var, n)}),
        )

    def update(self, dt: float):
        if len(self) == 0:
            return
        self.prev_x = self.x.copy()
        self.prev_y = self.y.copy()
        flake = self.kind == KIND_FLAKE
        chunk = ~flake

        # Taneler: sarkaç benzeri salınım + yavaş rüzgâr, dikey hız terminale yaklaşır
        self.phase += self.freq * (2 * np.pi) * dt
        sway = self.amp * np.cos(self.phase) * self.freq * 2.0
        target_vx = self.wind * self.wk + sway + self.drift
        self.vx = np.where(flake, self.vx + (target_vx - self.vx) * min(1.0, 3.0 * dt), self.vx)
        self.vy = np.where(flake, self.vy + (self.term - self.vy) * min(1.0, 2.0 * dt), self.vy)

        # Parçacıklar: yerçekimi ve hava sürtünmesi
        self.vy = np.where(chunk, np.minimum(self.vy + GRAVITY * dt, self.term), self.vy)
        self.vx = np.where(chunk, self.vx * (1.0 - min(1.0, self.chunk_drag * dt)), self.vx)
        if self.n_var > 1:
            self.rot += self.spin * dt

        self.x += self.vx * dt
        self.y += self.vy * dt

    def gust(self, px, py, vx, vy, radius):
        """İmleç esintisi: yakındaki parçalar imlecin hızıyla itilir."""
        if len(self) == 0:
            return
        d2 = (self.x - px) ** 2 + (self.y - py) ** 2
        near = d2 < radius * radius
        if not near.any():
            return
        k = (1.0 - np.sqrt(d2[near]) / radius) * 0.55
        self.vx[near] += np.float32(vx) * k
        self.vy[near] += np.float32(vy) * k * 0.6 - 40 * k
        self.spin[near] += self.rng.normal(0, 4, int(near.sum())).astype(np.float32)

    def keep(self, mask):
        """Yalnız mask=True olanları tutar."""
        for name in self.FIELDS:
            setattr(self, name, getattr(self, name)[mask])
        self.prev_x = self.prev_x[mask]
        self.prev_y = self.prev_y[mask]
