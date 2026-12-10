"""Noel Baba kızağı (yalnız kışın), hediye sürprizleri: konfeti ve kısa yazı.

Kızak ekranın üst bandında dönüşler yaparak dalgalı gezinir, arkasında sönen parıltı
bırakır, bazı geçişlerde hediye kutusu düşürür. Çizim önceden hazırlanmış karelerden
yapılır (geyiklerin dörtnala adımları), böylece geçiş sırasında işlemci düşük kalır.
"""
import math

import cairo
import numpy as np

# Kızağın kutusu (sağa bakarken, kızak ayağının alt ortası 0,0): sol, üst, sağ, alt
BOX = (-28, -45, 104, 7)
FRAMES = 4              # dörtnala döngüsü: iki ana poz + iki ara geçiş
GALLOP_HZ = 2.6         # saniyedeki adım döngüsü
WAVE_TIME = 1.6         # tıklanınca el sallama süresi (s)
TURN_TIME = 1.8         # U dönüşünün süresi (s)
TURN_LIFT = 14.0        # dönüşte kavisin yüksekliği (px)
SPARKLE_LIFE = 1.1      # parıltının sönme süresi (s)
CONFETTI_LIFE = 1.8
TEXT_LIFE = 2.0

CONFETTI_COLORS = ((0.95, 0.25, 0.30), (0.25, 0.65, 0.95), (0.98, 0.80, 0.20),
                   (0.35, 0.80, 0.40), (0.85, 0.40, 0.90), (1.0, 1.0, 1.0))


