"""Noel Baba kızağı (yalnız kışın), hediye sürprizleri: konfeti ve kısa yazı.

Kızak ekranın üst kısmında bir uçtan öbürüne dalgalı uçar, arkasında sönen parıltı
bırakır, bazı geçişlerde hediye kutusu düşürür. Çizim önceden hazırlanmış karelerden
yapılır (geyiklerin dörtnala adımları), böylece geçiş sırasında işlemci düşük kalır.
"""
import math

import cairo
import numpy as np

# Kızağın yerel kutusu (sağa bakarken, kızağın alt ortası 0,0): sol, üst, sağ, alt
BOX = (-62, -84, 262, 16)
FRAMES = 8              # dörtnala döngüsündeki kare sayısı
GALLOP_HZ = 2.6         # saniyedeki adım döngüsü
WAVE_TIME = 1.6         # tıklanınca el sallama süresi (s)
SPARKLE_LIFE = 1.1      # parıltının sönme süresi (s)
CONFETTI_LIFE = 2.6
TEXT_LIFE = 2.6

COAT = (0.82, 0.10, 0.12)
COAT_DARK = (0.60, 0.05, 0.08)
FUR = (0.98, 0.97, 0.95)
SKIN = (0.98, 0.80, 0.68)
DEER = (0.55, 0.36, 0.20)
DEER_DARK = (0.38, 0.23, 0.12)
DEER_LIGHT = (0.80, 0.65, 0.48)
GOLD = (0.98, 0.78, 0.22)
CONFETTI_COLORS = ((0.95, 0.25, 0.30), (0.25, 0.65, 0.95), (0.98, 0.80, 0.20),
                   (0.35, 0.80, 0.40), (0.85, 0.40, 0.90), (1.0, 1.0, 1.0))


class Sleigh:
    """Bir geçiş: konum, dalga, parıltı izi, hediye bırakma noktaları."""

    def __init__(self, rng, area, drops):
        x0, top, width, band = area     # uçuş alanı: sol x, üst y, genişlik, yükseklik
        self.rng = rng
        self.dir = 1 if rng.random() < 0.5 else -1
        self.duration = float(rng.uniform(8.0, 12.0))
        margin = BOX[2] + 40
        self.x_start = x0 - margin if self.dir > 0 else x0 + width + margin
        self.x_end = x0 + width + margin if self.dir > 0 else x0 - margin
        self.amp = float(rng.uniform(10, min(28, band * 0.25)))
        # dalganın tepesinde bile geyik boynuzları ekranın içinde kalsın
        low = top - BOX[1] + self.amp + 4
        self.base_y = float(max(low, top + rng.uniform(0.35, 0.75) * band))
        self.period = float(rng.uniform(2.6, 4.0))
        self.t = 0.0
        self.x, self.y = self.x_start, self.base_y
        self.tilt = 0.0
        self.wave_t = 0.0
        self.sparkles = []      # [x, y, yaş, boyut]
        # hediye bırakılacak ekran x'leri (geçiş yönünde sıralı)
        xs = sorted(rng.uniform(x0 + width * 0.12, x0 + width * 0.88, drops).tolist())
        self.drop_xs = xs if self.dir > 0 else xs[::-1]
        self.extra_drops = 0    # tıklanınca bırakılacak kutu
        self.done = False
        self.last_box = None

    def update(self, dt, drop_cb):
        self.t += dt
        p = min(1.0, self.t / self.duration)
        self.x = self.x_start + (self.x_end - self.x_start) * p
        w = 2 * math.pi / self.period
        self.y = self.base_y + self.amp * math.sin(self.t * w)
        # dalganın eğimine göre hafif burun yukarı/aşağı
        slope = self.amp * w * math.cos(self.t * w) / abs((self.x_end - self.x_start) / self.duration)
        self.tilt = max(-0.18, min(0.18, slope * 0.6)) * self.dir
        if self.wave_t > 0:
            self.wave_t = max(0.0, self.wave_t - dt)
        # parıltı izi: kızağın arkasından
        for s in self.sparkles:
            s[2] += dt
            s[1] += 8 * dt
        self.sparkles = [s for s in self.sparkles if s[2] < SPARKLE_LIFE]
        if p < 1.0 and self.rng.random() < 0.9:
            back = self.x - self.dir * 55
            self.sparkles.append([back + self.rng.normal(0, 6), self.y - 6 + self.rng.normal(0, 5),
                                  0.0, float(self.rng.uniform(2.0, 4.0))])
        # hediye: çuvalın altından düşer
        sack_x = self.x - self.dir * 30
        while self.drop_xs and (sack_x - self.drop_xs[0]) * self.dir >= 0:
            self.drop_xs.pop(0)
            drop_cb(sack_x, self.y - 20, self.dir * 60.0)
        while self.extra_drops > 0:
            self.extra_drops -= 1
            drop_cb(sack_x, self.y - 20, self.dir * 60.0)
        if p >= 1.0 and not self.sparkles:
            self.done = True

    def click(self):
        """Tıklanınca Noel Baba el sallar ve fazladan bir kutu bırakır."""
        if self.wave_t <= 0:
            self.wave_t = WAVE_TIME
            self.extra_drops += 1

    def frame(self):
        return int(self.t * GALLOP_HZ * FRAMES) % FRAMES

    def bbox(self, pad=10):
        l, t, r, b = BOX
        if self.dir < 0:
            l, r = -r, -l
        ext = abs(self.tilt) * 140      # eğim için pay
        return (int(self.x + l - pad), int(self.y + t - pad - ext),
                int(r - l + 2 * pad), int(b - t + 2 * pad + 2 * ext))

    def trail_box(self):
        if not self.sparkles:
            return None
        xs = [s[0] for s in self.sparkles]
        ys = [s[1] for s in self.sparkles]
        return (int(min(xs) - 8), int(min(ys) - 8), int(max(xs) - min(xs) + 16), int(max(ys) - min(ys) + 16))

    def contains(self, px, py):
        x, y, w, h = self.bbox(pad=0)
        return x <= px < x + w and y <= py < y + h and self.t < self.duration


