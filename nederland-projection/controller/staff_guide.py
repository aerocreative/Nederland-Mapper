"""
Staff guide shown on the touchscreen when the exhibit starts (V2).

It walks a museum staff member through the exhibit in four parts: how the app
works, setting up the Raspberry Pi and projector, lining up the projection with
ofxPiMapper, and daily care. English only (it is for staff, not visitors).

Shown:
  - every time the touchscreen app starts, after "Starting the projector";
    "Start the exhibit" leaves it. Nobody touching it for GUIDE_TIMEOUT_S
    (nederland_control.py) starts the exhibit by itself, so an unattended
    reboot still ends on the visitor menu.
  - later from the home screen: hold a finger on the title "Nederland,
    Colorado" for 3 seconds, or tap "? Staff guide" in the admin strip
    (mouse + keyboard plugged in).

Each part: "title", "color", "pages" = list of (heading, text). Keep a page to
about 80 words so it fits at 20 px or more; the controller shrinks text that
is too long and logs "guide text does not fit" below GUIDE_PX[1].
Write plain statements (same style rule as exhibit_content.py).
Facts here must match HOW_IT_WORKS.md and CLAUDE.md.
"""

GUIDE = [
    {
        "title": "How the exhibit works",
        "color": "#7cc576",
        "pages": [
            ("What visitors do",
             "The touchscreen shows five topics. A tap on a topic starts a short set of slides with "
             "Back and Next buttons. Each slide lights up its own picture on the model. The last "
             "slide of every topic lists its sources. ⌂ Home returns to the menu and the model "
             "turns plain white. Español / English sits in the top right corner. A red dot on the "
             "model marks Wild Bear Nature Center."),
            ("Three programs",
             "The touchscreen menu sends a picture number to the projector program. The projector "
             "program (NederlandMapper, built on ofxPiMapper) bends each picture to fit the model. "
             "A third program fetches live weather-station temperatures every 10 minutes over "
             "Wi-Fi. A watchdog restarts any of them that crashes or freezes. If the touchscreen "
             "says \"Projector restarting\", wait about 15 seconds."),
            ("It looks after itself",
             "Everything starts on its own about 40 seconds after the Pi powers on. A screen nobody "
             "touches for 3 minutes goes back to the menu in English. No internet means the "
             "temperature map keeps its last readings and says when they were taken. Every other "
             "topic works without internet."),
            ("Staff mode",
             "Plug in a USB mouse and a USB keyboard to unlock staff mode. A mouse pointer appears, "
             "and a strip along the bottom of the menu shows ✕ Exit, ? Staff guide, and Tiles / "
             "Circles / Bars (three menu styles; the choice is remembered). Unplug them and the "
             "touchscreen is visitor-proof again. To reopen this guide without a keyboard, hold a "
             "finger on the title \"Nederland, Colorado\" for 3 seconds."),
            ("Pictures and words",
             "The projected pictures are in the Desktop folder \"Nederland Layer Images\", one "
             "numbered folder per picture. A new picture dropped into a folder shows up within "
             "seconds, and STATUS.txt in that folder reports any problem. All visitor text is in "
             "nederland-projection/controller/exhibit_content.py. Restart the exhibit after "
             "editing it."),
        ],
    },
    {
        "title": "Setting up the Pi and projector",
        "color": "#4fb3e8",
        "pages": [
            ("Placing the projector",
             "Mount the projector above the model, lens pointing down, so its picture covers the "
             "whole model with a little to spare on every side. Fix it firmly: any bump moves the "
             "picture off the terrain. Keep its air vents and the Pi's case clear. The Pi has no "
             "fan and runs warm."),
            ("Cables",
             "Projector: micro-HDMI cable into the Pi's HDMI 0 port, the one next to the USB-C "
             "power socket. Touchscreen: the ribbon cable into the DSI connector. Power: the Pi "
             "needs a 5 V, 3 A USB-C supply (the official Raspberry Pi supply). The projector has "
             "its own power supply."),
            ("Projector settings",
             "The projector works at 1280 x 720, its native resolution; the Pi always sends that. "
             "Set the projector's keystone correction to zero and leave any digital zoom off. "
             "Turn the focus ring until the edges of the white picture look sharp on the model. "
             "The shape is corrected in the mapping software, so changing keystone or zoom later "
             "throws the calibration off."),
            ("Turning it on",
             "1. Switch on the projector.\n"
             "2. Switch on the Pi.\n"
             "3. Wait for \"Starting the projector\" and then this guide (about 40 seconds).\n"
             "4. Tap \"Start the exhibit\". The model should be white with the red dot.\n"
             "5. Tap through one topic to check the pictures land on the terrain."),
            ("Turning it off",
             "Plug in the mouse and keyboard and press ✕ Exit at the bottom of the menu. That "
             "closes all three programs. Then open the Raspberry Pi menu (top left of the "
             "touchscreen), choose Shutdown, wait for the green light on the Pi to stop "
             "flickering, and unplug it. Pulling the power while the Pi is running can damage "
             "its memory card."),
            ("Wi-Fi and restarting",
             "Only the live temperature needs Wi-Fi. To join a new network, press ✕ Exit and use "
             "the Wi-Fi icon in the taskbar on the touchscreen. Two Desktop icons start the "
             "exhibit again: \"Nederland Projection\" starts whatever is not running, and "
             "\"Restart Nederland Projection\" stops and starts everything. Turning the Pi off "
             "and on also works."),
        ],
    },
    {
        "title": "Lining up the projection",
        "color": "#f0b84a",
        "pages": [
            ("What the mapping does",
             "The projector throws a flat rectangle, but it sees the model at an angle. "
             "ofxPiMapper stretches the picture onto one four-cornered shape, a \"quad\", whose "
             "corners sit on the four corners of the model's base. All the pictures are drawn for "
             "exactly that area, so once the corners match, rivers, roads and the red dot land "
             "in the right places. The quad's source is called \"Nederland Layers\"."),
            ("When to do it",
             "Line it up again after the projector or the model has moved, after the projector's "
             "focus, zoom or keystone was changed, or when roads and rivers sit beside the "
             "terrain they belong to. Leave the touchscreen on the home menu so the model is "
             "white while you work."),
            ("Getting into the mapper",
             "Plug in the mouse and keyboard. Move the pointer off the right edge of the "
             "touchscreen: it appears on the projected picture. Click once on the picture so the "
             "keyboard talks to the mapper. Keys:\n"
             "1  normal show (pointer hidden)\n"
             "3  move corners\n"
             "4  choose the picture source\n"
             "i  show or hide ofxPiMapper's help"),
            ("Moving the corners",
             "Press 3. Click the quad to select it; round handles appear at its corners. Drag "
             "each handle onto a corner of the model's base. For fine moves, click a handle and "
             "use the arrow keys: 1 pixel per press, 10 with Shift held down. Drag the middle of "
             "the quad to move the whole shape. Press z to undo the last move."),
            ("Save and check",
             "Press s to save. Press 1 to return to the normal show. Open the Infrastructure topic "
             "on the touchscreen and check that the roads and Barker Reservoir sit on the matching "
             "shapes of the terrain. If something is off, press 3 and adjust again, then s and 1. "
             "Unplug the mouse and keyboard when you are done."),
            ("Keys to avoid",
             "In mode 3, Backspace or Delete removes the selected quad, and q, t, g, h and c add "
             "new shapes. Shift+F stretches the quad over the whole projector and f loads another "
             "preset. Mode 2 changes which part of the picture is used and should stay as it is. "
             "If a key does something unwanted, press z to undo it. Outside mode 1 the mapper "
             "also saves by itself every minute, so finish with 1."),
            ("Mode 4 and backups",
             "If the quad shows a checkerboard, press 4, click the quad, and pick \"Nederland "
             "Layers\" from the list, then s and 1. Every saved mapping is copied automatically to "
             "NederlandMapper/bin/data/mapping_backups (the newest 40 are kept, named by date and "
             "time). An empty or damaged mapping is replaced by the newest good copy at the next "
             "start. HOW_IT_WORKS.md explains how to put back an older copy by hand."),
        ],
    },
    {
        "title": "Daily care and problems",
        "color": "#e57373",
        "pages": [
            ("Opening checklist",
             "1. Projector on, then the Pi.\n"
             "2. Tap \"Start the exhibit\" (or wait 2 minutes).\n"
             "3. The model is white, with the red dot on Wild Bear Nature Center.\n"
             "4. Open Water and check the blue streams follow the valleys.\n"
             "5. Open Temperature and check the readings are from today."),
            ("If something looks wrong",
             "Projector black: wait 20 seconds, then double-click \"Restart Nederland Projection\" "
             "on the Desktop. Pictures off the terrain: line up the projection again (part 3). "
             "\"No new readings\": check the Wi-Fi. Touchscreen frozen: switch the Pi off and on. "
             "A terminal command, scripts/status.sh, prints a health report of every part."),
            ("Heat and care",
             "The Pi has no fan. Keep air moving around it and away from sunny windows. Projector "
             "lamps age with use: turn the projector off when the museum closes. Dust the lens "
             "with a dry lens cloth only. Keep drinks away from the model and the touchscreen."),
            ("Where to read more",
             "On the Pi and on the USB stick: HOW_IT_WORKS.md is the full operator guide, "
             "SOURCES.md lists where every fact on the slides comes from, and CLAUDE.md holds the "
             "technical notes. The script scripts/backup_to_usb.sh copies the whole project, the "
             "pictures and the saved mapping to a USB stick."),
            ("Ready",
             "Tap \"Start the exhibit\" to open the visitor menu. This guide appears again at the "
             "next start. To see it before then, hold a finger on the title \"Nederland, "
             "Colorado\" for 3 seconds."),
        ],
    },
]