class Sleigh:
    """Bir geziş: kenardan girer, üst bantta 1–2 U dönüşüyle 20–30 sn dolaşır, kenardan çıkar."""

    def __init__(self, rng, area, drops):
        x0, top, width, band = area     # uçuş alanı: sol x, üst y, genişlik, yükseklik
        self.rng = rng
        self.dir = 1 if rng.random() < 0.5 else -1     # o anki bakış yönü
        self.sx = 1.0                   # dönüşte yatay ölçek (1 → ince → 1)
        self.amp = float(rng.uniform(6, max(6.5, min(14, band * 0.18))))
        # dalganın ve dönüş kavisinin tepesinde de dibinde de bandın içinde kalsın
        low = top - BOX[1] + self.amp + TURN_LIFT + 2
        high = max(low, top + band - BOX[3] - self.amp)
        self.base_y = float(rng.uniform(low, high))
        self.period = float(rng.uniform(3.0, 4.5))
        self.speed = float(rng.uniform(120, 180))
        self.segments = self._plan(x0, width, int(rng.integers(1, 3)))
        self.duration = self.segments[-1][1]
        self.t = 0.0
        self.x, self.y = self.segments[0][3], self.base_y
        self.tilt = 0.0
        self.wave_t = 0.0
        self.sparkles = []      # [x, y, yaş, boyut]
        # hediyeler geziş boyunca dağıtılır (zaman olarak)
        self.drop_ts = sorted(rng.uniform(0.15, 0.85, drops) * self.duration)
        self.extra_drops = 0    # tıklanınca bırakılacak kutu
        self.screen = (x0, x0 + width)
        self.done = False
        self.last_box = None

    def _plan(self, x0, width, turns):
        """Zaman çizelgesi: [(t0, t1, tür, başlangıç x, bitiş x, yön)]; dönüşler yerinde U çizer."""
        margin = BOX[2] + 40
        d = self.dir
        start = x0 - margin if d > 0 else x0 + width + margin
        far, near = x0 + width * 0.86, x0 + width * 0.14

        def build(turns, speed):
            segs, t, x, dd = [], 0.0, start, d
            for k in range(turns):
                # ilk dönüş ekranın öbür yakasında, ikincisi geri dönüşte biraz daha içeride
                target = (far if dd > 0 else near) if k == 0 else \
                    (x0 + width * (0.72 if dd > 0 else 0.28))
                dt = abs(target - x) / speed
                segs.append((t, t + dt, "line", x, target, dd))
                t += dt
                segs.append((t, t + TURN_TIME, "turn", target, target, dd))
                t += TURN_TIME
                x, dd = target, -dd
            end = x0 + width + margin if dd > 0 else x0 - margin
            segs.append((t, t + abs(end - x) / speed, "line", x, end, dd))
            return segs
        segs = build(turns, self.speed)
        # geziş 20–30 sn sürsün: kısaysa ikinci dönüş eklenir, gerekirse hız (≥120) ayarlanır
        if segs[-1][1] < 20 and turns < 2:
            turns = 2
            segs = build(turns, self.speed)
        elif segs[-1][1] > 30 and turns > 1:
            turns = 1                   # geniş ekranda tek dönüş yeter
            segs = build(turns, self.speed)
        total = segs[-1][1]
        turn_t = turns * TURN_TIME
        if total < 20 or total > 30:
            goal = 20.0 if total < 20 else 30.0
            dist = (total - turn_t) * self.speed
            self.speed = max(120.0, min(180.0, dist / max(1.0, goal - turn_t)))
            segs = build(turns, self.speed)
        return segs

    def _pos(self, t):
        """(x, dalgasız y kayması, yön, yatay ölçek, yatay hız)."""
        for t0, t1, kind, xa, xb, d in self.segments:
            if t <= t1:
                u = (t - t0) / max(1e-6, t1 - t0)
                if kind == "line":
                    return xa + (xb - xa) * u, 0.0, d, 1.0, d * self.speed
                # U dönüşü: önce yavaşlar, kısa bir kavisle yükselir, ölçek inceltip yön değiştirir
                r = self.speed * TURN_TIME / math.pi
                x = xa + d * r * math.sin(math.pi * u)
                lift = -TURN_LIFT * math.sin(math.pi * u)
                c = math.cos(math.pi * u)
                return x, lift, d if u < 0.5 else -d, max(0.12, abs(c)), d * self.speed * c
        t0, t1, kind, xa, xb, d = self.segments[-1]
        return xb, 0.0, d, 1.0, d * self.speed

    def update(self, dt, drop_cb):
        self.t += dt
        y_prev = self.y
        x, lift, d, sx, vx = self._pos(min(self.t, self.duration))
        self.x, self.dir, self.sx = x, d, sx
        self.y = self.base_y + lift + self.amp * math.sin(self.t * 2 * math.pi / self.period)
        vy = (self.y - y_prev) / max(dt, 1e-3)
        # yükseliş/alçalışa göre hafif burun eğimi
        self.tilt = max(-0.15, min(0.15, 0.6 * vy / max(abs(vx), 60.0))) * self.dir
        if self.wave_t > 0:
            self.wave_t = max(0.0, self.wave_t - dt)
        # parıltı izi: kızağın arkasından
        for s in self.sparkles:
            s[2] += dt
            s[1] += 8 * dt
        self.sparkles = [s for s in self.sparkles if s[2] < SPARKLE_LIFE]
        alive = self.t < self.duration
        if alive and self.rng.random() < 0.9:
            back = self.x - self.dir * 27 * self.sx
            self.sparkles.append([back + self.rng.normal(0, 3), self.y - 8 + self.rng.normal(0, 3),
                                  0.0, float(self.rng.uniform(1.5, 3.0))])
        # hediye: çuvalın altından düşer (yalnız kızak ekrandayken)
        sack_x = self.x - self.dir * 11 * self.sx
        on_screen = self.screen[0] + 20 < sack_x < self.screen[1] - 20
        while self.drop_ts and self.t >= self.drop_ts[0]:
            if not on_screen:
                break
            self.drop_ts.pop(0)
            drop_cb(sack_x, self.y - 20, self.dir * 50.0)
        while self.extra_drops > 0 and alive:
            self.extra_drops -= 1
            drop_cb(sack_x, self.y - 20, self.dir * 50.0)
        if not alive and not self.sparkles:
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
        if self.sx < 1.0:               # dönüşte iki yön de kapsanır
            l, r = -r, r
        elif self.dir < 0:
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

    def burst(self, x, y, n=30):
        """Küçük kutuya göre konfeti: ~30 parça, 40–60 px yayılır."""
        rng = self.rng
        ang = rng.uniform(-math.pi * 0.97, -math.pi * 0.03, n)
        sp = rng.uniform(70, 150, n)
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
            c[3] += 150 * dt                        # yerçekimi
            drag = 1 - min(1.0, 2.6 * dt)           # hava sürtünmesi
            c[2] *= drag
            c[3] = np.minimum(c[3] * drag, 55)
            c[0] += c[2] * dt
            c[1] += c[3] * dt + np.sin(c[4]) * 20 * dt
            c[4] += c[5] * dt
            c[7] += dt
            keep = c[7] < CONFETTI_LIFE
            self.confetti = c[:, keep] if keep.any() else None
            if self.confetti is not None:
                c = self.confetti
                self.boxes.append((int(c[0].min() - 4), int(c[1].min() - 4),
                                   int(c[0].max() - c[0].min() + 8), int(c[1].max() - c[1].min() + 8)))
        for t in self.texts:
            t[3] += dt
            t[2] -= 10 * dt
        self.texts = [t for t in self.texts if t[3] < TEXT_LIFE]
        for msg, x, y, _age in self.texts:
            self.boxes.append((int(x - 90), int(y - 20), 180, 28))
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
                cr.rectangle(-1.3, -0.8, 2.6, 1.6)
                cr.set_source_rgba(*CONFETTI_COLORS[int(col)], a)
                cr.fill()
                cr.restore()
        for msg, x, y, age in self.texts:
            a = max(0.0, min(1.0, age / 0.2, (TEXT_LIFE - age) / 0.6))
            cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            cr.set_font_size(15)
            ext = cr.text_extents(msg)
            tx, ty = x - ext.width / 2 - ext.x_bearing, y
            cr.move_to(tx + 1, ty + 1)                  # ince koyu gölge
            cr.set_source_rgba(0.12, 0.04, 0.06, 0.7 * a)
            cr.show_text(msg)
            cr.move_to(tx, ty)
            cr.set_source_rgba(1.0, 0.97, 0.88, a)
            cr.show_text(msg)



