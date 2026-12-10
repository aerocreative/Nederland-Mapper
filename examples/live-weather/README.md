# Live Weather: what it looks like

These videos show the Live Weather topic (V5) in action. In each one the projector's picture is on the left and the
touchscreen is on the right. The projector's picture is shown square, the way it lands on the model; the mapper's
own 1280 x 720 picture is stretched to fit the square model.

The weather is made up. It was picked so every colour and effect shows at once, so it is far more extreme than
Nederland ever gets: -21 °F to 97 °F across the map, wind from 6 to 34 mph, heavy snow in the west with rain in the
east, and a week that goes from arctic cold to 82 °F.

The frames come from the exhibit's own code, run in the cloud: the mapper's `WeatherAnim` shader at 30 frames a
second (the rate the Pi uses) and the touchscreen program. On the Pi the slides change when a visitor taps Next and
the projector fades from one picture to the next, as in the walkthrough.

**[Walkthrough](live-weather-walkthrough.mp4)** (1 min 50 s): the home screen, then every Live Weather slide in turn.

## The temperature right now

[![The temperature slide](live-weather-1-temperature.jpg)](live-weather-1-temperature.mp4)

[Video, 12 s](live-weather-1-temperature.mp4). The map blends the temperature at 64 points: purple at 0 °F and colder,
blue at freezing, yellow at 66 °F, red at 100 °F. The second slide, "Higher is colder", keeps the same map.

## The wind right now

[![The wind slide](live-weather-2-wind.jpg)](live-weather-2-wind.mp4)

[Video, 15 s](live-weather-2-wind.mp4). A streak at each spot points the way the wind blows there. Faster, more orange
streaks mean stronger wind; calm air is pale blue.

## Snow and rain this hour

[![The snow and rain slide](live-weather-3-snow-and-rain.jpg)](live-weather-3-snow-and-rain.mp4)

[Video, 15 s](live-weather-3-snow-and-rain.mp4). White sparkles are snow and blue dots are rain. More of them means
heavier snow or rain, and where nothing falls the map stays dark.

## The week ahead

[![The week ahead slide](live-weather-4-week-ahead.jpg)](live-weather-4-week-ahead.mp4)

[Video, 66 s](live-weather-4-week-ahead.mp4). The map plays the next 7 days at 10 seconds a day, with the forecast's
snow and rain on top, and dims at night. The touchscreen shows each day's high over its low in the map's colours.
