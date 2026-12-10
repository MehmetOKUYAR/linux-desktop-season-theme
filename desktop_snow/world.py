"""Dünya: taneler + yığınlar + pencere olayları + imleç etkileşimi.

Çizimden ve GTK'dan bağımsızdır; sonraki aşamalardaki kartopu ve kürek
araçları buraya yeni etkileşim yöntemleri olarak eklenir.
"""
import math

import numpy as np

from . import branch
from .bodies import FLOOR, Bodies
from .flakes import KIND_CHUNK, FlakeField
from .piles import Pile
from .seasons import AUTUMN, PARAMS, SPRING, WINTER
from .wind import Wind

LEAF_VARIANTS = 8       # renk × şekil (render ile aynı)
PETAL_VARIANTS = 6


class World:
    def __init__(self, settings, width: int, height: int, seed=None):
        self.s = settings
        self.width = width
        self.height = height
        self.rng = np.random.default_rng(seed)
        self.field = FlakeField(self.rng)
        self.wind = Wind(self.rng)      # güç/yön app tarafından ayarlardan verilir
        self.season = WINTER
        self.params = PARAMS[WINTER]
        self.t = 0.0                    # dal salınımı için geçen süre
        self.branch_anchor = (width, 0)  # ilkbahar dalının tutunduğu köşe
        self.branch_gust = 0.0          # imleç esintisinde dal biraz daha sallanır
        self._gust_prev = None
        self.burst_t = 0.0              # hediye sürprizi: kısa yoğun kar sağanağı (s)
        self.floor = Pile(0, height, width, settings.column_width,
                          self.cap(True), is_floor=True)
        self.window_piles = {}          # xid -> Pile
        self.window_rects = {}          # xid -> (x, y, w, h)
        self.order = []                 # görünür pencere yığınları, alttan üste
        self._spawn_acc = 0.0
        self.snowing = True             # kapalıysa yeni tane yağmaz, mevcutlar sürer
        self._pointer = None
        self.dirty_rects = []           # bu karede yeniden çizilmesi gereken yığın alanları
        self.window_rects_shown = []    # görünür pencere dikdörtgenleri, alttan üste
        self.layout_changed = True      # pencere düzeni değişti mi (tam yeniden çizim)
        self.floor.occluders = []
        self.bodies = Bodies(self)
        self.plow_smash = True          # küreyici yolundaki kardan adamları yıksın mı

    # ------------------------------------------------------------------
    # Pencere olayları
    # ------------------------------------------------------------------
    def sync_windows(self, infos, workarea_top: int = 0):
        """Pencere anlık görüntüsünü uygular: taşınma/küçülme/kapanmada dök, boyutta uyarla."""
        s = self.s
        seen = set()
        for info in infos:
            xid = info.xid
            seen.add(xid)
            rect = (info.x, info.y, info.w, info.h)
            pile = self.window_piles.get(xid)
            if pile is None:
                pile = Pile(info.x, info.y, max(1, info.w), s.column_width, self.cap(False))
                pile.shown = info.shown
                self.window_piles[xid] = pile
                self.window_rects[xid] = rect
                continue
            old = self.window_rects[xid]
            if not info.shown:
                if info.minimized and pile.shown:
                    self.spill(pile)       # küçültüldü: kar dökülür
                    self.bodies.drop_surface(xid)
                pile.shown = False
                if old[:2] != rect[:2] or old[2] != rect[2]:
                    # başka çalışma alanında taşındıysa kar sessizce gider
                    pile.clear()
                    pile.move_to(info.x, info.y)
                    pile.resize(max(1, info.w))
                self.window_rects[xid] = rect
                continue
            if not pile.shown:
                pile.shown = True
                pile.dirty = True
            if (old[2], old[3]) == (rect[2], rect[3]):
                if abs(old[0] - rect[0]) > 1 or abs(old[1] - rect[1]) > 1:
                    self.spill(pile)       # taşındı: kar dökülür
                    pile.move_to(info.x, info.y)
            else:
                self._mark(pile)
                if old[1] != rect[1] and abs(old[1] - rect[1]) > 1 and old[0] == rect[0] and old[2] == rect[2]:
                    # yalnız üst kenar oynadı (yukarıdan boyutlama): kar yerinde kalamaz
                    self.spill(pile)
                pile.move_to(info.x, info.y)
                pile.resize(max(1, info.w))
            self.window_rects[xid] = rect

        for xid in list(self.window_piles):
            if xid not in seen:
                pile = self.window_piles.pop(xid)
                self.window_rects.pop(xid, None)
                if pile.shown:
                    self.spill(pile)       # kapandı: kar dökülür
                self.bodies.drop_surface(xid)

        # Görünürlük maskeleri: üstteki pencerelerin örttüğü kolonlarda kar yok
        shown = [(i.xid, i) for i in infos if i.shown]
        rects = [(i.x, i.y, i.w, i.h) for _x, i in shown]
        if rects != self.window_rects_shown:
            self.layout_changed = True
        self.window_rects_shown = rects
        # Taneler ve zemin bütün pencerelerin arkasında kalır
        self.floor.occluders = rects
        self.order = []
        for k, (xid, info) in enumerate(shown):
            pile = self.window_piles[xid]
            # Bir pencerenin yığınını yalnız ondan üstteki pencereler örter
            pile.occluders = rects[k + 1:]
            xs = pile.x + (np.arange(pile.n) + 0.5) * pile.col_w
            mask = (xs >= 0) & (xs < self.width)
            if pile.y <= workarea_top - 1 or pile.y >= self.height:
                mask[:] = False
            probe_y = pile.y - 2
            for _xid2, above in shown[k + 1:]:
                if above.y <= probe_y < above.y + above.h:
                    mask &= ~((xs >= above.x) & (xs < above.x + above.w))
            if not np.array_equal(mask, pile.visible):
                self._mark(pile)
            pile.set_visible(mask)
            self.order.append(pile)

    # ------------------------------------------------------------------
    # Yüzey yardımcıları (kartopu/kardan adam için)
    # ------------------------------------------------------------------
    def set_floor_area(self, x: int, y: int, width: int):
        """Zemini çalışma alanına göre ayarlar (sol dock şeridi hariç)."""
        fl = self.floor
        if (fl.x, fl.y, fl.width) == (x, y, width):
            return
        self.dirty_rects.append(fl.bounds())
        new = Pile(x, y, width, self.s.column_width, self.cap(True), is_floor=True)
        # eski yüksekliklerden ekran koordinatına göre örnekle
        xs = new.x + (np.arange(new.n) + 0.5) * new.col_w
        old_xs = fl.x + (np.arange(fl.n) + 0.5) * fl.col_w
        new.h = np.interp(xs, old_xs, fl.h, left=0, right=0).astype(np.float32)
        new.occluders = fl.occluders
        self.floor = new
        self.layout_changed = True

    # ------------------------------------------------------------------
    # Mevsim
    # ------------------------------------------------------------------
    def cap(self, is_floor: bool) -> float:
        """Mevsime göre yığın üst sınırı (kış: kullanıcı ayarı)."""
        base = self.s.floor_max_height if is_floor else self.s.window_max_height
        cap = self.params.floor_cap if is_floor else self.params.window_cap
        return base if cap is None else min(base, cap)

    def set_season(self, season: str):
        """Mevsimi değiştirir: tüm parçalar, yığınlar ve gövdeler temizlenir."""
        self.season = season
        self.params = PARAMS[season]
        f = self.field
        f.keep(np.zeros(len(f), dtype=bool))
        f.chunk_term = self.params.chunk_term
        f.chunk_drag = self.params.chunk_drag
        f.n_var = {WINTER: 1, AUTUMN: LEAF_VARIANTS, SPRING: PETAL_VARIANTS}[season]
        for pile in list(self.window_piles.values()) + [self.floor]:
            pile.clear()
            pile.max_h = self.cap(pile.is_floor)
        self.bodies.items = []
        self.bodies.debris = []
        self.bodies.held = None
        self.bodies.elf = None
        self.bodies.elf_queue = []
        self.layout_changed = True

    def branch_box(self, pad=16):
        """İlkbahar dalının ekrandaki kapsayan kutusu (x, y, w, h)."""
        l, t, r, b = branch.BOX
        ax, ay = self.branch_anchor
        # rüzgârla dönen dal ucu dikeyde daha çok oynar
        py = pad + int(-l * branch.MAX_ANGLE) if pad else 0
        return (int(ax + l - pad), int(ay + t - py), int(r - l + 2 * pad), int(b - t + 2 * py))

    def branch_angle(self):
        return branch.sway_angle(self.t, self.branch_gust, self.wind.norm())

    def _spawn_petals_from_branch(self, n):
        if n <= 0:
            return
        idx = self.rng.integers(0, len(branch.BLOSSOMS), n)
        ang = self.branch_angle()
        pts = [branch.to_screen(self.branch_anchor, ang, branch.BLOSSOMS[i][0], branch.BLOSSOMS[i][1])
               for i in idx.tolist()]
        xs = np.array([p[0] for p in pts]) + self.rng.normal(0, 3, n)
        ys = np.array([p[1] for p in pts]) + self.rng.normal(0, 3, n)
        self.field.spawn_petals(xs, ys, PETAL_VARIANTS)

    def shown_piles(self):
        return self.order + [self.floor]

    def key_of(self, pile):
        if pile is self.floor:
            return FLOOR
        for xid, p in self.window_piles.items():
            if p is pile:
                return xid
        return None

    def pile_at(self, px, py, pad=4.0):
        """İmlecin üstünde durduğu görünür kar yığını (en üstteki pencereden başlayarak)."""
        for pile in list(reversed(self.order)) + [self.floor]:
            if not (pile.x <= px < pile.x + pile.width):
                continue
            c = min(pile.n - 1, int((px - pile.x) / pile.col_w))
            if not pile.visible[c] or pile.h[c] < 1.5:
                continue
            if not (pile.y - pile.h[c] - pad <= py <= pile.y + 2):
                continue
            if any(ox <= px < ox + ow and oy <= py < oy + oh for ox, oy, ow, oh in pile.occluders):
                continue
            return pile
        return None

    def spill(self, pile: Pile):
        """Yığını aşağı düşen parçacıklara çevirir."""
        self._mark(pile)
        res = pile.spill_samples(self.rng)
        if res is None:
            return
        xs, ys, mass = res
        n = len(xs)
        vx = self.rng.normal(0, 35, n)
        vy = self.rng.uniform(-60, 30, n)
        self.field.spawn_chunks(xs, ys, vx, vy, mass, self.s.max_particles)

    # ------------------------------------------------------------------
    # Adım
    # ------------------------------------------------------------------
    def step(self, dt: float, pointer=None):
        s = self.s
        f = self.field

        self.t += dt
        self.wind.update(dt)
        f.wind = self.wind.v
        p = self.params
        # Yeni taneler (kışta yaprak/petal yerine kar)
        flakes_now = len(f) - f.count_kind(KIND_CHUNK)
        boost = 1.0
        if self.burst_t > 0:
            self.burst_t = max(0.0, self.burst_t - dt)
            boost = 4.0
        self._spawn_acc += s.spawn_rate * p.spawn_mult * boost * dt if self.snowing or boost > 1 else 0.0
        n_new = int(self._spawn_acc)
        self._spawn_acc -= n_new
        n_new = min(n_new, max(0, int(s.max_flakes * p.max_mult * min(boost, 2.0)) - flakes_now))
        if self.season == WINTER:
            f.spawn_flakes(n_new, self.width, s, self.height)
        elif self.season == AUTUMN:
            f.spawn_leaves(n_new, self.width, LEAF_VARIANTS, self.height)
        elif n_new > 0:
            # ilkbahar: bir kısmı daldan, kalanı yukarıdan rüzgârla gelir
            from_branch = int(self.rng.binomial(n_new, 0.4))
            self._spawn_petals_from_branch(from_branch)
            m = n_new - from_branch
            if m > 0:
                # petaller hafif sola akar; rüzgâr gelen yandan da girer
                f.wind -= 12.0
                xs, ys = f._entry(m, self.width, self.height, 25.0)
                f.wind += 12.0
                f.spawn_petals(xs, ys, PETAL_VARIANTS)

        f.update(dt)
        self._land()

        # Ekrandan çıkanları at
        if len(f):
            keep = (f.x > -60) & (f.x < self.width + 60) & (f.y < self.height + 10)
            if not keep.all():
                f.keep(keep)

        if pointer is not None and self.season != WINTER:
            self._pointer_gust(pointer, dt)
        if pointer is not None and self.bodies.held is None:
            self._pointer_push(pointer, dt)
        self.bodies.update(dt, pointer)

    def slow_step(self, dt: float):
        """Daha seyrek (yoklama hızında) çalışan işler: kayma, erime, uç taşması."""
        s = self.s
        for pile in self.order + [self.floor]:
            pile.relax(s.slope_limit, iterations=3)
            m = self.params.melt_mult
            pile.melt(dt, s.melt_rate * m, s.melt_rate_extra * min(m, 2.0))
            for ex, ey, m in pile.edge_overflow(s.edge_keep):
                n = max(1, int(m / 2.5))
                self.field.spawn_chunks(
                    np.full(n, ex, np.float32), np.full(n, ey, np.float32) - self.rng.random(n) * 2,
                    self.rng.normal(0, 8, n) + (-12 if ex < pile.x else 12),
                    self.rng.uniform(0, 20, n), m / n, s.max_particles)

    def _land(self):
        """Yüzeye değen taneleri yığına ekler. Yüzeyler yukarıdan aşağı sırayla."""
        f = self.field
        if len(f) == 0:
            return
        alive = np.ones(len(f), dtype=bool)
        surfaces = sorted(self.order, key=lambda p: p.y) + [self.floor]
        moving_down = f.y > f.prev_y
        for pile in surfaces:
            inx = alive & moving_down & (f.x >= pile.x) & (f.x < pile.x + pile.width)
            if not inx.any():
                continue
            idx = np.flatnonzero(inx)
            cols = pile.cols_for(f.x[idx])
            np.clip(cols, 0, pile.n - 1, out=cols)
            surf = pile.y - pile.h[cols]
            hit = pile.visible[cols] & (f.y[idx] >= surf) & (f.prev_y[idx] <= surf + 1.5)
            if pile.is_floor:
                hit |= f.y[idx] >= pile.y   # zemin her şeyi yakalar
            if hit.any():
                hit_idx = idx[hit]
                pile.deposit(cols[hit], f.mass[hit_idx])
                alive[hit_idx] = False
                self._mark(pile)
        if not alive.all():
            f.keep(alive)

    def _pointer_push(self, pointer, dt):
        """İmleç birikmiş karın içinden geçince karı savurur."""
        s = self.s
        px, py = pointer
        last = self._pointer
        self._pointer = (px, py)
        if last is None or dt <= 0:
            return
        vx, vy = (px - last[0]) / dt, (py - last[1]) / dt
        speed = (vx * vx + vy * vy) ** 0.5
        if speed < s.pointer_min_speed:
            return
        for pile in self.order + [self.floor]:
            if not (pile.x <= px < pile.x + pile.width):
                continue
            if not (pile.y - pile.max_h - 4 <= py <= pile.y + 3):
                continue
            if any(ox <= px < ox + ow and oy <= py < oy + oh for ox, oy, ow, oh in pile.occluders):
                continue    # imleç yığını örten bir pencerenin üstünde
            c = min(pile.n - 1, int((px - pile.x) / pile.col_w))
            if not pile.visible[c] or py < pile.y - pile.h[c] - 3:
                continue    # imleç karın üstünde, içine girmedi
            rad = max(1, s.pointer_radius // pile.col_w)
            lo, hi = max(0, c - rad), min(pile.n, c + rad + 1)
            seg = pile.h[lo:hi]
            # merkeze yakın kolonlardan daha çok kar alınır
            w = 1.0 - np.abs(np.arange(lo, hi) - c) / (rad + 1)
            take = seg * (0.35 + 0.5 * w) * pile.visible[lo:hi]
            mass = float(take.sum()) * pile.col_w
            if mass < 1.0:
                continue
            pile.h[lo:hi] -= take
            pile.dirty = True
            self._mark(pile)
            n = int(min(40, max(2, mass / 2.0)))
            xs = px + self.rng.normal(0, s.pointer_radius * 0.5, n)
            ys = pile.y - self.rng.random(n) * 4 - 2
            pvx = np.clip(vx, -900, 900) * 0.35 + self.rng.normal(0, 50, n)
            pvy = -np.abs(np.clip(vy, -900, 900)) * 0.2 - self.rng.uniform(70, 200, n)
            self.field.spawn_chunks(xs, ys, pvx, pvy, mass / n, s.max_particles)

    def _pointer_gust(self, pointer, dt):
        """Sonbahar/ilkbahar: hızlı geçen imleç yakındaki yaprak ve petalleri savurur."""
        px, py = pointer
        prev = self._gust_prev
        self._gust_prev = (px, py)
        self.branch_gust = max(0.0, self.branch_gust - dt * 0.8)
        if prev is None or dt <= 0:
            return
        vx, vy = (px - prev[0]) / dt, (py - prev[1]) / dt
        speed = math.hypot(vx, vy)
        if speed < 250:
            return
        vx, vy = max(-900.0, min(900.0, vx)), max(-900.0, min(900.0, vy))
        self.field.gust(px, py, vx, vy, 70.0)
        if self.season == SPRING:
            bx, by, bw, bh = self.branch_box(0)
            if bx <= px < bx + bw and by <= py < by + bh:
                # dal sallandı: fazladan petal düşer
                self.branch_gust = min(1.0, self.branch_gust + 0.25)
                if self.rng.random() < min(1.0, speed / 900.0):
                    self._spawn_petals_from_branch(int(self.rng.integers(2, 6)))

    def hidden_flakes(self, pad: float = 4.0):
        """Şimdiki ve önceki konumu tümüyle bir pencerenin arkasında kalan parçalar."""
        f = self.field
        hidden = np.zeros(len(f), dtype=bool)
        if len(f) == 0:
            return hidden
        lo_x = np.minimum(f.x, f.prev_x) - pad
        hi_x = np.maximum(f.x, f.prev_x) + pad
        lo_y = np.minimum(f.y, f.prev_y) - pad
        hi_y = np.maximum(f.y, f.prev_y) + pad
        for x, y, w, h in self.window_rects_shown:
            hidden |= (lo_x >= x) & (hi_x < x + w) & (lo_y >= y) & (hi_y < y + h)
        return hidden

    # ------------------------------------------------------------------
    def _mark(self, pile):
        self.dirty_rects.append(pile.bounds())
        pile.dirty = True

    def clear_all(self):
        self.field.keep(np.zeros(len(self.field), dtype=bool))
