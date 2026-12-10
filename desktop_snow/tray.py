"""Tepsi simgesi (AyatanaAppIndicator3) ve Türkçe menü."""
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk  # noqa: E402

from .i18n import _  # noqa: E402
from .seasons import CHOICES as SEASONS, resolve  # noqa: E402

SANTA_INTERVALS = (1, 3, 5, 10, 0)     # dakika; 0 = kapalı
WIND_LABELS = (("off", "off"), ("light", "wind_light"), ("strong", "wind_strong"))
WIND_DIRS = (("left", "left"), ("right", "right"), ("auto", "auto"))
LIGHT_STYLES = (("multi", "multi"), ("warm", "warm"))
from .prefs import INTENSITY_LEVELS, PLOW_INTERVALS, REPO_DIR  # noqa: E402

try:
    gi.require_version("AyatanaAppIndicator3", "0.1")
    from gi.repository import AyatanaAppIndicator3 as AppIndicator  # noqa: E402
except (ValueError, ImportError):
    AppIndicator = None


class Tray:
    """Menüden gelen istekleri app'e iletir; app durumu değiştikçe menüyü eşitler."""

    def __init__(self, app):
        self.app = app
        self._syncing = False
        self.indicator = None
        if AppIndicator is None:
            print("desktop-snow: AyatanaAppIndicator3 not found, tray icon disabled")
            return
        # GNOME tepsi eklentisi tema yolundaki adı çözemiyor; mutlak dosya yolu veriyoruz
        self.indicator = AppIndicator.Indicator.new(
            "desktop-snow", self._icon_path(),
            AppIndicator.IndicatorCategory.APPLICATION_STATUS)
        self.indicator.set_title(_("title"))
        self.indicator.set_status(AppIndicator.IndicatorStatus.ACTIVE)
        self.indicator.set_menu(self._build_menu())

    def _icon_path(self):
        # duraklatılınca soluk ikon
        name = "desktop-snow-tray-paused.svg" if self.app.prefs.get("paused") else "desktop-snow-tray.svg"
        return str(REPO_DIR / "data" / name)

    def _build_menu(self):
        menu = Gtk.Menu()
        prefs = self.app.prefs

        # En üstte: her şeyi gizleyip donduran Duraklat / Devam et
        self.pause_item = Gtk.MenuItem(label=_("resume") if prefs.get("paused") else _("pause"))
        self.pause_item.connect("activate", lambda *_: self.app.command("toggle"))
        menu.append(self.pause_item)
        menu.append(Gtk.SeparatorMenuItem())

        season_item = Gtk.MenuItem(label=_("season"))
        sub = Gtk.Menu()
        group = None
        self.season_items = []
        for name in SEASONS:
            it = Gtk.RadioMenuItem.new_with_label_from_widget(group, _(name))
            group = it
            it.set_active(prefs.get("season", "winter") == name)
            it.connect("toggled", self._on_season, name)
            sub.append(it)
            self.season_items.append((it, name))
        season_item.set_submenu(sub)
        menu.append(season_item)

        santa_item = Gtk.MenuItem(label=_("santa"))
        sub = Gtk.Menu()
        group = None
        self.santa_items = []
        for minutes in SANTA_INTERVALS:
            label = _("off") if minutes == 0 else _("minutes").format(minutes)
            it = Gtk.RadioMenuItem.new_with_label_from_widget(group, label)
            group = it
            it.set_active(int(prefs.get("santa_interval", 3)) == minutes)
            it.connect("toggled", self._on_santa_interval, minutes)
            sub.append(it)
            self.santa_items.append((it, minutes))
        sub.append(Gtk.SeparatorMenuItem())
        now_item = Gtk.MenuItem(label=_("santa_now"))
        now_item.connect("activate", lambda *_a: self.app.command("santa"))
        sub.append(now_item)
        santa_item.set_submenu(sub)
        menu.append(santa_item)

        # Işıklar (yalnız kışın yanar): aç-kapat ve stil
        lights_item = Gtk.MenuItem(label=_("lights"))
        sub = Gtk.Menu()
        self.lights_on_item = Gtk.CheckMenuItem(label=_("lights_on"))
        self.lights_on_item.set_active(bool(prefs.get("lights", True)))
        self.lights_on_item.connect("toggled", self._on_lights)
        sub.append(self.lights_on_item)
        sub.append(Gtk.SeparatorMenuItem())
        self.style_items = self._radio_group(sub, LIGHT_STYLES, prefs.get("lights_style", "multi"),
                                             self._on_lights_style)
        lights_item.set_submenu(sub)
        menu.append(lights_item)

        # Rüzgâr: güç ve yön
        wind_item = Gtk.MenuItem(label=_("wind"))
        sub = Gtk.Menu()
        self.wind_items = self._radio_group(sub, WIND_LABELS, prefs.get("wind", "light"), self._on_wind)
        sub.append(Gtk.SeparatorMenuItem())
        self.wind_dir_items = self._radio_group(sub, WIND_DIRS, prefs.get("wind_dir", "auto"), self._on_wind_dir)
        wind_item.set_submenu(sub)
        menu.append(wind_item)

        self.snow_item = Gtk.CheckMenuItem(label=self._fall_label())
        self.snow_item.set_active(prefs["enabled"])
        self.snow_item.connect("toggled", self._on_snow)
        menu.append(self.snow_item)

        level_item = Gtk.MenuItem(label=_("intensity"))
        sub = Gtk.Menu()
        group = None
        self.level_items = []
        for name, value in INTENSITY_LEVELS:
            it = Gtk.RadioMenuItem.new_with_label_from_widget(group, _(name))
            group = it
            it.set_active(abs(prefs["intensity"] - value) < 0.05)
            it.connect("toggled", self._on_level, value)
            sub.append(it)
            self.level_items.append((it, value))
        level_item.set_submenu(sub)
        menu.append(level_item)

        iv_item = Gtk.MenuItem(label=_("plow_interval"))
        sub = Gtk.Menu()
        group = None
        for name, minutes in PLOW_INTERVALS:
            label = _("off") if name == "off" else _("minutes").format(name)
            it = Gtk.RadioMenuItem.new_with_label_from_widget(group, label)
            group = it
            it.set_active(int(prefs.get("plow_interval", 2)) == minutes)
            it.connect("toggled", self._on_interval, minutes)
            sub.append(it)
        iv_item.set_submenu(sub)
        menu.append(iv_item)

        self.heavy_item = Gtk.CheckMenuItem(label=_("plow_on_heavy"))
        self.heavy_item.set_active(bool(prefs.get("plow_on_heavy", True)))
        self.heavy_item.connect("toggled", self._on_heavy)
        menu.append(self.heavy_item)

        self.smash_item = Gtk.CheckMenuItem(label=_("plow_smash"))
        self.smash_item.set_active(bool(prefs.get("plow_smash", True)))
        self.smash_item.connect("toggled", self._on_smash)
        menu.append(self.smash_item)

        menu.append(Gtk.SeparatorMenuItem())
        for label, cb in ((_("send_plow"), lambda *_: self.app.command("plow")),
                          (_("clear_snow"), lambda *_: self.app.command("clear-snow")),
                          (_("clear_snowmen"), lambda *_: self.app.command("clear-snowmen"))):
            it = Gtk.MenuItem(label=label)
            it.connect("activate", cb)
            menu.append(it)

        menu.append(Gtk.SeparatorMenuItem())
        self.auto_item = Gtk.CheckMenuItem(label=_("autostart"))
        self.auto_item.set_active(prefs["autostart"])
        self.auto_item.connect("toggled", self._on_autostart)
        menu.append(self.auto_item)

        quit_item = Gtk.MenuItem(label=_("quit"))
        quit_item.connect("activate", lambda *_: self.app.command("quit"))
        menu.append(quit_item)
        menu.show_all()
        return menu

    @staticmethod
    def _radio_group(sub, options, current, cb):
        group, items = None, []
        for value, key in options:
            it = Gtk.RadioMenuItem.new_with_label_from_widget(group, _(key))
            group = it
            it.set_active(current == value)
            it.connect("toggled", cb, value)
            sub.append(it)
            items.append((it, value))
        return items

    # --- menü olayları ----------------------------------------------------
    def _on_lights(self, item):
        if not self._syncing:
            self.app.set_lights(item.get_active())

    def _on_lights_style(self, item, value):
        if item.get_active() and not self._syncing:
            self.app.set_lights_style(value)

    def _on_wind(self, item, value):
        if item.get_active() and not self._syncing:
            self.app.set_wind(value)

    def _on_wind_dir(self, item, value):
        if item.get_active() and not self._syncing:
            self.app.set_wind_dir(value)

    def _on_snow(self, item):
        if not self._syncing:
            self.app.set_enabled(item.get_active())

    def _fall_label(self):
        """Yağış maddesinin adı mevsime göre: kar, yaprak ya da petal."""
        season = resolve(self.app.prefs.get("season", "winter"))
        return _({"autumn": "snowfall_autumn", "spring": "snowfall_spring"}.get(season, "snowfall"))

    def _on_santa_interval(self, item, minutes):
        if item.get_active() and not self._syncing:
            self.app.set_santa_interval(minutes)

    def _on_season(self, item, name):
        if item.get_active() and not self._syncing:
            self.app.set_season(name)

    def _on_level(self, item, value):
        if item.get_active() and not self._syncing:
            self.app.set_intensity(value)

    def _on_interval(self, item, minutes):
        if item.get_active() and not self._syncing:
            self.app.set_plow_interval(minutes)

    def _on_smash(self, item):
        if not self._syncing:
            self.app.set_plow_smash(item.get_active())

    def _on_heavy(self, item):
        if not self._syncing:
            self.app.set_plow_on_heavy(item.get_active())

    def _on_autostart(self, item):
        if not self._syncing:
            self.app.set_autostart(item.get_active())

    def sync(self):
        """Komutla değişen durumu menüye yansıtır."""
        if self.indicator is None:
            return
        self._syncing = True
        self.snow_item.set_active(self.app.prefs["enabled"])
        self.snow_item.set_label(self._fall_label())
        for it, name in self.season_items:
            it.set_active(self.app.prefs.get("season", "winter") == name)
        prefs = self.app.prefs
        self.lights_on_item.set_active(bool(prefs.get("lights", True)))
        for items, key in ((self.style_items, "lights_style"), (self.wind_items, "wind"),
                           (self.wind_dir_items, "wind_dir")):
            for it, value in items:
                it.set_active(prefs.get(key) == value)
        paused = bool(self.app.prefs.get("paused"))
        self.pause_item.set_label(_("resume") if paused else _("pause"))
        self.indicator.set_icon_full(self._icon_path(), _("resume") if paused else _("title"))
        self._syncing = False
