"""Cairo çizimi: yumuşak kenarlı tane sprite'ları ve yığın profilleri."""
import math

import cairo
import numpy as np

from . import branch, snowman

SPRITE_BINS = 10
ROT_BINS = 16           # yaprak/petal sprite'larında dönüş adımı
SQUASH = (1.0, 0.6, 0.25)   # yaprak takla atarken görünen genişlik oranları
LEAF_COLORS = (
    ((0.84, 0.20, 0.10), (0.55, 0.10, 0.05)),      # kırmızı
    ((0.95, 0.50, 0.10), (0.66, 0.30, 0.05)),      # turuncu
    ((0.96, 0.78, 0.20), (0.70, 0.52, 0.08)),      # sarı
    ((0.58, 0.34, 0.16), (0.36, 0.20, 0.08)),      # kahverengi
)
PETAL_TINTS = ((1.0, 0.70, 0.80), (1.0, 0.82, 0.88), (1.0, 0.93, 0.95))


class Renderer:
    def __init__(self, min_r: float, max_r: float):
        self.min_r = min_r
        self.max_r = max_r
        self.sprites = None     # hedef yüzeye benzer (sunucu tarafı) yüzeyler
        self.offsets = None
        self.season = "winter"
        self.leaf = None        # sonbahar: [renk*2+şekil][boy][dönüş][basıklık] -> (yüzey, yarı boy)
        self.petal = None       # ilkbahar: [ton*2+şekil][dönüş]
        self.branch_surf = None

    def _bin_radius(self, i):
        return self.min_r + (self.max_r - self.min_r) * (i + 0.5) / SPRITE_BINS

    def ensure_sprites(self, target: cairo.Surface):
        """Sprite'ları hedefle uyumlu yüzeyde bir kez üretir (X sunucusunda kalır)."""
        if self.sprites is not None:
            return
        self.sprites, self.offsets = [], []
        for i in range(SPRITE_BINS):
            r = self._bin_radius(i)
            glow = r + 1.6
            size = int(math.ceil(glow * 2)) + 2
            c = size / 2.0
            surf = target.create_similar(cairo.CONTENT_COLOR_ALPHA, size, size)
            cr = cairo.Context(surf)
            grad = cairo.RadialGradient(c, c, 0, c, c, glow)
            grad.add_color_stop_rgba(0.0, 1, 1, 1, 1.0)
            grad.add_color_stop_rgba(r / glow * 0.55, 1, 1, 1, 0.95)
            grad.add_color_stop_rgba(r / glow, 0.96, 0.98, 1.0, 0.55)
            grad.add_color_stop_rgba(1.0, 0.94, 0.97, 1.0, 0.0)
            cr.set_source(grad)
            cr.paint()
            self.sprites.append(surf)
            self.offsets.append(c)

    def sprite_index(self, r):
        idx = ((r - self.min_r) / (self.max_r - self.min_r) * SPRITE_BINS).astype(np.int32)
        return np.clip(idx, 0, SPRITE_BINS - 1)

    @staticmethod
    def clip_outside(cr: cairo.Context, rects, width: int, height: int):
        """Çizimi verilen pencere dikdörtgenlerinin dışına kırpar.

        Bölge farkı kullanılır (even-odd değil): üst üste binen pencerelerde de doğru.
        """
        if not rects:
            return
        region = cairo.Region(cairo.RectangleInt(0, 0, width, height))
        for x, y, w, h in rects:
            region.subtract(cairo.RectangleInt(int(x), int(y), int(w), int(h)))
        for i in range(region.num_rectangles()):
            r = region.get_rectangle(i)
            cr.rectangle(r.x, r.y, r.width, r.height)
        cr.clip()

    def draw_flakes(self, cr: cairo.Context, field, mask=None):
        """mask=True olan parçaları çizer (pencere arkasındakiler atlanır)."""
        if len(field) == 0:
            return
        if self.season != "winter":
            return self._draw_items(cr, field, mask)
        xs, ys, rs, als = field.x, field.y, field.r, field.a
        if mask is not None:
            xs, ys, rs, als = xs[mask], ys[mask], rs[mask], als[mask]
        idx = self.sprite_index(rs)
        sprites, offsets = self.sprites, self.offsets
        for x, y, i, a in zip(xs.tolist(), ys.tolist(), idx.tolist(), als.tolist()):
            o = offsets[i]
            cr.set_source_surface(sprites[i], x - o, y - o)
            cr.paint_with_alpha(a)

    def draw_pile(self, cr: cairo.Context, pile):
        """Görünür kolon dizilerini dolu bir profil olarak çizer."""
        if self.season != "winter":
            return self._draw_textured_pile(cr, pile)
        h = pile.h
        active = pile.visible & (h > 0.25)
        if not active.any():
            return
        # Kesintisiz dizileri bul
        padded = np.concatenate([[False], active, [False]])
        edges = np.flatnonzero(padded[1:] != padded[:-1])
        starts, ends = edges[0::2], edges[1::2]
        cw = pile.col_w
        base = pile.y
        top = base - pile.max_h
        grad = cairo.LinearGradient(0, top, 0, base)
        grad.add_color_stop_rgba(0.0, 1.0, 1.0, 1.0, 0.97)
        grad.add_color_stop_rgba(1.0, 0.86, 0.90, 0.96, 0.95)
        for s, e in zip(starts.tolist(), ends.tolist()):
            xs = pile.x + (np.arange(s, e) + 0.5) * cw
            ys = base - h[s:e]
            x0 = pile.x + s * cw
            x1 = min(pile.x + e * cw, pile.x + pile.width)
            cr.move_to(x0, base)
            cr.line_to(x0, base - h[s] * 0.6)
            for px, py in zip(xs.tolist(), ys.tolist()):
                cr.line_to(px, py)
            cr.line_to(x1, base - h[e - 1] * 0.6)
            cr.line_to(x1, base)
            cr.close_path()
        cr.set_source(grad)
        cr.fill()


    # ------------------------------------------------------------------
    # Sonbahar yaprakları ve ilkbahar petalleri
    # ------------------------------------------------------------------
    def ensure_season(self, target: cairo.Surface):
        """Mevsimin sprite'larını gerektiğinde bir kez üretir."""
        if self.season == "autumn" and self.leaf is None:
            self.leaf = [[[[_sprite(target, lambda cr, c=c, sh=sh, sz=sz: _leaf(cr, c, sh, sz),
                                    11 * sz + 3, rot * 2 * math.pi / ROT_BINS, sq)
                            for sq in SQUASH]
                           for rot in range(ROT_BINS)]
                          for sz in (0.62, 1.0)]
                         for c in range(len(LEAF_COLORS)) for sh in range(2)]
        if self.season == "spring" and self.petal is None:
            self.petal = [[_sprite(target, lambda cr, t=t, sh=sh: _petal(cr, t, sh), 7,
                                   rot * 2 * math.pi / ROT_BINS, 1.0)
                           for rot in range(ROT_BINS)]
                          for t in range(len(PETAL_TINTS)) for sh in range(2)]
            if self.branch_surf is None:
                self.branch_surf = _branch_surface(target)

    @staticmethod
    def _rot_bins(rot):
        return ((np.mod(rot, 2 * np.pi) / (2 * np.pi)) * ROT_BINS).astype(np.int32) % ROT_BINS

    def _draw_items(self, cr, field, mask):
        f = field
        sel = slice(None) if mask is None else mask
        xs, ys, als = f.x[sel], f.y[sel], f.a[sel]
        rb = self._rot_bins(f.rot[sel]).tolist()
        var = f.var[sel].astype(np.int32).tolist()
        if self.season == "autumn":
            big = (f.r[sel] >= 4.0).astype(np.int32).tolist()
            c = np.abs(np.cos(f.phase[sel]))
            sq = np.where(c > 0.7, 0, np.where(c > 0.35, 1, 2)).tolist()
            leaf = self.leaf
            for x, y, a, v, b, r, q in zip(xs.tolist(), ys.tolist(), als.tolist(), var, big, rb, sq):
                surf, o = leaf[v % 8][b][r][q]
                cr.set_source_surface(surf, x - o, y - o)
                cr.paint_with_alpha(a)
        else:
            petal = self.petal
            for x, y, a, v, r in zip(xs.tolist(), ys.tolist(), als.tolist(), var, rb):
                surf, o = petal[v % 6][r]
                cr.set_source_surface(surf, x - o, y - o)
                cr.paint_with_alpha(a)

    def _draw_textured_pile(self, cr, pile):
        """Yaprak/petal yığını: renkli profil + üstüne sabit desenli sprite serpintisi."""
        h = pile.h
        autumn = self.season == "autumn"
        thr = 1.2 if autumn else 0.5
        active = pile.visible & (h > thr)
        if not active.any():
            return
        cw, base = pile.col_w, pile.y
        padded = np.concatenate([[False], active, [False]])
        edges = np.flatnonzero(padded[1:] != padded[:-1])
        for s0, e0 in zip(edges[0::2].tolist(), edges[1::2].tolist()):
            xs = pile.x + (np.arange(s0, e0) + 0.5) * cw
            ys = base - h[s0:e0] * 0.85
            x0 = pile.x + s0 * cw
            x1 = min(pile.x + e0 * cw, pile.x + pile.width)
            cr.move_to(x0, base)
            for px, py in zip(xs.tolist(), ys.tolist()):
                cr.line_to(px, py)
            cr.line_to(x1, base)
            cr.close_path()
        if autumn:
            g = cairo.LinearGradient(0, base - pile.max_h, 0, base)
            g.add_color_stop_rgba(0.0, 0.80, 0.42, 0.12, 0.95)
            g.add_color_stop_rgba(1.0, 0.48, 0.24, 0.08, 0.95)
        else:
            g = cairo.LinearGradient(0, base - pile.max_h, 0, base)
            g.add_color_stop_rgba(0.0, 1.0, 0.80, 0.86, 0.55)
            g.add_color_stop_rgba(1.0, 0.98, 0.70, 0.80, 0.35)
        cr.set_source(g)
        cr.fill()
        # yalnız kırpma alanına düşen kolonlar için sprite (sabit desen: kolon + yığın tohumu)
        cx0, _cy0, cx1, _cy1 = cr.clip_extents()
        lo = max(0, int((cx0 - pile.x) / cw) - 6)
        hi = min(pile.n, int((cx1 - pile.x) / cw) + 7)
        if lo >= hi:
            return
        step = 2
        cols = np.arange(lo - lo % step, hi, step)
        cols = cols[(cols >= 0) & (cols < pile.n)]
        cols = cols[active[cols]]
        if len(cols) == 0:
            return
        hs = (cols.astype(np.uint64) * np.uint64(2654435761) + np.uint64(pile.seed * 40503)) & np.uint64(0xFFFFFFFF)
        hs = hs.astype(np.int64)
        layers = [(1.0, hs)]
        if autumn:
            layers.append((0.45, (hs * 7919 + 104729) & 0xFFFFFFFF))
        for frac, hh in layers:
            hc = h[cols]
            keep = hc > (10.0 if frac < 1 else thr)
            if not keep.any():
                continue
            cc, hh2, hc = cols[keep], hh[keep], hc[keep]
            px = pile.x + (cc + 0.5) * cw + (hh2 >> 14) % 5 - 2
            py = base - hc * frac + (hh2 >> 9) % 4 - 1 + (2 if autumn else 1)
            rot = ((hh2 >> 3) % ROT_BINS).tolist()
            var = (hh2 % 8 if autumn else hh2 % 6).tolist()
            if autumn:
                big = ((hh2 >> 7) & 1).tolist()
                sq = ((hh2 >> 12) % 2).tolist()
                for x, y, v, b, r, q in zip(px.tolist(), py.tolist(), var, big, rot, sq):
                    surf, o = self.leaf[v][b][r][q]
                    cr.set_source_surface(surf, x - o, y - o)
                    cr.paint()
            else:
                for x, y, v, r in zip(px.tolist(), py.tolist(), var, rot):
                    surf, o = self.petal[v][r]
                    cr.set_source_surface(surf, x - o, y - o)
                    cr.paint_with_alpha(0.95)

    def draw_heap(self, cr, body, resting: bool):
        """Sonbaharda kartopunun karşılığı: yaprak tepesi (yuvarlanmaz)."""
        x, y, r = body.x, body.y, body.r
        if resting:
            _contact_shadow(cr, x, y, r)
        hgt = r * 1.25
        cr.save()
        cr.translate(x, y)
        cr.scale(r, hgt)
        cr.arc(0, 0, 1.0, math.pi, 2 * math.pi)
        cr.close_path()
        cr.restore()
        g = cairo.LinearGradient(0, y - hgt, 0, y)
        g.add_color_stop_rgb(0.0, 0.82, 0.44, 0.12)
        g.add_color_stop_rgb(1.0, 0.46, 0.22, 0.07)
        cr.set_source(g)
        cr.fill()
        rnd = np.random.default_rng(body.id * 7 + 3)
        n = int(8 + r * 1.1)
        t = rnd.uniform(-0.92, 0.92, n)
        hf = rnd.random(n) ** 0.7 * np.sqrt(1 - t * t)
        order = np.argsort(-hf)             # aşağıdakiler en son (önde) çizilir
        for k in order.tolist():
            px = x + t[k] * r
            py = y - hf[k] * hgt + 3
            surf, o = self.leaf[int(rnd.integers(0, 8))][1][int(rnd.integers(0, ROT_BINS))][int(rnd.integers(0, 2))]
            cr.set_source_surface(surf, px - o, py - o)
            cr.paint()

    def draw_branch(self, cr, anchor, angle):
        """İlkbahar dalı: önceden çizilmiş yüzey hafif açıyla döndürülür."""
        if self.branch_surf is None:
            return
        l, t, _r, _b = branch.BOX
        cr.save()
        cr.translate(*anchor)
        cr.rotate(angle)
        cr.set_source_surface(self.branch_surf, l, t)
        cr.paint()
        cr.restore()


