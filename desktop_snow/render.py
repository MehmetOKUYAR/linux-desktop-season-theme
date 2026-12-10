"""Cairo çizimi: yumuşak kenarlı tane sprite'ları ve yığın profilleri."""
import math

import cairo
import numpy as np

SPRITE_BINS = 10


class Renderer:
    def __init__(self, min_r: float, max_r: float):
        self.min_r = min_r
        self.max_r = max_r
        self.sprites = None     # hedef yüzeye benzer (sunucu tarafı) yüzeyler
        self.offsets = None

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


# ----------------------------------------------------------------------
# Kartopu ve kardan adam
# ----------------------------------------------------------------------
COAL = (0.13, 0.13, 0.16)
STICK = (0.42, 0.27, 0.14)
SCARF = (0.80, 0.12, 0.16)
SCARF_DARK = (0.62, 0.07, 0.11)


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


def draw_snowman(cr, body, resting: bool):
    """Alt orta noktası (body.x, body.y) olan sevimli kardan adam."""
    rs = body.radii()
    r0, r1, r2 = rs[0], rs[1], rs[2]
    s = body.pop_scale()
    cr.save()
    cr.translate(body.x, body.y)
    cr.scale(s, s)
    if resting:
        _contact_shadow(cr, 0, 0, r0)
    c0 = -r0
    c1 = c0 - (r0 + r1) * 0.82
    c2 = c1 - (r1 + r2) * 0.82

    # Dal kollar (orta topun arkasında)
    aw = max(1.8, r1 * 0.075)
    _stick_arm(cr, -r1 * 0.6, c1 - r1 * 0.15, -r1 * 2.2, c1 - r1 * 0.95, aw, -1)
    _stick_arm(cr, r1 * 0.6, c1 - r1 * 0.15, r1 * 2.15, c1 - r1 * 0.75, aw, 1)

    _snow_sphere(cr, 0, c0, r0)
    _snow_sphere(cr, 0, c1, r1)

    # Düğmeler
    for k, dy in enumerate((-0.45, -0.05, 0.38)):
        br = max(1.2, r1 * (0.085 - 0.008 * k))
        cr.arc(0, c1 + r1 * dy, br, 0, 2 * math.pi)
        cr.set_source_rgb(*COAL)
        cr.fill()

    # Baş
    _snow_sphere(cr, 0, c2, r2)

    # Atkı: boyun bandı + sarkan uç
    neck = c2 + r2 * 0.88
    band_h = max(3.0, r2 * 0.32)
    cr.save()
    cr.translate(0, neck)
    cr.scale(1.0, band_h / (r2 * 1.04))
    cr.arc(0, 0, r2 * 1.04, 0, 2 * math.pi)
    cr.restore()
    cr.set_source_rgb(*SCARF)
    cr.fill()
    # sarkan uç
    tail_w = band_h * 0.95
    tx = r2 * 0.38
    cr.save()
    cr.translate(tx, neck)
    cr.rotate(-0.18)
    length = r1 * 0.85
    cr.rectangle(-tail_w / 2, 0, tail_w, length)
    cr.set_source_rgb(*SCARF_DARK)
    cr.fill()
    cr.set_source_rgba(1, 1, 1, 0.55)
    cr.set_line_width(max(0.8, tail_w * 0.12))
    for f in (0.3, 0.6):
        cr.move_to(-tail_w / 2, length * f)
        cr.line_to(tail_w / 2, length * f)
    cr.stroke()
    # püsküller
    cr.set_source_rgb(*SCARF_DARK)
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

    # Yüz: gözler, yanaklar, havuç burun, gülümseme
    for sx in (-1, 1):
        ex, ey = sx * r2 * 0.33, c2 - r2 * 0.2
        cr.arc(ex, ey, max(1.3, r2 * 0.1), 0, 2 * math.pi)
        cr.set_source_rgb(*COAL)
        cr.fill()
        cr.arc(ex - r2 * 0.03, ey - r2 * 0.035, max(0.5, r2 * 0.03), 0, 2 * math.pi)
        cr.set_source_rgba(1, 1, 1, 0.85)
        cr.fill()
        cr.save()
        cr.translate(sx * r2 * 0.52, c2 + r2 * 0.12)
        cr.scale(1.0, 0.6)
        cr.arc(0, 0, r2 * 0.14, 0, 2 * math.pi)
        cr.restore()
        cr.set_source_rgba(1.0, 0.55, 0.60, 0.35)
        cr.fill()
    nose = cairo.LinearGradient(0, c2, r2 * 0.75, c2)
    nose.add_color_stop_rgb(0, 1.0, 0.56, 0.12)
    nose.add_color_stop_rgb(1, 0.90, 0.38, 0.05)
    cr.move_to(r2 * 0.02, c2 - r2 * 0.08)
    cr.curve_to(r2 * 0.3, c2 - r2 * 0.07, r2 * 0.55, c2 - r2 * 0.01, r2 * 0.78, c2 + r2 * 0.05)
    cr.curve_to(r2 * 0.5, c2 + r2 * 0.08, r2 * 0.3, c2 + r2 * 0.1, r2 * 0.02, c2 + r2 * 0.1)
    cr.close_path()
    cr.set_source(nose)
    cr.fill()
    for k in range(5):
        a = math.radians(35 + k * 27.5)
        mx = math.cos(a) * r2 * 0.42
        my = c2 + r2 * 0.05 + math.sin(a) * r2 * 0.38
        cr.arc(mx, my, max(0.9, r2 * 0.05), 0, 2 * math.pi)
        cr.set_source_rgb(*COAL)
        cr.fill()
    cr.restore()


# ----------------------------------------------------------------------
# Kar küreme aracı
# ----------------------------------------------------------------------
YELLOW = (1.0, 0.78, 0.14)
YELLOW_DARK = (0.88, 0.62, 0.06)


def _rounded(cr, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    cr.close_path()


def draw_plow(cr, plow):
    """~70×40 px sevimli sarı kar küreme aracı; alt orta (plow.x, plow.y), sağa bakar."""
    if plow.alpha <= 0:
        return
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

    # bıçak önündeki kar topağı
    if plow.load > 1:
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
    g.add_color_stop_rgb(0, *YELLOW)
    g.add_color_stop_rgb(1, *YELLOW_DARK)
    _rounded(cr, -27, -25, 46, 13, 3.5)
    cr.set_source(g)
    cr.fill()
    # gövde çizgisi
    cr.rectangle(-27, -17.5, 46, 1.4)
    cr.set_source_rgba(0.15, 0.15, 0.18, 0.55)
    cr.fill()

    # kabin
    g = cairo.LinearGradient(0, -39, 0, -25)
    g.add_color_stop_rgb(0, *YELLOW)
    g.add_color_stop_rgb(1, *YELLOW_DARK)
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
    # bıçak: içbükey levha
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
