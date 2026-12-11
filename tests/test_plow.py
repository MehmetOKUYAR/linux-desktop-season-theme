"""Kar küreyici: gizlenen yüzeyde takılıp kalmamalı."""
import unittest
from types import SimpleNamespace

from desktop_snow.config import Settings
from desktop_snow.plow import Plow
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


if __name__ == "__main__":
    unittest.main()