# ----------------------------------------------------------------------
# Çizim: gölgeli vektör (D1). Kareler bir kez ImageSurface'a çizilir, sonra yalnız kopyalanır.
# ----------------------------------------------------------------------
COAT_RED = (0.78, 0.10, 0.12)
SKIN_T = (0.96, 0.76, 0.64)
BELT = (0.12, 0.08, 0.07)
GOLD_T = (0.93, 0.74, 0.28)
LACQ = (0.66, 0.07, 0.11)
RUNNER = (0.86, 0.68, 0.30)
SACK = (0.62, 0.45, 0.27)
DEER_C = (0.52, 0.34, 0.20)
DEER_D = (0.32, 0.20, 0.12)
DEER_L = (0.86, 0.77, 0.63)
FUR_C = (0.97, 0.95, 0.92)
HOOF = (0.14, 0.10, 0.08)
ANTLER = (0.78, 0.68, 0.52)
STRAP = (0.70, 0.10, 0.12)
LEATHER = (0.25, 0.15, 0.09)
MITT = (0.13, 0.30, 0.18)
GIFT_KINDS = (((0.78, 0.12, 0.16), GOLD_T, "stripe"), ((0.15, 0.45, 0.30), (0.96, 0.94, 0.90), "dots"))

# Sprite yüzeyinde yerel orijin payı ve boyutu; kızağın alt ortası yerel (24, 37)
SPR_OX, SPR_OY, SPR_W, SPR_H = 4, 8, 132, 52
ANCHOR = (24 + SPR_OX, 37 + SPR_OY)
DEERS = ((68, 19), (102, 16))
DEER_SCALE = 0.85
# Geyik bacakları: iki ana poz (açık uçuş, toplu adım); kareler arası ara geçiş
LEG_POSES = ({"fn": (62, 25), "ff": (48, 12), "hn": (-60, -28), "hf": (-46, -16)},
             {"fn": (25, -70), "ff": (12, -55), "hn": (35, -25), "hf": (22, -12)})
GIFT_OX, GIFT_OY, GIFT_W, GIFT_H = 3, 17, 22, 21


def _mul(c, k):
    return tuple(min(1.0, x * k) for x in c)