def _sprite(target, draw, half, rot, squash):
    """Küçük sprite yüzeyi: merkezde döndürülmüş ve basıklaştırılmış şekil."""
    size = int(math.ceil(half * 2)) + 2
    c = size / 2.0
    surf = target.create_similar(cairo.CONTENT_COLOR_ALPHA, size, size)
    cr = cairo.Context(surf)
    cr.translate(c, c)
    cr.rotate(rot)
    cr.scale(squash, 1.0)
    draw(cr)
    return surf, c


def _leaf(cr, color_idx, shape, size):
    """Akçaağaç (shape 0) ya da oval (shape 1) yaprak; damarlı."""
    fill, dark = LEAF_COLORS[color_idx]
    L = 10.0 * size
    if shape == 0:
        pts = []
        for k in range(10):
            ang = -math.pi / 2 + k * math.pi / 5
            rad = L if k % 2 == 0 else L * 0.45
            if k in (4, 6):         # alt loblar daha kısa
                rad *= 0.75
            pts.append((math.cos(ang) * rad, math.sin(ang) * rad))
        cr.move_to(*pts[0])
        for p in pts[1:]:
            cr.line_to(*p)
        cr.close_path()
    else:
        cr.move_to(0, -L)
        cr.curve_to(L * 0.6, -L * 0.5, L * 0.55, L * 0.5, 0, L * 0.85)
        cr.curve_to(-L * 0.55, L * 0.5, -L * 0.6, -L * 0.5, 0, -L)
        cr.close_path()
    g = cairo.RadialGradient(-L * 0.2, -L * 0.25, 0, 0, 0, L)
    g.add_color_stop_rgb(0, min(1, fill[0] + 0.08), min(1, fill[1] + 0.08), min(1, fill[2] + 0.05))
    g.add_color_stop_rgb(1, *fill)
    cr.set_source(g)
    cr.fill_preserve()
    cr.set_source_rgba(*dark, 0.7)
    cr.set_line_width(max(0.6, size * 0.7))
    cr.stroke()
    # damarlar ve sap
    cr.set_source_rgba(*dark, 0.85)
    cr.set_line_width(max(0.5, size * 0.6))
    if shape == 0:
        for k in (0, 2, 8):
            ang = -math.pi / 2 + k * math.pi / 5
            cr.move_to(0, L * 0.15)
            cr.line_to(math.cos(ang) * L * 0.8, math.sin(ang) * L * 0.8)
        cr.move_to(0, L * 0.15)
        cr.line_to(0, L * 0.95)
    else:
        cr.move_to(0, -L * 0.85)
        cr.line_to(0, L * 1.05)
        for f in (-0.4, 0.0, 0.35):
            cr.move_to(0, L * f)
            cr.line_to(L * 0.35, L * (f - 0.25))
            cr.move_to(0, L * f)
            cr.line_to(-L * 0.35, L * (f - 0.25))
    cr.stroke()


