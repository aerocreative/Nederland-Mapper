#!/bin/bash
# Copies what is created ON the Pi (not edited on GitHub) into the working copy
# ~/nederland-mapper: pictures, button photos, the saved projection mapping and
# the desktop configuration. Commit the result on a branch and merge it.
. "$(dirname "$0")/common.sh"
C="${1:-$HOME/nederland-mapper}"
cd "$C" || exit 1
mkdir -p layer-images button-pictures pi-state/{autostart,desktop,openbox}
rsync -rc --exclude STATUS.txt "$IMAGES_DIR/" layer-images/
rsync -rc "$HOME/Desktop/Nederland Button Pictures/" button-pictures/
cp "$OF_APP_DIR/bin/data/ofxpimapper.xml" pi-state/
cp "$HOME"/.config/autostart/*.desktop pi-state/autostart/
cp "$HOME"/Desktop/*.desktop pi-state/desktop/
cp "$HOME/.config/openbox/rpd-rc.xml" pi-state/openbox/ 2>/dev/null
cp "$HOME/.xsessionrc" pi-state/xsessionrc 2>/dev/null
git status -s
