"""Noel cücesi: açılmayan fazla (ya da çok bekleyen) hediyeyi gelip götürür.

Cüce kutunun durduğu yüzeyde yürür: zemindeyse en yakın ekran kenarından, pencere
üstündeyse pencerenin yakın köşesinden küçük bir zıplamayla gelir. Kutuyu başının üstüne
kaldırır, geldiği yöne yürüyüp çıkar. Tıklanırsa kutuyu bırakıp kaçar. Kareler (iki yön ×
yürüyüş × taşıma) bir kez çizilip önbellekte tutulur; gölge her iki yönde sağ-aşağıdır.
"""
import math

from .santa import _Paint, _render, draw_gift

FRAMES = 4
STEP_HZ = 2.2           # saniyedeki adım döngüsü
WALK = 42.0             # yürüme hızı (px/s)
CARRY = 36.0            # kutuyla yürüme hızı (px/s)
FLEE = 120.0            # kaçış hızı (px/s)
LIFT_TIME = 0.5         # kutuyu kaldırma süresi (s)
HOP_TIME = 0.45         # pencere köşesinden zıplama süresi (s)
FADE_TIME = 0.4         # vazgeçip kaybolma süresi (s)
SCALE = 0.85            # çizim ölçeği: boy ~25 px

GREEN = (0.16, 0.55, 0.28)
GREEN_D = (0.10, 0.38, 0.18)
SKIN = (0.97, 0.79, 0.66)
WHITE = (0.97, 0.96, 0.93)
RED = (0.82, 0.12, 0.15)
BROWN = (0.40, 0.25, 0.14)
GOLD = (0.93, 0.74, 0.28)

# sprite yüzeyi: ayak ortası yüzeyde (ANCHOR)
SPR_W, SPR_H = 32, 40
ANCHOR = (15, 35)


def _stocking(P, hip, ang):
    """Kırmızı-beyaz çizgili çorap ve sivri yeşil ayakkabı."""
    cr = P.cr
    x0, y0 = hip
    a = math.radians(ang)
    x1, y1 = x0 + 7 * math.sin(a), y0 + 7 * math.cos(a)
    P.line([(x0, y0), (x1, y1)], WHITE, 1.9)
    for k in (0.2, 0.55, 0.9):                       # kırmızı çizgiler
        xa, ya = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k
        P.line([(xa - 0.1, ya - 0.5), (xa + 0.1, ya + 0.5)], RED, 2.0, outline=False)
    P.fill(lambda: (cr.move_to(x1 - 1.4, y1 - 0.6), cr.line_to(x1 + 2.6, y1 + 0.2),
                    cr.curve_to(x1 + 3.6, y1 - 0.4, x1 + 3.4, y1 - 1.6, x1 + 2.8, y1 - 1.2),
                    cr.line_to(x1 + 1.2, y1 + 1.1), cr.line_to(x1 - 1.4, y1 + 1.1), cr.close_path()), GREEN_D)


def _arm(P, shoulder, hand):
    P.line([shoulder, hand], GREEN, 1.6)
    P.fill(lambda: P.cr.arc(hand[0], hand[1], 0.9, 0, 2 * math.pi), SKIN)


