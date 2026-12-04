"""
Staff guide shown on the touchscreen when the exhibit starts (V5, 2026-12-04).

For museum staff, English only. Four parts: opening and closing, lining up the
projection, problems, and first-time setup. Only what staff need to do; the
technical side is in HOW_IT_WORKS.md and NOTES.md.

Shown:
  - every time the touchscreen app starts, after "Starting the projector";
    "Start the exhibit" leaves it. Nobody touching it for GUIDE_TIMEOUT_S
    (nederland_control.py) starts the exhibit by itself, so an unattended
    reboot still ends on the visitor menu.
  - later from the home screen: hold a finger on the title "Nederland,
    Colorado" for 3 seconds, or tap "? Staff guide" in the admin strip
    (mouse + keyboard plugged in).

Each part: "title", "pages" = list of (heading, text) or (heading, text, diagram).
`diagram` names a drawing in guide_diagrams.py, shown to the right of the text.
Colour marks in the text (the guide's contents page explains them to staff):
    [x]   green: a key or button to press or tap
    [!x]  red: a key never to press, or something never to do
    {x}   amber: something to check or wait for
Text is set at one size (GUIDE_PX); a page with a diagram holds about 50 words,
one without about 80. nederland_control.py logs "guide text does not fit" if a
page is too long. Facts here must match HOW_IT_WORKS.md and NOTES.md.
"""

GUIDE = [
    {
        "title": "Opening and closing",
        "pages": [
            ("Turning it on",
             "1. Switch on the projector.\n"
             "2. Switch on the Pi.\n"
             "3. {Wait about 40 seconds} for this guide.\n"
             "4. Tap [Start the exhibit].\n"
             "{Check} that the model is white with a red dot on Wild Bear Nature Center, then tap "
             "through one topic. If nobody taps, the exhibit starts by itself after 2 minutes."),
            ("Turning it off",
             "1. Plug in the USB mouse and keyboard.\n"
             "2. Click [✕ Exit] at the bottom of the menu.\n"
             "3. Open the Raspberry Pi menu (top left of the touchscreen) and choose [Shutdown].\n"
             "4. {Wait until the green light on the Pi stops flickering}, then unplug the Pi.\n"
             "5. Switch off the projector.\n"
             "[!Never pull the Pi's power while it is running]: it can damage its memory card."),
            ("Staff mode",
             "A USB mouse and keyboard turn on staff mode: a pointer appears, and the bottom of "
             "the menu shows [✕ Exit] and [? Staff guide]. Unplug them and the touchscreen is "
             "visitor-proof again. To open this guide without them, hold a finger on the title "
             "\"Nederland, Colorado\" for 3 seconds.",
             "shutdown"),
            ("What visitors do",
             "Visitors tap one of six topics. Each topic is a few slides with Back and Next, and "
             "each slide lights up its own picture on the model, with a sound. [Sound on] mutes "
             "it, [Español] switches language. The last slide lists the sources. After 3 minutes "
             "without a tap the screen goes back to the menu in English and the model turns white."),
        ],
    },
    {
        "title": "Lining up the projection",
        "pages": [
            ("When to do it",
             "Line up the picture again when the projector or the model has moved, or when roads "
             "and streams land beside the valleys they belong to. Leave the touchscreen on the "
             "menu so the model is white. The order: move the whole picture, then make it the "
             "right size, then fit each corner.",
             "misaligned"),
            ("Open the editor",
             "1. Plug in the USB mouse and keyboard.\n"
             "2. Move the pointer off the right edge of the touchscreen. It appears on the model.\n"
             "3. Click once on the picture.\n"
             "4. Press [3]. Click inside the picture: a dot appears on each corner.",
             "screens"),
            ("Move the whole picture",
             "Drag from inside the picture (not on a corner dot) to slide all of it. For small "
             "steps, click inside the picture, then use the arrow keys: [←] [→] [↑] [↓] move it "
             "1 pixel, and with [Shift] held down 10 pixels.",
             "move"),
            ("Make it bigger or smaller",
             "A line runs from the middle of the picture to one corner and ends in a small "
             "square. Drag that square away from the middle to make the picture bigger, or "
             "toward it to make it smaller. The shape stays the same. [+] and [-] also resize, "
             "in big steps.",
             "resize"),
            ("Fit the corners",
             "Drag each corner dot onto the matching corner of the model's base. This also "
             "straightens out a picture that looks slanted. For fine moves, click a dot and use "
             "the arrow keys (1 pixel), or [Shift] and an arrow (10 pixels).",
             "corners"),
            ("Finish and check",
             "Press [1] to go back to the show. Every change is saved by itself, a second after "
             "you make it, and stays after a restart. Press [z] to undo the last change.\n"
             "{Check}: open Nederland Infrastructure. The roads and Barker Reservoir should sit "
             "on the matching shapes of the terrain. Then unplug the mouse and keyboard."),
            ("Keys",
             "Green keys are all you need. The red ones change the setup in ways that are hard "
             "to undo: [!Backspace] and [!Delete] remove the picture, [!q] [!t] [!g] [!h] [!c] "
             "add new shapes, [!Tab] changes what is shown. If one is pressed by mistake, press "
             "[z] at once.",
             "keys"),
        ],
    },
    {
        "title": "When something is wrong",
        "pages": [
            ("Projector or touchscreen",
             "Touchscreen says \"Projector restarting\": {wait about 15 seconds}.\n"
             "Model stays black: {wait 20 seconds}, then double-click \"Restart Nederland "
             "Projection\" on the Desktop.\n"
             "Touchscreen frozen: switch the Pi off and on.\n"
             "Pictures beside the terrain: line up the projection (part 2)."),
            ("Checkerboard or temperature",
             "Checkerboard on the model: plug in the mouse and keyboard, press [4], click the "
             "picture, pick \"Nederland Layers\" from the list, then press [1].\n"
             "Temperature topic says \"No new readings\": the Pi has lost Wi-Fi. Click [✕ Exit], "
             "pick a network from the Wi-Fi icon in the taskbar, then double-click \"Nederland "
             "Projection\" on the Desktop. Every other topic works without internet."),
        ],
    },
    {
        "title": "First-time setup",
        "pages": [
            ("Placing the projector",
             "Mount the projector above the model, lens pointing down, so its picture covers the "
             "whole model with a little to spare on every side. Fix it firmly: a small bump "
             "moves the picture off the terrain. Keep the projector's vents and the Pi's case "
             "clear. The Pi has no fan.",
             "projector"),
            ("Cables",
             "Projector: micro-HDMI into [HDMI 0], the port next to the USB-C power socket.\n"
             "Touchscreen: ribbon cable into the display (DSI) connector.\n"
             "Power: the official Raspberry Pi 5\u00a0V, 3\u00a0A USB-C supply.",
             "cables"),
            ("Projector settings",
             "Set keystone correction to zero and leave digital zoom off; the shape is fixed in "
             "the editor (part 2) instead. Turn the focus ring until the edges of the white "
             "picture look sharp. [!Changing keystone or zoom later] moves the picture, and it "
             "has to be lined up again."),
        ],
    },
]
