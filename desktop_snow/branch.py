"""İlkbaharda ekranın sağ üst köşesinden sarkan kiraz dalı: sabit geometri.

Koordinatlar dalın tutunduğu noktaya (ekranın sağ üst köşesi) göredir; dal sola ve
aşağı uzanır. Çizim (render) ve petal doğumu (world) aynı geometriyi kullanır.
"""
import math
import random

# Kapsayan kutu (yerel): sol, üst, sağ, alt
BOX = (-430, -12, 14, 250)

# (başlangıç, kontrol1, kontrol2, bitiş, kalınlık başta, kalınlık sonda)
LIMBS = [
    ((8, 6), (-90, 30), (-200, 70), (-330, 128), 13.0, 4.0),
    ((-120, 44), (-150, 90), (-175, 140), (-215, 196), 6.0, 2.2),
    ((-230, 92), (-280, 84), (-330, 70), (-395, 78), 5.0, 1.8),
    ((-60, 26), (-70, 60), (-60, 100), (-95, 140), 4.5, 1.8),
    ((-300, 116), (-325, 150), (-345, 180), (-370, 212), 3.6, 1.6),
    ((-10, 12), (-30, -2), (-60, -6), (-90, 0), 4.0, 1.6),
]


def _bezier(p0, p1, p2, p3, t):
    u = 1 - t
    x = u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0]
    y = u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]
    return x, y


def _make_blossoms():
    rnd = random.Random(7)
    out = []        # (x, y, yarıçap, renk tonu 0..2, dönüş)
    for i, (p0, p1, p2, p3, _w0, _w1) in enumerate(LIMBS):
        count = 9 if i == 0 else 6
        for k in range(count):
            t = 0.25 + 0.75 * (k + rnd.random() * 0.6) / count
            cx, cy = _bezier(p0, p1, p2, p3, min(1.0, t))
            # her noktada küçük bir çiçek kümesi
            for _j in range(rnd.randint(2, 4)):
                ang = rnd.uniform(0, 2 * math.pi)
                dist = rnd.uniform(3, 11)
                out.append((cx + math.cos(ang) * dist, cy + math.sin(ang) * dist + 3,
                            rnd.uniform(4.5, 7.0), rnd.randrange(3), rnd.uniform(0, 1.2)))
    return out


BLOSSOMS = _make_blossoms()


def sway_angle(t: float, gust: float = 0.0, wind: float = 0.0) -> float:
    """Rüzgârla salınım açısı (radyan); wind -1..1 (+ sağa). Dal sağ üst köşeden sola
    uzandığı için sağa esen rüzgâr ucunu yukarı, sola esen aşağı iter; güçlüde salınım artar."""
    w = abs(wind)
    return (-0.04 * wind + (0.012 + 0.025 * w) * math.sin(t * 0.9) + (0.006 + 0.012 * w) * math.sin(t * 2.3 + 1.0)
            + gust * 0.02 * math.sin(t * 7.0))


MAX_ANGLE = 0.12      # en büyük salınım açısı (kirli bölge payı için)


def to_screen(anchor, angle, x, y):
    ax, ay = anchor
    c, s = math.cos(angle), math.sin(angle)
    return ax + x * c - y * s, ay + x * s + y * c
