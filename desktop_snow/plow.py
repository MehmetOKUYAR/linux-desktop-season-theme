"""Kar küreme aracı: bir yüzeyin bir ucundan girer, karı bıçağıyla iterek öbür uca gider.

Konum aracın ALT ORTA noktasıdır. Yüzeye (pencere üst kenarı ya da zemin) göre
offset ile bağlıdır; pencere taşınınca onunla gider, pencere kapanınca düşer.
"""
import numpy as np

from .bodies import FLOOR, REST

WIDTH = 70.0
HEIGHT = 40.0
BACK = 30.0             # alt orta noktadan araç arkasına
FRONT = 34.0            # alt orta noktadan bıçak ucuna
SPEED = 58.0            # px/s
LOAD_CAP = 1600.0       # bıçak önünde taşınabilen kar (px²)
CLICK_MOVE = 4.0        # tıklama sayılan en büyük kayma (px)
CLICK_TIME = 0.30       # tıklama sayılan en uzun basış (s)
WAIT_TIME = 1.6         # engel önünde bekleme (s)
FADE_TIME = 0.6


class Plow:
    def __init__(self, world, key, direction):
        self.w = world
        self.key = key
        self.dir = direction            # +1 sağa, -1 sola
        pile = self._pile()
        if direction > 0:
            self.offset = -FRONT - 4    # sol uçtan, ekran/kenar dışından girer
        else:
            self.offset = pile.width + FRONT + 4
        self.x = pile.x + self.offset
        self.y = float(pile.y)
        self.vy = 0.0
        self.mode = "drive"             # drive | wait | fall | fade
        self.grab = None                # tutulurken: basış bilgisi
        rng = world.rng
        self.vx = 0.0
        self.visit_t = 0.0              # ziyaret süresi
        self.visit_len = float(rng.uniform(40.0, 60.0))
        self.laps = 0                   # bu yüzeydeki uç sayısı
        self.max_laps = int(rng.integers(2, 4))
        self.exiting = False
        self.pause_t = 0.0              # ara sıra kısa mola
        self.slow_t = 0.0               # çarpışma sonrası yavaşlama
        self._trail = []
        self.wait_t = 0.0
        self.turned = False
        self.load = 0.0
        self.alpha = 0.0                # giriş/çıkışta yumuşak görünme
        self.fade_out = False
        self.t = 0.0                    # lamba ve palet animasyonu
        self.puffs = []                 # egzoz dumanı: [x, y, yaş, boyut]
        self.last_box = None
        self.done = False

    # ------------------------------------------------------------------
    def _pile(self):
        if self.key == FLOOR:
            return self.w.floor
        return self.w.window_piles.get(self.key)

    def bbox(self, pad=6):
        x0 = self.x - max(BACK, FRONT) - 22 - pad
        w = 2 * (max(BACK, FRONT) + 22 + pad)
        return (int(x0), int(self.y - HEIGHT - 26 - pad), int(w), int(HEIGHT + 26 + 2 * pad))

    def contains(self, px, py):
        """İmleç aracın üstünde mi (yön ne olursa olsun simetrik kutu)."""
        half = max(BACK, FRONT) + 2
        return self.x - half <= px <= self.x + half and self.y - HEIGHT - 4 <= py <= self.y + 2

    # --- fareyle tutma ----------------------------------------------------
    def press(self, px, py, t):
        self.grab = {"x": px, "y": py, "t": t, "dx": px - self.x, "dy": py - self.y}
        self._trail = [(self.t, px)]
        self.mode = "held"
        self.vy = 0.0

    def release(self, px, py, t):
        g = self.grab or {"x": px, "y": py, "t": t}
        self.grab = None
        moved = abs(px - g["x"]) + abs(py - g["y"])
        if moved < CLICK_MOVE and t - g["t"] < CLICK_TIME and self._pile() is not None:
            # tek tıklama: yön değiştirir
            pile = self._pile()
            self._unload_here(pile)
            self.dir = -self.dir
            self.mode = "drive"
            return
        # sürükleme yönünde devam eder
        pts = [p for p in self._trail if self.t - p[0] <= 0.25]
        if len(pts) >= 2 and abs(pts[-1][1] - pts[0][1]) > 3:
            self.dir = 1 if pts[-1][1] > pts[0][1] else -1
        self._dump(self.x, self.y)
        self.key = None
        self.mode = "fall"
        self.vx = 0.0
        # sürüklenip bırakılınca ziyaret yeniden başlar
        self.visit_t = 0.0
        self.exiting = False
        self.laps = 0

    def surface_pile(self):
        return self._pile() if self.mode not in ("fall", "held") else None

    def shown(self):
        if self.mode in ("fall", "held"):
            return True
        pile = self._pile()
        return pile is not None and pile.shown

    def wobble(self):
        """Tutulurken hafif sallanma açısı (radyan)."""
        return 0.07 * np.sin(self.t * 9.0) if self.mode == "held" else 0.0

    # ------------------------------------------------------------------
    def update(self, dt, pointer=None):
        self.t += dt
        self._update_puffs(dt)
        if self.fade_out:
            if self.mode == "leave":
                self.x += SPEED * self.dir * dt     # çıkarken sürmeye devam eder
            self.alpha = max(0.0, self.alpha - dt / FADE_TIME)
            if self.alpha <= 0:
                self.done = True
            return
        self.alpha = min(1.0, self.alpha + dt / FADE_TIME)

        if self.mode == "held":
            if pointer is not None:
                px, py = pointer
                self._trail.append((self.t, px))
                self._trail = self._trail[-10:]
                self.x, self.y = px - self.grab["dx"], py - self.grab["dy"]
            return
        self.visit_t += dt
        if self.visit_t >= self.visit_len and not self.exiting:
            self.exiting = True
            fl = self.w.floor
            if self.key == FLOOR and self.mode in ("drive", "pause", "wait"):
                # zeminde en yakın uca yönelir
                self.dir = -1 if (self.x - fl.x) < (fl.x + fl.width - self.x) else 1
        if self.mode == "fall":
            self._update_fall(dt)
            return

        pile = self._pile()
        if pile is None:
            # pencere kapandı: düşer, alttaki yüzeye iner ve sürmeye devam eder
            self._dump(self.x, self.y)
            self.key = None
            self.mode = "fall"
            self.vy = 0.0
            return
        if not pile.shown:
            # pencere küçültüldü ya da başka çalışma alanında kaldı: yük yığına
            # bırakılır, ziyaret biter (yoksa app.plow dolu kalır, araç bir daha gelmez)
            self._unload_here(pile)
            self.fade_out = True
            return
        self.x = pile.x + self.offset
        self.y = float(pile.y)

        if self.pause_t > 0:
            self.pause_t -= dt
            if self.pause_t <= 0:
                self.mode = "drive"
            return
        if self.mode == "drive" and not self.exiting and self.w.rng.random() < 0.07 * dt:
            # kısa mola: lamba hızlı yanıp söner
            self.mode = "pause"
            self.pause_t = float(self.w.rng.uniform(1.0, 2.2))
            return
        if self.mode == "wait":
            self.wait_t -= dt
            if self.wait_t <= 0:
                # kardan adamı itmez: yükü bırakıp geri döner
                self._unload_here(pile)
                self.dir = -self.dir
                self.turned = True
                self.mode = "drive"
            return

        if self._blocked(pile):
            self.mode = "wait"
            self.wait_t = WAIT_TIME
            return

        speed = SPEED
        if self.slow_t > 0:
            # çarpışmada kısa yavaşlama
            self.slow_t -= dt
            speed = SPEED * 0.25
        step = speed * dt * self.dir
        self.offset += step
        self.x = pile.x + self.offset
        self._push(pile, abs(step))
        self._maybe_puff()
        if self.w.season == "autumn":
            self._blow_leaves(dt)

        # öbür uca vardı: yük kenardan dökülür, araç çıkar
        front = self.offset + FRONT * self.dir
        if (self.dir > 0 and front >= pile.width + 2) or (self.dir < 0 and front <= -2):
            edge_x = pile.x + (pile.width + 2 if self.dir > 0 else -2)
            self._at_end(pile, edge_x)

    def _at_end(self, pile, edge_x):
        """Uca varınca: yükü dök; geri dön, alttaki yüzeye in ya da (süre bittiyse) çık."""
        self._dump(edge_x, pile.y - 2)
        if self.exiting and pile.is_floor:
            self.mode = "leave"
            self.fade_out = True
            return
        self.laps += 1
        lower = self._surface_below(edge_x + self.dir * (BACK + 6), pile.y)
        # en az bir gidiş-dönüş yapmadan yığın inceldi diye ayrılmaz
        thin = self.laps >= 2 and (not pile.visible.any() or float(pile.h[pile.visible].mean()) < 1.5)
        if lower is not None and (self.exiting or self.laps >= self.max_laps or thin):
            # kenardan küçük bir zıplamayla aşağıdaki yüzeye iner
            self.key = None
            self.mode = "fall"
            self.x = edge_x + self.dir * BACK * 0.6
            self.vx = self.dir * 70.0
            self.vy = -150.0
            self.laps = 0
            self.max_laps = int(self.w.rng.integers(2, 4))
            return
        if self.exiting and lower is None and not pile.is_floor:
            self.fade_out = True
            return
        self.dir = -self.dir    # geri dönüp bir tur daha

    def _surface_below(self, x, y):
        best = None
        for pile in self.w.shown_piles():
            if pile.y <= y + 5 or not (pile.x <= x < pile.x + pile.width):
                continue
            c = min(pile.n - 1, max(0, int((x - pile.x) / pile.col_w)))
            if pile.visible[c] and (best is None or pile.y < best.y):
                best = pile
        return best

    def _update_fall(self, dt):
        """Serbest düşüş; ilk değdiği görünür yüzeye iner."""
        prev = self.y
        self.vy = min(self.vy + 1500.0 * dt, 1800.0)
        self.y += self.vy * dt
        self.x += self.vx * dt
        floor = self.w.floor
        self.x = min(max(self.x, floor.x + BACK), floor.x + floor.width - BACK)
        best = None
        for pile in self.w.shown_piles():
            if not (pile.x <= self.x < pile.x + pile.width):
                continue
            c = min(pile.n - 1, max(0, int((self.x - pile.x) / pile.col_w)))
            if not pile.visible[c]:
                continue
            crossed = prev <= pile.y <= self.y + 0.5 or (pile.is_floor and self.y >= pile.y)
            if crossed and (best is None or pile.y < best.y):
                best = pile
        if best is None:
            return
        self.key = self.w.key_of(best)
        self.offset = self.x - best.x
        self.y = float(best.y)
        self.vx = self.vy = 0.0
        self.mode = "drive"

    def _blocked(self, pile):
        """Yolundaki top/kardan adam: yıkma açıksa parçalar, değilse önünde bekler.

        Kullanıcının tuttuğu gövde REST durumunda olmadığı için hiç hesaba katılmaz.
        """
        front = self.x + FRONT * self.dir
        bodies = self.w.bodies
        for b in bodies.items:
            if b.state != REST or bodies.surface_pile(b) is not pile:
                continue
            r = b.radii()[0]
            gap = (b.x - r - front) if self.dir > 0 else (front - (b.x + r))
            if b.kind == "gift":
                continue    # kutu itilmez/sürüklenmez: araç önünden geçer, kutu yerinde kalır
            if self.w.plow_smash:
                if -r <= gap <= 2:
                    if b.shake_t <= 0:
                        bodies.start_smash(bodies.root(b), self.dir)
                        self.slow_t = 0.45
                continue
            if -r <= gap <= 8 + self.load ** 0.5 * 0.6:
                return True
        return False

    def add_load(self, mass):
        self.load += float(mass)

    def _push(self, pile, dist):
        """Bıçağın önündeki kolonlardaki karı alıp yüke ekler."""
        front = self.x + FRONT * self.dir - pile.x
        c0 = int((front - (dist + 2) * (self.dir > 0)) / pile.col_w)
        c1 = int((front + (dist + 2) * (self.dir < 0)) / pile.col_w) + 1
        lo, hi = max(0, min(c0, c1)), min(pile.n, max(c0, c1) + 1)
        if lo < hi:
            seg = pile.h[lo:hi]
            keep = 0.6      # bıçak altında ince bir tabaka kalır
            take = np.maximum(seg - keep, 0) * pile.visible[lo:hi]
            if take.any():
                pile.h[lo:hi] -= take.astype(np.float32)
                pile.dirty = True
                self.load += float(take.sum()) * pile.col_w
        # yük fazlası yanlardan taşar: biraz kar önde yığına geri bırakılır
        if self.load > LOAD_CAP:
            extra = self.load - LOAD_CAP
            self.load = LOAD_CAP
            ahead = int((front + self.dir * (8 + self.load ** 0.5)) / pile.col_w)
            if 0 <= ahead < pile.n:
                pile.deposit(np.array([ahead]), np.array([extra]))

    def _blow_leaves(self, dt):
        """Sonbahar: üfleyici önündeki yapraklardan bazılarını ileri savurur."""
        rng = self.w.rng
        if self.load < 15 or rng.random() > 6.0 * dt:
            return
        n = int(rng.integers(1, 4))
        m = min(self.load * 0.3, 12.0 * n)
        self.load -= m
        fx = self.x + (FRONT + 4) * self.dir
        xs = fx + rng.normal(0, 3, n)
        ys = self.y - rng.uniform(4, 14, n)
        vx = self.dir * rng.uniform(90, 220, n)
        vy = -rng.uniform(60, 190, n)
        self.w.field.spawn_chunks(xs, ys, vx, vy, m / n, self.w.s.max_particles + 200)

    def _unload_here(self, pile):
        if self.load <= 0:
            return
        front = self.x + FRONT * self.dir - pile.x
        c = int(min(max(front / pile.col_w, 0), pile.n - 1))
        cols = np.clip(np.arange(c - 4, c + 5), 0, pile.n - 1)
        pile.deposit(cols, np.full(len(cols), self.load / len(cols)))
        self.load = 0.0

    def _dump(self, x, y):
        """Yükü aşağı düşen parçacıklar olarak bırakır."""
        if self.load <= 1:
            self.load = 0.0
            return
        rng = self.w.rng
        n = int(min(120, max(4, self.load / 12)))
        xs = x + rng.normal(0, 4, n)
        ys = y - rng.random(n) * 8
        vx = self.dir * rng.uniform(20, 90, n)
        vy = rng.uniform(-40, 20, n)
        self.w.field.spawn_chunks(xs, ys, vx, vy, self.load / n, self.w.s.max_particles + 200)
        self.load = 0.0

    def _maybe_puff(self):
        if not self.puffs or self.puffs[-1][2] > 0.35:
            # egzoz borusunun ağzından
            self.puffs.append([self.x + 5.5 * self.dir, self.y - 34.0, 0.0, 2.0])

    def _update_puffs(self, dt):
        for p in self.puffs:
            p[2] += dt
            p[1] -= 14 * dt
            p[0] -= self.dir * 6 * dt
            p[3] += 3.0 * dt
        self.puffs = [p for p in self.puffs if p[2] < 1.4]

    def lamp_on(self):
        period = 0.25 if self.mode in ("held", "pause") else 0.8
        return (self.t % period) < period * 0.5

    def tread_phase(self):
        return (self.offset * 0.25) % 1.0


