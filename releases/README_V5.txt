Nederland Topographic Projection - VERSION 5
Marked 2026-12-10, merged through GitHub (aerocreative/Nederland-Mapper).

What is new in V5 (compared with V4's last state)
  * Live temperature as a soft gradient: the 64 readings blend into each other instead of
    drawing rings. Below freezing the blue turns purple, fully purple at 0 F. The touchscreen
    key is one colour bar.
  * The topic is "Live Weather" now, with three moving slides after the two temperature ones:
      - Wind: streaks of light flowing with the wind, faster where it blows harder.
      - Snow and rain this hour: white sparkles where it snows, blue dots where it rains.
      - The week ahead: the forecast played from now, 10 seconds a day, dimmed at night.
        On the touchscreen, a box for each day with the high above the low, in the map's colours.
    The data come from Open-Meteo with the temperature readings (the forecast once an hour).
  * Checked for the Pi 4: the shaders were compiled with the Pi's own graphics driver. All of
    them fit its graphics chip with room to spare at 30 new frames a second, so slide animations
    and weather slides now change the picture 30 times a second (the weather slides were
    redrawn 60 times a second, twice the work). The program and the touchscreen still run at 60.
    The weather adds well under 1 MB of memory.
  * The mapper source changed, so the Pi rebuilds the mapper when it installs V5. That takes a
    few minutes; the old mapper keeps running if the build fails.

Also new since V4 was marked on 2026-12-01 (merged one by one, already part of V4's last state)
  * Sound from the projector's speaker; compass and faster animations; looping sounds and slide
    text that stays put.
  * The Mountains and Skiing topic, Eldora ski runs and landmark names on the home screen,
    contour lines every 500 ft, a menu of picture bars only.
  * Slide animations drawn on the graphics chip instead of played as videos.
  * The staff guide with drawings; the projection calibration saves itself.
  * Terminal windows open on the touchscreen; the Sounds credits slide removed; slide facts
    checked against their sources (SOURCES.md).

Where each version is
  V1   NederlandProjection_V1.zip (USB stick and ~/Nederland-Projection-V1 on the Pi)
  V2   NederlandProjection_V2.zip, as marked 2026-11-11
       branch v2-final on GitHub = the last state of V2, just before V3 was merged
  V3   branch v3 on GitHub = the merge that brought V3 into main
       branch v3-final on GitHub = the last state of V3, just before V4 was merged
  V4   branch v4 on GitHub = the merge that brought V4 into main
       branch v4-final on GitHub = the last state of V4, just before V5 was merged
  V5   branch v5 on GitHub = the merge that brought V5 into main
  These branches are markers. Do not commit to them or delete them.

Going back to V4
  On any copy of the repo:
      git switch main && git pull
      git switch -c back-to-v4
      git fetch origin v5
      git revert -m 1 origin/v5
      git push -u origin back-to-v4
  Then open a pull request into main and merge it. The Pi installs it within 5 minutes,
  the same way it installs any change. This returns to V4's last state (v4-final): the
  temperature map with rings and no weather slides.
  Do not reset or force push main. The Pi's updater only moves forward, so going back
  has to be a new commit that undoes V5.
  The file VERSION then says V4 again. scripts/status.sh prints it on its first lines.