def _petal(cr, tint, shape):
    """Tek kiraz petali (shape 0) ya da beş yapraklı minik çiçek (shape 1)."""
    col = PETAL_TINTS[tint]
    if shape == 0:
        cr.move_to(0, -4.8)
        cr.curve_to(3.2, -3.0, 2.8, 2.6, 0.6, 4.4)
        cr.line_to(0, 3.6)
        cr.line_to(-0.6, 4.4)
        cr.curve_to(-2.8, 2.6, -3.2, -3.0, 0, -4.8)
        cr.close_path()
        cr.set_source_rgb(*col)
        cr.fill_preserve()
        cr.set_source_rgba(0.88, 0.45, 0.58, 0.55)
        cr.set_line_width(0.6)
        cr.stroke()
    else:
        _flower(cr, 0, 0, 5.2, col, 0.0)


def _flower(cr, x, y, r, col, rot):
    """Beş yapraklı kiraz çiçeği."""
    for k in range(5):
        a = rot + k * 2 * math.pi / 5
        cr.save()
        cr.translate(x + math.cos(a) * r * 0.48, y + math.sin(a) * r * 0.48)
        cr.rotate(a)
        cr.scale(1.0, 0.78)
        cr.arc(0, 0, r * 0.52, 0, 2 * math.pi)
        cr.restore()
        cr.set_source_rgb(*col)
        cr.fill_preserve()
        cr.set_source_rgba(0.90, 0.50, 0.62, 0.5)
        cr.set_line_width(max(0.5, r * 0.08))
        cr.stroke()
    cr.arc(x, y, r * 0.22, 0, 2 * math.pi)
    cr.set_source_rgb(0.92, 0.42, 0.52)
    cr.fill()
    for k in range(5):
        a = rot + 0.6 + k * 2 * math.pi / 5
        cr.arc(x + math.cos(a) * r * 0.3, y + math.sin(a) * r * 0.3, max(0.5, r * 0.07), 0, 2 * math.pi)
        cr.set_source_rgb(0.98, 0.85, 0.30)
        cr.fill()


