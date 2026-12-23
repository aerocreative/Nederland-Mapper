# Touchscreen design direction

Owner's direction (2026-11-30): keep the current look and refine it. This file records why the screen looks the way it
does, so later changes can be checked against it. The filter applied on top is antislop (during mode).

Reading this as: a museum kiosk for walk-up visitors of any age, in a dark, plain signage style.
Dial: ENERGY 1 / RHYTHM 1 / MOTION 1.

## Decisions and their reasons

| Decision | Reason |
|---|---|
| Dark background (`BG #0f1513`, panels `#1a2320`) | The room is dimmed for the projector. A bright touchscreen would wash out the model next to it. |
| One color per topic (6), nothing else colored | The color on a home tile is the same color as the topic's rule, title and Next button, so a visitor always knows which topic they are in. |
| Colored edge on each home bar | It is the topic color above; it is the only place the six colors meet, which makes the home screen the legend for the rest. |
| Six picture bars of equal size, the only menu style | Six topics of equal weight; a photo says what a topic is before the name is read. Owner's choice 2026-12-02 (Tiles and Circles removed). |
| Staff guide in one pale gray-green (`GUIDE_ACCENT`) | Staff pages must not look like a sixth visitor topic. One accent, used for Start and Next. |
| Staff guide colour code: green keys (press or tap), red keys (never press), amber words (check or wait) | Owner asked for colour coding (2026-12-04). Three meanings staff already know from traffic lights; only inside guide pages, never on visitor screens. Dark text on green and red, amber as text on the panel, all above 5:1. |
| Staff guide drawings: line drawings in the same colours (green = what you move, gray dashed = the model) | Owner asked for diagrams. Drawn on a canvas so they scale with the screen; no photos or stock art. |
| Staff guide text at one size (19 px) | Text that shrinks after it appears reads as a glitch. Pages are kept short enough instead. |
| Text 30 px, shrinking no lower than 20 px | Read standing, at arm's length, by all ages. Sources may go smaller because few people read them. |
| Font: first of Inter, Noto Sans, DejaVu Sans installed | Needs Spanish accents and the symbols on the buttons, and wide, open letter shapes at 30 px. |
| Back and Next carry ‹ and › | Direction is readable without reading English or Spanish. |
| No Back button on a topic's first slide | A dimmed Back looked tappable and did nothing. Home is in the top left. |
| Motion only on the glacier timeline and the loading dots | The timeline is the subject of its slide and has a Pause button. Nothing else moves. |
| Buttons at least 48 px tall | Fingers, including children's and gloved ones in winter. |
| No legend, title or credit in the projected picture | Owner's rule: the touchscreen carries the words. |
| Week ahead as a row of day boxes, high over low, filled with the map's temperature colours | Owner asked for a 7-day box calendar in the map's colours (2026-12-10). The fill is the key: a visitor matches a box to the map without a legend. Plain rectangles, no shadow or rounding, like the key swatches. Numbers black or white, whichever contrasts more (at least 4.5:1). "Today" in the topic colour marks where the week starts. |

## Known gaps

- Keyboard: visitors cannot use the screen with a keyboard. A keyboard on this Pi belongs to staff and to ofxPiMapper,
  whose calibration keys (1 to 4, arrows) would collide with any shortcuts here.
- Sources slides shrink to 16 to 24 px, smallest on Water & Glaciers and Mountains and Skiing.
- Checked on a virtual 800x480 screen, not with fingers on the real panel.