class Effects:
    """Hediye sürprizleri: konfeti parçaları ve yükselip sönen kısa yazılar."""

    def __init__(self, rng):
        self.rng = rng
        self.confetti = None    # numpy dizileri: x, y, vx, vy, rot, vrot, renk, yaş
        self.texts = []         # [metin, x, y, yaş]
        self.boxes = []         # önceki karedeki kirli kutular

    def burst(self, x, y, n=90):
        rng = self.rng
        ang = rng.uniform(-math.pi * 0.95, -math.pi * 0.05, n)
        sp = rng.uniform(120, 420, n)
        new = np.stack([np.full(n, x) + rng.normal(0, 4, n), np.full(n, y) + rng.normal(0, 4, n),
                        np.cos(ang) * sp, np.sin(ang) * sp, rng.uniform(0, 6.28, n),
                        rng.normal(0, 10, n), rng.integers(0, len(CONFETTI_COLORS), n).astype(float),
                        rng.uniform(0, 0.4, n)])
        self.confetti = new if self.confetti is None else np.concatenate([self.confetti, new], axis=1)

    def text(self, msg, x, y):
        self.texts.append([msg, x, y, 0.0])

    def active(self):
        return self.confetti is not None or bool(self.texts)

    def update(self, dt, dirty):
        for b in self.boxes:
            dirty.append(b)
        self.boxes = []
        c = self.confetti
        if c is not None:
            c[3] += 260 * dt                        # yerçekimi
            c[2] *= (1 - min(1.0, 1.6 * dt))        # hava sürtünmesi
            c[3] = np.minimum(c[3], 160)
            c[0] += c[2] * dt
            c[1] += c[3] * dt + np.sin(c[4]) * 20 * dt
            c[4] += c[5] * dt
            c[7] += dt
            keep = c[7] < CONFETTI_LIFE
            self.confetti = c[:, keep] if keep.any() else None
            if self.confetti is not None:
                c = self.confetti
                self.boxes.append((int(c[0].min() - 8), int(c[1].min() - 8),
                                   int(c[0].max() - c[0].min() + 16), int(c[1].max() - c[1].min() + 16)))
        for t in self.texts:
            t[3] += dt
            t[2] -= 22 * dt
        self.texts = [t for t in self.texts if t[3] < TEXT_LIFE]
        for msg, x, y, _age in self.texts:
            self.boxes.append((int(x - 170), int(y - 34), 340, 52))
        dirty.extend(self.boxes)

    def draw(self, cr):
        c = self.confetti
        if c is not None:
            for x, y, rot, col, age in zip(c[0].tolist(), c[1].tolist(), c[4].tolist(),
                                           c[6].tolist(), c[7].tolist()):
                a = min(1.0, (CONFETTI_LIFE - age) / 0.6)
                cr.save()
                cr.translate(x, y)
                cr.rotate(rot)
                cr.rectangle(-3, -1.6, 6, 3.2)
                cr.set_source_rgba(*CONFETTI_COLORS[int(col)], a)
                cr.fill()
                cr.restore()
        for msg, x, y, age in self.texts:
            a = min(1.0, age / 0.3, (TEXT_LIFE - age) / 0.6)
            cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            cr.set_font_size(26)
            ext = cr.text_extents(msg)
            tx, ty = x - ext.width / 2 - ext.x_bearing, y
            cr.move_to(tx, ty)
            cr.text_path(msg)
            cr.set_source_rgba(0.55, 0.05, 0.10, 0.85 * a)
            cr.set_line_width(4)
            cr.stroke_preserve()
            cr.set_source_rgba(1.0, 0.97, 0.85, a)
            cr.fill()