def _elf(cr, f, carrying):
    """Sağa bakan cüce; ayak ortası (0,0). f: adım karesi, carrying: kollar havada."""
    P = _Paint(cr)
    ph = f / FRAMES * 2 * math.pi
    swing = 24 * math.sin(ph)
    bob = -0.6 * abs(math.sin(ph))
    cr.translate(0, bob)
    # uzak bacak, uzak kol
    _stocking(P, (-0.8, -8), -swing)
    if not carrying:
        _arm(P, (-1.5, -14.5), (-1.5 - 2.5 * math.sin(ph), -9.5))
    else:
        _arm(P, (-1.5, -14.5), (-2.2, -26.5))
    _stocking(P, (0.8, -8), swing)
    # yeşil tunik, beyaz etek kenarı, kemer
    P.fill(lambda: (cr.move_to(-3.2, -16), cr.line_to(3.2, -16), cr.line_to(5, -7.5),
                    cr.line_to(-5, -7.5), cr.close_path()), GREEN)
    P.fill(lambda: (cr.move_to(-5.2, -8.6), cr.line_to(5.2, -8.6), cr.line_to(5.2, -7.2),
                    cr.line_to(-5.2, -7.2), cr.close_path()), WHITE, outline=False)
    P.fill(lambda: cr.rectangle(-4.0, -11.6, 8.0, 1.4), BROWN, outline=False)
    P.fill(lambda: cr.rectangle(-0.8, -11.9, 1.6, 2.0), GOLD, outline=False)
    P.fill(P.ellipse(0, -16, 3.6, 1.1), WHITE)        # yaka
    # baş: yüz, sivri kulak, göz, yanak
    P.fill(lambda: (cr.move_to(-2.6, -20.2), cr.line_to(-6.0, -23.2), cr.line_to(-2.0, -18.6),
                    cr.close_path()), SKIN)
    P.fill(lambda: cr.arc(0.4, -19.6, 3.3, 0, 2 * math.pi), SKIN)
    cr.arc(2.0, -20.1, 0.45, 0, 2 * math.pi)
    cr.set_source_rgb(0.08, 0.06, 0.05)
    cr.fill()
    cr.arc(2.4, -18.6, 0.75, 0, 2 * math.pi)
    cr.set_source_rgba(0.95, 0.5, 0.5, 0.7)
    cr.fill()
    # sivri külah ve ponpon (geriye kıvrık)
    P.fill(lambda: (cr.move_to(-3.4, -21.4), cr.curve_to(-2.6, -26, -2.0, -28.5, -5.2, -30.2),
                    cr.curve_to(-3.0, -27.4, 1.6, -25.6, 3.8, -21.4), cr.close_path()), GREEN)
    P.fill(P.ellipse(0.2, -21.6, 3.9, 0.9), WHITE)
    P.fill(lambda: cr.arc(-5.4, -30.2, 1.1, 0, 2 * math.pi), WHITE)
    # yakın kol
    if not carrying:
        _arm(P, (1.5, -14.5), (1.5 + 2.5 * math.sin(ph), -9.5))
    else:
        _arm(P, (1.5, -14.5), (2.4, -26.5))


_CACHE = {}


def sprite(d, f, carrying):
    key = (d, f, carrying)
    if key not in _CACHE:
        def draw(cr):
            cr.translate(*ANCHOR)
            cr.scale(SCALE, SCALE)
            _elf(cr, f, carrying)
        _CACHE[key] = _render(SPR_W, SPR_H, draw, flip=d < 0)
    return _CACHE[key]


