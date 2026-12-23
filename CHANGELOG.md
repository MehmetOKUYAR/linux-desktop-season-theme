# Changelog

## 1.4.0 - 2026-12-23

- **Living snowmen:** standing snowmen sway their twig arms and wave now and then, first with
  one arm, then with the other. Their eyes and head follow the mouse pointer, and they blink
  once in a while. Each one moves at its own pace. Only the moving upper part is redrawn, and
  the clickable area has not changed.

## 1.3.2 - 2026-12-11

- **Fix:** in heavy snow the snowplow came back every 30 seconds and seemed never to leave the
  screen. It now comes once for the same snow buildup (it can come again when the buildup
  clears or after 5 minutes); the regular interval works as before.
- The snowplow no longer pushes or drags presents; it drives past them and they stay where
  they landed.

## 1.3.1 - 2026-12-11

- **Fix:** the snowplow no longer gets stuck when the window it is clearing is minimized or
  left on another workspace. It drops its load on that pile and fades out, and later visits
  (timer and the tray's *Send the snowplow now*) work again.

## 1.3.0 - 2026-12-11

- **Christmas lights** (winter only): a string of small, glowing bulbs hangs in two or three
  curved swags along the top of the screen, just below the panel (behind your windows), and a
  short string lies on the snow on top of the four biggest visible windows. The bulbs fade
  slowly in waves and alternating patterns (no hard blinking) and sway in the wind. New
  *Lights* tray submenu: On/Off and Multicolor or Warm white (default: on, multicolor).
  Santa's sleigh flies below the string.
- **Wind:** new *Wind* tray submenu: Off, Light or Strong, and Left, Right or Auto (Auto: the
  direction and strength change slowly, with an occasional short gust). Snow, leaves and
  petals drift with the wind (clearly slanted when strong); the cherry branch and the lights
  sway with it. Saved; `--wind off|light|strong` and `--wind-dir left|right|auto`. The default
  (Light, Auto) looks like before.

## 1.2.0 - 2026-12-11

- **Santa's sleigh drops presents** (winter only; in *Auto* during winter months): a sleigh
  with two galloping reindeer visits every few minutes for 20–30 seconds: it flies across
  above your windows, leaves the screen and comes back from the same side at a different height
  (two or three passes, fewer on wide screens), leaving a fading sparkle trail. On every
  second visit it drops 1–3 presents that land on snow, windows or the floor.
- **Presents:** click one to open it: confetti, a short heavy snow shower, a hat or a new
  scarf for the nearest snowman (saved), or a "Happy New Year!" greeting. At most 5 unopened
  presents: when a sixth lands, or a present waits 10 minutes, a little Christmas elf walks
  in, lifts the oldest one over his head and carries it away. Click the elf and he drops it
  and runs off. The snowplow pushes presents instead of crushing them.
- Click the sleigh and Santa waves and drops an extra present.
- New *Santa* tray submenu: every 1/3/5/10 minutes or Off (default 3; first visit about a
  minute after start) and *Send Santa now*; `--santa-now` on the command line.
  Santa does not come while paused, over fullscreen windows or when the screen is locked.
- The *Snowfall* item is named *Falling leaves* in autumn and *Falling petals* in spring.
- The GitHub repository is now called **linux-desktop-season-theme**
  (github.com/MehmetOKUYAR/linux-desktop-season-theme; the old address redirects). The app,
  the command and the Debian package are still called `desktop-snow`.

## 1.1.0 - 2026-12-10

- **Seasons:** new *Season* submenu in the tray (Winter, Autumn, Spring, Auto) and
  `--season winter|autumn|spring|auto`. The choice is saved; Winter stays the default.
  Switching fades the current season out before the new one starts.
- **Autumn:** tumbling, swaying leaves in four colours that pile up on windows with a leafy
  texture, blow away from a fast mouse, leaf piles (press and drag; click to scatter) and a
  green leaf blower instead of the snowplow.
- **Spring:** a swaying cherry branch in the top-right corner, drifting pink petals, a thin
  petal carpet that slowly fades, and extra petals when the mouse shakes the branch.
- **Auto:** December–February winter, March–May spring, September–November autumn,
  June–August spring.
- Snowmen and leaf piles are saved per season.

## 1.0.1 - 2026-12-10

- New **Pause / Resume** item at the top of the tray menu. Pausing hides everything
  (snow, piles, snowballs, snowmen, snowplow), stops the simulation and timers (no CPU
  use) and freezes the snowplow countdown. Resuming brings everything back where it was.
  The paused state is remembered across restarts. The tray icon is dimmed while paused.
- New command line options `--pause` and `--resume`; `--toggle` now pauses and resumes.
  Starting `desktop-snow` again while paused resumes it.
- **Snowfall** now only turns new snowfall on and off; piles, snowmen and the snowplow stay.

## 1.0.0 - 2026-12-10

- First release: snow that piles up on windows and the bottom of the screen, snowballs and
  snowmen, snowplow, tray menu, start at login, `.deb` package.
