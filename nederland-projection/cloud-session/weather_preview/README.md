# Checking the weather shader without a Pi

`main.cpp` is a tiny openFrameworks app that draws one weather view with the real `WeatherAnim` and saves frames.

1. Make an app folder from the oF linux64 template (Makefile, empty `addons.make`), copy `config.make` and
   `src/std_compat.h` from `NederlandMapper/`, put this `main.cpp` in `src/` and link `WeatherAnim.h/.cpp` from
   `NederlandMapper/src/`. `make Release`.
2. Data: `python3 scripts/live_temperature.py --demo --once --out /tmp/x/layers/5.png` writes `/tmp/x/weather/`.
3. `xvfb-run -a -s "-screen 0 1280x720x24" bin/WeatherTest /tmp/x/weather 31 /tmp/out/wind 1.0 1.5 2.0`
   (view 31, 32 or 33, then the seconds at which to save `/tmp/out/wind_<t>.png`).
