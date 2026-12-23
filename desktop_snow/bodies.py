"""Kartopları ve kardan adamlar: toplama, sürükleme, fırlatma, yığma, yüzeye bağlanma.

Konum her zaman gövdenin ALT ORTA noktasıdır (x, y). Duran gövde bir yüzeye
(pencere üst kenarı ya da zemin) ya da altındaki topa bağlıdır; pencere taşınınca
onunla birlikte taşınır, pencere kapanınca/küçülünce düşer.
"""
import math
import time

import numpy as np

from . import snowman
from .elf import Elf

BALL, SNOWMAN, GIFT = "ball", "snowman", "gift"
REST, HELD, FLY = 0, 1, 2
FLOOR = "floor"

GRAVITY = 1500.0
MAX_R = 60.0
MIN_R = 3.5
DENSITY = 0.5           # toplanan kar (px²) -> top kesit alanı katsayısı
STACK_K = 0.82          # üst üste toplarda merkezler arası mesafe / yarıçap toplamı
THROW_SPEED = 260.0     # bundan hızlı bırakılan top fırlar
DUST_SPEED = 750.0      # bundan sert çarpan top toz kaldırır
POP_TIME = 0.45         # kardan adam doğuş animasyonu (s)
CLICK_MOVE = 4.0        # tıklama sayılan en büyük kayma (px)
CLICK_TIME = 0.30       # tıklama sayılan en uzun basış (s)
SHAKE_TIME = 0.28       # araç çarpınca sarsıntı süresi (s)
PLOW_SHARE = 0.4        # parçalanan karın araç yüküne eklenen payı
DEBRIS_LIFE = 3.5       # konan süsün kaybolmadan önceki süresi (s)
GIFT_R = 8.0            # hediye kutusunun yarı genişliği (px)
GIFT_MAX = 5            # ekranda en çok açılmamış kutu
GIFT_LIFE = 600.0       # açılmamış kutu bu kadar sonra karın içine batar (s)
OPEN_TIME = 0.7         # kutu açılma animasyonu (s)
SINK_TIME = 1.6         # kutunun kara batma süresi (s)


def radius_for(mass: float) -> float:
    return min(MAX_R, max(MIN_R, math.sqrt(max(mass, 0.0) * DENSITY / math.pi)))


def mass_for(r: float) -> float:
    return math.pi * r * r / DENSITY


