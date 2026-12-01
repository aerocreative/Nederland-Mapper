Nederland Topographic Projection - VERSION 4
Marked 2026-12-01, merged through GitHub (aerocreative/Nederland-Mapper).

What is new in V4 (compared with V3)
  * Ambient sound: when a visitor taps Next onto a slide, the mapper plays that slide's sound
    with its animation (birds, creek, wind, elk bugle, town). It fades in over 1 second and
    fades out after about 10 seconds, or within 1 second when the visitor leaves the slide.
    Nothing plays between slides. The sounds are in audio/ (one .ogg per view, credits in
    audio/CREDITS.md) and the updater copies them to ~/nederland-projection/audio.
    Birds are Colorado species from xeno-canto; nine slides carry CC BY-NC-SA 4.0 because
    of them (fine for the exhibit, not for commercial use; see audio/CREDITS.md).
  * Touchscreen: a "Sound on" / "Sound off" button next to the language button on every
    slide. It turns back on when the exhibit resets itself after nobody touches it.
  * The mapper source changed (LayerSource, ofApp, main), so the Pi rebuilds the mapper when it
    installs V4. That takes a few minutes; the old mapper keeps running if the build fails.
  * Sound plays through the Pi's default audio output. Pick HDMI (projector) or the headphone
    jack with the speaker icon on the Pi's taskbar.

Where each version is
  V1   NederlandProjection_V1.zip (USB stick and ~/Nederland-Projection-V1 on the Pi)
  V2   NederlandProjection_V2.zip, as marked 2026-11-11
       branch v2-final on GitHub = the last state of V2, just before V3 was merged
  V3   branch v3 on GitHub = the merge that brought V3 into main
       branch v3-final on GitHub = the last state of V3, just before V4 was merged
  V4   branch v4 on GitHub = the merge that brought V4 into main
  These branches are markers. Do not commit to them or delete them.

Going back to V3
  On any copy of the repo:
      git switch main && git pull
      git switch -c back-to-v3
      git fetch origin v4
      git revert -m 1 origin/v4
      git push -u origin back-to-v3
  Then open a pull request into main and merge it. The Pi installs it within 5 minutes,
  the same way it installs any change.
  Do not reset or force push main. The Pi's updater only moves forward, so going back
  has to be a new commit that undoes V4.
  The file VERSION then says V3 again. scripts/status.sh prints it on its first lines.
  The .ogg files stay in ~/nederland-projection/audio but nothing plays them.