def _branch_surface(target):
    """Kiraz dalını (dallar + çiçek kümeleri) bir kez çizer."""
    l, t, r, b = branch.BOX
    surf = target.create_similar(cairo.CONTENT_COLOR_ALPHA, int(r - l), int(b - t))
    cr = cairo.Context(surf)
    cr.translate(-l, -t)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    for p0, p1, p2, p3, w0, w1 in branch.LIMBS:
        steps = 14
        prev = p0
        for i in range(1, steps + 1):
            tt = i / steps
            pt = branch._bezier(p0, p1, p2, p3, tt)
            w = w0 + (w1 - w0) * tt
            cr.set_source_rgb(0.30, 0.18, 0.12)
            cr.set_line_width(w + 1.2)
            cr.move_to(*prev)
            cr.line_to(*pt)
            cr.stroke()
            cr.set_source_rgb(0.45, 0.29, 0.20)
            cr.set_line_width(w * 0.55)
            cr.move_to(prev[0], prev[1] - w * 0.15)
            cr.line_to(pt[0], pt[1] - w * 0.15)
            cr.stroke()
            prev = pt
    for x, y, rr, tint, rot in branch.BLOSSOMS:
        _flower(cr, x, y, rr, PETAL_TINTS[tint], rot)
    return surf


# ----------------------------------------------------------------------
# Kartopu ve kardan adam
# ----------------------------------------------------------------------
COAL = (0.13, 0.13, 0.16)
STICK = (0.42, 0.27, 0.14)
SCARF = (0.80, 0.12, 0.16)
SCARF_DARK = (0.62, 0.07, 0.11)
SCARVES = ((SCARF, SCARF_DARK), ((0.16, 0.62, 0.30), (0.08, 0.44, 0.18)),
           ((0.20, 0.40, 0.85), (0.10, 0.24, 0.62)))


def _top_hat(cr, y, r):
    """Kardan adama hediye: siyah silindir şapka, kırmızı bantlı."""
    cr.save()
    cr.translate(0, y)
    cr.rotate(-0.12)
    cr.save()
    cr.scale(r * 0.95, r * 0.18)
    cr.arc(0, 0, 1, 0, 2 * math.pi)
    cr.restore()
    cr.set_source_rgb(0.10, 0.10, 0.12)
    cr.fill()
    cr.rectangle(-r * 0.58, -r * 1.0, r * 1.16, r * 1.0)
    cr.fill()
    cr.rectangle(-r * 0.58, -r * 0.32, r * 1.16, r * 0.2)
    cr.set_source_rgb(0.80, 0.12, 0.16)
    cr.fill()
    cr.restore()


def _snow_sphere(cr, cx, cy, r):
    """Yumuşak gölgeli kar küresi."""
    g = cairo.RadialGradient(cx - r * 0.38, cy - r * 0.42, r * 0.08, cx, cy, r)
    g.add_color_stop_rgba(0.0, 1.0, 1.0, 1.0, 1.0)
    g.add_color_stop_rgba(0.55, 0.97, 0.98, 1.0, 1.0)
    g.add_color_stop_rgba(1.0, 0.80, 0.86, 0.94, 1.0)
    cr.arc(cx, cy, r, 0, 2 * math.pi)
    cr.set_source(g)
    cr.fill_preserve()
    cr.set_source_rgba(0.60, 0.68, 0.80, 0.45)
    cr.set_line_width(max(0.8, r * 0.025))
    cr.stroke()


