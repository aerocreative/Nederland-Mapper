Nederland Topographic Projection - VERSION 3
Marked 2026-11-30, merged through GitHub (aerocreative/Nederland-Mapper).

What is new in V3 (compared with V2)
  * Wording: 4 slide edits in English and Spanish, 6 staff guide headings renamed. No fact changed.
  * Touchscreen: no Back button on a topic's first slide, Home and language buttons at least
    48 px tall, the staff guide in one colour, "Official websites" no longer in capitals.
  * DESIGN.md: the design direction and the reason for each visual decision.
  * The Pi's updater checks the slide text file before it installs an update.
  * No picture, mapper source or calibration changed. Nothing to rebuild.

Where each version is
  V1   NederlandProjection_V1.zip (USB stick and ~/Nederland-Projection-V1 on the Pi)
  V2   NederlandProjection_V2.zip, as marked 2026-11-11
       branch v2-final on GitHub = the last state of V2, just before V3 was merged
  V3   branch v3 on GitHub = the merge that brought V3 into main
  v2-final and v3 are markers. Do not commit to them or delete them.

Going back to V2
  On any copy of the repo:
      git switch main && git pull
      git switch -c back-to-v2
      git fetch origin v3
      git revert -m 1 origin/v3
      git push -u origin back-to-v2
  Then open a pull request into main and merge it. The Pi installs it within 5 minutes,
  the same way it installs any change.
  Do not reset or force push main. The Pi's updater only moves forward, so going back
  has to be a new commit that undoes V3.
  The file VERSION then says V2 again. scripts/status.sh prints it on its first lines.
