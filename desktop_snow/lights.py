"""Kış ışık zinciri: ekranın üst kenarından sarkan kablo ve büyük pencerelerin karı üstüne
yatırılmış kısa zincirler.

Ampuller küçük (≈6×9 px), gölgeli ve parlak; çevrelerinde hafif ışıma halesi var. Yanıp sönme
yavaş dalga/sıra desenleriyle olur ve saniyede en çok 4 kez güncellenir. Her güncellemede
zincirler kendi küçük yüzeylerine bir kez çizilir; kare çiziminde yalnız bu yüzeyler basılır.
"""
import math

import cairo

from .santa import _Paint, _render

MULTI = "multi"
WARM = "warm"
STYLES = (MULTI, WARM)

TICK = 0.25             # durum güncelleme aralığı (s) → 4 Hz
LEVELS = 6              # parlaklık basamakları (önbellekteki sprite sayısı)
SPR_W, SPR_H = 24, 28
SOCKET = (12, 6)        # aşağı bakan ampulde duy noktası (sprite içinde)
TOP_SPACING = 32        # üst zincirde ampul aralığı (px)
WIN_SPACING = 26        # pencere zincirinde ampul aralığı (px)
WIN_MAX = 4             # en çok kaç pencereye zincir
WIN_LEN = 300           # pencere zincirinin en uzun boyu (px)
PATTERN_TIME = 24.0     # bir desenin süresi (s)
PATTERN_FADE = 3.0      # desenler arası yumuşak geçiş (s)
CABLE = (0.10, 0.22, 0.12)

COLORS = {
    MULTI: ((0.95, 0.20, 0.22), (1.0, 0.72, 0.15), (0.20, 0.80, 0.35), (0.25, 0.52, 1.0)),
    WARM: ((1.0, 0.84, 0.52),),
}


def _bright(level):
    return 0.28 + 0.72 * level / (LEVELS - 1)


def _mix(c, k):
    return tuple(min(1.0, x * k) for x in c)


def _bulb(cr, color, b, up):
    """Duy + cam; b: parlaklık 0..1. Işık hep sol üstten (yukarı bakan ampulde de)."""
    P = _Paint(cr)
    sx, sy = SOCKET
    glass = _mix(color, 0.45 + 0.6 * b)
    d = -1 if up else 1
    cr.save()
    if up:
        cr.translate(0, SPR_H)
    # duy: koyu yeşil küçük silindir
    top = sy if not up else -sy
    P.fill(lambda: (cr.rectangle(sx - 2.0, min(top, top + d * 3.2), 4.0, 3.2)), (0.16, 0.30, 0.18))
    # cam: armut biçimli elips, duyun altında (ya da üstünde)
    cy = top + d * (3.2 + 4.2)
    P.fill(P.ellipse(sx, cy, 3.0, 4.6), glass)
    # parlak çekirdek ve parlama
    if b > 0.5:
        g = cairo.RadialGradient(sx, cy, 0, sx, cy, 3.2)
        g.add_color_stop_rgba(0, 1, 1, 0.92, 0.75 * (b - 0.5) * 2)
        g.add_color_stop_rgba(1, 1, 1, 0.92, 0)
        cr.set_source(g)
        cr.arc(sx, cy, 3.2, 0, 2 * math.pi)
        cr.fill()
    cr.set_source_rgba(1, 1, 1, 0.55 + 0.35 * b)
    cr.save()
    cr.translate(sx - 1.1, cy - 1.6)
    cr.scale(0.8, 1.4)
    cr.arc(0, 0, 1, 0, 2 * math.pi)
    cr.restore()
    cr.fill()
    cr.restore()


def _halo(color, b):
    r = 11.0
    size = int(r * 2) + 2
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    cr = cairo.Context(surf)
    c = size / 2
    g = cairo.RadialGradient(c, c, 0, c, c, r)
    a = 0.42 * max(0.0, (b - 0.28) / 0.72)
    g.add_color_stop_rgba(0, *_mix(color, 1.2), a)
    g.add_color_stop_rgba(0.45, *color, a * 0.45)
    g.add_color_stop_rgba(1, *color, 0)
    cr.set_source(g)
    cr.paint()
    return surf


class _Sprites:
    """(renk, basamak, yukarı) -> (cam yüzeyi, hale yüzeyi); bir kez çizilir."""

    def __init__(self):
        self.cache = {}

    def get(self, color, level, up):
        key = (color, level, up)
        s = self.cache.get(key)
        if s is None:
            b = _bright(level)
            glass = _render(SPR_W, SPR_H, lambda cr: _bulb(cr, color, b, up))
            s = (glass, _halo(color, b))
            self.cache[key] = s
        return s