def _contact_shadow(cr, cx, y, r):
    cr.save()
    cr.translate(cx, y)
    cr.scale(1.0, 0.22)
    g = cairo.RadialGradient(0, 0, 0, 0, 0, r * 0.9)
    g.add_color_stop_rgba(0.0, 0.30, 0.38, 0.52, 0.30)
    g.add_color_stop_rgba(1.0, 0.30, 0.38, 0.52, 0.0)
    cr.arc(0, 0, r * 0.9, 0, 2 * math.pi)
    cr.set_source(g)
    cr.fill()
    cr.restore()


def draw_ball(cr, body, resting: bool):
    cx, cy, r = body.centers()[0]
    if resting:
        _contact_shadow(cr, cx, body.y, r)
    _snow_sphere(cr, cx, cy, r)


def _stick_arm(cr, x0, y0, x1, y1, width, side):
    cr.set_source_rgb(*STICK)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.set_line_width(width)
    cr.move_to(x0, y0)
    cr.line_to(x1, y1)
    cr.stroke()
    # iki küçük dal
    for t, ang, ln in ((0.62, -0.9, 0.28), (0.82, 0.55, 0.2)):
        bx, by = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        length = math.hypot(x1 - x0, y1 - y0) * ln
        base = math.atan2(y1 - y0, x1 - x0)
        a = base + ang * (1 if side > 0 else -1)
        cr.set_line_width(width * 0.65)
        cr.move_to(bx, by)
        cr.line_to(bx + math.cos(a) * length, by + math.sin(a) * length)
        cr.stroke()


def _snowman_centers(body):
    """Alt orta nokta (0, 0) iken üç topun (merkez y, yarıçap) değerleri."""
    return [(cy - body.y, r) for _, cy, r in body.centers()]


def _snowman_base(cr, body, resting):
    """Durağan alt kısım: gölge, iki top ve düğmeler."""
    (c0, r0), (c1, r1), _ = _snowman_centers(body)
    if resting:
        _contact_shadow(cr, 0, 0, r0)
    _snow_sphere(cr, 0, c0, r0)
    _snow_sphere(cr, 0, c1, r1)
    for k, dy in enumerate((-0.45, -0.05, 0.38)):
        br = max(1.2, r1 * (0.085 - 0.008 * k))
        cr.arc(0, c1 + r1 * dy, br, 0, 2 * math.pi)
        cr.set_source_rgb(*COAL)
        cr.fill()


def _snowman_scarf(cr, body):
    """Atkı: boyun bandı + sarkan uç; oynayan başın gövdeyle birleşimini örter."""
    _, (_, r1), (c2, r2) = _snowman_centers(body)
    # hediyeden gelen atkı rengi
    scarf, scarf_dark = SCARVES[int(body.extras.get("scarf", 0)) % len(SCARVES)]
    neck = c2 + r2 * 0.88
    band_h = max(3.0, r2 * 0.32)
    cr.save()
    cr.translate(0, neck)
    cr.scale(1.0, band_h / (r2 * 1.04))
    cr.arc(0, 0, r2 * 1.04, 0, 2 * math.pi)
    cr.restore()
    cr.set_source_rgb(*scarf)
    cr.fill()
    # sarkan uç
    tail_w = band_h * 0.95
    tx = r2 * 0.38
    cr.save()
    cr.translate(tx, neck)
    cr.rotate(-0.18)
    length = r1 * 0.85
    cr.rectangle(-tail_w / 2, 0, tail_w, length)
    cr.set_source_rgb(*scarf_dark)
    cr.fill()
    cr.set_source_rgba(1, 1, 1, 0.55)
    cr.set_line_width(max(0.8, tail_w * 0.12))
    for f in (0.3, 0.6):
        cr.move_to(-tail_w / 2, length * f)
        cr.line_to(tail_w / 2, length * f)
    cr.stroke()
    # püsküller
    cr.set_source_rgb(*scarf_dark)
    cr.set_line_width(max(0.7, tail_w * 0.1))
    for i in range(4):
        fx = -tail_w / 2 + tail_w * (i + 0.5) / 4
        cr.move_to(fx, length)
        cr.line_to(fx, length + tail_w * 0.45)
    cr.stroke()
    cr.restore()
    # bandın üst ışığı
    cr.save()
    cr.translate(0, neck - band_h * 0.25)
    cr.scale(1.0, band_h * 0.4 / (r2 * 0.9))
    cr.arc(0, 0, r2 * 0.9, math.pi * 1.1, math.pi * 1.9)
    cr.restore()
    cr.set_source_rgba(1, 0.6, 0.6, 0.45)
    cr.set_line_width(max(0.8, band_h * 0.18))
    cr.stroke()