class _Paint:
    """Üstten ışıklı gradyan dolgu + ince koyu kontur."""

    def __init__(self, cr):
        self.cr = cr

    def fill(self, path, c, outline=True):
        cr = self.cr
        path()
        _x0, y0, _x1, y1 = cr.fill_extents()
        g = cairo.LinearGradient(0, y0, 0, y1)
        g.add_color_stop_rgb(0, *_mul(c, 1.28))
        g.add_color_stop_rgb(0.45, *c)
        g.add_color_stop_rgb(1, *_mul(c, 0.68))
        cr.set_source(g)
        if outline:
            cr.fill_preserve()
            cr.set_source_rgba(*_mul(c, 0.35), 0.9)
            cr.set_line_width(0.45)
            cr.stroke()
        else:
            cr.fill()

    def line(self, pts, c, w, outline=True):
        cr = self.cr
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)

        def path():
            cr.move_to(*pts[0])
            for p in pts[1:]:
                cr.line_to(*p)
        if outline:
            path()
            cr.set_source_rgba(*_mul(c, 0.35), 0.9)
            cr.set_line_width(w + 0.7)
            cr.stroke()
        path()
        cr.set_source_rgb(*c)
        cr.set_line_width(w)
        cr.stroke()

    def ellipse(self, x, y, rx, ry, rot=0.0):
        cr = self.cr
        return lambda: (cr.save(), cr.translate(x, y), cr.rotate(rot), cr.scale(rx, ry),
                        cr.arc(0, 0, 1, 0, 2 * math.pi), cr.restore())


def _leg(P, hip, a1, a2, c):
    x, y = hip
    jx, jy = x + 6.2 * math.sin(math.radians(a1)), y + 6.2 * math.cos(math.radians(a1))
    fx, fy = jx + 6.6 * math.sin(math.radians(a2)), jy + 6.6 * math.cos(math.radians(a2))
    P.line([(x, y), (jx, jy)], c, 2.3)                 # üst bacak
    P.line([(jx, jy), (fx, fy)], c, 1.15)              # ince alt bacak
    P.line([(fx, fy), (fx + 0.7 * math.sin(math.radians(a2 + 30)), fy + 0.9)], HOOF, 1.3, outline=False)


def _reindeer(P, legs):
    """Sağa bakan geyik; yerel sırt ortası (0,0). legs: bacak açıları."""
    cr = P.cr
    _leg(P, (5.5, 0.5), *legs["ff"], DEER_D)
    _leg(P, (-9.5, -0.5), *legs["hf"], DEER_D)
    P.fill(P.ellipse(-12.6, -3, 1.2, 1.9, -0.5), FUR_C, outline=False)     # kuyruk

    def body():
        cr.move_to(-12, -1)
        cr.curve_to(-12, -5, -6, -6, 0, -5.5)
        cr.curve_to(5, -5.2, 9, -6, 11, -3)
        cr.curve_to(12.5, 0, 11, 3.5, 7, 4)
        cr.curve_to(2, 5, -5, 5, -9, 3.5)
        cr.curve_to(-12, 2.5, -13, 1, -12, -1)
        cr.close_path()
    P.fill(body, DEER_C)
    P.fill(lambda: (cr.move_to(-7, 3.2), cr.curve_to(-2, 4.6, 4, 4.4, 7.5, 3.4),
                    cr.curve_to(3, 2.6, -3, 2.6, -7, 3.2), cr.close_path()), DEER_L, outline=False)

    def neck():
        cr.move_to(6.5, -5)
        cr.curve_to(9, -8, 11.5, -11, 13.5, -13.5)
        cr.line_to(16.2, -11.2)
        cr.curve_to(14, -8, 12.5, -4, 11.2, -1)
        cr.close_path()
    P.fill(neck, DEER_C)
    P.fill(lambda: (cr.move_to(11.5, -1.5), cr.curve_to(13.8, -5, 15.6, -8.5, 15.8, -10.8),
                    cr.curve_to(14.6, -8, 12.6, -4.5, 10.6, -2.2), cr.close_path()), DEER_L, outline=False)

    def head():
        cr.move_to(13, -15)
        cr.curve_to(16, -16.5, 19, -14, 21, -12.3)
        cr.curve_to(21.6, -11, 19.5, -10, 17.5, -10.4)
        cr.curve_to(15.5, -10.8, 12.5, -12, 13, -15)
        cr.close_path()
    P.fill(head, DEER_C)
    P.fill(lambda: (cr.move_to(13.6, -14.6), cr.line_to(10.4, -16.6), cr.line_to(12.6, -13.2),
                    cr.close_path()), DEER_D, outline=False)                # kulak
    cr.arc(16.2, -13.6, 0.55, 0, 2 * math.pi)                               # göz
    cr.set_source_rgb(0.06, 0.04, 0.03)
    cr.fill()
    cr.arc(20.9, -11.9, 0.6, 0, 2 * math.pi)                                # koyu burun
    cr.set_source_rgb(0.12, 0.08, 0.06)
    cr.fill()
    for dx, k in ((1.3, 0.8), (0, 1.0)):                                    # dallı boynuzlar
        ac = _mul(ANTLER, k)
        P.line([(14.2 + dx, -15.3), (13.2 + dx, -18), (10.8 + dx, -20.5), (8.2 + dx, -22.6)], ac, 0.85)
        P.line([(13.4 + dx, -17.4), (15.6 + dx, -20.6)], ac, 0.7)
        P.line([(11.2 + dx, -20.1), (12 + dx, -23.6)], ac, 0.7)
        P.line([(14.2 + dx, -15.8), (16.6 + dx, -17.2)], ac, 0.6)
    _leg(P, (7, 1), *legs["fn"], DEER_C)
    _leg(P, (-8, 0), *legs["hn"], DEER_C)
    # koşum: göğüs ve bel kayışı, altın çan
    P.line([(6.6, -5.2), (8.6, -1), (9.4, 3.4)], STRAP, 1.2)
    P.line([(-2, -5.5), (-2.2, 4.6)], STRAP, 1.0)
    P.fill(lambda: cr.arc(10.4, 3.9, 1.05, 0, 2 * math.pi), GOLD_T)