class Body:
    _next_id = 1

    def __init__(self, kind, x, y, masses):
        self.id = Body._next_id
        Body._next_id += 1
        self.kind = kind
        self.x, self.y = float(x), float(y)
        self.masses = [float(m) for m in masses]
        self.vx = self.vy = 0.0
        self.state = FLY
        self.surface = None     # FLOOR ya da pencere xid'i (yalnız REST)
        self.offset = 0.0       # yüzeyin sol kenarına göre x
        self.support = None     # altındaki top (yığında)
        self.pop_t = 0.0
        self.shake_t = 0.0      # araç çarptı: kısa sarsıntı, sonra parçalanır
        self.smash_dir = 0      # parçaların saçılacağı yön
        self.last_box = None    # önceki karedeki çizim kutusu (kirli bölge için)
        self.extras = {}        # kardan adam süsleri: {"hat": True, "scarf": renk no}
        self.age = 0.0          # hediye: yaşı (s)
        self.open_t = 0.0       # hediye: açılma animasyonu ilerlemesi (s)
        self.sink_t = 0.0       # hediye: kara batma ilerlemesi (s)
        self.claimed = False    # hediye: bir cüce almaya geliyor
        self.life = snowman.Life(self.id) if kind == SNOWMAN else None     # canlı duruş
        self.art = None         # kardan adam: önbellekteki durağan parçalar (render)

    @property
    def busy(self):
        """Açılan ya da batan hediye: tıklanmaz, taşınmaz."""
        return self.open_t > 0 or self.sink_t > 0

    # --- geometri ---------------------------------------------------------
    def radii(self):
        rs = [radius_for(m) for m in self.masses]
        return sorted(rs, reverse=True) if self.kind == SNOWMAN else rs

    @property
    def r(self):
        return self.radii()[0]

    def total_mass(self):
        return sum(self.masses)

    def centers(self):
        """Alttan üste (cx, cy, r) listesi."""
        rs = self.radii()
        cy = self.y - rs[0]
        out = [(self.x, cy, rs[0])]
        for i in range(1, len(rs)):
            cy -= (rs[i - 1] + rs[i]) * STACK_K
            out.append((self.x, cy, rs[i]))
        return out

    def pop_scale(self):
        if self.pop_t <= 0:
            return 1.0
        p = 1.0 - self.pop_t / POP_TIME
        return 0.7 + 0.3 * p + 0.16 * math.sin(p * math.pi)

    def shake_dx(self):
        return math.sin(self.shake_t * 90.0) * 2.2 if self.shake_t > 0 else 0.0

    def bbox(self, pad=3):
        cs = self.centers()
        rs = self.radii()
        if self.kind == SNOWMAN:
            half = max(rs[0], rs[1] * 2.35)
        else:
            half = rs[0]
        top = cs[-1][1] - cs[-1][2]
        s = max(1.0, self.pop_scale()) if self.kind == SNOWMAN else 1.0
        height = (self.y - top) * s
        half *= s
        pad += 3 if self.shake_t > 0 else 0
        if self.kind == SNOWMAN and self.extras.get("hat"):
            pad += int(rs[2] * 1.1)     # şapka başın üstüne taşar
        if self.kind == GIFT and self.open_t > 0:
            pad += int(rs[0] * 2.5)     # açılan kapak yukarı fırlar
        return (int(self.x - half - pad), int(self.y - height - pad),
                int(2 * half + 2 * pad + 1), int(height + 2 * pad + 4))

    def draw_box(self, live=False):
        """Çizimin kapladığı kutu; tıklama alanı (bbox) sallanan kolla büyümesin diye ayrıdır.

        live: yalnız hareketli üst kısım (baş, atkı, kollar).
        """
        if self.kind != SNOWMAN:
            return self.bbox()
        (_, _, r0), (_, c1, r1), (_, c2, r2) = self.centers()
        s = max(1.0, self.pop_scale())
        half = max(r1 * 2.45, r2 * 1.35)
        up = self.y - min(c1 - r1 * 2.0, c2 - r2 * (2.0 if self.extras.get("hat") else 1.15))
        if live:
            down = c1 + r1 * 0.35 - self.y
        else:
            half, down = max(half, r0), r0 * 0.2    # alt top ve temas gölgesi
        pad = 4 + (3 if self.shake_t > 0 else 0)
        x0, x1 = math.floor(self.x - half * s) - pad, math.ceil(self.x + half * s) + pad
        y0, y1 = math.floor(self.y - up * s) - pad, math.ceil(self.y + down * s) + pad
        return x0, y0, x1 - x0, y1 - y0

    def hit(self, px, py, pad=3.0):
        for cx, cy, r in self.centers():
            if (px - cx) ** 2 + (py - cy) ** 2 <= (r + pad) ** 2:
                return True
        return False