# ----------------------------------------------------------------------
# Çizim
# ----------------------------------------------------------------------
class SleighArt:
    """Kızak karelerini (dörtnala × el sallama) hedef yüzeyle uyumlu bir kez üretir."""

    def __init__(self):
        self.frames = None
        self.spark = None

    def ensure(self, target):
        if self.frames is not None:
            return
        l, t, r, b = BOX
        self.frames = {}
        for wave in (False, True):
            for f in range(FRAMES):
                surf = target.create_similar(cairo.CONTENT_COLOR_ALPHA, int(r - l), int(b - t))
                cr = cairo.Context(surf)
                cr.translate(-l, -t)
                _draw_sleigh(cr, f / FRAMES * 2 * math.pi, f if wave else None)
                self.frames[(wave, f)] = surf
        s = 12
        self.spark = target.create_similar(cairo.CONTENT_COLOR_ALPHA, s, s)
        cr = cairo.Context(self.spark)
        g = cairo.RadialGradient(s / 2, s / 2, 0, s / 2, s / 2, s / 2)
        g.add_color_stop_rgba(0, 1, 1, 0.9, 1)
        g.add_color_stop_rgba(0.35, 1, 0.92, 0.6, 0.8)
        g.add_color_stop_rgba(1, 1, 0.85, 0.4, 0)
        cr.set_source(g)
        cr.paint()

    def draw(self, cr, sl):
        for x, y, age, size in sl.sparkles:
            a = max(0.0, 1.0 - age / SPARKLE_LIFE)
            sc = size / 6.0
            cr.save()
            cr.translate(x, y)
            cr.scale(sc, sc)
            cr.set_source_surface(self.spark, -6, -6)
            cr.paint_with_alpha(a)
            cr.restore()
        if sl.t >= sl.duration:
            return
        wave = sl.wave_t > 0
        surf = self.frames[(wave, sl.frame())]
        l, t, _r, _b = BOX
        cr.save()
        cr.translate(sl.x, sl.y)
        cr.rotate(sl.tilt)
        cr.scale(sl.dir, 1)
        cr.set_source_surface(surf, l, t)
        cr.paint()
        cr.restore()


