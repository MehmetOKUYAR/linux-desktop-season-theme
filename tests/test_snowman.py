"""Canlı kardan adam: göz sınırı, açı sınırları, faz farkı, yeniden çizim kutusu."""
import math
import unittest

import cairo

from desktop_snow import render, snowman
from desktop_snow.bodies import FLOOR, HELD, REST, SNOWMAN, Body, mass_for
from desktop_snow.config import Settings
from desktop_snow.world import World

DT = 1 / 30


def _world():
    w = World(Settings(), 1920, 1080, seed=1)
    w.set_floor_area(0, 1040, 1920)
    return w


def _man(world, radii=(40, 30, 22), x=500.0):
    b = Body(SNOWMAN, x, world.floor.y, [mass_for(r) for r in radii])
    b.state, b.surface, b.offset = REST, FLOOR, x - world.floor.x
    world.bodies.items.append(b)
    return b


def _pixels_outside(body, box, arm, tilt):
    """Verilen duruşta çizilip kutunun içi silindikten sonra kalan pikseller."""
    body.life.pose = snowman.NEUTRAL._replace(arm_l=arm, arm_r=arm, tilt=tilt)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1920, 1200)
    cr = cairo.Context(surf)
    render.draw_snowman(cr, body, True)
    cr.set_operator(cairo.OPERATOR_CLEAR)
    cr.rectangle(*box)
    cr.fill()
    surf.flush()
    return bytes(surf.get_data())


HIGH = (snowman.WAVE_LIFT + snowman.WAVE_SWING, snowman.TILT_MAX)
LOW = (snowman.ARM_RIGHT - snowman.ARM_SWING, -snowman.TILT_MAX)


class PoseTest(unittest.TestCase):
    def test_pupil_stays_inside_eye(self):
        for deg in range(0, 360, 15):
            for dist in (0, 1, 30, 5000):
                dx, dy = math.cos(math.radians(deg)) * dist, math.sin(math.radians(deg)) * dist
                ox, oy = snowman.pupil_offset(*snowman.look_vector(dx, dy, 20), 4.0, 2.2)
                self.assertLessEqual(math.hypot(ox, oy) + 2.2, 4.0 + 1e-9)
                self.assertGreaterEqual(ox * dx + oy * dy, 0)

    def test_angles_bounded_and_motion_smooth(self):
        life = snowman.Life(3)
        prev, raised = life.current(), set()
        for i in range(int(60 / DT)):
            life.step(DT, (1.0, 0.0) if i % 200 < 100 else (-1.0, 0.0))
            p = life.current()
            for k, arm in enumerate((p.arm_l, p.arm_r)):
                self.assertGreaterEqual(arm, LOW[0])
                self.assertLessEqual(arm, HIGH[0])
                if arm > 0.8:
                    raised.add(k)
            self.assertLessEqual(abs(p.tilt), snowman.TILT_MAX + 1e-9)
            self.assertLess(abs(p.arm_l - prev.arm_l), 0.12)
            self.assertLess(abs(p.tilt - prev.tilt), 0.02)
            prev = p
        self.assertEqual(raised, {0, 1})        # iki kol da sırayla el salladı

    def test_neighbours_are_out_of_phase(self):
        phases = sorted(snowman.Life(i).phase for i in range(1, 6))
        self.assertGreater(min(b - a for a, b in zip(phases, phases[1:])), 0.5)


class SnowmanBodyTest(unittest.TestCase):
    def test_looks_at_pointer_and_freezes_when_held(self):
        w = _world()
        b = _man(w)
        for _ in range(90):
            w.bodies.update(DT, (0, 900))
        self.assertLess(b.life.pose.look_x, -0.5)
        b.state = HELD
        pose = b.life.pose._replace(lid=1.0)
        w.bodies.update(DT, None)
        self.assertEqual(b.life.pose, pose)

    def test_drawing_stays_inside_dirty_box(self):
        w = _world()
        for radii in ((60, 45, 33), (60, 60, 60), (14, 10, 8), (60, 30, 4)):
            b = _man(w, radii)
            b.extras = {"hat": True}
            for arm, tilt in (HIGH, LOW):
                self.assertFalse(any(_pixels_outside(b, b.draw_box(), arm, tilt)), (radii, arm))

    def test_live_box_covers_every_pose_change(self):
        w = _world()
        for radii in ((60, 45, 33), (60, 60, 60), (14, 10, 8), (60, 30, 4)):
            b = _man(w, radii)
            box = b.draw_box(live=True)
            self.assertEqual(_pixels_outside(b, box, *HIGH), _pixels_outside(b, box, *LOW), radii)


if __name__ == "__main__":
    unittest.main()
