# The week ahead: animated 7-day forecast

`weather_forecast_week.js` plays the Open-Meteo GFS forecast for the model's footprint one hour at a time, 10 seconds per day at Normal speed, then loops. It is built on `weather_open_meteo.js` and keeps its footprint, 8 x 8 sample grid, colors and wind streaks.

## Run it

- **p5 web editor:** paste `weather_forecast_week.js` into `sketch.js` and press Play. The editor's default `index.html` works.
- **Locally:** put `index.html` and `weather_forecast_week.js` in one folder and open `index.html`. It loads p5.js 1.11.13 from jsDelivr.
- **Projector:** set `PI_FRAME = true`. The canvas becomes exactly 1280 x 720 and holds no text. The controls and readout stay in the page below the canvas.
- **Offline test:** press **Save data** once while online. That downloads `sample.json`. Upload it to the editor (or put it next to `index.html`) and set `USE_SAMPLE = true`.

## Modes and controls

- **Temperature:** the starter's color field (1°F bands, blue 32°F, yellow 66°F, red 100°F) for the hour shown, with a 0.3 s cross-fade when the hour changes.
- **Wind:** the starter's streaks with that hour's speed and direction.
- **Rain and snow:** short falling streaks where `rain` is above zero and flakes where `snowfall` is above zero. A spot's chance of starting a drop follows the amount, so dry ground stays dark. There are at most 1,500 at once.
- **Night:** between sunset and the next sunrise (from the daily data) the map dims to 45%, with an hour-long fade at each change.
- **Controls:** the mode buttons, 7 day buttons (a tap jumps to midnight of that day and pauses), Play/Pause, Slow/Normal/Fast, and Save data. All buttons are at least 48 px tall and work with the keyboard. Visitors whose system asks for less motion start paused.
- **Readout:** day, hour, that day's high and low, the time of the last good fetch, and the Open-Meteo credit. "Loading the forecast..." shows before the first data. If the first fetch fails, the readout says so and retries every minute. If a later fetch fails, it keeps playing the old data and says "Offline, showing forecast from (time)".

## Constants at the top

| Constant | What it does |
|---|---|
| `PI_FRAME` | `true` = 1280 x 720 canvas for the projector |
| `USE_SAMPLE` | `true` = read `sample.json` in place of the API |
| `REFRESH_MS`, `RETRY_MS` | fetch once an hour; retry every minute while there is no data |
| `SECONDS_PER_DAY`, `SPEEDS` | 10 s per day at Normal; Slow is half that speed, Fast is double |
| `FADE_S` | length of the cross-fade between two hours |
| `T_COLD`, `T_MID`, `T_HOT`, `COLD`, `MID`, `HOT`, `BAND`, `FIELD_RES` | temperature colors, unchanged from the starter |
| `WIND_*`, `CALM_MPH`, `STREAK_*` | wind streaks, unchanged from the starter |
| `MAX_PARTICLES` | rain and snow particle cap (1,500) |
| `RAIN_FULL`, `SNOW_FULL` | inches per hour that draw the densest rain or snow (0.1 and 0.5) |
| `NIGHT_LEVEL`, `TWILIGHT_MIN` | how dark night is, and how long the change at sunrise and sunset takes |

## Differences from the challenge brief

- The request asks for `rain` and `showers` (thunderstorm rain, added together) in place of `precipitation`. Precipitation includes the water in falling snow, so drawing streaks for it would draw rain during snowfall.
- `cloud_cover` is not requested, and the clouds and week-strip stretch goals were not built.
- Rain and snow only change when the hour changes; particles already falling finish their fall first. In time, only the temperature field cross-fades.
- Gaps: if the API sends `null` for an hour (GFS turns 3-hourly after day 5), the last real value is held. If it sends values for every hour, those are Open-Meteo's own numbers and are shown as they come.

## Checks (2026-11-30)

The cloud workspace that built this cannot reach api.open-meteo.com, so every check ran in headless Chrome against a made-up test file with the same shape as an Open-Meteo response: 64 locations, 168 hours, rain on day 2, snow on day 3, and nulls after hour 120. That file is not `sample.json` and is not included. Run the sketch once online to confirm the real response parses.

1. **Locations and hours:** the parser rejects anything other than 64 locations, or arrays of unequal length. The test file passed with 168 hours. Not yet confirmed against the real API.
2. **Projector canvas:** with `PI_FRAME = true` the canvas was 1280 x 720. p5's `text()` was wrapped with a counter before the sketch loaded, and it was called 0 times over about 12 s across all three modes. The sketch has no `text()` call at all.
3. **Marker spot (944, 417):** nothing is drawn there on purpose. Only the weather layers and the night dimming touch the canvas.
4. **Town color:** at 2 PM on day 1 the pixel at the center of grid point 45 (the nearest to the town) drew (94, 127, 161), which is the band color for that point's 44.7°F.
5. **Frame rate:** about 60 fps in Temperature, 56 in Wind and 60 in Rain and snow, at 1280 x 720 in headless Chrome on a 2-core cloud machine. **Not measured on a Raspberry Pi 4.**
6. **Particles:** at most 1,500 alive (the cap, reached during heavy test snow).
7. **Network off, no sample:** the readout said "Could not load the forecast (Failed to fetch). Trying again in a minute." There were no other errors.
8. **Click-through:** every button was clicked once. Temperature, Wind and Rain and snow each set the mode and showed as pressed. Tue to Mon each jumped to hours 0, 24 and so on up to 144, and paused. Play and Pause toggled. Slow, Normal and Fast each set the speed and showed as pressed. Save data became available once data arrived. At 390 px wide the panel stacks under the map with no sideways scrolling.