def _reindeer(cr, x, y, phase):
    """Sağa bakan geyik; (x, y) gövde altı. phase: dörtnala adım açısı."""
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    # bacaklar (arkadakiler biraz koyu)
    legs = ((-11, phase + math.pi, DEER_DARK), (12, phase, DEER_DARK),
            (-8, phase + math.pi + 0.6, DEER), (15, phase + 0.6, DEER))
    for lx, ph, col in legs:
        sw = math.sin(ph)
        hx, hy = x + lx, y - 4
        kx, ky = hx + sw * 7, hy + 9
        fx, fy = kx + math.sin(ph - 0.8) * 6 - 2, ky + 8
        cr.set_source_rgb(*col)
        cr.set_line_width(3.2)
        cr.move_to(hx, hy)
        cr.line_to(kx, ky)
        cr.line_to(fx, fy)
        cr.stroke()
        cr.set_source_rgb(0.20, 0.13, 0.08)
        cr.arc(fx, fy, 1.7, 0, 2 * math.pi)
        cr.fill()
    bob = math.sin(phase * 2) * 1.2
    # gövde
    cr.save()
    cr.translate(x, y - 10 + bob)
    cr.scale(20, 9)
    cr.arc(0, 0, 1, 0, 2 * math.pi)
    cr.restore()
    g = cairo.LinearGradient(0, y - 19, 0, y - 1)
    g.add_color_stop_rgb(0, *DEER)
    g.add_color_stop_rgb(1, *DEER_DARK)
    cr.set_source(g)
    cr.fill()
    # açık renkli karın ve kuyruk
    cr.save()
    cr.translate(x + 2, y - 5 + bob)
    cr.scale(12, 3.5)
    cr.arc(0, 0, 1, 0, math.pi)
    cr.restore()
    cr.set_source_rgb(*DEER_LIGHT)
    cr.fill()
    cr.arc(x - 20, y - 14 + bob, 3, 0, 2 * math.pi)
    cr.set_source_rgb(*FUR)
    cr.fill()
    # boyun ve baş
    hx, hy = x + 24, y - 30 + bob
    cr.move_to(x + 12, y - 16 + bob)
    cr.line_to(hx - 3, hy + 4)
    cr.line_to(hx + 3, hy + 6)
    cr.line_to(x + 19, y - 10 + bob)
    cr.close_path()
    cr.set_source_rgb(*DEER)
    cr.fill()
    cr.save()
    cr.translate(hx + 3, hy)
    cr.rotate(0.25)
    cr.scale(8, 5.5)
    cr.arc(0, 0, 1, 0, 2 * math.pi)
    cr.restore()
    cr.set_source_rgb(*DEER)
    cr.fill()
    cr.arc(hx + 10, hy + 2, 2.0, 0, 2 * math.pi)       # burun (koyu)
    cr.set_source_rgb(0.22, 0.14, 0.10)
    cr.fill()
    cr.arc(hx + 3, hy - 1.5, 1.2, 0, 2 * math.pi)      # göz
    cr.set_source_rgb(0.08, 0.06, 0.05)
    cr.fill()
    # kulak ve boynuzlar
    cr.move_to(hx - 2, hy - 3)
    cr.line_to(hx - 9, hy - 6)
    cr.line_to(hx - 3, hy - 0.5)
    cr.close_path()
    cr.set_source_rgb(*DEER_DARK)
    cr.fill()
    cr.set_source_rgb(0.42, 0.28, 0.16)
    cr.set_line_width(1.8)
    for dx in (-1.0, 2.0):
        bx, by = hx + dx, hy - 4
        cr.move_to(bx, by)
        cr.line_to(bx - 4, by - 13)
        cr.move_to(bx - 1.5, by - 5)
        cr.line_to(bx + 3, by - 10)
        cr.move_to(bx - 3, by - 9)
        cr.line_to(bx - 9, by - 13)
    cr.stroke()
    # koşum: kırmızı bant ve altın çan
    cr.set_source_rgb(*COAT)
    cr.set_line_width(3)
    cr.move_to(x + 10, y - 19 + bob)
    cr.line_to(x + 12, y - 2 + bob)
    cr.stroke()
    cr.arc(x + 12, y - 2 + bob, 2.2, 0, 2 * math.pi)
    cr.set_source_rgb(*GOLD)
    cr.fill()


def _sleigh_body(cr):
    """Kırmızı kızak: altın kızaklar ve kıvrık burun."""
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    # kızak ayakları
    cr.set_source_rgb(*GOLD)
    cr.set_line_width(2.6)
    cr.move_to(-50, 8)
    cr.line_to(44, 8)
    cr.curve_to(58, 8, 62, 0, 56, -6)
    cr.stroke()
    for sx in (-34, 0, 30):
        cr.move_to(sx, 8)
        cr.line_to(sx + 3, -2)
    cr.stroke()
    # gövde
    cr.move_to(-54, -30)
    cr.curve_to(-58, -14, -50, -2, -36, -2)
    cr.line_to(30, -2)
    cr.curve_to(46, -2, 52, -14, 50, -26)
    cr.curve_to(49, -34, 58, -38, 62, -32)
    cr.curve_to(56, -46, 40, -42, 38, -30)
    cr.line_to(-54, -30)
    cr.close_path()
    g = cairo.LinearGradient(0, -40, 0, -2)
    g.add_color_stop_rgb(0, 0.90, 0.16, 0.16)
    g.add_color_stop_rgb(1, 0.62, 0.06, 0.08)
    cr.set_source(g)
    cr.fill_preserve()
    cr.set_source_rgb(*GOLD)
    cr.set_line_width(1.6)
    cr.stroke()
    cr.move_to(-48, -12)
    cr.curve_to(-20, -8, 10, -8, 40, -12)
    cr.stroke()


