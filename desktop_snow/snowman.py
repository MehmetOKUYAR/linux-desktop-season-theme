"""Kardan adamın canlı duruşu: kol salınımı, el sallama, baş eğimi, bakış ve göz kırpma.

Yalnız hareket matematiği (cairo yok); çizim render.draw_snowman içindedir. Uzunluklar
yarıçap oranıdır: kollar orta topa (r1), yüz başa (r2) göre.
"""
import math
from collections import namedtuple

ARM_LEFT, ARM_RIGHT = 0.464, 0.369      # kolun duruş açısı, yataydan yukarı (rad)
ARM_LEN = (1.79, 1.66)                  # sol, sağ kol boyu / r1
SHOULDER = (0.6, 0.15)                  # omuzun orta top merkezine uzaklığı / r1
ARM_SWING = 0.13                        # sakin salınım genliği (rad)
WAVE_LIFT = 0.92                        # el sallarken kolun ortalama açısı (rad)
WAVE_SWING = 0.22                       # el sallama genliği (rad)
WAVE_TIME = 2.6                         # el sallama süresi (s)
WAVE_HZ = 1.5
TILT_IDLE = 0.055                       # başın kendi salınımı (rad)
TILT_LOOK = 0.07                        # imlece doğru eğilme (rad)
TILT_MAX = TILT_IDLE + TILT_LOOK
BLINK_TIME = 0.18                       # göz kırpma süresi (s)
EYE_RATE, HEAD_RATE = 7.0, 2.5          # takip hızı (1/s): göz önce, baş ardından döner
MIN_STEP = 0.4                          # bundan küçük değişiklik çizdirilmez (px)
GOLDEN = 0.618034                       # art arda doğanların fazı birbirinden uzak düşer

Pose = namedtuple("Pose", "arm_l arm_r tilt look_x look_y yaw pitch lid")
# doğuş animasyonu ve ilk kare: hafif sağa bakan sakin duruş
NEUTRAL = Pose(ARM_LEFT, ARM_RIGHT, 0.0, 0.5, 0.0, 0.7, 0.0, 1.0)


def look_vector(dx, dy, r):
    """İmleç yönü, boyu 1'den küçük vektör: yakında az, uzakta çok sapar."""
    d = math.hypot(dx, dy)
    if d < 1e-6:
        return 0.0, 0.0
    m = d / (d + 2.0 * max(r, 1.0))
    return dx / d * m, dy / d * m


def pupil_offset(look_x, look_y, eye_r, pupil_r):
    """Göz bebeğinin göz merkezine kayması; bebek göz sınırının içinde kalır."""
    room = max(0.0, eye_r - pupil_r)
    d = math.hypot(look_x, look_y)
    k = room / d if d > 1.0 else room
    return look_x * k, look_y * k


def _envelope(t, total, ramp):
    """0 → 1 → 0 yumuşak geçiş."""
    p = min(1.0, max(0.0, min(t, total - t) / ramp))
    return p * p * (3.0 - 2.0 * p)


class Life:
    """Bir kardan adamın hareket durumu; faz ve tempo kimlikten gelir."""

    def __init__(self, seed: int):
        u = (seed * GOLDEN) % 1.0
        self.phase = u * 2 * math.pi
        self.t = u * 40.0
        self.tempo = 0.9 + 0.2 * ((seed * GOLDEN * 7) % 1.0)
        self.wave_every = 11.0 + 6.0 * ((seed * GOLDEN * 3) % 1.0)     # s
        self.blink_every = 3.6 + 2.4 * ((seed * GOLDEN * 5) % 1.0)     # s
        self.look = (NEUTRAL.look_x, NEUTRAL.look_y)
        self.head = (NEUTRAL.yaw, NEUTRAL.pitch)
        self.pose = NEUTRAL         # ekrandaki duruş

    def step(self, dt, target):
        """Zamanı ilerletir; target: look_vector sonucu ya da None (bakış yerinde kalır)."""
        self.t += dt
        if target is not None:
            ke, kh = 1.0 - math.exp(-EYE_RATE * dt), 1.0 - math.exp(-HEAD_RATE * dt)
            self.look = tuple(a + (b - a) * ke for a, b in zip(self.look, target))
            self.head = tuple(a + (b - a) * kh for a, b in zip(self.head, target))

    def current(self) -> Pose:
        t, ph = self.t * self.tempo, self.phase
        arms = [ARM_LEFT + ARM_SWING * math.sin(1.25 * t + ph),
                ARM_RIGHT + ARM_SWING * math.sin(1.05 * t + ph * 1.7 + 1.0)]
        n, w = divmod(self.t, self.wave_every)
        if w < WAVE_TIME:
            side = int(n) % 2       # sırayla sol ve sağ kol
            k = _envelope(w, WAVE_TIME, 0.55)
            up = WAVE_LIFT + WAVE_SWING * math.sin(2 * math.pi * WAVE_HZ * w)
            arms[side] += (up - arms[side]) * k
        tilt = TILT_IDLE * math.sin(0.8 * t + ph * 1.3) + TILT_LOOK * self.head[0]
        b = self.t % self.blink_every
        lid = abs(1.0 - 2.0 * b / BLINK_TIME) if b < BLINK_TIME else 1.0
        return Pose(arms[0], arms[1], tilt, self.look[0], self.look[1],
                    self.head[0], self.head[1], lid)

    def advance(self, dt, target, r1, r2) -> bool:
        """Adım atar; gözle görülür değişiklik varsa ekrandaki duruşu yeniler ve True döner."""
        self.step(dt, target)
        new, old = self.current(), self.pose
        moved = max(abs(new.arm_l - old.arm_l) * r1 * ARM_LEN[0],
                    abs(new.arm_r - old.arm_r) * r1 * ARM_LEN[1],
                    abs(new.tilt - old.tilt) * r2 * 2.0,
                    abs(new.look_x - old.look_x) * r2 * 0.1,
                    abs(new.look_y - old.look_y) * r2 * 0.1,
                    abs(new.yaw - old.yaw) * r2 * 0.8,
                    abs(new.pitch - old.pitch) * r2 * 0.3,
                    abs(new.lid - old.lid) * r2 * 0.4)
        # kırpma bitince göz mutlaka tam açılır
        if moved < MIN_STEP and not (new.lid == 1.0 and old.lid < 1.0):
            return False
        self.pose = new
        return True

    def open_eyes(self):
        """Tutulan ya da düşen kardan adam donar; gözü yarı kapalı kalmaz."""
        self.pose = self.pose._replace(lid=1.0)
