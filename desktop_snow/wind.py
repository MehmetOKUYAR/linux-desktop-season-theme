"""Rüzgâr: güç (kapalı / hafif / güçlü) ve yön (sol / sağ / otomatik).

Tek bir yatay hız (px/s, + sağa) üretir; kar, yaprak ve petaller bununla sürüklenir,
kiraz dalı ve ışık zinciri bununla salınır. Yığın fiziğine dokunmaz.
"""
import math

OFF, LIGHT, STRONG = "off", "light", "strong"
LEFT, RIGHT, AUTO = "left", "right", "auto"
STRENGTHS = (OFF, LIGHT, STRONG)
DIRECTIONS = (LEFT, RIGHT, AUTO)

# güç -> (en az, en çok) hız büyüklüğü (px/s)
RANGES = {OFF: (0.0, 0.0), LIGHT: (3.0, 14.0), STRONG: (55.0, 85.0)}
REF = 85.0              # salınım için normalleştirme (güçlü rüzgârın üst sınırı)


class Wind:
    def __init__(self, rng, strength=LIGHT, direction=AUTO):
        self.rng = rng
        self.strength = strength if strength in STRENGTHS else LIGHT
        self.direction = direction if direction in DIRECTIONS else AUTO
        self.v = 0.0                # şimdiki hız
        self._target = 0.0
        self._timer = 0.0
        self._sign = 1.0 if rng.random() < 0.5 else -1.0
        self._gust = 0.0            # kısa esinti: kalan süre (s)
        self._gust_v = 0.0
        self._gust_wait = float(rng.uniform(15, 40))
        self.t = 0.0

    def set(self, strength=None, direction=None):
        if strength in STRENGTHS:
            self.strength = strength
        if direction in DIRECTIONS:
            self.direction = direction
        self._timer = 0.0           # yeni hedef hemen seçilir

    def _pick(self):
        lo, hi = RANGES[self.strength]
        rng = self.rng
        if self.direction == LEFT:
            sign = -1.0
        elif self.direction == RIGHT:
            sign = 1.0
        else:
            # otomatik: yön ara sıra döner
            if rng.random() < 0.3:
                self._sign = -self._sign
            sign = self._sign
        self._target = sign * float(rng.uniform(lo, hi))
        self._timer = float(rng.uniform(6, 14))

    def update(self, dt):
        self.t += dt
        self._timer -= dt
        if self._timer <= 0:
            self._pick()
        if self.strength == OFF:
            self._gust = 0.0
        elif self.direction == AUTO:
            # ara sıra kısa esinti (rüzgâr yönünde)
            if self._gust > 0:
                self._gust = max(0.0, self._gust - dt)
            else:
                self._gust_wait -= dt
                if self._gust_wait <= 0:
                    self._gust = float(self.rng.uniform(1.5, 3.0))
                    base = 35.0 if self.strength == LIGHT else 50.0
                    sign = 1.0 if self._target >= 0 else -1.0
                    self._gust_v = sign * base * float(self.rng.uniform(0.8, 1.2))
                    self._gust_wait = float(self.rng.uniform(20, 45))
        target = self._target
        if self._gust > 0:
            # yumuşak giriş-çıkış
            target += self._gust_v * math.sin(min(1.0, self._gust / 0.8) * math.pi / 2)
        rate = 0.25 if self._gust <= 0 else 1.2
        self.v += (target - self.v) * min(1.0, rate * dt)

    def norm(self):
        """-1..1 arası güç (salınım için)."""
        return max(-1.0, min(1.0, self.v / REF))