def _santa(cr, wave_frame):
    """Kızakta oturan Noel Baba; wave_frame verilirse sağ eli havada sallanır."""
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    # çuval (arkada)
    cr.save()
    cr.translate(-34, -40)
    cr.scale(17, 15)
    cr.arc(0, 0, 1, 0, 2 * math.pi)
    cr.restore()
    cr.set_source_rgb(0.62, 0.44, 0.26)
    cr.fill()
    for (px, py, w, h, col) in ((-44, -60, 9, 8, (0.25, 0.6, 0.9)), (-33, -63, 8, 9, (0.35, 0.75, 0.35)),
                                (-25, -58, 8, 7, (0.95, 0.75, 0.2))):
        cr.rectangle(px, py, w, h)
        cr.set_source_rgb(*col)
        cr.fill()
        cr.rectangle(px + w / 2 - 1, py, 2, h)
        cr.set_source_rgb(1, 1, 1)
        cr.fill()
    cr.move_to(-46, -52)
    cr.curve_to(-40, -56, -28, -56, -22, -52)
    cr.set_source_rgb(0.48, 0.32, 0.18)
    cr.set_line_width(2.2)
    cr.stroke()
    # gövde (kırmızı ceket)
    cr.save()
    cr.translate(0, -34)
    cr.scale(15, 16)
    cr.arc(0, 0, 1, 0, 2 * math.pi)
    cr.restore()
    cr.set_source_rgb(*COAT)
    cr.fill()
    cr.rectangle(-15, -30, 30, 4)
    cr.set_source_rgb(0.12, 0.10, 0.10)
    cr.fill()
    cr.rectangle(-3, -31, 6, 6)
    cr.set_source_rgb(*GOLD)
    cr.fill()
    cr.rectangle(-1.2, -50, 2.4, 18)
    cr.set_source_rgb(*FUR)
    cr.fill()
    # dizginleri tutan sol kol (öne)
    cr.set_source_rgb(*COAT_DARK)
    cr.set_line_width(6)
    cr.move_to(6, -40)
    cr.line_to(20, -30)
    cr.stroke()
    cr.arc(21, -30, 3.4, 0, 2 * math.pi)
    cr.set_source_rgb(0.15, 0.12, 0.12)
    cr.fill()
    # sağ kol: el sallıyorsa yukarıda
    if wave_frame is not None:
        ang = -1.9 + 0.35 * math.sin(wave_frame / FRAMES * 4 * math.pi)
        ex, ey = -6 + math.cos(ang) * 18, -44 + math.sin(ang) * 18
        cr.set_source_rgb(*COAT)
        cr.set_line_width(6)
        cr.move_to(-6, -44)
        cr.line_to(ex, ey)
        cr.stroke()
        cr.arc(ex, ey, 3.6, 0, 2 * math.pi)
        cr.set_source_rgb(0.15, 0.12, 0.12)
        cr.fill()
    # baş: yüz, sakal, şapka
    cr.arc(2, -56, 8, 0, 2 * math.pi)
    cr.set_source_rgb(*SKIN)
    cr.fill()
    cr.move_to(-7, -56)
    cr.curve_to(-8, -42, 12, -42, 11, -56)
    cr.curve_to(8, -51, -4, -51, -7, -56)
    cr.set_source_rgb(*FUR)
    cr.fill()
    cr.arc(5, -57.5, 1.1, 0, 2 * math.pi)
    cr.set_source_rgb(0.1, 0.08, 0.08)
    cr.fill()
    cr.arc(8.5, -55, 2.2, 0, 2 * math.pi)
    cr.set_source_rgb(0.95, 0.60, 0.55)
    cr.fill()
    cr.move_to(-8, -61)
    cr.curve_to(-6, -74, 6, -76, 12, -70)
    cr.curve_to(16, -67, 18, -64, 19, -62)
    cr.line_to(11, -61)
    cr.close_path()
    cr.set_source_rgb(*COAT)
    cr.fill()
    cr.arc(19, -61, 3, 0, 2 * math.pi)
    cr.set_source_rgb(*FUR)
    cr.fill()
    cr.save()
    cr.translate(2, -62)
    cr.scale(11, 3)
    cr.arc(0, 0, 1, 0, 2 * math.pi)
    cr.restore()
    cr.fill()