def visible_columns(world, pile):
    """Yığının ekranda görünen kolonları (zeminde pencerelerin örtmediği yerler)."""
    if not pile.is_floor:
        return pile.visible
    xs = pile.x + (np.arange(pile.n) + 0.5) * pile.col_w
    mask = np.ones(pile.n, dtype=bool)
    for ox, oy, ow, oh in world.window_rects_shown:
        if oy <= pile.y - 6 < oy + oh:
            mask &= ~((xs >= ox) & (xs < ox + ow))
    return mask


def choose_surface(world, rng):
    """En kalın görünür kar olan yüzeyi seçer: (anahtar, ortalama yükseklik)."""
    best = None
    for pile in world.shown_piles():
        vis = visible_columns(world, pile)
        if not vis.any():
            continue
        score = float(pile.h[vis].mean())
        if best is None or score > best[1]:
            best = (world.key_of(pile), score)
    return best


def heavy_target(world, peak_ratio=0.85, total_ratio=0.35):
    """Çok kar birikti mi? Öyleyse aracın gideceği yüzeyin anahtarı, değilse None.

    Tetik: görünür bir yığının tepesi üst sınırın %85'ine ulaştı ya da görünür
    toplam kar, görünür kapasitenin %35'ini geçti.
    """
    best_key, best_ratio = None, 0.0
    total, capacity = 0.0, 0.0
    for pile in world.shown_piles():
        vis = visible_columns(world, pile)
        if not vis.any():
            continue
        h = pile.h[vis]
        ratio = float(h.max()) / pile.max_h
        if ratio > best_ratio:
            best_key, best_ratio = world.key_of(pile), ratio
        total += float(h.sum())
        capacity += pile.max_h * len(h)
    if best_key is None:
        return None
    if best_ratio >= peak_ratio:
        return best_key
    if capacity > 0 and total / capacity >= total_ratio:
        choice = choose_surface(world, None)
        return choice[0] if choice else best_key
    return None