class Bodies:
    """Gövdelerin listesi ve fare ile etkileşim."""

    def __init__(self, world):
        self.w = world
        self.items = []
        self.held = None
        self._hold = None       # basış bilgisi: zaman, başlangıç, eski durum, yeni mi
        self._trail = []        # (t, x, y) son imleç konumları
        self.changed = False    # kaydedilecek değişiklik var mı
        self.debris = []        # saçılan süsler: havuç, kömür, dal, atkı parçası
        self.on_smash = None    # parçalanınca araca yük eklemek için geri çağrı
        self.on_gift_open = None    # hediye açılınca sürpriz için geri çağrı
        self.elf = None             # fazla hediyeyi götüren cüce (aynı anda en çok bir)
        self.elf_queue = []         # sırada bekleyen kutular

    # ------------------------------------------------------------------
    # Yardımcılar
    # ------------------------------------------------------------------
    def pile_for(self, key):
        if key == FLOOR:
            return self.w.floor
        return self.w.window_piles.get(key)

    def root(self, b):
        while b.support is not None:
            b = b.support
        return b

    def surface_pile(self, b):
        """Duran gövdenin bağlı olduğu yığın (yoksa None)."""
        if b.state != REST:
            return None
        return self.pile_for(self.root(b).surface)

    def is_shown(self, b):
        if b.state != REST:
            return True
        pile = self.surface_pile(b)
        return pile is not None and pile.shown

    def above(self, b):
        return [o for o in self.items if o.support is b]

    def stack_height(self, b):
        n = 1
        while b.support is not None:
            b = b.support
            n += 1
        return n

    def body_at(self, px, py):
        for b in reversed(self.items):
            if b is not self.held and not b.busy and self.is_shown(b) and b.hit(px, py):
                if b.state == REST:
                    pile = self.surface_pile(b)
                    if pile is not None and self._occluded(pile, px, py):
                        continue
                return b
        return None

    @staticmethod
    def _occluded(pile, px, py):
        return any(ox <= px < ox + ow and oy <= py < oy + oh for ox, oy, ow, oh in pile.occluders)

    def _mark(self, b):
        box = b.draw_box()
        self.w.dirty_rects.append(box)
        if b.last_box is not None and b.last_box != box:
            self.w.dirty_rects.append(b.last_box)
        b.last_box = box

    def _fall(self, b):
        """Gövdeyi serbest bırakır; üstündekiler de düşer."""
        for o in self.above(b):
            o.support = None
            self._fall(o)
        b.state = FLY
        b.surface = None
        b.support = None
        b.vx, b.vy = 0.0, 0.0
        self.changed = True

    # ------------------------------------------------------------------
    # Fare olayları
    # ------------------------------------------------------------------
    def press(self, px, py, t):
        """Sol tuş basıldı. Bir gövde ya da yığın tutulduysa True."""
        if self.w.season == "spring":
            return False        # ilkbaharda top ya da tepe yok
        b = self.body_at(px, py)
        is_new = False
        if b is None:
            pile = self.w.pile_at(px, py)
            if pile is None:
                return False
            mass = pile.take(px, 10, 0.6)
            if mass < 4:
                return False
            b = Body(BALL, px, py + radius_for(mass), [mass])
            self.items.append(b)
            is_new = True
        self._hold = {
            "t": t, "x": px, "y": py, "new": is_new,
            "old": (b.state, b.surface, b.offset, b.support, b.x, b.y),
            "dx": px - b.x, "dy": py - b.y,
        }
        for o in self.above(b):
            o.support = None
            self._fall(o)
        b.state = HELD
        b.support = None
        b.surface = None
        self.held = b
        self._trail = [(t, px, py)]
        self._mark(b)
        return True

    def release(self, px, py, t):
        b = self.held
        if b is None:
            return
        self.held = None
        h = self._hold or {}
        moved = math.hypot(px - h.get("x", px), py - h.get("y", py))
        quick = (t - h.get("t", t)) < CLICK_TIME and moved < CLICK_MOVE
        if b.kind == GIFT and quick:
            # hediyeye tek tıklama: yerinde açılır
            st, surf, off, sup, ox, oy = h["old"]
            b.state, b.surface, b.offset, b.support, b.x, b.y = st, surf, off, sup, ox, oy
            if b.state != REST:
                b.state = FLY
            self.open_gift(b)
            return
        if quick and not h.get("new") and self.w.season == "autumn":
            # sonbahar: yaprak tepesine tek tıklama onu dağıtır
            self.dissolve(b, burst=True)
            return
        if quick and not h.get("new"):
            # sadece tıklama: gövde yerinde kalır
            st, surf, off, sup, ox, oy = h["old"]
            if sup is None or sup in self.items:
                b.state, b.surface, b.offset, b.support, b.x, b.y = st, surf, off, sup, ox, oy
                if b.state != REST:
                    b.state = FLY
                self._mark(b)
                return
        if quick and h.get("new") and b.r < 6:
            # yığına tek tıklama: minik topu kara geri çevir
            self.dissolve(b, burst=False)
            return
        vx, vy = self._velocity(t)
        if self.w.season != "winter":
            vx = vy = 0.0       # yaprak tepesi fırlatılmaz, bırakıldığı yerden düşer
        if math.hypot(vx, vy) > THROW_SPEED:
            scale = min(1.0, 2200.0 / math.hypot(vx, vy))
            b.vx, b.vy = vx * scale, vy * scale
        else:
            b.vx, b.vy = 0.0, 0.0
        b.state = FLY
        self.changed = True

    def double_click(self, px, py):
        b = self.held or self.body_at(px, py)
        if b is not None and b.kind != GIFT:
            self.held = None
            self.dissolve(b)

    def _velocity(self, t):
        pts = [p for p in self._trail if t - p[0] <= 0.09]
        if len(pts) < 2:
            pts = self._trail[-2:]
        if len(pts) < 2:
            return 0.0, 0.0
        (t0, x0, y0), (t1, x1, y1) = pts[0], pts[-1]
        dt = max(1e-3, t1 - t0)
        return (x1 - x0) / dt, (y1 - y0) / dt

    def start_smash(self, b, direction):
        """Araç çarptı: önce kısa sarsıntı, sonra parçalanma (update içinde)."""
        if b.shake_t > 0 or b.state != REST:
            return
        b.shake_t = SHAKE_TIME
        b.smash_dir = direction

    def smash(self, b):
        """Gövdeyi parçalar: kar topaklara dağılır, süsler saçılır, karın bir kısmı araca."""
        if b not in self.items:
            return 0.0
        rng = self.w.rng
        d = b.smash_dir or 1
        cs = b.centers()
        if b.kind == SNOWMAN:
            (x0, c0, r0), (x1, c1, r1), (x2, c2, r2) = cs
            parts = [("carrot", x2 + r2 * 0.4 * d, c2)]
            parts += [("coal", x2 + sx * r2 * 0.33, c2 - r2 * 0.2) for sx in (-1, 1)]
            parts += [("coal", x1, c1 + r1 * dy) for dy in (-0.45, -0.05, 0.38)]
            parts += [("stick", x1 - r1 * 1.4, c1 - r1 * 0.5), ("stick", x1 + r1 * 1.4, c1 - r1 * 0.5)]
            parts += [("scarf", x2, c2 + r2 * 0.9)]
            scale = r2 / 12.0
            for kind, px, py in parts:
                self.debris.append({
                    "kind": kind, "x": px, "y": py, "rot": float(rng.uniform(0, 6.28)),
                    "vx": d * float(rng.uniform(60, 220)) + float(rng.normal(0, 40)),
                    "vy": -float(rng.uniform(140, 340)), "vrot": float(rng.normal(0, 9)),
                    "scale": max(0.7, min(2.2, scale)), "rest": False, "life": DEBRIS_LIFE,
                    "box": None,
                })
        total = b.total_mass()
        to_plow = total * PLOW_SHARE
        self.dissolve(b, burst=True, mass_fraction=1.0 - PLOW_SHARE, push_dir=d)
        return to_plow

    def dissolve(self, b, burst=True, mass_fraction=1.0, push_dir=0):
        """Gövdeyi kar parçacıklarına çevirir (kar yığınlara geri döner)."""
        for o in self.above(b):
            self._fall(o)
        self._mark(b)
        if b in self.items:
            self.items.remove(b)
        total = b.total_mass() * mass_fraction
        rng = self.w.rng
        cs = b.centers()
        n = int(min(160, max(6, total / 25)))
        idx = rng.integers(0, len(cs), n)
        cx = np.array([cs[i][0] for i in idx]); cy = np.array([cs[i][1] for i in idx])
        cr = np.array([cs[i][2] for i in idx])
        ang = rng.uniform(0, 2 * np.pi, n)
        rad = np.sqrt(rng.random(n)) * cr
        xs, ys = cx + np.cos(ang) * rad, cy + np.sin(ang) * rad
        sp = 140 if burst else 30
        vx = np.cos(ang) * rng.uniform(20, sp, n) + push_dir * rng.uniform(30, 160, n)
        vy = np.sin(ang) * rng.uniform(20, sp, n) - (80 if burst else 0)
        self.w.field.spawn_chunks(xs, ys, vx, vy, total / n, self.w.s.max_particles + 200)
        self.changed = True

    # ------------------------------------------------------------------
    # Hediyeler
    # ------------------------------------------------------------------
    def unopened_gifts(self):
        """Açılmamış ve henüz bir cücenin almaya gelmediği kutular."""
        return [b for b in self.items if b.kind == GIFT and not b.busy and not b.claimed]

    def add_gift(self, x, y, vx=0.0):
        """Kızaktan düşen kutu; en çok GIFT_MAX açılmamış kutu kalır (fazlasını cüce götürür)."""
        gifts = self.unopened_gifts()
        while len(gifts) >= GIFT_MAX:
            self.claim_gift(min(gifts, key=lambda g: g.id))
            gifts = self.unopened_gifts()
        b = Body(GIFT, x, y, [mass_for(GIFT_R)])
        b.vx, b.vy = vx, 40.0
        self.items.append(b)
        self._mark(b)
        return b

    def open_gift(self, b):
        if b.busy:
            return
        b.open_t = 1e-3
        self._mark(b)
        if self.on_gift_open is not None:
            self.on_gift_open(b)

    def claim_gift(self, b):
        """Kutuyu götürmesi için cüce sırasına ekler."""
        if b.claimed or b.busy:
            return
        b.claimed = True
        self.elf_queue.append(b)

    def gift_ready(self, b, pile):
        """Cüce için kutu hâlâ o yüzeyde duruyor mu (açılmadı, düşmedi, taşınmadı)."""
        return (b in self.items and not b.busy and b.state == REST and b is not self.held
                and self.surface_pile(b) is pile)

    def take_gift(self, b):
        """Cüce kutuyu kaldırdı: listeden çıkar (cücenin üstünde çizilir)."""
        self._mark(b)
        for o in self.above(b):
            o.support = None
            self._fall(o)
        if b in self.items:
            self.items.remove(b)

    def drop_carried(self, b, x, y):
        """Cüce kaçarken kutuyu bırakır: kutu yerinde düşer, yeniden açılmayı bekler."""
        b.state, b.x, b.y = FLY, x, y
        b.vx, b.vy = 0.0, 0.0
        b.surface = b.support = None
        b.last_box = None
        self.items.append(b)
        self._mark(b)

    def gift_gone(self, b):
        b.claimed = False

    def _update_elf(self, dt):
        """Sıradaki kutu için cüce çağırır, yürütür; bitince sıradakine geçer."""
        if self.elf is None:
            while self.elf_queue:
                g = self.elf_queue[0]
                if g not in self.items or g.busy or not g.claimed:
                    self.elf_queue.pop(0)
                    if g in self.items:
                        g.claimed = False
                    continue
                pile = self.surface_pile(g)
                if g.state != REST or g is self.held or pile is None or not pile.shown:
                    return              # kutu henüz bir yüzeye oturmadı: bekler
                self.elf_queue.pop(0)
                self.elf = Elf(self, g, self.root(g).surface, pile)
                break
            else:
                return
        e = self.elf
        e.update(dt)
        box = e.bbox()
        self.w.dirty_rects.append(box)
        if e.last_box is not None and e.last_box != box:
            self.w.dirty_rects.append(e.last_box)
        e.last_box = box
        if e.done:
            self.w.dirty_rects.append(box)
            self.elf = None

    def sink_gift(self, b):
        if b.busy:
            return
        if b is self.held:
            self.held = None
        b.sink_t = 1e-3
        self._mark(b)

    def _update_gift(self, b, dt):
        """Hediye: yaşlanır, açılır ya da batar; bitince listeden çıkar."""
        b.age += dt
        if b.open_t > 0 or b.sink_t > 0:
            if b.open_t > 0:
                b.open_t += dt
            else:
                b.sink_t += dt
            self._mark(b)
            if b.open_t >= OPEN_TIME or b.sink_t >= SINK_TIME:
                self.items.remove(b)
            return True
        if b.age >= GIFT_LIFE and b.state == REST:
            self.claim_gift(b)          # çok bekleyen kutuyu da cüce götürür
        return False

    def nearest_snowman(self, x, y):
        men = [b for b in self.items if b.kind == SNOWMAN and b.state == REST]
        if not men:
            return None
        return min(men, key=lambda m: (m.x - x) ** 2 + (m.y - y) ** 2)

    def _dust(self, x, y, r, speed):
        rng = self.w.rng
        n = int(min(30, 6 + speed / 80))
        xs = x + rng.normal(0, r * 0.5, n)
        ys = np.full(n, y - 2.0)
        vx = rng.normal(0, 120, n)
        vy = -rng.uniform(60, 220, n)
        self.w.field.spawn_chunks(xs, ys, vx, vy, 0.8, self.w.s.max_particles + 200)

    # ------------------------------------------------------------------
    # Adım
    # ------------------------------------------------------------------
    def update(self, dt, pointer, now=None):
        now = time.monotonic() if now is None else now
        self._update_debris(dt)
        self._update_elf(dt)
        for b in list(self.items):
            if b.kind == GIFT and self._update_gift(b, dt):
                continue
            if b.shake_t > 0:
                if b.state != REST:
                    b.shake_t = 0.0     # kullanıcı tuttu: parçalanmaz
                else:
                    b.shake_t = max(0.0, b.shake_t - dt)
                    self._mark(b)
                    if b.shake_t == 0.0:
                        got = self.smash(b)
                        if self.on_smash is not None:
                            self.on_smash(got)
                        continue
            if b.pop_t > 0:
                b.pop_t = max(0.0, b.pop_t - dt)
                self._mark(b)
            if b.state == HELD:
                self._update_held(b, dt, pointer, now)
            elif b.state == FLY:
                self._update_fly(b, dt)
            else:
                self._update_rest(b)
            if b.life is not None:
                self._update_life(b, dt, pointer)

    def _update_life(self, b, dt, pointer):
        """Duran kardan adam sallanır ve imlece bakar; yalnız üst kısmı yeniden çizilir."""
        if b.state != REST or b.pop_t > 0 or b.shake_t > 0:
            b.life.open_eyes()
            return
        pile = self.surface_pile(b)
        if pile is None or not pile.shown:
            return
        x, y, w, h = box = b.draw_box(live=True)
        if any(ox <= x and oy <= y and ox + ow >= x + w and oy + oh >= y + h
               for ox, oy, ow, oh in pile.occluders):
            return              # tamamen bir pencerenin arkasında
        _, (_, _, r1), (cx, cy, r2) = b.centers()
        target = None if pointer is None else snowman.look_vector(pointer[0] - cx, pointer[1] - cy, r2)
        if b.life.advance(dt, target, r1, r2):
            self.w.dirty_rects.append(box)

    def _update_debris(self, dt):
        """Saçılan süsler: düşer, ilk yüzeye konar, birkaç saniye sonra kaybolur."""
        if not self.debris:
            return
        keep = []
        for p in self.debris:
            if p["box"] is not None:
                self.w.dirty_rects.append(p["box"])
            if p["rest"]:
                p["life"] -= dt
            else:
                prev = p["y"]
                p["vy"] = min(p["vy"] + 1100.0 * dt, 900.0)
                p["vx"] *= (1.0 - min(1.0, 0.8 * dt))
                p["x"] += p["vx"] * dt
                p["y"] += p["vy"] * dt
                p["rot"] += p["vrot"] * dt
                if p["vy"] > 0:
                    for pile in self.w.shown_piles():
                        if not (pile.x <= p["x"] < pile.x + pile.width):
                            continue
                        c = min(pile.n - 1, max(0, int((p["x"] - pile.x) / pile.col_w)))
                        top = pile.y - pile.h[c] * 0.7
                        if pile.visible[c] and (prev <= top <= p["y"] or (pile.is_floor and p["y"] >= top)):
                            p["y"], p["rest"] = top, True
                            break
                if p["y"] > self.w.height + 40:
                    p["life"] = 0
            s = 16 * p["scale"]
            p["box"] = (int(p["x"] - s), int(p["y"] - s), int(2 * s), int(2 * s))
            self.w.dirty_rects.append(p["box"])
            if p["life"] > 0:
                keep.append(p)
        self.debris = keep

    def _update_held(self, b, dt, pointer, now):
        if pointer is None:
            return
        px, py = pointer
        self._trail.append((now, px, py))
        if len(self._trail) > 12:
            self._trail = self._trail[-12:]
        h = self._hold
        last_x, last_y = b.x + h["dx"], b.y + h["dy"]
        moved = math.hypot(px - last_x, py - last_y)
        if b.kind == BALL and b.r < MAX_R and moved > 0.5:
            # topu yuvarlarken altındaki kar toplanır
            got = 0.0
            r = b.r
            for pile in self.w.shown_piles():
                if not (pile.x - r <= px < pile.x + pile.width + r):
                    continue
                bottom = py - h["dy"]       # topun alt noktası
                if not (pile.y - pile.max_h - 2 <= bottom <= pile.y + r * 0.6):
                    continue
                if self._occluded(pile, px, py):
                    continue
                got += pile.take(px, max(6.0, r * 0.9), min(0.6, 0.03 + moved / 60.0))
            if got > 0:
                b.masses[0] += got
        if b.kind == BALL:
            # top imleci merkezinden takip eder; büyüdükçe alt noktası aşağı iner
            h["dx"], h["dy"] = 0.0, -b.r
        nx, ny = px - h["dx"], py - h["dy"]
        if (nx, ny) != (b.x, b.y) or b.last_box is None:
            b.x, b.y = nx, ny
            self._mark(b)

    def _update_fly(self, b, dt):
        w = self.w
        prev_y = b.y
        b.vy = min(b.vy + GRAVITY * dt, 2200.0)
        b.vx *= (1.0 - min(1.0, 0.4 * dt))
        b.x += b.vx * dt
        b.y += b.vy * dt
        floor = w.floor
        r = b.r
        lo, hi = floor.x + r, floor.x + floor.width - r
        if b.x < lo or b.x > hi:
            b.x = min(max(b.x, lo), hi)
            b.vx = -b.vx * 0.3
        self._mark(b)
        if b.vy <= 0:
            return
        # İnebileceği yerler: önce top yığınları, sonra yüzeyler; ilk değilen kazanır
        best = None
        if b.kind == BALL and self.w.season == "winter":     # yaprak tepeleri üst üste binmez
            for o in self.items:
                if o is b or o.kind != BALL or o.state != REST or not self.is_shown(o):
                    continue
                if self.above(o) or self.stack_height(o) >= 3:
                    continue
                if abs(b.x - o.x) > o.r * 0.9:
                    continue
                cx, cy, orr = o.centers()[-1]
                land = cy - (orr + r) * STACK_K + r
                if prev_y <= land <= b.y + 0.5 and (best is None or land < best[0]):
                    best = (land, "ball", o)
        for pile in w.shown_piles():
            if not (pile.x <= b.x < pile.x + pile.width):
                continue
            c = min(pile.n - 1, max(0, int((b.x - pile.x) / pile.col_w)))
            if not pile.visible[c]:
                continue
            land = pile.y
            crossed = prev_y <= land <= b.y + 0.5 or (pile.is_floor and b.y >= land)
            if crossed and (best is None or land < best[0]):
                best = (land, "pile", pile)
        if best is None:
            return
        land, what, target = best
        speed = b.vy
        b.y = land
        b.vx = b.vy = 0.0
        b.state = REST
        if what == "ball":
            b.support = target
            b.x = target.x
        else:
            b.surface = self.w.key_of(target)
            b.offset = b.x - target.x
        if speed > DUST_SPEED:
            self._dust(b.x, b.y, b.r, speed)
        self._mark(b)
        self.changed = True
        if what == "ball" and self.stack_height(b) >= 3:
            self._make_snowman(b)

    def _update_rest(self, b):
        if b.support is not None:
            sup = b.support
            if sup not in self.items:
                self._fall(b)
                return
            cx, cy, sr = sup.centers()[-1]
            r = b.r
            nx, ny = cx, cy - (sr + r) * STACK_K + r
        else:
            pile = self.pile_for(b.surface)
            if pile is None:
                self._fall(b)
                return
            if not pile.shown:
                return
            if not (0 <= b.offset < pile.width):
                self._fall(b)
                return
            nx, ny = pile.x + b.offset, pile.y
        if (nx, ny) != (b.x, b.y):
            b.x, b.y = nx, ny
            self._mark(b)
        elif b.last_box is None:
            self._mark(b)

    def _make_snowman(self, top):
        """Üç top üst üste geldi: büyükten küçüğe dizili kardan adama dönüşür."""
        chain = [top]
        while chain[-1].support is not None:
            chain.append(chain[-1].support)
        base = chain[-1]
        sm = Body(SNOWMAN, base.x, base.y, [c.total_mass() for c in chain])
        sm.state = REST
        sm.surface, sm.offset = base.surface, base.offset
        sm.pop_t = POP_TIME
        for c in chain:
            self._mark(c)
            self.items.remove(c)
        self.items.append(sm)
        self._mark(sm)
        # küçük kutlama: hafif kar serpintisi
        cs = sm.centers()
        self._dust(sm.x, cs[-1][1], cs[-1][2], 400)
        self.changed = True

    # ------------------------------------------------------------------
    # Pencere olayları
    # ------------------------------------------------------------------
    def drop_surface(self, key):
        """Pencere kapandı/küçüldü: üstündekiler düşer."""
        for b in list(self.items):
            if b.state == REST and b.support is None and b.surface == key:
                self._fall(b)

    # ------------------------------------------------------------------
    # Kalıcılık
    # ------------------------------------------------------------------
    def to_state(self):
        # hediyeler kalıcı değildir (zamanla batarlar)
        rest = [b for b in self.items if b.state == REST and b.kind != GIFT]
        # destekler önce yazılsın
        rest.sort(key=self.stack_height)
        index = {b.id: i for i, b in enumerate(rest)}
        out = []
        for b in rest:
            out.append({
                "kind": b.kind, "masses": b.masses, "x": b.x, "y": b.y,
                "surface": b.surface if b.support is None else None,
                "offset": b.offset,
                "support": index.get(b.support.id) if b.support is not None else None,
            })
            if b.extras:
                out[-1]["extras"] = b.extras
        return out

    def load_state(self, data):
        made = []
        for d in data:
            try:
                b = Body(d["kind"], d["x"], d["y"], d["masses"])
                if isinstance(d.get("extras"), dict):
                    b.extras = dict(d["extras"])
            except (KeyError, TypeError):
                made.append(None)
                continue
            sup = d.get("support")
            if sup is not None and 0 <= sup < len(made) and made[sup] is not None:
                b.state, b.support = REST, made[sup]
            else:
                surf = d.get("surface")
                pile = self.pile_for(surf) if surf is not None else None
                if pile is not None and pile is not self.w.floor and 0 <= d.get("offset", -1) < pile.width:
                    b.state, b.surface, b.offset = REST, surf, d["offset"]
                else:
                    # yüzey artık yok: zemine düşer
                    b.state = FLY
                    b.y = min(b.y, self.w.floor.y - 1)
            made.append(b)
            self.items.append(b)
