# Changelog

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