def catenary(span, sag, n):
    """Zincir eğrisi: 0..span arası n+1 nokta, uçlar 0'da, en alt nokta sag kadar aşağıda."""
    half = span / 2.0
    lo, hi = 0.5, 1e6
    for _ in range(60):     # sag = a(cosh(half/a) - 1) için a'yı ikiye bölerek bul
        a = (lo + hi) / 2
        v = a * (math.cosh(min(50.0, half / a)) - 1)
        if v > sag:
            lo = a
        else:
            hi = a
    a = (lo + hi) / 2
    pts = []
    for k in range(n + 1):
        x = span * k / n
        pts.append((x, sag - a * (math.cosh((x - half) / a) - 1)))
    return pts


def pattern(i, t):
    """Ampul i için t anında parlaklık 0..1: yavaş dalga / karşılıklı / sıra / ılık parıltı."""
    k = int(t // PATTERN_TIME)
    u = t - k * PATTERN_TIME

    def one(p):
        p %= 4
        if p == 0:
            return 0.5 + 0.5 * math.sin(2 * math.pi * (t / 4.0 - i / 7.0))
        if p == 1:
            return 0.5 + 0.5 * math.sin(2 * math.pi * t / 5.0 + math.pi * (i % 2))
        if p == 2:
            return 0.5 + 0.5 * math.cos(2 * math.pi * (t / 6.0 - (i % 4) / 4.0))
        return 0.78 + 0.22 * math.sin(2 * math.pi * (t / 7.0 + i * 0.37))

    b = one(k)
    if u > PATTERN_TIME - PATTERN_FADE:
        w = (u - (PATTERN_TIME - PATTERN_FADE)) / PATTERN_FADE
        b = b * (1 - w) + one(k + 1) * w
    return b


class Chain:
    """Bir zincir: kablo noktaları ve ampuller [(x, y, renk sırası, yukarı mı)] ekran koord."""

    def __init__(self, cable, bulbs, up, clip_key):
        self.cable = cable          # [[(x, y), ...], ...] (kopuk parçalar)
        self.bulbs = bulbs
        self.up = up
        self.clip_key = clip_key    # None: bütün pencerelerin arkası; xid: o yığının üstündekiler
        self.surf = None
        self.origin = (0, 0)
        xs = [p[0] for seg in cable for p in seg] + [b[0] for b in bulbs]
        ys = [p[1] for seg in cable for p in seg] + [b[1] for b in bulbs]
        if xs:
            x0, x1 = min(xs) - 16, max(xs) + 16
            y0, y1 = min(ys) - 20, max(ys) + 20
            self.box = (int(x0), int(y0), int(x1 - x0) + 1, int(y1 - y0) + 1)
        else:
            self.box = (0, 0, 0, 0)


class Lights:
    def __init__(self):
        self.on = True
        self.style = MULTI
        self.sprites = _Sprites()
        self.chains = []
        self._next = 0.0
        self._stale = True
        self.top_bottom = None      # üst zincirin en alt noktası (kızak bunun altından uçar)
        self.levels = []

    # ------------------------------------------------------------------
    def boxes(self):
        return [c.box for c in self.chains if c.box[2] > 0]

    def clear(self):
        old = self.boxes()
        self.chains = []
        self.top_bottom = None
        return old

    def top_clearance(self, wa):
        """Üst zincirin kapladığı bandın alt sınırı (ışıklar kapalıyken None)."""
        _wx, wy, ww, _wh = wa
        if not self.on:
            return None
        sag = self._sag(self._segments(ww)[1])
        return wy + 1 + sag + 2 * SOCKET[1] + 10 + 8

    @staticmethod
    def _segments(ww):
        n = 2 if ww < 1500 else 3
        return n, (ww - 12) / n

    @staticmethod
    def _sag(span):
        return max(14.0, min(26.0, 0.03 * span))

    def update(self, t, world, wa, wind):
        """4 Hz: geometri ve parlaklıkları yeniden hesaplar; kirli kutuları döndürür."""
        if t < self._next:
            return []
        self._next = t + TICK
        old = self.boxes()
        colors = COLORS[self.style]
        sway = wind * 0.7 + 0.15 * math.sin(t * 1.1) * (0.3 + abs(wind))
        chains = [self._top_chain(wa, sway, len(colors))]
        chains += self._window_chains(world, sway, len(colors))
        idx = 0
        for ch in chains:
            for k, b in enumerate(ch.bulbs):
                level = int(round(pattern(idx, t) * (LEVELS - 1)))
                ch.bulbs[k] = b + (level,)
                idx += 1
        self.chains = chains
        self._stale = True
        return old + self.boxes()

    def _top_chain(self, wa, sway, ncol):
        wx, wy, ww, _wh = wa
        n, span = self._segments(ww)
        sag = self._sag(span)
        y0 = wy + 1
        cable, bulbs = [], []
        angle = max(-0.35, min(0.35, -sway * 0.35))     # sarkan ampulün ucu rüzgâr yönüne
        ci = 0
        for s in range(n):
            x0 = wx + 6 + s * span
            pts = catenary(span, sag, 24)
            # rüzgârda kablo, derinliğiyle orantılı yana kayar (uçlar sabit)
            seg = [(x0 + x + sway * y * 0.35, y0 + y) for x, y in pts]
            cable.append(seg)
            m = max(1, int((span - 28) // TOP_SPACING))
            step = (span - 28) / m
            for k in range(m + 1):
                x = 14 + k * step
                # kablo üstündeki y'yi eğriden doğrusal ara değerle bul
                j = min(23, int(x / span * 24))
                (xa, ya), (xb, yb) = pts[j], pts[j + 1]
                y = ya + (yb - ya) * (x - xa) / max(1e-6, xb - xa)
                bulbs.append((x0 + x + sway * y * 0.35, y0 + y, ci % ncol, angle))
                ci += 1
        self.top_bottom = y0 + sag + 2 * SOCKET[1] + 10
        return Chain(cable, bulbs, False, None)

    def _window_chains(self, world, sway, ncol):
        """Görünür en büyük (en çok 4) pencerenin karı üstüne kısa zincir; ampuller yukarı."""
        cands = []
        shown = set(id(p) for p in world.order)
        for xid, pile in world.window_piles.items():
            if id(pile) not in shown or not pile.visible.any():
                continue
            rx, ry, rw, rh = world.window_rects.get(xid, (0, 0, 0, 0))
            cands.append((rw * rh, xid, pile))
        cands.sort(key=lambda c: -c[0])
        out = []
        angle = max(-0.25, min(0.25, sway * 0.25))
        for _area, xid, pile in cands[:WIN_MAX]:
            length = min(WIN_LEN, pile.width * 0.55)
            if length < 60:
                continue
            cx = pile.x + pile.width / 2
            xa, xb = cx - length / 2, cx + length / 2

            def surf_y(x):
                c = min(pile.n - 1, max(0, int((x - pile.x) / pile.col_w)))
                return c, pile.y - float(pile.h[c])

            cable, seg = [], []
            x = xa
            while x <= xb + 0.1:
                c, y = surf_y(x)
                if pile.visible[c] and not self._covered(pile, x, y):
                    seg.append((x, y))
                elif seg:
                    cable.append(seg)
                    seg = []
                x += 6
            if seg:
                cable.append(seg)
            bulbs = []
            m = max(1, int(length // WIN_SPACING))
            for k in range(m + 1):
                x = xa + k * length / m
                c, y = surf_y(x)
                if pile.visible[c] and not self._covered(pile, x, y):
                    bulbs.append((x, y, k % ncol, angle))
            if bulbs:
                out.append(Chain(cable, bulbs, True, xid))
        return out

    @staticmethod
    def _covered(pile, x, y):
        return any(ox <= x < ox + ow and oy <= y - 4 < oy + oh for ox, oy, ow, oh in pile.occluders)

    # ------------------------------------------------------------------
    def _render_chain(self, ch, target):
        bx, by, bw, bh = ch.box
        try:
            surf = target.create_similar(cairo.CONTENT_COLOR_ALPHA, bw, bh)
        except Exception:
            surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, bw, bh)
        cr = cairo.Context(surf)
        cr.translate(-bx, -by)
        colors = COLORS[self.style]
        # kablo: koyu yeşil, ince açık kenar çizgisi
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        for seg in ch.cable:
            if len(seg) < 2:
                continue
            for w, col in ((1.9, (0.04, 0.09, 0.05, 0.85)), (1.1, (*CABLE, 1.0))):
                cr.move_to(*seg[0])
                for p in seg[1:]:
                    cr.line_to(*p)
                cr.set_source_rgba(*col)
                cr.set_line_width(w)
                cr.stroke()
        sx, sy = SOCKET
        for x, y, ci, angle, level in ch.bulbs:
            glass, halo = self.sprites.get(colors[ci % len(colors)], level, ch.up)
            cr.save()
            cr.translate(x, y)
            cr.rotate(angle)
            hy = 7.4 if not ch.up else -7.4      # cam merkezi duydan 7,4 px uzakta
            hs = halo.get_width() / 2
            cr.set_source_surface(halo, -hs, hy - hs)
            cr.paint()
            cr.set_source_surface(glass, -sx, -sy if not ch.up else -(SPR_H - sy))
            cr.paint()
            cr.restore()
        ch.surf = surf

    def draw(self, cr, clip_rects_for):
        """clip_rects_for(chain) -> zincirin arkasında kalacağı pencere dikdörtgenleri."""
        if not self.chains:
            return
        target = cr.get_target()
        if self._stale:
            for ch in self.chains:
                if ch.box[2] > 0:
                    self._render_chain(ch, target)
            self._stale = False
        x0, y0, x1, y1 = cr.clip_extents()
        for ch in self.chains:
            if ch.surf is None:
                continue
            bx, by, bw, bh = ch.box
            if not (bx < x1 and bx + bw > x0 and by < y1 and by + bh > y0):
                continue
            cr.save()
            clip_rects_for(ch, cr)
            cr.set_source_surface(ch.surf, bx, by)
            cr.paint()
            cr.restore()