class Elf:
    """Bir kutuyu almaya gelen cüce (durum makinesi)."""

    def __init__(self, bodies, gift, key, pile):
        self.bodies = bodies
        self.gift = gift            # hedef kutu (taşınırken listeden çıkar)
        self.key = key              # yürüdüğü yüzey: "floor" ya da pencere kimliği
        self.carry = None           # taşınan kutu
        self.on_floor = pile.is_floor
        # en yakın kenar ya da köşe: gelinen ve gidilecek taraf
        left, right = pile.x, pile.x + pile.width
        self.side = -1 if gift.x - left <= right - gift.x else 1
        edge = left if self.side < 0 else right
        self.exit_x = edge + self.side * (20 if self.on_floor else 2)
        self.dir = -self.side       # kutuya doğru bakar
        self.x = self.exit_x if self.on_floor else edge + self.side * 9
        self.y = pile.y
        self.lift = 0.0             # zıplama yüksekliği (px, yukarı pozitif)
        self._hop_t = None          # küreyiciden kaçış zıplaması
        self.state = "walk" if self.on_floor else "hop_in"
        self.t = 0.0                # durum içi süre
        self.walk_t = 0.0
        self.alpha = 1.0
        self.done = False
        self.last_box = None

    # --------------------------------------------------------------
    def pile(self):
        return self.bodies.pile_for(self.key)

    def frame(self):
        return int(self.walk_t * STEP_HZ * FRAMES) % FRAMES

    def bbox(self, pad=4):
        x = int(self.x - ANCHOR[0] - pad)
        top = self.y - self.lift - ANCHOR[1] - (22 if self.carry is not None else 0)
        return (x, int(top - pad), SPR_W + 2 * pad, int(self.y - self.lift - top + (SPR_H - ANCHOR[1]) + 2 * pad))

    def contains(self, px, py):
        x, y, w, h = self.bbox(pad=2)
        return self.state not in ("fade", "flee") and x <= px < x + w and y <= py < y + h

    def hop(self):
        """Küreyici yaklaşınca kısa zıplar (yolu kesilmez)."""
        if self.state in ("walk", "leave", "lift") and self._hop_t is None:
            self._hop_t = 0.0

    # --------------------------------------------------------------
    def _release_gift(self, requeue=False):
        """Kutuyu yerinde bırakır. requeue: kutu sonra yeniden alınır; değilse sayacı sıfırlanır."""
        g = self.carry or self.gift
        if g is None:
            return
        if requeue:
            self.bodies.elf_queue.append(g)     # claimed kalır
        else:
            g.claimed = False
            g.age = 0.0
        if self.carry is not None:
            self.carry = None
            self.bodies.drop_carried(g, self.x, self.y - self.lift - 26)
        self.gift = None

    def flee(self):
        """Tıklandı: kutuyu bırakıp en yakın kenardan kaçar."""
        if self.state in ("fade", "flee", "hop_out"):
            return
        self._release_gift()
        self.state, self.t = "flee", 0.0
        self.dir = self.side

    def abort(self):
        """Yüzey kayboldu ya da kutu gitti: bırakır ve silinerek çıkar."""
        self._release_gift(requeue=True)
        self.state, self.t = "fade", 0.0

    def update(self, dt):
        self.t += dt
        pile = self.pile()
        if self.state != "fade" and (pile is None or not pile.shown):
            self.abort()
        if pile is not None:
            self.y = pile.y
        hop_t = self._hop_t
        if hop_t is not None and self.state not in ("hop_in", "hop_out"):
            hop_t += dt
            self.lift = 9.0 * math.sin(math.pi * min(1.0, hop_t / 0.4))
            self._hop_t = hop_t if hop_t < 0.4 else None
            if self._hop_t is None:
                self.lift = 0.0
        st = self.state
        if st == "hop_in":
            # pencerenin yanından köşesine küçük bir zıplama
            u = min(1.0, self.t / HOP_TIME)
            edge = pile.x if self.side < 0 else pile.x + pile.width
            self.x = edge + self.side * (9 - 13 * u)
            self.lift = -14 * (1 - u) + 10 * math.sin(math.pi * u)
            if u >= 1.0:
                self.lift = 0.0
                self.state, self.t = "walk", 0.0
        elif st == "walk":
            g = self.gift
            if g is None or not self.bodies.gift_ready(g, pile):
                # kutu açıldı, taşındı ya da düştü: eli boş döner
                self.gift = None
                if g is not None and g in self.bodies.items and not g.busy:
                    self.bodies.elf_queue.append(g)     # düştü ya da itildi: sonra yeniden
                elif g is not None:
                    g.claimed = False
                self.state, self.dir = "leave", self.side
            else:
                self.walk_t += dt
                dx = g.x - self.x
                if abs(dx) <= 3:
                    self.state, self.t = "lift", 0.0
                    self.carry, self.gift = g, None
                    self.bodies.take_gift(g)
                else:
                    self.dir = 1 if dx > 0 else -1
                    self.x += self.dir * min(abs(dx), WALK * dt)
        elif st == "lift":
            if self.t >= LIFT_TIME:
                self.state, self.dir = "leave", self.side
        elif st in ("leave", "flee"):
            self.walk_t += dt * (2.0 if st == "flee" else 1.0)
            speed = FLEE if st == "flee" else (CARRY if self.carry is not None else WALK)
            self.x += self.side * speed * dt
            if (self.x - self.exit_x) * self.side >= 0:
                if self.on_floor:
                    self.done = True
                else:
                    self.state, self.t = "hop_out", 0.0
        elif st == "hop_out":
            u = min(1.0, self.t / HOP_TIME)
            self.x = self.exit_x + self.side * 12 * u
            self.lift = 8 * math.sin(math.pi * u) - 18 * u * u
            self.alpha = 1.0 - u
            if u >= 1.0:
                self.done = True
        elif st == "fade":
            self.alpha = max(0.0, 1.0 - self.t / FADE_TIME)
            if self.alpha <= 0:
                self.done = True
        if self.done and self.carry is not None:
            self.bodies.gift_gone(self.carry)
            self.carry = None

    def draw(self, cr):
        carrying = self.carry is not None or self.state == "lift"
        surf = sprite(self.dir, self.frame() if self.state in ("walk", "leave", "flee") else 0, carrying)
        ax = ANCHOR[0] if self.dir > 0 else SPR_W - ANCHOR[0]
        y = self.y - self.lift
        if self.carry is not None:
            # kutu yerden başın üstüne kalkar
            u = min(1.0, self.t / LIFT_TIME) if self.state == "lift" else 1.0
            g = self.carry
            g.x, g.y = self.x + self.dir * 0.5, y - 26 * u
            cr.save()
            if self.alpha < 1.0:
                cr.push_group()
            draw_gift(cr, g, False)
            if self.alpha < 1.0:
                cr.pop_group_to_source()
                cr.paint_with_alpha(self.alpha)
            cr.restore()
        cr.set_source_surface(surf, self.x - ax, y - ANCHOR[1])
        cr.paint_with_alpha(self.alpha)