def _sleigh(P, wave):
    """Kıvrık metal ayaklı lake kızak, dolu çuval, Noel Baba. Dizgin tutan elin yerini döner."""
    cr = P.cr
    for x in (8, 21, 34):
        P.line([(x, 31), (x, 37)], RUNNER, 0.9)
    P.line([(1, 37), (40, 37)], RUNNER, 1.3)
    cr.move_to(40, 37)
    cr.curve_to(46, 37, 48.5, 33, 46.5, 29.3)
    cr.curve_to(45.2, 27.2, 42.2, 27.8, 42.8, 30)
    cr.set_source_rgb(*_mul(RUNNER, 0.35))
    cr.set_line_width(2.0)
    cr.stroke_preserve()
    cr.set_source_rgb(*RUNNER)
    cr.set_line_width(1.3)
    cr.stroke()
    # dolu hediye çuvalı
    P.fill(lambda: (cr.move_to(6.5, 21.5), cr.curve_to(4, 12, 9.5, 6.5, 14, 7.3),
                    cr.curve_to(19, 6.6, 21.5, 13, 19.5, 21.5), cr.close_path()), SACK)
    for (x, y, w, h, c) in ((8.6, 4.2, 3.6, 3.6, (0.22, 0.55, 0.85)), (12.4, 3.0, 3.4, 4.6, (0.25, 0.62, 0.32)),
                            (15.8, 4.6, 3.2, 3.2, GOLD_T)):
        P.fill(lambda x=x, y=y, w=w, h=h: cr.rectangle(x, y, w, h), c)
        P.line([(x + w / 2, y + 0.2), (x + w / 2, y + h - 0.2)], FUR_C, 0.5, outline=False)
    P.line([(11.3, 8.2), (16.6, 8.0)], _mul(SACK, 0.6), 0.8, outline=False)
    # Noel Baba: ceket, kemer, kürk yaka
    P.fill(lambda: (cr.move_to(21, 22), cr.curve_to(21, 13, 25, 10, 28.5, 10),
                    cr.curve_to(32, 10, 34, 14, 34, 22), cr.close_path()), COAT_RED)
    P.fill(lambda: cr.rectangle(21.4, 16, 12.4, 1.7), BELT, outline=False)
    P.fill(lambda: cr.rectangle(27, 15.6, 2.2, 2.4), GOLD_T)
    P.fill(lambda: cr.rectangle(27.6, 10.5, 1.2, 5.2), FUR_C, outline=False)
    P.fill(P.ellipse(28.4, 10.6, 4.2, 1.6), FUR_C)
    hand = (37.4, 14.4)
    P.line([(31.5, 12.2), hand], COAT_RED, 2.5)
    P.fill(lambda: cr.arc(hand[0], hand[1], 1.15, 0, 2 * math.pi), MITT)
    if wave is not None:
        # öbür el havada sallanır
        ang = math.radians(-150 + 25 * math.sin(wave * 2 * math.pi))
        wx, wy = 24.5 + 7.5 * math.cos(ang), 12 + 7.5 * math.sin(ang)
        P.line([(24.5, 12), (wx, wy)], COAT_RED, 2.4)
        P.fill(lambda: cr.arc(wx, wy, 1.15, 0, 2 * math.pi), MITT)
    # yüz, beyaz sakal, şapka ve ponpon
    P.fill(lambda: cr.arc(28.7, 6.8, 2.5, 0, 2 * math.pi), SKIN_T)
    P.fill(lambda: (cr.move_to(26, 6.8), cr.curve_to(25.4, 12.4, 31.8, 12.6, 31.4, 6.8),
                    cr.curve_to(30.2, 8.6, 27.2, 8.6, 26, 6.8), cr.close_path()), FUR_C)
    cr.arc(29.8, 6.1, 0.45, 0, 2 * math.pi)
    cr.set_source_rgb(0.1, 0.07, 0.06)
    cr.fill()
    cr.arc(30.6, 7.3, 0.7, 0, 2 * math.pi)
    cr.set_source_rgba(0.95, 0.55, 0.5, 0.8)
    cr.fill()

    def hat():
        cr.move_to(25.8, 5.4)
        cr.curve_to(25.6, 2.0, 28.5, 0.8, 30.6, 2.2)
        cr.curve_to(31.4, 3.0, 31.6, 4.2, 31.6, 5.4)
        cr.close_path()
        cr.move_to(27, 2.2)
        cr.curve_to(25.2, 1.0, 23.6, 1.8, 23.2, 3.6)
        cr.line_to(24.4, 3.9)
        cr.curve_to(24.8, 3.0, 25.8, 2.7, 26.6, 3.2)
        cr.close_path()
    P.fill(hat, COAT_RED)
    P.fill(P.ellipse(28.7, 5.3, 3.2, 0.9), FUR_C)
    P.fill(lambda: cr.arc(23.3, 4.1, 1.15, 0, 2 * math.pi), FUR_C)
    # lake gövde (Noel Baba'nın önünde) + altın süs

    def body():
        cr.move_to(3, 14)
        cr.curve_to(1, 18, 2, 28, 8, 31)
        cr.line_to(36, 31)
        cr.curve_to(41, 31, 44, 27, 44, 23)
        cr.curve_to(44, 21, 46, 19.5, 47.5, 20.5)
        cr.curve_to(48, 18, 45, 17, 42.5, 19)
        cr.line_to(40, 21)
        cr.line_to(12, 21)
        cr.curve_to(9, 21, 8, 15, 5, 12.5)
        cr.curve_to(4, 12, 3, 13, 3, 14)
        cr.close_path()
    P.fill(body, LACQ)
    P.line([(4.5, 25.5), (15, 28), (30, 28), (42, 25)], GOLD_T, 0.7, outline=False)
    P.fill(lambda: cr.arc(4.4, 13.4, 1.2, 0, 2 * math.pi), GOLD_T)
    return hand