def _snowman_eyes(cr, r, pose):
    """Gözler (baş merkezi 0, 0): bebek imlece kayar, göz sınırından çıkmaz."""
    eye_r = r * 0.19
    small = eye_r < 2.0         # küçük boyda göz akı seçilmez: yalnız kömür nokta oynar
    if small:
        pupil_r = max(1.2, r * 0.1)
        eye_r = pupil_r + r * 0.1
    else:
        pupil_r = max(1.2, r * 0.105)
    ox, oy = snowman.pupil_offset(pose.look_x, pose.look_y, eye_r * 0.94, pupil_r)
    for sx in (-1, 1):
        cr.save()
        cr.translate(sx * r * 0.33, -r * 0.2)
        if pose.lid < 0.3:
            # kapalı göz: aşağı kavisli koyu çizgi
            cr.arc(0, -eye_r * 0.5, eye_r, math.radians(35), math.radians(145))
            cr.set_source_rgb(*COAL)
            cr.set_line_width(max(1.0, r * 0.06))
            cr.stroke()
            cr.restore()
            continue
        cr.scale(1.0, pose.lid)
        if not small:
            cr.arc(0, 0, eye_r, 0, 2 * math.pi)
            cr.set_source_rgb(1, 1, 1)
            cr.fill_preserve()
            cr.set_source_rgba(0.30, 0.36, 0.48, 0.85)
            cr.set_line_width(max(0.7, r * 0.028))
            cr.stroke()
        cr.arc(ox, oy, pupil_r, 0, 2 * math.pi)
        cr.set_source_rgb(*COAL)
        cr.fill()
        cr.arc(ox - pupil_r * 0.3, oy - pupil_r * 0.35, max(0.5, pupil_r * 0.3), 0, 2 * math.pi)
        cr.set_source_rgba(1, 1, 1, 0.85)
        cr.fill()
        cr.restore()


def _snowman_face(cr, r, pose):
    """Yüz (baş merkezi 0, 0): baş döndükçe yüz kayar, havuç imlece uzanır."""
    cr.save()
    cr.translate(pose.yaw * r * 0.13, pose.pitch * r * 0.07)
    for sx in (-1, 1):
        cr.save()
        cr.translate(sx * r * 0.52, r * 0.12)
        cr.scale(1.0, 0.6)
        cr.arc(0, 0, r * 0.14, 0, 2 * math.pi)
        cr.restore()
        cr.set_source_rgba(1.0, 0.55, 0.60, 0.35)
        cr.fill()
    for k in range(5):
        a = math.radians(35 + k * 27.5)
        cr.arc(math.cos(a) * r * 0.42, r * 0.05 + math.sin(a) * r * 0.38, max(0.9, r * 0.05),
               0, 2 * math.pi)
        cr.set_source_rgb(*COAL)
        cr.fill()
    _snowman_eyes(cr, r, pose)
    # havuç: karşıdan bakınca yuvarlak, yana döndükçe uzayan koni
    by, br = r * 0.02, r * 0.105
    tx, ty = pose.yaw * r * 0.78, by + r * 0.05 + pose.pitch * r * 0.22
    d = math.hypot(tx, ty - by)
    if d > br:
        nose = cairo.LinearGradient(0, by, tx, ty)
        nose.add_color_stop_rgb(0, 1.0, 0.56, 0.12)
        nose.add_color_stop_rgb(1, 0.90, 0.38, 0.05)
        cr.set_source(nose)
        # uçtan taban çemberine teğetler
        a, half = math.atan2(ty - by, tx), math.acos(br / d)
        cr.arc(0, by, br, a + half, a - half + 2 * math.pi)
        cr.line_to(tx, ty)
        cr.close_path()
    else:
        cr.set_source_rgb(1.0, 0.56, 0.12)
        cr.arc(0, by, br, 0, 2 * math.pi)
    cr.fill()
    cr.restore()


def _snowman_art(cr, body, resting):
    """Durağan parçaları (gövde, baş küresi, atkı) bir kez çizip saklar: [(yüzey, sol, üst)]."""
    (_, r0), (c1, r1), (c2, r2) = _snowman_centers(body)
    key = (r0, r1, r2, body.extras.get("scarf", 0), resting)
    if body.art is not None and body.art[0] == key:
        return body.art[1]
    parts = []
    for paint, (x0, y0, x1, y1) in (
            (lambda c: _snowman_base(c, body, resting), (-r0, c1 - r1, r0, r0 * 0.2)),
            (lambda c: _snow_sphere(c, 0, 0, r2), (-r2, -r2, r2, r2)),
            (lambda c: _snowman_scarf(c, body),
             (-r2 * 1.1, c2 + r2 * 0.4, r2 * 1.1 + r1 * 0.2, c2 + r2 * 1.4 + r1 + 3))):
        left, top = math.floor(x0) - 3, math.floor(y0) - 3
        surf = cr.get_target().create_similar(cairo.CONTENT_COLOR_ALPHA,
                                              math.ceil(x1) + 3 - left, math.ceil(y1) + 3 - top)
        c = cairo.Context(surf)
        c.translate(-left, -top)
        paint(c)
        parts.append((surf, left, top))
    body.art = (key, parts)
    return parts


