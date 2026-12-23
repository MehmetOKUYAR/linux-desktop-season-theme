"""Uygulama: komut satırı, ana döngü, duraklatma (tam ekran / kilit), temiz kapanış."""
import argparse
import signal
import sys
import time

import cairo
import gi
import numpy as np

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gio, GLib, Gtk  # noqa: E402

from . import __version__  # noqa: E402
from . import prefs as prefs_mod  # noqa: E402
from . import single  # noqa: E402
from . import santa  # noqa: E402
from . import wind as wind_mod  # noqa: E402
from .lights import Lights, STYLES as LIGHT_STYLES  # noqa: E402
from . import seasons  # noqa: E402
from .i18n import _  # noqa: E402
from . import state  # noqa: E402
from .plow import HeavyTrigger, new_plow  # noqa: E402
from .tray import Tray  # noqa: E402
from .bodies import BALL, GIFT, REST  # noqa: E402
from .config import Settings  # noqa: E402
from . import render  # noqa: E402
from .overlay import Overlay  # noqa: E402
from .render import Renderer  # noqa: E402
from .windows import WindowTracker, is_desktop_point  # noqa: E402
from .world import World  # noqa: E402

TILE = 32           # kirli bölge ızgarası (px)
INPUT_CHUNK = 16    # tıklama bölgesinde yığın parça genişliği (kolon)
INPUT_STEP = 6      # tıklama bölgesi yüksekliği bu adıma yuvarlanır (px)
SAVE_DELAY = 3.0    # değişiklikten sonra kaydetme gecikmesi (s)
PASSIVE_MS = 16         # boş masaüstünde basılıyken yoklama aralığı (~60 Hz)
SEASON_FADE = 2.5       # mevsim değişince eskisinin solma süresi (s)
SANTA_FIRST = 60.0      # açılıştan sonra ilk Noel Baba geçişi (s)


class ScreenLockWatch:
    """org.gnome.ScreenSaver üzerinden kilit durumunu izler."""

    def __init__(self, on_change):
        self.active = False
        self._on_change = on_change
        try:
            self.proxy = Gio.DBusProxy.new_for_bus_sync(
                Gio.BusType.SESSION, Gio.DBusProxyFlags.DO_NOT_AUTO_START, None,
                "org.gnome.ScreenSaver", "/org/gnome/ScreenSaver", "org.gnome.ScreenSaver", None)
            self.proxy.connect("g-signal", self._on_signal)
            res = self.proxy.call_sync("GetActive", None, Gio.DBusCallFlags.NONE, 500, None)
            self.active = bool(res.unpack()[0])
        except Exception as exc:  # kilit izlenemezse yalnız uyarı
            print(f"desktop-snow: cannot watch screen lock: {exc}", file=sys.stderr)
            self.proxy = None

    def _on_signal(self, _proxy, _sender, name, params):
        if name == "ActiveChanged":
            self.active = bool(params.unpack()[0])
            self._on_change()


