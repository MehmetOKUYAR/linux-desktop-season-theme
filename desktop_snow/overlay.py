"""Tam ekran, şeffaf, tıklamaları geçiren, odak almayan katman penceresi."""
import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gtk  # noqa: E402


class Overlay(Gtk.Window):
    def __init__(self, draw_cb):
        # POPUP = override-redirect: pencere yöneticisi yönetmez; görev çubuğunda
        # görünmez, tüm çalışma alanlarında durur, odak almaz, en üst katmandadır.
        super().__init__(type=Gtk.WindowType.POPUP)
        self.set_title("desktop-snow")
        self.set_app_paintable(True)
        self.set_accept_focus(False)
        self.set_focus_on_map(False)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_keep_above(True)

        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual is not None and screen.is_composited():
            self.set_visual(visual)
        else:
            print("desktop-snow: warning: no RGBA visual/compositing, transparency may not work")

        geo = self._monitor_geometry()
        self.screen_w, self.screen_h = geo.width, geo.height
        self.move(geo.x, geo.y)
        self.set_default_size(geo.width, geo.height)
        self.resize(geo.width, geo.height)

        # Fare olayları yalnız input shape bölgesinde (kar yığınları, toplar) gelir
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK
                        | Gdk.EventMask.POINTER_MOTION_MASK)
        self.connect("draw", lambda _w, cr: draw_cb(cr))
        self.connect("realize", self._on_realize)

    def _monitor_geometry(self):
        display = Gdk.Display.get_default()
        mon = display.get_primary_monitor() or display.get_monitor(0)
        return mon.get_geometry()

    def _on_realize(self, _w):
        self.make_click_through()

    def make_click_through(self):
        """Boş input shape: bütün fare olayları alttaki pencerelere gider."""
        self.input_shape_combine_region(cairo.Region())
        gdk_win = self.get_window()
        if gdk_win is not None:
            gdk_win.input_shape_combine_region(cairo.Region(), 0, 0)

    def set_input_region(self, region):
        """Tıklama yakalanan bölge; dışındaki tıklamalar alttaki pencerelere geçer."""
        gdk_win = self.get_window()
        if gdk_win is not None:
            gdk_win.input_shape_combine_region(region, 0, 0)

    def keep_on_top(self):
        gdk_win = self.get_window()
        if gdk_win is not None and self.get_visible():
            gdk_win.raise_()
