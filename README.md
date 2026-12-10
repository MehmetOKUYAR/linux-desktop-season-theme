# desktop-snow

[Türkçe](README.tr.md)

Interactive snowfall for the GNOME desktop on X11. Snow falls behind your windows, piles
up on window title bars and along the bottom of the screen, and slides off when a window
is moved, minimized or closed. Roll snowballs, stack them into snowmen and watch a small
snowplow clear the piles. The overlay never takes focus: clicks go straight through to
your applications.

![demo](docs/demo.gif)

## Features

- Snow piles up on the visible top edge of every window (client-side decorations are
  handled) and on the bottom of the screen, above the dock.
- Snow never falls through windows; piles hidden behind other windows are not drawn.
- Moving, minimizing or closing a window drops its snow.
- The mouse pointer pushes piled snow around.
- Hold the left button on snow and drag to roll a snowball (up to ~60 px radius). Release
  fast to throw it, slowly to drop it.
- Stack three balls to build a snowman (eyes, carrot nose, buttons, twig arms, scarf).
  Double-click a ball or snowman to break it up. Snowmen are remembered between sessions.
- A snowplow visits every few minutes, pushes the snow around, dumps it at the edge and
  hops down to lower surfaces. It also comes when a pile gets too high. Drag it anywhere,
  click it to turn it around. It can knock snowmen down (optional).
- Snow melts slowly; snowfall pauses over fullscreen windows and while the screen is locked.
- Pause/Resume from the tray: everything is hidden and frozen (no CPU use) and comes back
  exactly as it was.
- Tray menu, start at login, single instance, low CPU use.

## Requirements

- Ubuntu 22.04 or 24.04 (or another Debian-based distribution with GNOME).
- **An X11 session.** It does not work on Wayland. On the login screen click the gear
  icon and choose **"Ubuntu on Xorg"**. Check with `echo $XDG_SESSION_TYPE` (should print `x11`).
- A compositing window manager (GNOME Shell is one).
- For the tray icon on GNOME: the AppIndicator extension (`gnome-shell-extension-appindicator`,
  enabled by default on Ubuntu).

## Install (.deb)

Download `desktop-snow_1.0.1_all.deb` from the [latest release](https://github.com/MehmetOKUYAR/desktop-snow/releases/latest), then:

```bash
sha256sum -c SHA256SUMS            # optional: verify the download
sudo apt install ./desktop-snow_1.0.1_all.deb
desktop-snow &
```

Or open **Desktop Snow** from the applications menu. On first run it adds itself to
`~/.config/autostart` so it starts at login; turn this off from the tray menu.

## Run from source

```bash
sudo apt install python3-gi python3-gi-cairo python3-cairo python3-numpy \
    gir1.2-gtk-3.0 gir1.2-wnck-3.0 gir1.2-ayatanaappindicator3-0.1 x11-utils
git clone https://github.com/MehmetOKUYAR/desktop-snow.git
cd desktop-snow
./desktop-snow
```

Build the package yourself with `./packaging/build-deb.sh` (no root needed; the result
lands in `dist/`).

## Usage

| Command | What it does |
|---|---|
| `desktop-snow` | start (or resume the running instance) |
| `desktop-snow --intensity 0.5` | lighter snow (0.2 to 2) |
| `desktop-snow --fps 24` | lower frame rate, less CPU |
| `desktop-snow --max-window-pile 30 --max-ground-pile 70` | pile height limits in px |
| `desktop-snow --plow` | send the snowplow now |
| `desktop-snow --pause` | pause: hide everything and stop |
| `desktop-snow --resume` | resume where it left off |
| `desktop-snow --toggle` | pause or resume |
| `desktop-snow --quit` | quit |
| `desktop-snow --version` | print the version |

Only one instance runs; a second call passes its command to the running one.

**Tray menu:** Pause/Resume (hides and freezes everything; the state is kept across
restarts), Snowfall (only stops new snow; piles, snowmen and the snowplow stay), Intensity (Low/Medium/High), Snowplow interval
(1/2/5 min, Off), Come when snow piles up, Snowplow knocks down snowmen, Send the
snowplow now, Clear snow, Clear snowmen, Start at login, Quit. The menu follows the
system language (English or Turkish).

## Settings and files

| Path | Content |
|---|---|
| `~/.config/desktop-snow/settings.json` | tray menu choices |
| `~/.config/desktop-snow/state.json` | saved snowmen and snowballs |
| `~/.config/autostart/desktop-snow.desktop` | start at login |

## Uninstall

```bash
desktop-snow --quit
sudo apt remove desktop-snow
rm -r ~/.config/desktop-snow ~/.config/autostart/desktop-snow.desktop   # optional: your settings
```

## Performance

About 5–8% of one CPU core and 60–70 MB of RAM at the default settings (30 fps) on a
1080p screen. Use `--fps 24` or a lower intensity to reduce it further. Only changed parts
of the screen are redrawn.

## FAQ

**Nothing appears.** Make sure you are on X11 (`echo $XDG_SESSION_TYPE`). On Wayland the
program exits with a message.

**Snow stopped falling.** A fullscreen window (video, game) or the lock screen pauses it.
Also check *Pause/Resume* and *Snowfall* in the tray menu.

**There is no tray icon.** Enable the AppIndicator extension, or control the app with the
command line options above.

**Can I click through the snow?** Yes. Clicks are only caught on piled snow, snowballs,
snowmen and the snowplow; everywhere else they reach the window underneath.

**Does it work with multiple monitors?** It covers the whole X screen; it is mostly tested
on a single monitor.

## License

MIT, see [LICENSE](LICENSE).

Demo background: Ubuntu default wallpaper (`warty-final-ubuntu.png`) © Canonical Ltd,
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The demo GIF and screenshot
in `docs/` are shared under the same license.