def draw_snowman(cr, body, resting: bool):
    """Alt orta noktası (body.x, body.y) olan sevimli kardan adam; duruşu body.life verir."""
    _, (c1, r1), (c2, r2) = _snowman_centers(body)
    pose = body.life.pose
    s = body.pop_scale()
    # doğuş animasyonunda ölçek her kare değişir: önbellek yerine doğrudan çizilir
    art = _snowman_art(cr, body, resting) if body.pop_t <= 0 else None

    def part(i, paint):
        if art is None:
            paint()
            return
        surf, left, top = art[i]
        cr.set_source_surface(surf, left, top)
        cr.paint()

    cr.save()
    if art is None:
        cr.translate(body.x, body.y)
        cr.scale(s, s)
    else:
        cr.translate(round(body.x), round(body.y))     # önbellek tam piksele oturur, bulanmaz

    # Dal kollar (orta topun arkasında), omuzdan döner
    aw = max(1.8, r1 * 0.075)
    for side, angle, length in ((-1, pose.arm_l, snowman.ARM_LEN[0]), (1, pose.arm_r, snowman.ARM_LEN[1])):
        x0, y0 = side * r1 * snowman.SHOULDER[0], c1 - r1 * snowman.SHOULDER[1]
        _stick_arm(cr, x0, y0, x0 + side * math.cos(angle) * length * r1,
                   y0 - math.sin(angle) * length * r1, aw, side)
    part(0, lambda: _snowman_base(cr, body, resting))

    # Baş boyundan eğilir; küre simetrik olduğu için yalnız kayar, ışığı yerinde kalır
    neck = r2 * 0.88
    cr.save()
    cr.translate(math.sin(pose.tilt) * neck, c2 + neck - math.cos(pose.tilt) * neck)
    part(1, lambda: _snow_sphere(cr, 0, 0, r2))
    cr.rotate(pose.tilt)
    if body.extras.get("hat"):
        _top_hat(cr, -r2 * 0.72, r2)
    _snowman_face(cr, r2, pose)
    cr.restore()
    part(2, lambda: _snowman_scarf(cr, body))
    cr.restore()


# ----------------------------------------------------------------------
# Kar küreme aracı
# ----------------------------------------------------------------------
YELLOW = (1.0, 0.78, 0.14)
YELLOW_DARK = (0.88, 0.62, 0.06)
GREEN = (0.40, 0.70, 0.28)
GREEN_DARK = (0.24, 0.50, 0.17)


