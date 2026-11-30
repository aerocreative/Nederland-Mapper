#!/bin/bash
# Creates the Desktop folder where the layer pictures are dropped:
#   ~/Desktop/Nederland Layer Images/
#       README - how to add your images.txt
#       1 Foliage by Elevation/   2 Water and Glaciers/
#       3 Animal Migration/       4 Nederland Infrastructure/
# Safe to run again: existing folders and pictures are never touched.
. "$(dirname "$0")/common.sh"

mkdir -p "$IMAGES_DIR"
for d in "1 Foliage by Elevation" "2 Water and Glaciers" "3 Animal Migration" "4 Nederland Infrastructure"; do
  mkdir -p "$IMAGES_DIR/$d"
done

readme="$IMAGES_DIR/README - how to add your images.txt"
if [ ! -f "$readme" ]; then
  cat > "$readme" <<'EOF'
HOW TO ADD YOUR MAP IMAGES
==========================

Put ONE picture into each of the four numbered folders in here:

   1 Foliage by Elevation        shown when "Foliage by Elevation" is tapped
   2 Water and Glaciers          shown when "Water & Glaciers" is tapped
   3 Animal Migration            shown when "Animal Migration" is tapped
   4 Nederland Infrastructure    shown when "Nederland Infrastructure" is tapped

Version 2: every slide on the touchscreen has its own picture. Folders 11 to 23
hold those slide pictures. They are made from the full pictures by
   python3 ~/nederland-projection/scripts/make_story_pictures.py
   python3 ~/nederland-projection/scripts/make_infrastructure_map.py --all
so run those again after replacing a full picture (see HOW_IT_WORKS.md).

The projector notices new pictures by itself within a few
seconds - no restart needed, and the touchscreen keeps working meanwhile.

Good to know
------------
* The file name does not matter. PNG and JPG both work.
* Best size: 1280 x 720 pixels (16:9), the projector's own size. Bigger
  pictures work too (they are shrunk automatically); smaller ones are stretched.
* The picture is stretched to fill the whole area you lined up on the model,
  so make it edge-to-edge of that area.
* To replace a picture, drop the new one into the same folder. If a folder
  holds more than one picture, the NEWEST one is used. Old ones can stay there
  as a backup, or be deleted.
* Something not showing? Open STATUS.txt (in this folder once the projector
  program is running). It says which picture each view uses and what is wrong.
* Optional: create a folder called "0 Home Screen" and put a picture in it to
  change what the model shows before anyone taps a button. Without it the
  model shows plain white.
* Keep this folder on the Desktop with this name; the projector program looks
  for it there.
EOF
fi
echo "Image folder ready: $IMAGES_DIR"
