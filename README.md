# Ubuntu Snow Theme — Desktop Snow, Christmas Lights & Santa for Linux

An interactive Ubuntu snow theme that puts snow on your Linux desktop and lets it pile up on your windows.

This is a desktop snow effect for Ubuntu / GNOME: snow falls behind your windows and settles
on their top edges, you can roll snowballs and build snowmen, a little snowplow clears the
piles, Santa's sleigh drops presents and Christmas lights glow along the top of the screen.
Autumn leaves and spring cherry blossoms are included for the rest of the year. Think of it
as a modern xsnow alternative for a compositing GNOME desktop on X11.

The repository is called `linux-desktop-season-theme`; the app, the command and the Debian
package are called `desktop-snow`.

[![Latest release](https://img.shields.io/github/v/release/MehmetOKUYAR/linux-desktop-season-theme)](https://github.com/MehmetOKUYAR/linux-desktop-season-theme/releases/latest)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Platform: Linux | X11](https://img.shields.io/badge/platform-Linux%20%7C%20X11-lightgrey)
![Python 3](https://img.shields.io/badge/python-3-3776AB?logo=python&logoColor=white)

[Türkçe](README.tr.md)

![Snow piling up on windows on the Ubuntu desktop, with a snowman and a snowplow](docs/demo.gif)

## Features

- Snow that piles up on window title bars and the bottom of the screen, and slides off when a window moves
- Snowballs and snowmen you build with the mouse
- Living snowmen that wave, blink and follow the mouse pointer with their eyes
- A little snowplow that clears the piles
- Santa's sleigh dropping presents, and a Christmas elf who carries the extra ones away
- Christmas lights along the top of the screen and on your windows
- Wind: off, light or strong, left, right or changing on its own
- Autumn leaves and spring cherry blossoms (or *Auto* by month)
- Clicks pass through to your apps; low CPU use; English and Turkish tray menu

**[Download the .deb](https://github.com/MehmetOKUYAR/linux-desktop-season-theme/releases/latest)**, then:

```bash
sudo apt install ./desktop-snow_1.4.0_all.deb && desktop-snow &
```

If you want snow on your Linux desktop this winter, desktop-snow is a small desktop snow
effect that lives on top of your windows without getting in the way. Clicks pass straight
through to your applications, and the overlay never takes focus. It makes a quiet
winter or holiday desktop decoration, for example an Ubuntu Christmas desktop.

## Feature details

- **Snowfall for GNOME** that falls behind your windows and settles on the visible top edge
  of every window (client-side decorations handled) and along the bottom of the screen,
  above the dock.
- Snow never falls through windows; piles hidden behind other windows are not drawn.
- Moving, minimizing or closing a window makes its snow slide off.
- The mouse pointer pushes piled snow around.
- **Snowballs:** hold the left button on snow and drag to roll a ball (up to ~60 px radius).
  Release fast to throw it, slowly to drop it.
- **Snowmen:** stack three balls to build a snowman with eyes, a carrot nose, buttons, twig
  arms and a scarf. They sway their arms, wave now and then, blink, and turn their eyes and
  head towards the mouse pointer. Double-click to break one up. Snowmen are remembered
  between sessions.
- **Snowplow:** visits every few minutes, pushes the snow, dumps it at the edge and hops down
  to lower surfaces. It also comes when a pile gets too high. Drag it anywhere, click it to
  turn it around. It can knock snowmen down (optional).
- **Pause / Resume** from the tray: everything is hidden and frozen (no CPU use) and comes
  back exactly as it was.
- Snow melts slowly; snowfall pauses over fullscreen windows and while the screen is locked.
- **Seasons:** winter snow, autumn leaves or spring cherry blossoms, or *Auto* by month.
- **Santa's sleigh drops presents** in winter: click a present for confetti, a snow shower,
  a hat or scarf for your snowman, or a "Happy New Year!" greeting. Unopened extra presents
  are carried away by a little elf.
- **Christmas lights** in winter: softly glowing bulbs hang along the top of the screen and
  lie on the snow on your biggest windows (multicolor or warm white).
- **Wind:** off, light or strong, blowing left, right or changing on its own with gusts.
- Tray menu (English or Turkish), start at login, single instance, low CPU use.

## Install on Ubuntu / Debian (.deb)

Used on **Ubuntu 22.04** (GNOME, Xorg); the package installs and starts on **Ubuntu 24.04**
(use the Xorg session there). It should also work on **Debian** with GNOME on Xorg and on
**Linux Mint (X11)**, but those are untested.

1. Download `desktop-snow_1.4.0_all.deb` and `SHA256SUMS` from the
   [latest release](https://github.com/MehmetOKUYAR/linux-desktop-season-theme/releases/latest).
2. Install and start it:

```bash
sha256sum -c SHA256SUMS            # optional: verify the download
sudo apt install ./desktop-snow_1.4.0_all.deb
desktop-snow &
```

You can also open **Desktop Snow** from the applications menu. On first run it adds itself
to `~/.config/autostart` so the snow starts at login; turn this off from the tray menu.

### Run from source

```bash
sudo apt install python3-gi python3-gi-cairo python3-cairo python3-numpy \
    gir1.2-gtk-3.0 gir1.2-wnck-3.0 gir1.2-ayatanaappindicator3-0.1 x11-utils
git clone https://github.com/MehmetOKUYAR/linux-desktop-season-theme.git
cd linux-desktop-season-theme
./desktop-snow
```

Build the package yourself with `./packaging/build-deb.sh` (no root needed; the result lands
in `dist/`).

## Usage (snowballs, snowmen, snowplow)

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
| `desktop-snow --santa-now` | send Santa's sleigh now (winter only) |
| `desktop-snow --season autumn` | switch season: `winter`, `autumn`, `spring` or `auto` |
| `desktop-snow --wind strong` | wind strength: `off`, `light` (default) or `strong` |
| `desktop-snow --wind-dir left` | wind direction: `left`, `right` or `auto` (default) |
| `desktop-snow --quit` | quit |
| `desktop-snow --version` | print the version |

Only one instance runs; a second call passes its command to the running one.

- **Roll a snowball:** press and hold on piled snow, drag, release.
- **Build a snowman:** drop a ball on top of another; the third ball makes a snowman.
- **Move things:** grab a resting ball, a snowman or the snowplow and drop it elsewhere.
- **Break up:** double-click a ball or a snowman.

![Snowmen waving and following the mouse pointer with their eyes on the Ubuntu desktop](docs/snowman.gif)

## Seasons (winter snow, autumn leaves, spring cherry blossoms)

Pick a season from the tray menu (*Season*) or with `--season`. The choice is remembered.
When you switch, the current piles fade out and the new season starts falling. Winter is the
default.

| Season | What you get |
|---|---|
| **Winter** | snow, snowballs, snowmen and the snowplow (everything above) |
| **Autumn** | red, orange, yellow and brown leaves tumble and sway down and pile up on windows; a fast mouse blows them around; press and drag on leaves to rake a leaf pile, click a pile to scatter it; a green leaf blower clears the piles |
| **Spring** | a cherry branch hangs from the top-right corner and sways; pink petals drift sideways and leave a thin carpet that slowly fades; shake the mouse near the branch to shake more petals loose |
| **Auto** | December–February winter, March–May spring, September–November autumn; June–August also uses spring |

Snowmen and leaf piles are saved separately, so switching seasons does not lose them.

![Autumn leaves piling up on windows on the Ubuntu desktop](docs/autumn.gif)
![Spring cherry blossom branch and falling petals on the Ubuntu desktop](docs/spring.gif)

## Santa's sleigh and presents

In winter (and in *Auto* during winter months) Santa's sleigh visits every 3 minutes (the first
time about a minute after start) for 20–30 seconds: it flies across above your windows, leaves
the screen and comes back from the same side at a different height. Every second visit it drops 1–3 presents. Click a present to open it: confetti, a short snow shower, a hat or a new scarf for
the nearest snowman (kept), or "Happy New Year!". Click the sleigh and Santa waves and drops
one more. Up to 5 unopened presents stay on screen: when there are more, or a present waits
10 minutes, a little Christmas elf walks in and carries the oldest one away (click him and he
drops it and runs). The snowplow pushes presents aside instead of crushing them.
Change how often Santa comes, or send him now, from the *Santa* tray submenu.

![Santa's sleigh with reindeer dropping presents on the Ubuntu desktop](docs/santa.gif)

## Christmas lights and wind

In winter a string of small Christmas lights hangs in curved swags along the top of the
screen, just below the panel and behind your windows, and a short string lies on the snow on
top of the four biggest visible windows. The bulbs fade slowly in waves and patterns instead of
blinking. Turn them off or switch between *Multicolor* and *Warm white* in the *Lights* tray
submenu. Santa's sleigh flies below the string.

The *Wind* tray submenu sets the strength (Off, Light, Strong) and the direction (Left, Right,
Auto). With *Auto* the wind turns and changes strength slowly, with an occasional gust. Snow,
leaves and petals drift with it, and the cherry branch and the lights sway. The default is
Light and Auto.

![Christmas lights and windblown snow on the Ubuntu desktop](docs/lights.gif)

## Tray menu

Pause/Resume (hides and freezes everything; kept across restarts), Season (Winter, Autumn,
Spring, Auto), Santa (every 1/3/5/10 min or Off, Send Santa now), Lights (On, Multicolor
or Warm white), Wind (Off/Light/Strong, Left/Right/Auto), Snowfall (named Falling leaves or Falling petals in autumn and spring) (only stops new
snow; piles, snowmen and the snowplow stay), Intensity (Low/Medium/High), Snowplow interval
(1/2/5 min, Off), Come when snow piles up, Snowplow knocks down snowmen, Send the snowplow
now, Clear snow, Clear snowmen, Start at login, Quit. The menu follows the system language.

Settings and saved snowmen are stored in your home folder:

| Path | Content |
|---|---|
| `~/.config/desktop-snow/settings.json` | tray menu choices |
| `~/.config/desktop-snow/state.json` | saved snowmen and snowballs |
| `~/.config/autostart/desktop-snow.desktop` | start at login |

## Requirements (X11 / Xorg — Wayland not supported)

- Ubuntu 22.04, Ubuntu 24.04 or another Debian-based distribution with GNOME.
- **An X11 (Xorg) session.** Wayland is not supported, because a Wayland app cannot place a
  click-through overlay above other windows or read their positions.
- A compositing window manager (GNOME Shell is one).
- For the tray icon on GNOME: the AppIndicator extension (`gnome-shell-extension-appindicator`,
  enabled by default on Ubuntu).

**How to switch to Xorg:** log out, click your user name, then click the gear icon in the
bottom-right corner and choose **"Ubuntu on Xorg"** (or "GNOME on Xorg"). Log in. Check with
`echo $XDG_SESSION_TYPE`; it should print `x11`.

## Performance (CPU / RAM)

About 10% of one CPU core and 60–70 MB of RAM at the default settings (30 fps) on a 1080p
screen, including the Christmas lights and Santa's visits, and about 0% while paused. Use `--fps 24` or a lower intensity to reduce it further.
Only the changed parts of the screen are redrawn.

## FAQ

**How do I get snow on my Ubuntu desktop?**
Install the `.deb` from the [latest release](https://github.com/MehmetOKUYAR/linux-desktop-season-theme/releases/latest)
and run `desktop-snow`, or start *Desktop Snow* from the applications menu. You need an Xorg session.

**Is it an xsnow alternative?**
Yes. Like xsnow it puts falling snow on your desktop, and in addition snow settles on the visible top edge of each window and
on the bottom of the screen, slides off when you move a window, and works with a compositing
GNOME desktop.

**Does it work on Wayland?**
No. The program exits with a message on Wayland. Switch to "Ubuntu on Xorg" on the login
screen (see [Requirements](#requirements-x11--xorg--wayland-not-supported)).

**Does it slow my computer?**
Not noticeably: about 10% of one CPU core and around 70 MB of RAM on a 1080p screen, and
about 0% while paused or behind a fullscreen window. See [Performance](#performance-cpu--ram).

**How do I uninstall?**
Run `desktop-snow --quit`, then `sudo apt remove desktop-snow`. See [Uninstall](#uninstall).

**Snow stopped falling. Why?**
A fullscreen window (video, game) or the lock screen pauses it. Also check *Pause/Resume* and
*Snowfall* in the tray menu.

**There is no tray icon.**
Enable the AppIndicator extension, or control the app with the command line options above.

**Can I still click my windows through the snow?**
Yes. Clicks are only caught on piled snow, snowballs, snowmen and the snowplow; everywhere
else they reach the window underneath.

**Does it work with multiple monitors?**
It covers the whole X screen; it is mostly tested on a single monitor.

## Uninstall

```bash
desktop-snow --quit
sudo apt remove desktop-snow
rm -r ~/.config/desktop-snow ~/.config/autostart/desktop-snow.desktop   # optional: your settings
```

## License

MIT, see [LICENSE](LICENSE). Changes are listed in [CHANGELOG.md](CHANGELOG.md).

Demo background: Ubuntu default wallpaper (`warty-final-ubuntu.png`) © Canonical Ltd,
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The demo GIF and screenshot
in `docs/` are shared under the same license.

Not affiliated with Canonical or the Ubuntu project.