def _rounded(cr, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    cr.close_path()


def draw_plow(cr, plow, renderer=None):
    """~70×40 px sevimli sarı kar küreme aracı; alt orta (plow.x, plow.y), sağa bakar.

    Sonbaharda yeşil yaprak üfleyici olarak çizilir.
    """
    if plow.alpha <= 0:
        return
    autumn = plow.w.season == "autumn" and renderer is not None and renderer.leaf is not None
    main, main_dark = (GREEN, GREEN_DARK) if autumn else (YELLOW, YELLOW_DARK)
    cr.push_group()
    # egzoz dumanı (dünya koordinatında)
    for px, py, age, size in plow.puffs:
        a = max(0.0, 0.35 * (1.0 - age / 1.4))
        cr.arc(px, py, size, 0, 2 * math.pi)
        cr.set_source_rgba(0.72, 0.74, 0.78, a)
        cr.fill()
    cr.save()
    cr.translate(plow.x, plow.y)
    # tutulurken hafif sallanır (alt orta noktadan biraz yukarıdaki eksen etrafında)
    wob = plow.wobble()
    if wob:
        cr.translate(0, -20)
        cr.rotate(wob)
        cr.translate(0, 20)
    cr.scale(plow.dir, 1.0)

    # bıçak önündeki kar topağı (sonbaharda yaprak kümesi)
    if plow.load > 1 and autumn:
        hr = min(15.0, 3.0 + math.sqrt(plow.load) * 0.32)
        n = int(3 + hr * 0.8)
        for k in range(n):
            a = (k * 2.39996) % (2 * math.pi)
            d = hr * math.sqrt((k + 0.5) / n)
            lx = 38 + hr * 0.5 + math.cos(a) * d * 1.2
            ly = -hr * 0.55 + math.sin(a) * d * 0.7
            surf, o = renderer.leaf[(k * 3) % 8][1][(k * 5) % ROT_BINS][k % 2]
            cr.set_source_surface(surf, lx - o, ly - o)
            cr.paint()
    elif plow.load > 1:
        hr = min(15.0, 3.0 + math.sqrt(plow.load) * 0.32)
        g = cairo.RadialGradient(40 + hr * 0.3, -hr * 0.9, 1, 38 + hr * 0.5, -hr * 0.5, hr * 1.4)
        g.add_color_stop_rgb(0, 1, 1, 1)
        g.add_color_stop_rgb(1, 0.84, 0.89, 0.96)
        cr.save()
        cr.translate(36 + hr * 0.55, -hr * 0.55)
        cr.scale(1.25, 0.75)
        cr.arc(0, 0, hr, 0, 2 * math.pi)
        cr.restore()
        cr.set_source(g)
        cr.fill()

    # palet
    _rounded(cr, -29, -13, 50, 13, 6.5)
    cr.set_source_rgb(0.20, 0.21, 0.24)
    cr.fill()
    # palet dişleri (hareketle kayar)
    ph = plow.tread_phase()
    cr.set_source_rgba(0.38, 0.40, 0.45, 1)
    for i in range(9):
        tx = -26 + (i + ph) * 5.2
        if tx < 18:
            cr.rectangle(tx, -1.8, 2.2, 1.8)
    cr.fill()
    for wx in (-21.5, -4, 13.5):
        cr.arc(wx, -6.5, 4.4, 0, 2 * math.pi)
        cr.set_source_rgb(0.55, 0.57, 0.62)
        cr.fill()
        cr.arc(wx, -6.5, 1.6, 0, 2 * math.pi)
        cr.set_source_rgb(0.30, 0.31, 0.35)
        cr.fill()

    # gövde
    g = cairo.LinearGradient(0, -25, 0, -12)
    g.add_color_stop_rgb(0, *main)
    g.add_color_stop_rgb(1, *main_dark)
    _rounded(cr, -27, -25, 46, 13, 3.5)
    cr.set_source(g)
    cr.fill()
    # gövde çizgisi
    cr.rectangle(-27, -17.5, 46, 1.4)
    cr.set_source_rgba(0.15, 0.15, 0.18, 0.55)
    cr.fill()

    # kabin
    g = cairo.LinearGradient(0, -39, 0, -25)
    g.add_color_stop_rgb(0, *main)
    g.add_color_stop_rgb(1, *main_dark)
    _rounded(cr, -24, -39, 22, 15, 3.5)
    cr.set_source(g)
    cr.fill()
    # cam
    gw = cairo.LinearGradient(-20, -36, -6, -28)
    gw.add_color_stop_rgb(0, 0.80, 0.92, 1.0)
    gw.add_color_stop_rgb(1, 0.50, 0.70, 0.90)
    _rounded(cr, -20.5, -36.5, 15, 9, 2)
    cr.set_source(gw)
    cr.fill()
    cr.move_to(-17, -35.5)
    cr.line_to(-13, -28.5)
    cr.set_source_rgba(1, 1, 1, 0.6)
    cr.set_line_width(1.2)
    cr.stroke()

    # egzoz borusu
    cr.rectangle(4, -33, 3, 8)
    cr.set_source_rgb(0.30, 0.31, 0.35)
    cr.fill()

    # bıçak kolları
    cr.set_source_rgb(0.32, 0.33, 0.37)
    cr.set_line_width(2.2)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.move_to(17, -20)
    cr.line_to(26, -14)
    cr.move_to(17, -10)
    cr.line_to(26, -6)
    cr.stroke()
    if autumn:
        # üfleyici ağzı: öne açılan gri huni
        cr.move_to(24, -19)
        cr.line_to(35, -24)
        cr.line_to(35, -1)
        cr.line_to(24, -6)
        cr.close_path()
        gb = cairo.LinearGradient(24, 0, 35, 0)
        gb.add_color_stop_rgb(0, 0.55, 0.57, 0.62)
        gb.add_color_stop_rgb(1, 0.38, 0.40, 0.45)
        cr.set_source(gb)
        cr.fill()
        cr.rectangle(33.5, -24, 2, 23)
        cr.set_source_rgb(0.25, 0.26, 0.30)
        cr.fill()
    else:
        _draw_blade(cr)

    # tepe lambası
    lit = plow.lamp_on()
    if lit:
        glow = cairo.RadialGradient(-13, -42, 0, -13, -42, 11)
        glow.add_color_stop_rgba(0, 1.0, 0.6, 0.1, 0.55)
        glow.add_color_stop_rgba(1, 1.0, 0.6, 0.1, 0.0)
        cr.arc(-13, -42, 11, 0, 2 * math.pi)
        cr.set_source(glow)
        cr.fill()
    cr.rectangle(-16, -40.5, 6, 1.5)
    cr.set_source_rgb(0.25, 0.25, 0.28)
    cr.fill()
    cr.arc(-13, -40.5, 2.8, math.pi, 2 * math.pi)
    cr.set_source_rgb(1.0, 0.62, 0.12) if lit else cr.set_source_rgb(0.70, 0.40, 0.12)
    cr.fill()
    cr.restore()
    cr.pop_group_to_source()
    cr.paint_with_alpha(plow.alpha)


def _draw_blade(cr):
    """Kar küreme bıçağı: içbükey levha."""
    cr.move_to(25, -1)
    cr.curve_to(30, -6, 30, -17, 26, -23)
    cr.line_to(31, -24)
    cr.curve_to(35, -17, 35, -6, 34, 0)
    cr.close_path()
    gb = cairo.LinearGradient(25, 0, 35, 0)
    gb.add_color_stop_rgb(0, 0.95, 0.50, 0.10)
    gb.add_color_stop_rgb(1, 0.80, 0.34, 0.05)
    cr.set_source(gb)
    cr.fill()
    cr.move_to(34, 0)
    cr.line_to(25, -1)
    cr.set_source_rgb(0.75, 0.77, 0.80)
    cr.set_line_width(1.4)
    cr.stroke()


def draw_debris(cr, p):
    """Parçalanan kardan adamın saçılan süsü."""
    alpha = min(1.0, p["life"] / 1.0)
    if alpha <= 0:
        return
    s = p["scale"]
    cr.save()
    cr.translate(p["x"], p["y"])
    cr.rotate(p["rot"])
    cr.scale(s, s)
    cr.push_group()
    kind = p["kind"]
    if kind == "carrot":
        cr.move_to(-1, -2.2)
        cr.curve_to(3, -2, 6, -1, 9, 0)
        cr.curve_to(6, 1, 3, 2, -1, 2.2)
        cr.close_path()
        cr.set_source_rgb(0.98, 0.52, 0.10)
        cr.fill()
    elif kind == "coal":
        cr.arc(0, 0, 1.6, 0, 2 * math.pi)
        cr.set_source_rgb(*COAL)
        cr.fill()
    elif kind == "stick":
        cr.set_source_rgb(*STICK)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_line_width(1.5)
        cr.move_to(-8, 0)
        cr.line_to(8, 0)
        cr.move_to(3, 0)
        cr.line_to(6, -3.5)
        cr.stroke()
    else:   # atkı parçası
        _rounded(cr, -6, -2, 12, 4, 1.6)
        cr.set_source_rgb(*SCARF)
        cr.fill()
        cr.rectangle(1.5, -2, 1.2, 4)
        cr.set_source_rgba(1, 1, 1, 0.5)
        cr.fill()
    cr.pop_group_to_source()
    cr.paint_with_alpha(alpha)
    cr.restore()