def _draw_sleigh(cr, phase, wave_frame):
    """Bütün takım: kızak + Noel Baba + üç geyik ve dizginler (sağa bakar)."""
    deer = ((110, 0.0), (165, 1.3), (220, 2.5))
    # dizginler
    cr.set_source_rgba(0.40, 0.18, 0.10, 0.9)
    cr.set_line_width(1.2)
    for dx, off in deer:
        bob = math.sin((phase + off) * 2) * 1.2
        cr.move_to(21, -30)
        cr.curve_to(50, -26, dx - 30, -22, dx + 10, -17 + bob)
    cr.stroke()
    _sleigh_body(cr)
    _santa(cr, wave_frame)
    for dx, off in deer:
        _reindeer(cr, dx, -2, phase + off)


def draw_gift(cr, body, resting):
    """Renkli hediye kutusu + kurdele; açılırken kapak fırlar, batarken kara gömülür."""
    r = body.r
    w, h = r * 1.9, r * 1.45
    x, y = body.x, body.y
    pal = ((0.85, 0.15, 0.20), (0.20, 0.55, 0.90), (0.25, 0.70, 0.35), (0.65, 0.30, 0.85), (0.98, 0.70, 0.15))
    rib = ((0.98, 0.85, 0.30), (1.0, 1.0, 1.0), (0.95, 0.20, 0.25), (0.98, 0.85, 0.30), (0.75, 0.10, 0.15))
    k = body.id % len(pal)
    alpha = 1.0
    sink = 0.0
    if body.sink_t > 0:
        p = min(1.0, body.sink_t / 1.6)
        sink = p * (h + r * 0.6)
        alpha = 1.0 - p * 0.6
    opening = body.open_t > 0
    p_open = min(1.0, body.open_t / 0.7) if opening else 0.0
    cr.save()
    if sink:
        cr.rectangle(x - w, y - h * 4, w * 2, h * 4)     # kar yüzeyinin altı görünmez
        cr.clip()
    cr.push_group()
    cr.translate(x, y + sink)
    box_a = 1.0 - p_open
    if box_a > 0:
        cr.rectangle(-w / 2, -h, w, h)
        cr.set_source_rgba(*pal[k], box_a)
        cr.fill()
        cr.rectangle(-w * 0.09, -h, w * 0.18, h)
        cr.set_source_rgba(*rib[k], box_a)
        cr.fill()
    # kapak + fiyonk (açılınca yukarı fırlayıp döner)
    cr.save()
    if opening:
        cr.translate(p_open * r * 0.8, -h - p_open * r * 3.0)
        cr.rotate(p_open * 1.2)
        cr.translate(0, h)
    lid_a = 1.0 - max(0.0, p_open - 0.5) * 2
    cr.rectangle(-w / 2 - 2, -h - r * 0.35, w + 4, r * 0.38)
    cr.set_source_rgba(*[c * 0.85 for c in pal[k]], lid_a)
    cr.fill()
    cr.rectangle(-w * 0.09, -h - r * 0.35, w * 0.18, r * 0.38)
    cr.set_source_rgba(*rib[k], lid_a)
    cr.fill()
    for sx in (-1, 1):
        cr.save()
        cr.translate(sx * r * 0.32, -h - r * 0.55)
        cr.rotate(sx * 0.5)
        cr.scale(r * 0.36, r * 0.2)
        cr.arc(0, 0, 1, 0, 2 * math.pi)
        cr.restore()
        cr.set_source_rgba(*rib[k], lid_a)
        cr.fill()
    cr.restore()
    cr.pop_group_to_source()
    cr.paint_with_alpha(alpha)
    cr.restore()
