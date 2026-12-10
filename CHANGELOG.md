# Changelog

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