class SnowApp:
    def __init__(self, settings: Settings, cli_intensity=None):
        self.s = settings
        self.prefs = prefs_mod.load()
        # komut satırında verilmediyse kayıtlı yoğunluk kullanılır
        self.s.intensity = float(cli_intensity if cli_intensity is not None else self.prefs["intensity"])
        self.overlay = Overlay(self._on_draw)
        self.world = World(settings, self.overlay.screen_w, self.overlay.screen_h)
        self.renderer = Renderer(settings.flake_min_r, settings.flake_max_r)
        self.tracker = WindowTracker()
        self.lock = ScreenLockWatch(self._update_pause)
        self.paused = False
        self.fullscreen = False
        self._tick_id = None
        self._paused_at = None
        self._last = time.monotonic()
        self._last_slow = time.monotonic()
        self._prev_tiles = np.zeros(0, dtype=np.int64)
        self._full_redraw = True
        self._hidden = np.zeros(0, dtype=bool)
        seat = Gdk.Display.get_default().get_default_seat()
        self.pointer_dev = seat.get_pointer() if seat else None
        self._raise_counter = 0
        self._fade = None               # mevsim geçişi: {"to": mevsim, "t": geçen süre}
        self._season_check = 0.0
        self._frame = 0
        self._input_rects = None
        self._last_input = 0.0
        self._save_due = None
        self.plow = None
        self.sleigh = None              # Noel Baba kızağı (yalnız kışın)
        self.sleigh_art = santa.SleighArt()
        self.effects = santa.Effects(np.random.default_rng())
        self.lights = Lights()          # kış ışık zinciri
        self.lights.on = bool(self.prefs.get("lights", True))
        if self.prefs.get("lights_style") in LIGHT_STYLES:
            self.lights.style = self.prefs["lights_style"]
        self.world.wind.set(self.prefs.get("wind"), self.prefs.get("wind_dir"))
        self._santa_due = None
        self._santa_pass = 0
        self._plow_due = None   # bir sonraki araç geçişi (run'da kurulur)
        self._last_plow = 0.0
        self._last_plow_end = -1e9      # son ziyaretin bittiği an
        self._heavy = HeavyTrigger()    # çok kar tetiği (art arda gelmez)
        self._root = Gdk.get_default_root_window()
        self._btn_prev = False          # önceki karede sol tuş basılı mıydı
        self._passive = False           # boş masaüstünde başlayan basış izleniyor mu
        self._passive_held = False      # bu basışla top toplanıyor mu
        self._wa = (0, 0, self.overlay.screen_w, self.overlay.screen_h)
        self.tray = None
        self.instance = None
        self.overlay.connect("button-press-event", self._on_press)
        self.overlay.connect("button-release-event", self._on_release)

    # ------------------------------------------------------------------
    def run(self):
        self.overlay.show_all()
        self.overlay.make_click_through()
        self._poll_windows(force=True)     # duraklatılmış açılsa da zemin ve pencereler kurulur
        self._set_world_season(seasons.resolve(self.prefs.get("season", seasons.WINTER)))
        self.world.bodies.load_state(state.load(season=self.world.season))
        prefs_mod.write_app_entry()
        prefs_mod.write_autostart(bool(self.prefs["autostart"]))
        self.world.plow_smash = bool(self.prefs.get("plow_smash", True))
        self.world.bodies.on_smash = self._smash_to_plow
        self.world.bodies.on_gift_open = self._on_gift_open
        if int(self.prefs.get("santa_interval", 3)) > 0:
            self._santa_due = time.monotonic() + SANTA_FIRST
        self.tray = Tray(self)
        self.world.snowing = bool(self.prefs["enabled"])
        self._reset_plow_timer()
        self._update_pause()
        if not self.paused:
            self._start_tick()
        GLib.timeout_add(int(1000 / self.s.window_poll_hz), self._poll_windows)
        for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, sig, self._quit)
        Gtk.main()

    def _quit(self, *_a):
        state.save(self.world.bodies.to_state(), season=self.world.season)
        if self.instance is not None:
            self.instance.close()
        Gtk.main_quit()
        return False

    # ------------------------------------------------------------------
    def _update_pause(self):
        # Duraklatma (kullanıcı), tam ekran ya da kilit: katman gizlenir, simülasyon durur
        should = self.fullscreen or self.lock.active or bool(self.prefs.get("paused"))
        if should == self.paused:
            return
        self.paused = should
        if should:
            self._paused_at = time.monotonic()
            self._stop_tick()
            self.overlay.hide()
        else:
            now = time.monotonic()
            if self._paused_at is not None:
                # araç sayaçları duraklatma süresince donar
                gap = now - self._paused_at
                if self._plow_due is not None:
                    self._plow_due += gap
                if self._santa_due is not None:
                    self._santa_due += gap      # Noel Baba sayacı da donar
                self._last_plow_end += gap
                self._paused_at = None
            self._last = now
            self._last_slow = now
            self._start_tick()
            self._full_redraw = True
            self.overlay.show_all()
            self.overlay.make_click_through()
            self._input_rects = None

    def _workarea(self):
        # Üst panel ve sol dock dışındaki alan (_NET_WORKAREA)
        display = Gdk.Display.get_default()
        mon = display.get_primary_monitor() or display.get_monitor(0)
        return mon.get_workarea()

    def _start_tick(self):
        if self._tick_id is None:
            self._tick_id = GLib.timeout_add(max(5, int(1000 / self.s.fps)), self._tick)

    def _stop_tick(self):
        if self._tick_id is not None:
            GLib.source_remove(self._tick_id)
            self._tick_id = None

    def _poll_windows(self, force=False):
        if self.prefs.get("paused") and not force:
            # kullanıcı duraklattı: pencere taraması da yapılmaz (işlemci ~0)
            return True
        infos = self.tracker.snapshot()
        self.fullscreen = (not self.s.ignore_fullscreen) and any(i.shown and i.fullscreen for i in infos)
        self._update_pause()
        if not self.paused:
            wa = self._workarea()
            self._wa = (wa.x, wa.y, wa.width, wa.height)
            anchor = (wa.x + wa.width, wa.y)
            if anchor != self.world.branch_anchor:
                self.world.branch_anchor = anchor     # ilkbahar dalı sağ üst köşede
                self.world.layout_changed = True
            if self.prefs.get("season") == seasons.AUTO and time.monotonic() >= self._season_check:
                self._season_check = time.monotonic() + 600
                self._request_season(seasons.resolve(seasons.AUTO))
            # zemin sol dock şeridinin üstüne taşmasın
            self.world.set_floor_area(wa.x, wa.y + wa.height, wa.width)
            self.world.sync_windows(infos, wa.y)
            now = time.monotonic()
            self.world.slow_step(min(1.0, now - self._last_slow))
            self._last_slow = now
            self._schedule_plow()
            self._schedule_santa()
            self._update_input_region()
            self._maybe_save()
            self._raise_counter += 1
            if self._raise_counter % int(self.s.window_poll_hz) == 0:
                self.overlay.keep_on_top()
        return True

    # ------------------------------------------------------------------
    # Komutlar (tepsi menüsü ve ikinci başlatma)
    # ------------------------------------------------------------------
    def command(self, cmd):
        if cmd == "plow":
            self.send_plow()
        elif cmd == "santa":
            self.send_santa()
        elif cmd == "toggle":
            self.set_paused(not self.prefs.get("paused"))
        elif cmd == "pause":
            self.set_paused(True)
        elif cmd in ("resume", "show"):
            self.set_paused(False)
        elif cmd == "clear-snow":
            self.clear_snow()
        elif cmd == "clear-snowmen":
            self.clear_snowmen()
        elif cmd.startswith("season:"):
            self.set_season(cmd.split(":", 1)[1])
        elif cmd.startswith("wind:"):
            self.set_wind(cmd.split(":", 1)[1])
        elif cmd.startswith("wind-dir:"):
            self.set_wind_dir(cmd.split(":", 1)[1])
        elif cmd == "quit":
            self._quit()
        if self.tray is not None:
            self.tray.sync()

    # ------------------------------------------------------------------
    # Mevsim
    # ------------------------------------------------------------------
    def set_season(self, choice: str):
        """Tepsi/komut satırı seçimi: winter | autumn | spring | auto (ayarlara yazılır)."""
        if choice not in seasons.CHOICES:
            return
        self.prefs["season"] = choice
        prefs_mod.save(self.prefs)
        self._season_check = 0.0
        self._request_season(seasons.resolve(choice))
        if self.tray is not None:
            self.tray.sync()

    def _request_season(self, target):
        if self._fade is not None:
            self._fade["to"] = target
            return
        if target == self.world.season:
            return
        if self.paused:
            self._switch_season(target)
            return
        # önce eski mevsim solar, sonra yenisi yağmaya başlar
        self._fade = {"to": target, "t": 0.0}
        self.world.snowing = False

    def _set_world_season(self, season):
        self.world.set_season(season)
        self.renderer.season = season

    def _switch_season(self, target):
        world = self.world
        if world.bodies.held is not None:
            world.bodies.release(world.bodies.held.x, world.bodies.held.y, time.monotonic())
        state.save(world.bodies.to_state(), season=world.season)
        self.plow = None
        self.sleigh = None
        self._set_world_season(target)
        world.bodies.load_state(state.load(season=target))
        world.snowing = bool(self.prefs["enabled"])
        self._fade = None
        self._full_redraw = True
        self._input_rects = None
        self._reset_plow_timer()
        minutes = int(self.prefs.get("santa_interval", 3))
        if target == seasons.WINTER and minutes > 0:
            self._santa_due = time.monotonic() + minutes * 60    # kışa dönünce sayaç yeniden kurulur
        self._update_input_region(force=True)

    def set_enabled(self, on: bool):
        """Yalnız yeni kar yağışını açar/kapatır; yığınlar ve araç sürer."""
        self.prefs["enabled"] = bool(on)
        self.world.snowing = bool(on)
        prefs_mod.save(self.prefs)

    def set_paused(self, on: bool):
        """Her şeyi gizler ve dondurur; devam edince kaldığı yerden sürer."""
        if bool(on) == bool(self.prefs.get("paused")):
            return
        if on:
            state.save(self.world.bodies.to_state(), season=self.world.season)
        self.prefs["paused"] = bool(on)
        prefs_mod.save(self.prefs)
        self._update_pause()
        if not on:
            self._poll_windows()
        if self.tray is not None:
            self.tray.sync()

    # ------------------------------------------------------------------
    # Rüzgâr ve ışıklar
    # ------------------------------------------------------------------
    def set_wind(self, strength: str):
        if strength not in wind_mod.STRENGTHS:
            return
        self.prefs["wind"] = strength
        prefs_mod.save(self.prefs)
        self.world.wind.set(strength=strength)
        if self.tray is not None:
            self.tray.sync()

    def set_wind_dir(self, direction: str):
        if direction not in wind_mod.DIRECTIONS:
            return
        self.prefs["wind_dir"] = direction
        prefs_mod.save(self.prefs)
        self.world.wind.set(direction=direction)
        if self.tray is not None:
            self.tray.sync()

    def set_lights(self, on: bool):
        self.prefs["lights"] = bool(on)
        prefs_mod.save(self.prefs)
        self.lights.on = bool(on)
        self.lights._next = 0.0         # bir sonraki karede kurulur ya da kaldırılır

    def set_lights_style(self, style: str):
        if style not in LIGHT_STYLES:
            return
        self.prefs["lights_style"] = style
        prefs_mod.save(self.prefs)
        self.lights.style = style
        self.lights._next = 0.0

    def _update_lights(self, now):
        """Işıklar yalnız kışın ve açıkken; durum 4 Hz'de değişir."""
        lights = self.lights
        dirty = self.world.dirty_rects
        if lights.on and self.world.season == seasons.WINTER:
            dirty.extend(lights.update(now, self.world, self._wa, self.world.wind.norm()))
        elif lights.chains:
            dirty.extend(lights.clear())

    def _lights_clip(self, chain, cr):
        sw, sh = self.overlay.screen_w, self.overlay.screen_h
        if chain.clip_key is None:
            # üst zincir bütün pencerelerin arkasında kalır
            self.renderer.clip_outside(cr, self.world.window_rects_shown, sw, sh)
        else:
            pile = self.world.window_piles.get(chain.clip_key)
            if pile is not None:
                self.renderer.clip_outside(cr, pile.occluders, sw, sh)

    def set_intensity(self, value: float):
        self.s.intensity = float(value)
        self.prefs["intensity"] = float(value)
        prefs_mod.save(self.prefs)

    def set_autostart(self, on: bool):
        self.prefs["autostart"] = bool(on)
        prefs_mod.save(self.prefs)
        prefs_mod.write_autostart(bool(on))

    def clear_snow(self):
        """Yığınları ve düşen karı sıfırlar; kardan adamlar kalır."""
        for pile in self.world.shown_piles() + list(self.world.window_piles.values()):
            pile.clear()
        self.world.clear_all()
        self._full_redraw = True

    def clear_snowmen(self):
        bodies = self.world.bodies
        bodies.held = None
        bodies.items = []
        bodies.elf_queue = []
        if bodies.elf is not None:
            bodies.elf.abort()          # elindeki kutu da gider
        bodies.changed = True
        self._full_redraw = True
        self._input_rects = None

    def set_plow_interval(self, minutes: int):
        self.prefs["plow_interval"] = int(minutes)
        prefs_mod.save(self.prefs)
        self._reset_plow_timer()

    def _smash_to_plow(self, mass):
        """Parçalanan gövdenin karının bir kısmı aracın önündeki yüke eklenir."""
        if self.plow is not None:
            self.plow.add_load(mass)
        self._touch()

    def set_plow_smash(self, on: bool):
        self.prefs["plow_smash"] = bool(on)
        self.world.plow_smash = bool(on)
        prefs_mod.save(self.prefs)

    def set_plow_on_heavy(self, on: bool):
        self.prefs["plow_on_heavy"] = bool(on)
        prefs_mod.save(self.prefs)

    def _reset_plow_timer(self):
        minutes = int(self.prefs.get("plow_interval", 2))
        self._plow_due = time.monotonic() + minutes * 60 if minutes > 0 else None

    def send_plow(self, key=None):
        if self.plow is not None or self.paused or self._fade is not None or \
                self.world.season == seasons.SPRING:
            return
        self.plow = new_plow(self.world, self.world.rng, key)
        self._last_plow = time.monotonic()
        self._plow_due = None       # ziyaret sürerken sayaç durur

    # ------------------------------------------------------------------
    # Noel Baba
    # ------------------------------------------------------------------
    def set_santa_interval(self, minutes: int):
        self.prefs["santa_interval"] = int(minutes)
        prefs_mod.save(self.prefs)
        self._santa_due = time.monotonic() + minutes * 60 if minutes > 0 else None

    def send_santa(self):
        """Kızağı şimdi gönderir (yalnız kışın; duraklatma/tam ekran/geçişte gelmez)."""
        if self.sleigh is not None or self.paused or self._fade is not None or \
                self.world.season != seasons.WINTER:
            return
        wx, wy, ww, wh = self._wa
        # üst ışık zinciri varsa kızak onun altından geçer (çarpmaz)
        clear = self.lights.top_clearance(self._wa) if self.lights.on else None
        start = max(wy + 2, clear) if clear is not None else wy + 2
        top, band = max(wy + 10, start), max(120.0, self.overlay.screen_h * 0.30 - 20)
        # mümkünse en üstteki pencere tepesinin üstündeki boş bantta uçar
        tops = [ry for rx, ry, rw, rh in self.world.window_rects_shown
                if ry + rh > wy and rx < wx + ww and rx + rw > wx]
        if tops:
            free = min(tops) - start - 4
            if free >= 70:              # kızak ~52 px + dalga payı sığar
                top, band = start, min(band, free)
        rng = self.world.rng
        # iki geçişten birinde 1–3 kutu
        drops = int(rng.integers(1, 4)) if self._santa_pass % 2 == 0 else 0
        self._santa_pass += 1
        self.sleigh = santa.Sleigh(rng, (wx, top, ww, band), drops)
        self._santa_due = None          # geçiş sürerken sayaç durur

    def _schedule_santa(self):
        if self._santa_due is not None and time.monotonic() >= self._santa_due and self.sleigh is None:
            if self.world.season == seasons.WINTER:
                self.send_santa()
            else:
                self._santa_due = None

    def _drop_gift(self, x, y, vx):
        # pencerenin önüne düşmesin: kızak bir pencerenin arkasındaysa kutu bırakılmaz
        if any(rx <= x < rx + rw and ry <= y < ry + rh for rx, ry, rw, rh in self.world.window_rects_shown):
            return
        self.world.bodies.add_gift(x, y, vx)

    def _on_gift_open(self, b):
        """Kutu açıldı: konfeti ve rastgele bir sürpriz."""
        bodies = self.world.bodies
        rng = self.world.rng
        cx, cy = b.x, b.y - b.r
        self.effects.burst(cx, cy, 30)
        man = bodies.nearest_snowman(cx, cy)
        options = ["confetti", "snow", "text"]
        if man is not None:
            options += ["hat"] * (0 if man.extras.get("hat") else 2) + ["scarf"]
        pick = options[int(rng.integers(0, len(options)))]
        if pick == "confetti":
            self.effects.burst(cx, cy, 30)
        elif pick == "snow":
            self.world.burst_t = 5.0
        elif pick == "text":
            sw = self.overlay.screen_w
            self.effects.text(_("happy"), min(max(cx, 80), sw - 80), max(cy - 24, 24))
        else:
            if pick == "hat":
                man.extras["hat"] = True
            else:
                man.extras["scarf"] = (int(man.extras.get("scarf", 0)) + 1) % 3
            man.pop_t = 0.45
            bodies._mark(man)
            bodies.changed = True
            top = man.centers()[-1]
            self.effects.burst(top[0], top[1] - top[2], 15)

    def _schedule_plow(self):
        """Sabit aralıkla (varsayılan 2 dk) ya da çok kar birikince araç gelir."""
        if self.plow is not None:
            return
        now = time.monotonic()
        if self._plow_due is not None and now >= self._plow_due:
            self.send_plow()
            return
        # çok kar: son ziyaretten en az 30 sn sonra o yığına gelir; aynı birikim için bir kez
        if self.prefs.get("plow_on_heavy", True):
            key = self._heavy.check(self.world, now, self._last_plow_end)
            if key is not None:
                self.send_plow(key)
                if self.plow is not None:
                    self._heavy.fired()

    # ------------------------------------------------------------------
    # Fare: kartopu ve kardan adam
    # ------------------------------------------------------------------
    def _on_press(self, _w, ev):
        if ev.button != 1:
            return False
        bodies = self.world.bodies
        if ev.type == Gdk.EventType._2BUTTON_PRESS:
            bodies.double_click(ev.x_root, ev.y_root)
            self._touch()
            return True
        if ev.type == Gdk.EventType.BUTTON_PRESS:
            sl = self.sleigh
            elf = bodies.elf
            if elf is not None and elf.contains(ev.x_root, ev.y_root):
                elf.flee()      # cüce kutuyu bırakıp kaçar
                return True
            if sl is not None and sl.contains(ev.x_root, ev.y_root):
                sl.click()      # Noel Baba el sallar, bir kutu daha bırakır
                return True
            plow = self.plow
            if plow is not None and plow.shown() and plow.contains(ev.x_root, ev.y_root):
                plow.press(ev.x_root, ev.y_root, time.monotonic())   # aracı tut
                return True
            bodies.press(ev.x_root, ev.y_root, time.monotonic())
            self._touch()
        return True

    def _on_release(self, _w, ev):
        if ev.button != 1:
            return False
        plow = self.plow
        if plow is not None and plow.grab is not None:
            plow.release(ev.x_root, ev.y_root, time.monotonic())
            return True
        self.world.bodies.release(ev.x_root, ev.y_root, time.monotonic())
        self._touch()
        return True

    def _touch(self):
        if self._save_due is None:
            self._save_due = time.monotonic() + SAVE_DELAY

    def _maybe_save(self):
        bodies = self.world.bodies
        if bodies.changed:
            bodies.changed = False
            self._touch()
        if self._save_due is not None and time.monotonic() >= self._save_due and bodies.held is None:
            self._save_due = None
            state.save(bodies.to_state(), season=self.world.season)

    def _update_input_region(self, force=False):
        """Tıklama yakalanan bölge = görünür yığınlar + gövdeler (değişince, ≤4 Hz)."""
        now = time.monotonic()
        world = self.world
        if world.bodies.held is not None or (self.plow is not None and self.plow.grab is not None):
            return      # sürüklerken örtük fare yakalaması yeterli
        if not force and now - self._last_input < 0.25:
            return
        self._last_input = now
        sw, sh = self.overlay.screen_w, self.overlay.screen_h
        region = cairo.Region()
        # ilkbaharda tıklama yakalanmaz (petaller yalnız imleçle savrulur)
        for pile in ([] if world.season == seasons.SPRING else world.shown_piles()):
            h = np.where(pile.visible, pile.h, 0.0)
            n = len(h)
            pad = (-n) % INPUT_CHUNK
            peaks = np.pad(h, (0, pad)).reshape(-1, INPUT_CHUNK).max(axis=1)
            part = cairo.Region()
            for k in np.flatnonzero(peaks > 2.0).tolist():
                top = int(np.ceil((peaks[k] + 4) / INPUT_STEP) * INPUT_STEP)
                x0 = int(pile.x + k * INPUT_CHUNK * pile.col_w)
                x1 = int(min(pile.x + pile.width, x0 + INPUT_CHUNK * pile.col_w))
                part.union(cairo.RectangleInt(x0, int(pile.y) - top, x1 - x0, top))
            for ox, oy, ow, oh in pile.occluders:
                part.subtract(cairo.RectangleInt(int(ox), int(oy), int(ow), int(oh)))
            region.union(part)
        elf = world.bodies.elf
        if elf is not None:
            part = cairo.Region(cairo.RectangleInt(*elf.bbox(pad=8)))   # ≤4 Hz güncellenir: pay
            pile = elf.pile()
            if pile is not None:
                for ox, oy, ow, oh in pile.occluders:
                    part.subtract(cairo.RectangleInt(int(ox), int(oy), int(ow), int(oh)))
            region.union(part)
        sl = self.sleigh
        if sl is not None and sl.t < sl.duration:
            part = cairo.Region(cairo.RectangleInt(*sl.bbox(pad=40)))
            for ox, oy, ow, oh in world.window_rects_shown:
                part.subtract(cairo.RectangleInt(int(ox), int(oy), int(ow), int(oh)))
            region.union(part)
        plow = self.plow
        if plow is not None and plow.shown():
            part = cairo.Region(cairo.RectangleInt(*plow.bbox(pad=0)))
            pile = plow.surface_pile()
            if pile is not None:
                for ox, oy, ow, oh in pile.occluders:
                    part.subtract(cairo.RectangleInt(int(ox), int(oy), int(ow), int(oh)))
            region.union(part)
        for b in world.bodies.items:
            if not world.bodies.is_shown(b):
                continue
            part = cairo.Region(cairo.RectangleInt(*b.bbox(pad=4)))
            pile = world.bodies.surface_pile(b)
            if pile is not None:
                for ox, oy, ow, oh in pile.occluders:
                    part.subtract(cairo.RectangleInt(int(ox), int(oy), int(ow), int(oh)))
            region.union(part)
        region.intersect(cairo.RectangleInt(0, 0, sw, sh))
        rects = [tuple((r.x, r.y, r.width, r.height)) for r in
                 (region.get_rectangle(i) for i in range(region.num_rectangles()))]
        if rects != self._input_rects:
            self._input_rects = rects
            self.overlay.set_input_region(region)

    # ------------------------------------------------------------------
    # Pasif izleme: boş masaüstünde basılı tutup kara girince kartopu
    # ------------------------------------------------------------------
    def _pointer_state(self):
        """(x, y, sol_tuş_basılı) — fareyi yakalamadan okunur."""
        if self.pointer_dev is None or self._root is None:
            return None
        try:
            _w, x, y, mask = self._root.get_device_position(self.pointer_dev)
            return (x, y, bool(mask & Gdk.ModifierType.BUTTON1_MASK))
        except Exception:
            return None

    def _in_input(self, x, y):
        return any(rx <= x < rx + rw and ry <= y < ry + rh
                   for rx, ry, rw, rh in (self._input_rects or []))

    def _watch_button(self, st):
        """Yeni basışın boş masaüstünde başlayıp başlamadığına bakar."""
        if st is None:
            return
        x, y, down = st
        if down and not self._btn_prev and not self._passive:
            busy = self.world.bodies.held is not None or (self.plow is not None and self.plow.grab is not None)
            # uygulama penceresinde başlayan basışa (metin seçme vb.) hiç dokunulmaz
            if not busy and not self._in_input(x, y) and \
                    is_desktop_point(x, y, self.world.window_rects_shown, self._wa):
                self._passive = True
                self._passive_held = False
                GLib.timeout_add(PASSIVE_MS, self._passive_poll)
        self._btn_prev = down

    def _passive_poll(self):
        st = self._pointer_state()
        bodies = self.world.bodies
        now = time.monotonic()
        if st is None or not st[2] or self.paused:
            # tuş bırakıldı: normal bırakma mantığı (hız -> fırlatma / düşme)
            if self._passive_held and bodies.held is not None:
                x, y = (st[0], st[1]) if st else (bodies.held.x, bodies.held.y)
                bodies.release(x, y, now)
                self._touch()
            self._passive = False
            self._passive_held = False
            return False
        x, y, _ = st
        if not self._passive_held and bodies.held is None and self.world.pile_at(x, y) is not None:
            if bodies.press(x, y, now):
                self._passive_held = True
        return True

    def _tick(self):
        now = time.monotonic()
        dt = min(0.1, now - self._last)
        self._last = now
        if self.paused:
            return True
        st = self._pointer_state()
        pointer = (st[0], st[1]) if st else None
        self._watch_button(st)
        self.world.step(dt, pointer)
        self._frame += 1
        if self._fade is not None:
            self._fade["t"] += dt
            if self._fade["t"] >= SEASON_FADE:
                self._switch_season(self._fade["to"])
            else:
                self._full_redraw = True
        if self.world.season == seasons.SPRING and self._frame % 2 == 0:
            self.world.dirty_rects.append(self.world.branch_box())     # dal salınımı
        plow = self.plow
        if plow is not None:
            plow.update(dt, pointer if plow.grab is not None else None)
            box = plow.bbox()
            elf = self.world.bodies.elf
            if elf is not None and plow.shown() and plow.surface_pile() is elf.pile():
                ex = elf.bbox(pad=0)
                if box[0] < ex[0] + ex[2] and ex[0] < box[0] + box[2]:
                    elf.hop()           # küreyici geçerken cüce kısa zıplar
            self.world.dirty_rects.append(box)
            if plow.last_box is not None and plow.last_box != box:
                self.world.dirty_rects.append(plow.last_box)
            plow.last_box = box
            if plow.done:
                self.plow = None
                self._last_plow_end = time.monotonic()
                self._reset_plow_timer()    # aralık ziyaret bitince başlar
        sl = self.sleigh
        if sl is not None:
            sl.update(dt, self._drop_gift)
            dirty = self.world.dirty_rects
            box = sl.bbox()
            dirty.append(box)
            if sl.last_box is not None and sl.last_box != box:
                dirty.append(sl.last_box)
            sl.last_box = box
            tb = sl.trail_box()
            if tb is not None:
                dirty.append(tb)
            if sl.done:
                self.sleigh = None
                minutes = int(self.prefs.get("santa_interval", 3))
                self._santa_due = time.monotonic() + minutes * 60 if minutes > 0 else None
        self._update_lights(now)
        if self.effects.active() or self.effects.boxes:
            self.effects.update(dt, self.world.dirty_rects)
        self._hidden = self.world.hidden_flakes(max(4.0, self.world.params.half))
        self._queue_dirty()
        return True

    # ------------------------------------------------------------------
    def _queue_dirty(self):
        """Yalnız değişen 32 px'lik karoları ve yığın alanlarını yeniden çizdirir."""
        w = self.overlay
        if self.world.layout_changed:
            self.world.layout_changed = False
            self._full_redraw = True
        if self._full_redraw:
            self._full_redraw = False
            w.queue_draw()
            return
        f = self.world.field
        cols = (w.screen_w + TILE - 1) // TILE
        rows = (w.screen_h + TILE - 1) // TILE
        if len(f):
            pad = max(6, int(self.world.params.half) + 2)
            # her parçanın önceki ve şimdiki konumunu kapsayan kutu en çok 2x2 karo tutar
            tx0 = np.clip(((np.minimum(f.x, f.prev_x) - pad) // TILE).astype(np.int64), 0, cols - 1)
            tx1 = np.clip(((np.maximum(f.x, f.prev_x) + pad) // TILE).astype(np.int64), 0, cols - 1)
            ty0 = np.clip(((np.minimum(f.y, f.prev_y) - pad) // TILE).astype(np.int64), 0, rows - 1)
            ty1 = np.clip(((np.maximum(f.y, f.prev_y) + pad) // TILE).astype(np.int64), 0, rows - 1)
            # pencere arkasında kalanlar ekranda değişiklik yapmaz
            onscreen = (np.maximum(f.y, f.prev_y) + pad > 0) & ~self._hidden
            ids = [ty * cols + tx for ty in (ty0, ty1) for tx in (tx0, tx1)]
            tiles = np.unique(np.concatenate([i[onscreen] for i in ids]))
        else:
            tiles = np.zeros(0, dtype=np.int64)
        all_tiles = np.union1d(tiles, self._prev_tiles)
        self._prev_tiles = tiles

        region = cairo.Region()
        # aynı satırdaki ardışık karoları birleştir
        if len(all_tiles):
            r = all_tiles // cols
            c = all_tiles % cols
            breaks = np.flatnonzero((np.diff(r) != 0) | (np.diff(c) != 1)) + 1
            for seg_r, seg_c in zip(np.split(r, breaks), np.split(c, breaks)):
                region.union(cairo.RectangleInt(int(seg_c[0]) * TILE, int(seg_r[0]) * TILE,
                                                int(len(seg_c)) * TILE, TILE))
        world = self.world
        for rect in world.dirty_rects:
            region.union(cairo.RectangleInt(*rect))
        world.dirty_rects = []
        for pile in world.order + [world.floor]:
            if pile.dirty:
                region.union(cairo.RectangleInt(*pile.bounds()))
                pile.dirty = False
        if not region.is_empty():
            w.queue_draw_region(region)

    def _on_draw(self, cr: cairo.Context):
        self.renderer.ensure_sprites(cr.get_target())
        self.renderer.ensure_season(cr.get_target())
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        if self.paused:
            return False
        fade = self._fade
        if fade is not None:
            # mevsim geçişi: eski mevsimin her şeyi birlikte solar
            cr.push_group()
            self._draw_scene(cr)
            cr.pop_group_to_source()
            cr.paint_with_alpha(max(0.0, 1.0 - fade["t"] / SEASON_FADE))
            return False
        self._draw_scene(cr)
        return False

    def _draw_scene(self, cr: cairo.Context):
        cr.set_operator(cairo.OPERATOR_OVER)
        x0, y0, x1, y1 = cr.clip_extents()
        world = self.world
        sw, sh = self.overlay.screen_w, self.overlay.screen_h
        for pile in world.order + [world.floor]:
            bx, by, bw, bh = pile.bounds()
            if bx < x1 and bx + bw > x0 and by < y1 and by + bh > y0:
                cr.save()
                # yığın yalnız kendisinden üstteki pencerelerin arkasında kalır
                self.renderer.clip_outside(cr, pile.occluders, sw, sh)
                self.renderer.draw_pile(cr, pile)
                cr.restore()
        if world.season == seasons.SPRING:
            bx, by, bw, bh = world.branch_box()
            if bx < x1 and bx + bw > x0 and by < y1 and by + bh > y0:
                cr.save()
                self.renderer.clip_outside(cr, world.window_rects_shown, sw, sh)
                self.renderer.draw_branch(cr, world.branch_anchor, world.branch_angle())
                cr.restore()
        if self.lights.chains:
            self.lights.draw(cr, self._lights_clip)
        bodies = world.bodies
        moving = []
        for b in bodies.items:
            if b.state != REST:
                moving.append(b)
                continue
            pile = bodies.surface_pile(b)
            if pile is None or not pile.shown:
                continue
            bx, by, bw, bh = b.draw_box()
            if not (bx < x1 and bx + bw > x0 and by < y1 and by + bh > y0):
                continue
            cr.save()
            # duran gövde, bağlı olduğu yüzey gibi üstteki pencerelerin arkasında kalır
            self.renderer.clip_outside(cr, pile.occluders, sw, sh)
            self._draw_body(cr, b, True)
            cr.restore()
        elf = bodies.elf
        if elf is not None:
            pile = elf.pile()
            cr.save()
            if pile is not None:
                self.renderer.clip_outside(cr, pile.occluders, sw, sh)
            elf.draw(cr)
            cr.restore()
        plow = self.plow
        if plow is not None and plow.shown():
            pile = plow.surface_pile()
            cr.save()
            if pile is not None:
                self.renderer.clip_outside(cr, pile.occluders, sw, sh)
            render.draw_plow(cr, plow, self.renderer)
            cr.restore()
        # kızak, parıltı ve sürprizler de pencerelerin arkasından geçer
        if self.sleigh is not None or self.effects.active():
            cr.save()
            self.renderer.clip_outside(cr, world.window_rects_shown, sw, sh)
            if self.sleigh is not None:
                self.sleigh_art.ensure(cr.get_target())
                self.sleigh_art.draw(cr, self.sleigh)
            self.effects.draw(cr)
            cr.restore()
        # düşen taneler ve parçacıklar bütün pencerelerin arkasından geçer
        cr.save()
        self.renderer.clip_outside(cr, world.window_rects_shown, sw, sh)
        self.renderer.draw_flakes(cr, world.field, ~world.hidden_flakes(world.params.half))
        cr.restore()
        # tutulan ya da uçan gövdeler ve saçılan süsler en önde
        for b in moving:
            self._draw_body(cr, b, False)
        for p in bodies.debris:
            render.draw_debris(cr, p)

    def _draw_body(self, cr, b, resting):
        dx = b.shake_dx()
        if dx:
            cr.save()
            cr.translate(dx, 0)
        if b.kind == GIFT:
            santa.draw_gift(cr, b, resting)
        elif b.kind == BALL and self.world.season == seasons.AUTUMN:
            self.renderer.draw_heap(cr, b, resting)
        elif b.kind == BALL:
            render.draw_ball(cr, b, resting)
        else:
            render.draw_snowman(cr, b, resting)
        if dx:
            cr.restore()


def parse_args(argv=None):
    p = argparse.ArgumentParser(prog="desktop-snow",
                                description="Interactive snowfall overlay for GNOME on X11")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    p.add_argument("--intensity", type=float, default=None,
                   help="snow intensity 0.2-2 (default: saved setting, initially 1)")
    p.add_argument("--fps", type=int, default=30, help="frames per second (default 30)")
    p.add_argument("--max-window-pile", type=float, default=30.0,
                   help="max snow height on window edges in px (default 30)")
    p.add_argument("--max-ground-pile", type=float, default=70.0,
                   help="max snow height at the screen bottom in px (default 70)")
    p.add_argument("--plow", action="store_true", help="send the snowplow now")
    p.add_argument("--santa-now", action="store_true", help="send Santa's sleigh now (winter only)")
    p.add_argument("--wind", choices=wind_mod.STRENGTHS, help="wind strength: off, light (default) or strong")
    p.add_argument("--wind-dir", choices=wind_mod.DIRECTIONS,
                   help="wind direction: left, right or auto (default; slowly changing with short gusts)")
    p.add_argument("--season", choices=seasons.CHOICES,
                   help="winter (snow), autumn (leaves), spring (cherry blossoms) or auto (by month)")
    p.add_argument("--pause", action="store_true", help="pause: hide everything and stop (CPU ~0)")
    p.add_argument("--resume", action="store_true", help="resume after --pause")
    p.add_argument("--toggle", action="store_true", help="toggle pause/resume")
    p.add_argument("--quit", action="store_true", help="quit the running instance")
    p.add_argument("--ignore-fullscreen", action="store_true",
                   help="keep snowing over fullscreen windows (testing)")
    a = p.parse_args(argv)
    if a.intensity is not None:
        a.intensity = float(min(2.0, max(0.2, a.intensity)))
    a.fps = int(min(60, max(10, a.fps)))
    a.max_window_pile = float(min(120.0, max(2.0, a.max_window_pile)))
    a.max_ground_pile = float(min(300.0, max(2.0, a.max_ground_pile)))
    return a


def main(argv=None):
    args = parse_args(argv)
    commands = [c for c, on in (("plow", args.plow), ("santa", args.santa_now), ("pause", args.pause), ("resume", args.resume),
                                 ("toggle", args.toggle), ("quit", args.quit)) if on]
    if args.season:
        commands.insert(0, "season:" + args.season)
    if args.wind:
        commands.append("wind:" + args.wind)
    if args.wind_dir:
        commands.append("wind-dir:" + args.wind_dir)
    instance = single.Instance()
    if not instance.acquire():
        # zaten çalışıyor: komutu ilettikten sonra çık
        if not single.send(commands):
            print("desktop-snow: already running (could not send command)", file=sys.stderr)
        return 0
    if args.quit:
        return 0
    display = Gdk.Display.get_default()
    if display is None or "X11" not in type(display).__name__:
        print("desktop-snow: an X11 session is required (Wayland is not supported)", file=sys.stderr)
        return 1
    app = SnowApp(Settings(intensity=1.0, fps=args.fps,
                           ignore_fullscreen=args.ignore_fullscreen,
                           window_max_height=args.max_window_pile,
                           floor_max_height=args.max_ground_pile),
                  cli_intensity=args.intensity)
    app.instance = instance
    instance.listen(app.command)
    for cmd in commands:
        if cmd in ("plow", "santa"):
            GLib.timeout_add(1500, lambda c=cmd: (app.command(c), False)[1])
        elif cmd in ("toggle", "pause", "resume"):
            app.command(cmd)
        elif cmd.startswith("season:"):
            app.prefs["season"] = cmd.split(":", 1)[1]
            prefs_mod.save(app.prefs)
        elif cmd.startswith(("wind:", "wind-dir:")):
            app.command(cmd)        # ayarlara yazılır, rüzgâr hemen değişir
    app.run()
    return 0