def _legs_at(f):
    """FRAMES karelik döngüde ara pozu verir (0 → 1 → 0)."""
    u = 0.5 - 0.5 * math.cos(f / FRAMES * 2 * math.pi)
    a, b = LEG_POSES
    return {k: (a[k][0] + (b[k][0] - a[k][0]) * u, a[k][1] + (b[k][1] - a[k][1]) * u) for k in a}


def _team(cr, f, wave):
    P = _Paint(cr)
    S = DEER_SCALE
    legs = _legs_at(f)
    prev = (44, 24)
    for cx, cy in DEERS:                     # çekme kayışları
        P.line([prev, (cx + 8.6 * S, cy - 1.0 * S)], LEATHER, 0.5, outline=False)
        prev = (cx - 11 * S, cy + 0.5 * S)
    hand = _sleigh(P, wave)
    for i, (cx, cy) in enumerate(DEERS):
        P.line([hand, (cx + 7 * S, cy - 4.5 * S)], LEATHER, 0.4, outline=False)    # dizgin
        cr.save()
        cr.translate(cx, cy + (0.6 if (f + i) % 2 else 0))
        cr.scale(S, S)
        _reindeer(P, _legs_at((f + i * FRAMES // 4) % FRAMES) if i else legs)
        cr.restore()


def _view(surf):
    surf.flush()
    return np.ndarray((surf.get_height(), surf.get_stride() // 4, 4), np.uint8,
                      surf.get_data())[:, :surf.get_width()]


def _blur(a, r):
    k = 2 * r + 1
    p = np.pad(a, r, mode="constant")
    c = p.cumsum(0)
    c = np.vstack([c[k - 1:k], c[k:] - c[:-k]]).cumsum(1)
    c = np.hstack([c[:, k - 1:k], c[:, k:] - c[:, :-k]])
    return c / (k * k)


def _drop_shadow(surf, dx=1, dy=2, strength=0.28):
    """Havada hafif gölge: bulanık alfa, aşağı-sağa kaydırılmış, sprite'ın altına."""
    a = _view(surf)
    alpha = a[..., 3] / 255.0
    sh = np.zeros_like(alpha)
    sh[dy:, dx:] = _blur(alpha, 1)[:-dy, :-dx]
    add = 255 * strength * sh * (1 - alpha)
    a[..., 3] = np.clip(a[..., 3] + add, 0, 255).astype(np.uint8)
    surf.mark_dirty()


def _render(w, h, draw, flip=False):
    """Kareyi çizer; gerekirse aynalar, gölgeyi aynalamadan SONRA ekler (ışık hep sol üstten)."""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    cr = cairo.Context(surf)
    draw(cr)
    if flip:
        a = _view(surf)
        a[:] = a[:, ::-1].copy()
        surf.mark_dirty()
    _drop_shadow(surf)
    return surf


class SleighArt:
    """Kızak kareleri (dörtnala × el sallama) bir kez çizilir ve önbellekte tutulur."""

    def __init__(self):
        self.frames = None
        self.spark = None

    def ensure(self, target=None):
        if self.frames is not None:
            return
        self.frames = {}
        for wave in (False, True):
            for f in range(FRAMES):
                def draw(cr, f=f, wave=wave):
                    cr.translate(SPR_OX, SPR_OY)
                    _team(cr, f, (f / FRAMES * 2) % 1.0 if wave else None)
                for d in (1, -1):       # iki yön ayrı hazır kare (gölge her ikisinde sağ-aşağı)
                    self.frames[(d, wave, f)] = _render(SPR_W, SPR_H, draw, flip=d < 0)
        s = 8
        self.spark = cairo.ImageSurface(cairo.FORMAT_ARGB32, s, s)
        cr = cairo.Context(self.spark)
        g = cairo.RadialGradient(s / 2, s / 2, 0, s / 2, s / 2, s / 2)
        g.add_color_stop_rgba(0, 1, 1, 0.9, 1)
        g.add_color_stop_rgba(0.35, 1, 0.9, 0.55, 0.8)
        g.add_color_stop_rgba(1, 1, 0.85, 0.4, 0)
        cr.set_source(g)
        cr.paint()

    def draw(self, cr, sl):
        for x, y, age, size in sl.sparkles:
            a = max(0.0, 1.0 - age / SPARKLE_LIFE)
            sc = size / 4.0
            cr.save()
            cr.translate(x, y)
            cr.scale(sc, sc)
            cr.set_source_surface(self.spark, -4, -4)
            cr.paint_with_alpha(a)
            cr.restore()
        if sl.t >= sl.duration:
            return
        surf = self.frames[(sl.dir, sl.wave_t > 0, sl.frame())]
        ax = ANCHOR[0] if sl.dir > 0 else SPR_W - ANCHOR[0]
        cr.save()
        cr.translate(sl.x, sl.y)
        cr.rotate(sl.tilt)
        if sl.sx < 1.0:
            cr.scale(sl.sx, 1)          # dönüşte kısa inceltme, sonra öbür yönün karesi
        cr.set_source_surface(surf, -ax, -ANCHOR[1])
        cr.paint()
        cr.restore()


# ----------------------------------------------------------------------
# Hediye kutusu: desenli ön yüz, koyu yan yüz, açık kapak, kurdele ve fiyonk
# ----------------------------------------------------------------------
_GIFT_CACHE = {}


def _gift_body(P, paper, ribbon, kind):
    cr = P.cr
    W, H, D = 12.0, 10.0, 3.0
    P.fill(lambda: (cr.move_to(W, 0), cr.line_to(W + D, -2), cr.line_to(W + D, -H - 2),
                    cr.line_to(W, -H), cr.close_path()), _mul(paper, 0.7))
    P.fill(lambda: cr.rectangle(0, -H, W, H), paper)
    cr.save()
    cr.rectangle(0, -H, W, H)
    cr.clip()
    cr.set_source_rgba(*FUR_C, 0.55)
    if kind == "stripe":
        cr.set_line_width(0.9)
        for i in range(-12, 16, 3):
            cr.move_to(i, 0)
            cr.line_to(i + H, -H)
        cr.stroke()
    else:
        for yy in range(1, 10, 3):
            for xx in range(1 + (yy // 3) % 2, 13, 3):
                cr.arc(xx, -yy - 0.5, 0.55, 0, 2 * math.pi)
                cr.fill()
    cr.restore()
    P.fill(lambda: cr.rectangle(W / 2 - 1, -H, 2, H), ribbon, outline=False)
    P.fill(lambda: (cr.move_to(W, -H / 2 - 1), cr.line_to(W + D, -H / 2 - 3), cr.line_to(W + D, -H / 2 - 1),
                    cr.line_to(W, -H / 2 + 1), cr.close_path()), _mul(ribbon, 0.75), outline=False)


def _gift_lid(P, paper, ribbon):
    cr = P.cr
    W, H, D = 12.0, 10.0, 3.0
    P.fill(lambda: (cr.move_to(-0.6, -H), cr.line_to(W + 0.6, -H), cr.line_to(W + D + 0.6, -H - 2),
                    cr.line_to(D - 0.6, -H - 2), cr.close_path()), _mul(paper, 1.2))
    P.fill(lambda: (cr.move_to(W / 2 - 1, -H), cr.line_to(W / 2 + 1, -H),
                    cr.line_to(W / 2 + 1 + D * 0.5, -H - 2), cr.line_to(W / 2 - 1 + D * 0.5, -H - 2),
                    cr.close_path()), ribbon, outline=False)
    bx, by = W / 2 + 0.8, -H - 1.6
    for s in (-1, 1):
        P.fill(P.ellipse(bx + s * 2.0, by - 1.0, 2.1, 1.3, s * 0.45), ribbon)
        P.line([(bx, by), (bx + s * 1.6, by + 1.8)], _mul(ribbon, 0.85), 0.7, outline=False)
    P.fill(lambda: cr.arc(bx, by - 0.4, 0.9, 0, 2 * math.pi), _mul(ribbon, 0.8))


def _gift_sprites(k):
    """(gövde, kapak) yüzeyleri; kutunun alt ortası yüzeyde (GIFT_OX+7.5, GIFT_OY)."""
    if k not in _GIFT_CACHE:
        paper, ribbon, kind = GIFT_KINDS[k]

        def body(cr):
            cr.translate(GIFT_OX, GIFT_OY)
            _gift_body(_Paint(cr), paper, ribbon, kind)

        def lid(cr):
            cr.translate(GIFT_OX, GIFT_OY)
            _gift_lid(_Paint(cr), paper, ribbon)
        _GIFT_CACHE[k] = (_render(GIFT_W, GIFT_H, body), _render(GIFT_W, GIFT_H, lid))
    return _GIFT_CACHE[k]


def draw_gift(cr, body, resting):
    """Kutu; açılırken kapak fırlayıp döner, batarken kara gömülür."""
    surf_body, surf_lid = _gift_sprites(body.id % len(GIFT_KINDS))
    ax, ay = GIFT_OX + 7.5, GIFT_OY
    x, y = body.x, body.y
    alpha, sink = 1.0, 0.0
    if body.sink_t > 0:
        p = min(1.0, body.sink_t / 1.6)
        sink = p * 18
        alpha = 1.0 - p * 0.6
    p_open = min(1.0, body.open_t / 0.7) if body.open_t > 0 else 0.0
    cr.save()
    if sink:
        cr.rectangle(x - 20, y - 60, 40, 60)     # kar yüzeyinin altı görünmez
        cr.clip()
    cr.set_source_surface(surf_body, x - ax, y + sink - ay)
    cr.paint_with_alpha(alpha * (1.0 - p_open))
    cr.save()
    cr.translate(x + p_open * 6, y + sink - p_open * 22)
    cr.rotate(p_open * 1.2)
    cr.set_source_surface(surf_lid, -ax, -ay)
    cr.paint_with_alpha(alpha * (1.0 - max(0.0, p_open - 0.5) * 2))
    cr.restore()
    cr.restore()
