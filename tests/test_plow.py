"""Kar küreyici: gizlenen yüzeyde takılıp kalmamalı."""
import unittest
from types import SimpleNamespace

from desktop_snow.config import Settings
from desktop_snow.plow import FLOOR, HeavyTrigger, Plow, new_plow
from desktop_snow.world import World

DT = 1 / 30


def _world_with_window(shown=True):
    w = World(Settings(), 1920, 1080, seed=1)
    w.set_floor_area(0, 1040, 1920)
    info = SimpleNamespace(xid=7, x=300, y=400, w=600, h=400, shown=shown, minimized=False)
    w.sync_windows([info], 30)
    w.sync_windows([info], 30)
    return w, info


class PlowHiddenSurfaceTest(unittest.TestCase):
    def _run(self, plow, seconds):
        for _ in range(int(seconds / DT)):
            plow.update(DT)
            if plow.done:
                return True
        return False

    def test_visit_ends_when_window_goes_to_other_workspace(self):
        w, info = _world_with_window()
        plow = Plow(w, 7, 1)
        self._run(plow, 1.0)
        info.shown = False
        w.sync_windows([info], 30)
        self.assertTrue(self._run(plow, 5.0))

    def test_visit_ends_when_window_minimized(self):
        w, info = _world_with_window()
        plow = Plow(w, 7, -1)
        self._run(plow, 1.0)
        info.shown, info.minimized = False, True
        w.sync_windows([info], 30)
        self.assertTrue(self._run(plow, 5.0))

    def test_load_stays_on_hidden_pile(self):
        w, info = _world_with_window()
        pile = w.window_piles[7]
        plow = Plow(w, 7, 1)
        plow.load = 300.0
        info.shown = False
        w.sync_windows([info], 30)
        before = float(pile.h.sum())
        plow.update(DT)
        self.assertEqual(plow.load, 0.0)
        self.assertGreater(float(pile.h.sum()), before)

    def test_shown_surface_still_driven(self):
        w, _info = _world_with_window()
        plow = Plow(w, 7, 1)
        x0 = plow.x
        self._run(plow, 2.0)
        self.assertFalse(plow.fade_out)
        self.assertNotEqual(plow.x, x0)


def _heavy_world():
    """Birçok pencerenin üstü dolu: bir ziyaret hepsini temizleyemez."""
    w = World(Settings(), 1920, 1080, seed=2)
    w.set_floor_area(70, 1080, 1850)
    infos = [SimpleNamespace(xid=i, x=100 + i * 170, y=200 + i * 60, w=520, h=300, shown=True, minimized=False)
             for i in range(1, 7)]
    w.sync_windows(infos, 30)
    w.sync_windows(infos, 30)
    for pile in w.window_piles.values():
        pile.h[:] = pile.max_h
    w.floor.h[:] = w.floor.max_h * 0.9
    return w


class HeavyTriggerTest(unittest.TestCase):
    def _simulate(self, w, seconds, dt=0.1):
        """app._schedule_plow'un çok kar kısmı (aralık sayacı kapalı)."""
        trig = HeavyTrigger()
        plow, last_end, visits, present = None, -1e9, [], 0.0
        t = 0.0
        while t < seconds:
            if plow is None:
                key = trig.check(w, t, last_end)
                if key is not None:
                    plow = new_plow(w, w.rng, key)
                    trig.fired()
                    visits.append(t)
            else:
                plow.update(dt)
                present += dt
                if plow.done:
                    plow, last_end = None, t
            t += dt
        return visits, present / seconds

    def test_plow_does_not_return_every_cooldown_while_snow_stays_heavy(self):
        visits, present = self._simulate(_heavy_world(), 600.0)
        # eskiden her çıkıştan 30 sn sonra yeniden geliyordu (~%60 ekranda)
        self.assertLessEqual(len(visits), 2)
        self.assertLess(present, 0.4)
        if len(visits) == 2:
            self.assertGreaterEqual(visits[1] - visits[0], HeavyTrigger.REARM)

    def test_rearms_after_snow_clears(self):
        w = _heavy_world()
        trig = HeavyTrigger()
        self.assertIsNotNone(trig.check(w, 0.0, -1e9))
        trig.fired()
        self.assertIsNone(trig.check(w, 40.0, 0.0))         # aynı birikim: gelmez
        for pile in w.shown_piles():
            pile.h[:] = 0.0
        self.assertIsNone(trig.check(w, 50.0, 0.0))         # kar bitti: yeniden kurulur
        for pile in w.window_piles.values():
            pile.h[:] = pile.max_h
        self.assertIsNotNone(trig.check(w, 60.0, 0.0))      # yeni birikim: gelir


class PlowGiftTest(unittest.TestCase):
    def test_plow_does_not_push_gift(self):
        w = World(Settings(), 1920, 1080, seed=4)
        w.set_floor_area(0, 1080, 1920)
        w.floor.h[:] = 20.0
        bodies = w.bodies
        bodies.add_gift(600.0, 1000.0)
        for _ in range(120):
            bodies.update(DT, None)
        gift = bodies.items[0]
        x0, off0 = gift.x, gift.offset
        plow = Plow(w, FLOOR, 1)
        for _ in range(int(30 / DT)):
            plow.update(DT)
            bodies.update(DT, None)
        self.assertGreater(plow.x, x0 + 100)                 # araç kutunun yerini geçti
        self.assertIn(gift, bodies.items)
        self.assertEqual((gift.x, gift.offset), (x0, off0))  # kutu yerinde kaldı


if __name__ == "__main__":
    unittest.main()