class HeavyTrigger:
    """Çok kar tetiği: aynı birikim için art arda gelmez.

    Kar sürekli yağıp birden çok yüzey dolu kaldığında heavy_target hiç None
    olmaz; yalnız bekleme süresine bakılırsa araç her çıkıştan COOLDOWN sonra
    yeniden gelir ve ekrandan hiç ayrılmıyor gibi görünür. Tetik bir kez
    çalışınca, kar azalıp koşul bir kez kalkana ya da REARM süresi dolana
    kadar yeniden çalışmaz (düzenli aralık sayacı ayrıca işler).
    """
    COOLDOWN = 30.0     # son ziyaretten sonra en az bekleme (s)
    REARM = 300.0       # koşul hiç kalkmasa da yeniden tetiklenebilme süresi (s)

    def __init__(self):
        self.armed = True

    def check(self, world, now, last_end):
        """Gidilecek yüzeyin anahtarı ya da None."""
        key = heavy_target(world)
        if key is None:
            self.armed = True       # birikim bitti: sonraki birikimde yine gelir
            return None
        since = now - last_end
        if since < self.COOLDOWN or (not self.armed and since < self.REARM):
            return None
        return key

    def fired(self):
        self.armed = False


def new_plow(world, rng, key=None):
    if key is None:
        choice = choose_surface(world, rng)
        if choice is None:
            return None
        key = choice[0]
    direction = 1 if rng.random() < 0.5 else -1
    return Plow(world, key, direction)
