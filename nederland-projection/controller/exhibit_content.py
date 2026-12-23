"""Everything visitors read on the touchscreen (V2).

Each TOPIC is one button on the home screen. A topic is a short story told in
SLIDES. Every slide has
    view   the picture NederlandMapper projects while the slide is shown
           (the number of a folder in "Nederland Layer Images" on the Desktop)
    head   the heading
    text   two or three short sentences (None = the slide is only a map key)
    key    the few colours that matter on THIS slide (may be empty)
    timeline  (optional) name of an animated timeline shown under the text
           instead of the key strip: "arapaho" = glacier_timeline.py. It
           plays the measured years by itself and sends their views (24-27);
           "view" is the picture shown when the slide opens.
A "Sources" slide is added automatically at the end from the topic's "sources":
    from   short citations: what the information is and who it came from
    more   official (government) web sites where a visitor can learn more,
           written as a name and a short site address, never a long link

Writing rules (from the exhibit's owner):
  * One idea per slide, about 35 words. The text is shown large; longer text is
    shrunk to fit and becomes hard to read.
  * Plain statements a visitor of any background can follow, written the way
    a person at the nature center would say them. No dashes. No "it's not
    this, it's this" contrasts (say what is true and stop). No headings or
    labels built like "where this comes from", "what this does", "how X
    works", "what this means": name the thing itself instead.
  * Every fact must come from a source cited in the topic's "sources" (the
    exact pages and web addresses are in SOURCES.md, not on the screen).
    Sources are never named on the story slides.
  * English and Spanish must say the same thing.
  * Temperatures are written 32°F (no space) so they never wrap apart.
  * On a slide of a "live" topic, "{now}", "{wind}" and "{precip}" are replaced by the latest
    readings (temperature, wind, and snow and rain this hour).
"""


def K(color, en, es, style="solid", angle=45):
    """One map-key entry. style: solid, line, dash, hatch, outline, dot, gradient (every entry
    of the key is then a stop on one colour bar) or calendar (the key is the 7-day forecast)."""
    return {"color": color, "en": en, "es": es, "style": style, "angle": angle}


def T(en, es):
    return {"en": en, "es": es}


# The wind streaks' colours (windRGB in NederlandMapper/src/WeatherAnim.cpp), evenly spaced.
WIND_KEY = [
    K("#78aaff", "0 mph", "0 mph", style="gradient"),
    K("#ffffff", "15 mph", "15 mph", style="gradient"),
    K("#ff5a1e", "30 mph", "30 mph", style="gradient"),
]
PRECIP_KEY = [
    K("#ffffff", "Snow", "Nieve", style="dot"),
    K("#78beff", "Rain", "Lluvia", style="dot"),
]

# The temperature colours (FROST/COLD/MID/HOT in scripts/live_temperature.py): one gradient bar with
# these stops, evenly spaced, and the fill of the week calendar's boxes.
TEMP_STOPS = [(0, "#8c1ee6"), (32, "#0046ff"), (66, "#ffe100"), (100, "#e60000")]
TEMP_KEY = [K(c, f"{t}°F", f"{t}°F", style="gradient") for t, c in TEMP_STOPS]
# The touchscreen draws the 7-day forecast here (nederland_control._draw_calendar), not a key.
WEEK_CALENDAR = [K("#e07828", "7-day forecast", "Pronóstico de 7 días", style="calendar")]

TOPICS = [
    # ------------------------------------------------------------------ 1
    {
        "id": 1,
        "color": "#4f9d5d",
        "title": T("Foliage by Elevation", "Vegetación según la altitud"),
        "short": T("Forests from canyon to peak", "Bosques del cañón a las cumbres"),
        "slides": [
            {"view": 1,
             "head": T("The forest changes as you climb", "El bosque cambia al subir"),
             "text": T(
                 "It gets colder and snowier the higher you go. Trees that do well "
                 "in the canyon give way to others farther up. Each color on the "
                 "model is one kind of plant cover.",
                 "Cuanto más se sube, más frío hace y más nieva. Los árboles que "
                 "crecen bien en el cañón dejan su lugar a otros más arriba. Cada "
                 "color del modelo es un tipo de vegetación."),
             "key": []},
            {"view": 21,
             "head": T("Around town", "Cerca del pueblo"),
             "text": T(
                 "Ponderosa pine likes the sunny slopes and Douglas-fir takes the "
                 "shady ones. Lodgepole pine and aspen grow with them. This forest "
                 "reaches up to about 9,000 feet.",
                 "Al pino ponderosa le gustan las laderas soleadas y el abeto de "
                 "Douglas ocupa las sombreadas. El pino contorta y el álamo temblón "
                 "crecen con ellos. Este bosque llega hasta unos 9,000 pies."),
             "key": [K("#aac828", "Ponderosa pine", "Pino ponderosa"),
                     K("#00a096", "Douglas-fir forest", "Bosque de abeto de Douglas"),
                     K("#28aa3c", "Lodgepole pine", "Pino contorta"),
                     K("#ffc800", "Aspen", "Álamo temblón")]},
            {"view": 22,
             "head": T("The high forest", "El bosque alto"),
             "text": T(
                 "Above about 9,000 feet, Engelmann spruce and subalpine fir take "
                 "over the forest. Summers up here are short and cool. Limber pine hangs "
                 "on along the windy, rocky ridges.",
                 "Por encima de unos 9,000 pies, la pícea de Engelmann y el abeto "
                 "subalpino dominan el bosque. Aquí arriba los veranos son cortos y "
                 "frescos. El pino flexible resiste en las crestas rocosas y "
                 "ventosas."),
             "key": [K("#006e46", "Spruce and fir", "Pícea y abeto"),
                     K("#aa5adc", "Limber pine", "Pino flexible")]},
            {"view": 23,
             "head": T("Above the trees", "Sobre los árboles"),
             "text": T(
                 "Around 11,000 feet the forest ends. It is too cold and windy for "
                 "trees. Up here you find tundra plants a few inches tall, bare rock "
                 "and snowfields.",
                 "Alrededor de los 11,000 pies se acaba el bosque. Hace demasiado "
                 "frío y viento para los árboles. Aquí arriba hay plantas de tundra de "
                 "pocas pulgadas de alto, roca desnuda y campos de nieve."),
             "key": [K("#e696aa", "Alpine tundra", "Tundra alpina"),
                     K("#78787d", "Bare rock", "Roca desnuda"),
                     K("#ffffff", "Snow and ice", "Nieve y hielo")]},
            {"view": 1,
             "head": T("All the colors", "Todos los colores"),
             "text": None,
             "key": [K("#006e46", "Spruce-fir forest", "Bosque de pícea y abeto"),
                     K("#28aa3c", "Lodgepole pine", "Pino contorta"),
                     K("#aac828", "Ponderosa pine", "Pino ponderosa"),
                     K("#00a096", "Douglas-fir forest", "Bosque de abeto de Douglas"),
                     K("#aa5adc", "Limber pine", "Pino flexible"),
                     K("#ffc800", "Aspen", "Álamo temblón"),
                     K("#dc7828", "Shrubland", "Matorral"),
                     K("#96ff78", "Meadow and grassland", "Praderas y pastizales"),
                     K("#00dcff", "Willows and wetland", "Sauces y humedales"),
                     K("#e696aa", "Alpine tundra", "Tundra alpina"),
                     K("#78787d", "Bare rock", "Roca desnuda"),
                     K("#ffffff", "Snow and ice", "Nieve y hielo"),
                     K("#1e46ff", "Open water", "Agua")]},
        ],
        "sources": {
            "from": [
                T("Plant map: LANDFIRE, from the U.S. Forest Service, U.S. Department of the Interior and U.S. Geological Survey.",
                  "Mapa de vegetación: LANDFIRE, del Servicio Forestal, el Departamento del Interior y el Servicio Geológico de EE. UU."),
                T("Life zones and elevations: National Park Service; University of Colorado research in the Indian Peaks.",
                  "Zonas de vida y altitudes: Servicio de Parques Nacionales; estudios de la Universidad de Colorado en los Indian Peaks."),
                T("Sounds (shortened and mixed): Sue Riffe, Eric DeFonso, Ted Floyd (xeno-canto, CC BY-NC-SA 4.0); "
                  "dawiddevill, newlocknew (Freesound, CC BY 4.0).",
                  "Sonidos (acortados y mezclados): Sue Riffe, Eric DeFonso, Ted Floyd (xeno-canto, CC BY-NC-SA 4.0); "
                  "dawiddevill, newlocknew (Freesound, CC BY 4.0)."),
            ],
            "more": [
                T("Rocky Mountain National Park: nps.gov/romo", "Parque Nacional Rocky Mountain: nps.gov/romo"),
                T("Arapaho and Roosevelt National Forests: fs.usda.gov/arp",
                  "Bosques Nacionales Arapaho y Roosevelt: fs.usda.gov/arp"),
                T("LANDFIRE: landfire.gov", "LANDFIRE: landfire.gov"),
            ],
        },
    },
    # ------------------------------------------------------------------ 2
    {
        "id": 2,
        "color": "#3b8ec2",
        "title": T("Water & Glaciers", "Agua y glaciares"),
        "short": T("Glaciers, creeks and Barker Reservoir", "Glaciares, arroyos y el embalse Barker"),
        "slides": [
            {"view": 11,
             "head": T("Five small glaciers", "Cinco glaciares pequeños"),
             "text": T(
                 "Small glaciers sit in rocky bowls just below the Continental "
                 "Divide. The white dots show five: Arapaho, Arikaree, Navajo, "
                 "Isabelle and Fair. Arapaho has long been called Colorado's "
                 "largest glacier.",
                 "Hay glaciares pequeños en hoyas rocosas justo debajo de la "
                 "Divisoria Continental. Los puntos blancos muestran cinco: Arapaho, "
                 "Arikaree, Navajo, Isabelle y Fair. Desde hace mucho se dice que "
                 "Arapaho es el glaciar más grande de Colorado."),
             "key": [K("#ebfaff", "Glacier", "Glaciar", "dot")]},
            # Glacier timeline (2026-11-23). Numbers: glacier_record.py and SOURCES.md.
            {"view": 24,
             "timeline": "arapaho",
             "head": T("Watch Arapaho shrink", "Mire cómo se encoge Arapaho"),
             "text": T(
                 "Old maps and photos show Arapaho Glacier's size back to 1900. "
                 "Press a year, or let it play. On the model, the circle covers as much ground as the ice "
                 "did that year.",
                 "Mapas y fotos antiguos muestran el tamaño del glaciar Arapaho "
                 "desde 1900. Toque un año o déjelo avanzar. En el modelo, el círculo cubre tanto terreno como el "
                 "hielo ese año."),
             "key": [K("#ebfaff", "Glacier that year", "El glaciar ese año"),
                     K("#78b4d2", "Glacier in 1900", "El glaciar en 1900", "outline")]},
            {"view": 27,
             "head": T("Thinner, too", "También más delgado"),
             "text": T(
                 "From 1900 to 1960 the ice got about 2.5 feet thinner every year. "
                 "From 1960 to 2005 it thinned about 4 inches a year. A 2010 study "
                 "found the thickest ice was about 50 feet.",
                 "De 1900 a 1960 el hielo perdió unos 2.5 pies de grosor cada año. "
                 "De 1960 a 2005 perdió unas 4 pulgadas al año. Un estudio de 2010 "
                 "halló que el hielo más grueso medía unos 50 pies."),
             "key": [K("#ebfaff", "Glacier in 1999", "El glaciar en 1999"),
                     K("#78b4d2", "Glacier in 1900", "El glaciar en 1900", "outline")]},
            {"view": 27,
             "head": T("2026: little snow, record heat", "2026: poca nieve, calor récord"),
             "text": T(
                 "In 2026 Colorado had its worst snowpack on record, then record "
                 "summer heat. Arapaho lost nearly 10 feet of thickness that year. "
                 "Its glaciers thinned about twice as fast as in the five years before.",
                 "En 2026 Colorado tuvo la peor capa de nieve registrada y luego un "
                 "verano de calor récord. Arapaho perdió casi 10 pies de grosor ese "
                 "año. Sus glaciares adelgazaron cerca del doble de rápido que en los "
                 "cinco años anteriores."),
             "key": [K("#ebfaff", "Glacier in 1999", "El glaciar en 1999"),
                     K("#78b4d2", "Glacier in 1900", "El glaciar en 1900", "outline")]},
            {"view": 27,
             "head": T("The last corner", "El último rincón"),
             "text": T(
                 "The ice left sits in a shady corner below the peaks, where "
                 "avalanches add snow. In 2010 scientists expected that to slow the "
                 "loss, and wrote it could vanish in as few as 65 years at its "
                 "recent pace.",
                 "El hielo que queda está en un rincón con sombra bajo las cumbres, "
                 "donde las avalanchas suman nieve. En 2010 los científicos "
                 "esperaban que eso frenara la pérdida, y escribieron que a su ritmo "
                 "reciente podría desaparecer en apenas 65 años."),
             "key": [K("#ebfaff", "Glacier in 1999", "El glaciar en 1999"),
                     K("#78b4d2", "Glacier in 1900", "El glaciar en 1900", "outline")]},
            {"view": 12,
             "head": T("Meltwater heads downhill", "El deshielo corre cuesta abajo"),
             "text": T(
                 "Follow the dotted lines downhill from the ice. Arapaho and "
                 "Arikaree glaciers feed North Boulder Creek, and that creek carries "
                 "drinking water to the city of Boulder.",
                 "Siga las líneas de puntos cuesta abajo desde el hielo. Los "
                 "glaciares Arapaho y Arikaree alimentan North Boulder Creek, y ese "
                 "arroyo lleva agua potable a la ciudad de Boulder."),
             "key": [K("#ebfaff", "Glacier", "Glaciar", "dot"),
                     K("#c8d8e0", "Meltwater path", "Camino del deshielo", "dash"),
                     K("#285faa", "Creek", "Arroyo", "line")]},
            {"view": 13,
             "head": T("Snow fills Barker Reservoir", "La nieve llena el embalse Barker"),
             "text": T(
                 "Barker Reservoir is the lake beside Nederland. It fills with "
                 "melted snow from the outlined land, and Eldora's ski runs are on "
                 "that land too. Middle Boulder Creek and its streams bring the "
                 "water down.",
                 "El embalse Barker es el lago junto a Nederland. Se llena con la "
                 "nieve derretida de la zona marcada, donde también están las pistas "
                 "de esquí de Eldora. Middle Boulder Creek y sus arroyos traen el agua."),
             "key": [K("#00263a", "Land that drains to Barker", "Tierra que desagua en Barker", "outline_fill"),
                     K("#00d7ff", "Streams to Barker", "Arroyos hacia Barker", "line"),
                     K("#ffffff", "Eldora ski runs", "Pistas de esquí de Eldora", "line")]},
            {"view": 2,
             "head": T("All the creeks together", "Todos los arroyos juntos"),
             "text": T(
                 "Snow melts in late spring and the creeks run high. Barker Dam has "
                 "held back Middle Boulder Creek since 1910. Barker is one of "
                 "Boulder's main sources of drinking water.",
                 "La nieve se derrite a finales de la primavera y los arroyos "
                 "crecen. La presa Barker retiene Middle Boulder Creek desde 1910. "
                 "Barker es una de las principales fuentes de agua potable de Boulder."),
             "key": [K("#00d7ff", "Streams to Barker", "Arroyos hacia Barker", "line"),
                     K("#285faa", "Other creeks", "Otros arroyos", "line"),
                     K("#0096ff", "Lakes and reservoirs", "Lagos y embalses")]},
        ],
        "sources": {
            "from": [
                T("Glacier locations: U.S. Geological Survey. Streams: traced from the model's own terrain.",
                  "Ubicación de los glaciares: Servicio Geológico de EE. UU. Arroyos: trazados sobre el terreno del modelo."),
                T("Barker Reservoir and Boulder's water: City of Boulder.",
                  "Embalse Barker y el agua de Boulder: Ciudad de Boulder."),
                T("Arapaho Glacier since 1900: Arctic, Antarctic, and Alpine Research, 2010.",
                  "El glaciar Arapaho desde 1900: Arctic, Antarctic, and Alpine Research, 2010."),
                T("Glacier thinning in 2026: Colorado State University, reported by the Associated Press.",
                  "Pérdida de grosor en 2026: Universidad Estatal de Colorado, según Associated Press."),
                T("Arikaree Glacier and North Boulder Creek: University of Colorado Mountain Research Station.",
                  "Glaciar Arikaree y North Boulder Creek: Mountain Research Station, Universidad de Colorado."),
                T("Sounds (shortened and mixed): Ted Floyd, Sue Riffe, Dave Miller (xeno-canto, CC BY-NC-SA 4.0); "
                  "volivieri, Brown_Sound (Freesound, CC BY 4.0).",
                  "Sonidos (acortados y mezclados): Ted Floyd, Sue Riffe, Dave Miller (xeno-canto, CC BY-NC-SA 4.0); "
                  "volivieri, Brown_Sound (Freesound, CC BY 4.0)."),
                T("Eldora ski runs: OpenStreetMap contributors.",
                  "Pistas de esquí de Eldora: colaboradores de OpenStreetMap."),
            ],
            "more": [
                T("City of Boulder: bouldercolorado.gov", "Ciudad de Boulder: bouldercolorado.gov"),
                T("U.S. Geological Survey: usgs.gov", "Servicio Geológico de EE. UU.: usgs.gov"),
                T("Arapaho and Roosevelt National Forests: fs.usda.gov/arp",
                  "Bosques Nacionales Arapaho y Roosevelt: fs.usda.gov/arp"),
            ],
        },
    },
    # ------------------------------------------------------------------ 3
    {
        "id": 3,
        "color": "#c98a3a",
        "title": T("Animal Migration", "Migración animal"),
        "short": T("Elk, moose, deer and bears through the year", "Uapitíes, alces, venados y osos durante el año"),
        "slides": [
            {"view": 14,
             "head": T("Elk in summer", "El uapití en verano"),
             "text": T(
                 "Elk spend the summer up high, in the green areas. Calves are born "
                 "from late May into June. Pink stripes mark the places cows go to "
                 "give birth.",
                 "El uapití (elk) pasa el verano en lo alto, en las zonas verdes. "
                 "Las crías nacen de finales de mayo a junio. Las rayas rosas marcan "
                 "los lugares adonde van las hembras a parir."),
             "key": [K("#1e692d", "Summer range", "Área de verano"),
                     K("#3cbe50", "Herds gather here", "Aquí se juntan las manadas"),
                     K("#ff50c3", "Calving area", "Zona de cría", "hatch", 135)]},
            {"view": 15,
             "head": T("Elk in winter", "El uapití en invierno"),
             "text": T(
                 "Deep snow buries their food, so the herds move down to the blue "
                 "areas for winter. Colorado has more than 300,000 elk, the largest "
                 "population in the world.",
                 "La nieve profunda entierra su alimento, así que las manadas bajan "
                 "a las zonas azules para el invierno. Colorado tiene más de 300,000 "
                 "uapitíes, la población más grande del mundo."),
             "key": [K("#285ae1", "Winter range", "Área de invierno"),
                     K("#50d2ff", "Herds gather here", "Aquí se juntan las manadas")]},
            {"view": 16,
             "head": T("Crossing the road", "Cruzar la carretera"),
             "text": T(
                 "The yellow lines are routes herds follow between seasons. Red "
                 "marks the spots they cross a highway. On another Colorado highway, "
                 "wildlife bridges, underpasses and fences cut collisions by about "
                 "90 percent.",
                 "Las líneas amarillas son rutas que las manadas siguen entre "
                 "estaciones. El rojo marca los puntos donde cruzan una carretera. "
                 "En otra carretera de Colorado, puentes, pasos y cercas para fauna "
                 "redujeron los choques cerca de un 90 por ciento."),
             "key": [K("#ffe100", "Migration route", "Ruta migratoria", "line"),
                     K("#ff2d2d", "Highway crossing", "Cruce de carretera", "line")]},
            {"view": 7,
             "head": T("Moose", "Alce (moose)"),
             "text": T(
                 "Colorado released 24 moose in North Park in 1978 and 1979. More than "
                 "3,000 now live across the mountains. They eat the willows that "
                 "grow along creeks.",
                 "Colorado soltó 24 alces en North Park en 1978 y 1979. Hoy más de "
                 "3,000 viven por las montañas. Comen los sauces que crecen junto a "
                 "los arroyos."),
             "key": [K("#2350d7", "Winter range", "Área de invierno"),
                     K("#00cdaf", "Best habitat", "Mejor hábitat"),
                     K("#46d75a", "Moose gather here", "Aquí se juntan", "hatch", 45)]},
            {"view": 8,
             "head": T("Mule deer", "Venado bura"),
             "text": T(
                 "Mule deer come down to the blue areas for winter and eat shrubs. "
                 "Some Colorado mule deer walk 40 miles or more between their summer "
                 "and winter ranges.",
                 "El venado bura baja a las zonas azules para el invierno y come "
                 "arbustos. Algunos venados bura de Colorado caminan 40 millas o más "
                 "entre sus áreas de verano y de invierno."),
             "key": [K("#2350d7", "Winter range", "Área de invierno"),
                     K("#46d7ff", "Herds gather here", "Aquí se juntan las manadas")]},
            {"view": 9,
             "head": T("Black bears", "Osos negros"),
             "text": T(
                 "In fall a black bear tries to eat about 20,000 calories a day to "
                 "fatten up for winter. Orange stripes mark areas where bears and "
                 "people have had repeated run-ins.",
                 "En otoño un oso negro trata de comer unas 20,000 calorías al día "
                 "para engordar antes del invierno. Las rayas naranjas marcan zonas "
                 "donde osos y personas han tenido encuentros repetidos."),
             "key": [K("#32963f", "Summer feeding", "Alimentación de verano"),
                     K("#ffc328", "Fall feeding", "Alimentación de otoño"),
                     K("#ff7d00", "Bear and people conflicts", "Conflictos con personas", "hatch", 45)]},
        ],
        "sources": {
            "from": [
                T("Ranges and routes on the model: Colorado Parks and Wildlife, Species Activity Mapping.",
                  "Áreas y rutas del modelo: Colorado Parks and Wildlife, Species Activity Mapping."),
                T("Animal facts: Colorado Parks and Wildlife; National Park Service; U.S. Geological Survey.",
                  "Datos sobre los animales: Colorado Parks and Wildlife; Servicio de Parques Nacionales; Servicio Geológico de EE. UU."),
                T("Sounds (shortened and mixed): Sue Riffe (xeno-canto, CC BY-NC-SA 4.0); ayamahambho (Freesound, CC BY 4.0).",
                  "Sonidos (acortados y mezclados): Sue Riffe (xeno-canto, CC BY-NC-SA 4.0); ayamahambho (Freesound, CC BY 4.0)."),
                T("Wildlife crossings: Colorado Department of Transportation, Highway 9 study, 2015 to 2020.",
                  "Pasos de fauna: Departamento de Transporte de Colorado, estudio de la carretera 9, 2015 a 2020."),
            ],
            "more": [
                T("Colorado Parks and Wildlife: cpw.state.co.us", "Colorado Parks and Wildlife: cpw.state.co.us"),
                T("Rocky Mountain National Park: nps.gov/romo", "Parque Nacional Rocky Mountain: nps.gov/romo"),
                T("Colorado Department of Transportation: codot.gov", "Departamento de Transporte de Colorado: codot.gov"),
            ],
        },
    },
    # ------------------------------------------------------------------ 4
    {
        "id": 4,
        "color": "#b0566b",
        "title": T("Nederland Infrastructure", "Infraestructura de Nederland"),
        "short": T("Roads, homes, water and power", "Caminos, casas, agua y electricidad"),
        "slides": [
            {"view": 17,
             "head": T("Roads in and out", "Caminos de entrada y salida"),
             "text": T(
                 "Highway 119 runs down Boulder Canyon to Boulder. The Peak to Peak "
                 "Highway heads north toward Estes Park and south toward Black Hawk. "
                 "It dates to 1918 and is Colorado's oldest scenic byway.",
                 "La carretera 119 baja por el cañón de Boulder hasta Boulder. La "
                 "carretera Peak to Peak va al norte hacia Estes Park y al sur hacia "
                 "Black Hawk. Data de 1918 y es la ruta escénica más antigua de "
                 "Colorado."),
             "key": [K("#ffd21e", "State highway", "Carretera estatal", "line"),
                     K("#ffffff", "Other roads", "Otros caminos", "line")]},
            {"view": 18,
             "head": T("Homes in the forest", "Casas en el bosque"),
             "text": T(
                 "Each orange dot is a building. Many homes sit deep in the forest, "
                 "and wildfire is a danger there. In July 2016 the Cold Springs "
                 "Fire burned 528 acres and eight homes near town.",
                 "Cada punto naranja es un edificio. Muchas casas están dentro del "
                 "bosque, y allí los incendios son un peligro. En julio de 2016 "
                 "el incendio Cold Springs quemó 528 acres y ocho casas cerca del "
                 "pueblo."),
             "key": [K("#ffaa5a", "Building", "Edificio", "dot"),
                     K("#ff2d2d", "Fire station", "Estación de bomberos", "dot")]},
            {"view": 19,
             "head": T("Water and power", "Agua y electricidad"),
             "text": T(
                 "Barker Dam stands 175 feet tall. It was finished in 1910 to make "
                 "electricity. The City of Boulder bought it in 2001 and now runs it "
                 "mostly for drinking water.",
                 "La presa Barker mide 175 pies de alto. Se terminó en 1910 para "
                 "generar electricidad. La ciudad de Boulder la compró en 2001 y hoy "
                 "la usa sobre todo para agua potable."),
             "key": [K("#2d6eff", "Reservoir", "Embalse"),
                     K("#3ccdff", "Dam and water pipes", "Presa y tuberías de agua", "line"),
                     K("#78ff50", "Power line", "Línea eléctrica", "line")]},
            {"view": 20,
             "head": T("A railroad under the Divide", "Un tren bajo la Divisoria"),
             "text": T(
                 "The pink line is the railroad. Along the dashes, trains run 6.2 "
                 "miles through the Moffat Tunnel, under the Continental Divide. The "
                 "tunnel opened in 1928 and still carries freight and Amtrak trains.",
                 "La línea rosa es el ferrocarril. En el tramo punteado, los trenes "
                 "recorren 6.2 millas por el túnel Moffat, bajo la Divisoria "
                 "Continental. El túnel se abrió en 1928 y aún lleva trenes de carga "
                 "y de Amtrak."),
             "key": [K("#ff3cc8", "Railroad", "Ferrocarril", "line"),
                     K("#ff3cc8", "Moffat Tunnel", "Túnel Moffat", "dash")]},
        ],
        "sources": {
            "from": [
                T("Roads, buildings, power lines and railroad: OpenStreetMap contributors.",
                  "Caminos, edificios, líneas eléctricas y ferrocarril: colaboradores de OpenStreetMap."),
                T("Barker Dam and hydropower: City of Boulder; Boulder Reporting Lab, 2026.",
                  "Presa Barker y energía hidroeléctrica: Ciudad de Boulder; Boulder Reporting Lab, 2026."),
                T("Cold Springs Fire, 2016: Boulder Office of Disaster Management.",
                  "Incendio Cold Springs, 2016: Oficina de Manejo de Desastres de Boulder."),
                T("Peak to Peak Byway: U.S. Forest Service; Colorado Department of Transportation. Moffat Tunnel: Amtrak; Colorado State Library.",
                  "Ruta Peak to Peak: Servicio Forestal de EE. UU.; Departamento de Transporte de Colorado. Túnel Moffat: Amtrak; Biblioteca Estatal de Colorado."),
                T("Sounds (shortened and mixed): Eric DeFonso (xeno-canto, CC BY-NC-SA 4.0); morgantj (Freesound, CC BY 4.0).",
                  "Sonidos (acortados y mezclados): Eric DeFonso (xeno-canto, CC BY-NC-SA 4.0); morgantj (Freesound, CC BY 4.0)."),
            ],
            "more": [
                T("City of Boulder: bouldercolorado.gov", "Ciudad de Boulder: bouldercolorado.gov"),
                T("Boulder County: bouldercounty.gov", "Condado de Boulder: bouldercounty.gov"),
                T("Colorado Department of Transportation: codot.gov", "Departamento de Transporte de Colorado: codot.gov"),
            ],
        },
    },
    # ------------------------------------------------------------------ 5
    {
        "id": 5,
        "color": "#e07828",
        "title": T("Live Weather", "El tiempo en vivo"),
        "short": T("Temperature, wind, snow and the week ahead", "Temperatura, viento, nieve y la semana"),
        # scripts/live_temperature.py makes picture 5 and, with live_weather.py, the data for the animated
        # views 31-33 (NederlandMapper/src/WeatherAnim.cpp) every 15 minutes, from Open-Meteo.
        "live": True,
        "slides": [
            {"view": 5,
             "head": T("The temperature right now", "La temperatura ahora mismo"),
             "text": T(
                 "{now}"
                 "\n\nThe colors come from NOAA weather models, read at 64 points "
                 "across the map. Between those points the color is an estimate.",
                 "{now}"
                 "\n\nLos colores vienen de los modelos del tiempo de la NOAA, leídos "
                 "en 64 puntos del mapa. Entre esos puntos el color es una estimación."),
             "key": TEMP_KEY},
            {"view": 5,
             "head": T("Higher is colder", "Más alto, más frío"),
             "text": T(
                 "Air cools about 3.5°F for every 1,000 feet you climb, so the peaks "
                 "are usually colder than town. On calm, clear nights cold air can "
                 "sink and pool in the valleys.",
                 "El aire se enfría unos 3.5°F por cada 1,000 pies de subida, así "
                 "que las cumbres suelen estar más frías que el pueblo. En noches "
                 "despejadas y sin viento, el aire frío puede bajar y acumularse en "
                 "los valles."),
             "key": TEMP_KEY},
            {"view": 31,
             "head": T("The wind right now", "El viento ahora mismo"),
             "text": T(
                 "{wind}"
                 "\n\nEach streak points the way the wind blows at that spot. "
                 "Faster, more orange streaks mean stronger wind.",
                 "{wind}"
                 "\n\nCada trazo apunta hacia donde sopla el viento en ese lugar. "
                 "Los trazos más rápidos y más anaranjados indican viento más fuerte."),
             "key": WIND_KEY},
            {"view": 32,
             "head": T("Snow and rain this hour", "Nieve y lluvia en esta hora"),
             "text": T(
                 "{precip}"
                 "\n\nWhite sparkles are snow and blue dots are rain. More of them "
                 "means heavier snow or rain. Where nothing falls, the map stays dark.",
                 "{precip}"
                 "\n\nLos destellos blancos son nieve y los puntos azules, lluvia. Cuantos más "
                 "hay, más fuerte nieva o llueve. Donde no cae nada, el mapa queda oscuro."),
             "key": PRECIP_KEY},
            {"view": 33,
             "head": T("The week ahead", "La semana que viene"),
             "text": T(
                 "The map plays the next 7 days, 10 seconds a day, and dims at night. "
                 "Below are each day's high and low in Nederland.",
                 "El mapa muestra los próximos 7 días, 10 segundos por día, y se oscurece de noche. "
                 "Abajo, la máxima y la mínima de cada día en Nederland."),
             "key": WEEK_CALENDAR},
        ],
        "sources": {
            "from": [
                T("Live temperature, wind, snow, rain and the 7-day forecast: Open-Meteo, from NOAA weather models, updated about every hour.",
                  "Temperatura, viento, nieve, lluvia y pronóstico de 7 días en vivo: Open-Meteo, de modelos del tiempo de la NOAA, actualizados más o menos cada hora."),
                T("Air cooling with height and cold air in valleys: National Weather Service.",
                  "Enfriamiento del aire con la altura y aire frío en los valles: Servicio Meteorológico Nacional de EE. UU."),
            ],
            "more": [
                T("National Weather Service, Boulder office: weather.gov/bou",
                  "Servicio Meteorológico Nacional, oficina de Boulder: weather.gov/bou"),
            ],
        },
    },
    # ------------------------------------------------------------------ 6
    # Mountains (2026-12-02). Pictures 28-30 and the runs and peaks on 13 and 24-27
    # come from scripts/make_ski_landmarks.py (OpenStreetMap).
    {
        "id": 6,
        "color": "#9682c8",
        "title": T("Mountains and Skiing", "Montañas y esquí"),
        "short": T("Peaks, ski runs and the Divide", "Cumbres, pistas y la Divisoria"),
        "slides": [
            {"view": 28,
             "head": T("The Indian Peaks", "Los Indian Peaks"),
             "text": T(
                 "The tallest peaks rise along the Continental Divide, on the model's "
                 "western side. North Arapaho Peak is the highest, at about 13,500 feet. Many peaks "
                 "nearby are named after Native American tribes, like Apache, "
                 "Navajo and Arikaree.",
                 "Las cumbres más altas se alzan sobre la Divisoria Continental, en "
                 "el lado oeste del modelo. North Arapaho Peak es la más alta, con unos 13,500 pies. Muchas cumbres "
                 "cercanas llevan nombres de pueblos indígenas, como Apache, Navajo "
                 "y Arikaree."),
             "key": [K("#ebf5ff", "The three highest peaks", "Las tres más altas", "dot"),
                     K("#96a0af", "Other peaks over 12,000 feet", "Otras de más de 12,000 pies", "dot"),
                     K("#966437", "Bare rock", "Roca desnuda"),
                     K("#4b341e", "Alpine tundra", "Tundra alpina"),
                     K("#f5f8ff", "Snow and ice", "Nieve y hielo")]},
            {"view": 29,
             "head": T("Eldora ski area", "La estación de esquí Eldora"),
             "text": T(
                 "Eldora ski area opened in the early 1960s, just west of Nederland. "
                 "Its runs cover about 680 acres. Little Hawk, built in 1968, was "
                 "Eldora's first chairlift.",
                 "La estación de esquí Eldora abrió a principios de los años "
                 "sesenta, justo al oeste de Nederland. Sus pistas cubren unos 680 "
                 "acres. Little Hawk, de 1968, fue el primer telesilla de Eldora."),
             "key": [K("#28dc5a", "Easiest run", "Pista fácil", "line"),
                     K("#328cff", "More difficult", "Más difícil", "line"),
                     K("#ffffff", "Most difficult", "La más difícil", "line"),
                     K("#b98cff", "Chairlift", "Telesilla", "line"),
                     K("#c8c8c8", "Cross-country trail", "Pista de esquí de fondo", "dash")]},
            {"view": 30,
             "head": T("The Continental Divide", "La Divisoria Continental"),
             "text": T(
                 "The yellow line is the Continental Divide. Rain and snow that "
                 "fall west of it flow toward the Pacific Ocean. Water east of it, "
                 "including Nederland's, heads for the Gulf of Mexico.",
                 "La línea amarilla es la Divisoria Continental. La lluvia y la "
                 "nieve que caen al oeste corren hacia el océano Pacífico. El agua "
                 "del este, incluida la de Nederland, va hacia el golfo de México."),
             "key": [K("#ffcd3c", "Continental Divide", "Divisoria Continental", "line"),
                     K("#122a5f", "Flows to the Pacific", "Corre hacia el Pacífico"),
                     K("#503412", "Flows to the Gulf of Mexico", "Corre hacia el golfo de México")]},
        ],
        "sources": {
            "from": [
                T("Peaks, ski runs, lifts and the Continental Divide on the model: OpenStreetMap contributors.",
                  "Cumbres, pistas, telesillas y la Divisoria Continental en el modelo: colaboradores de OpenStreetMap."),
                T("Rock, tundra and snow: LANDFIRE, U.S. Geological Survey and U.S. Forest Service.",
                  "Roca, tundra y nieve: LANDFIRE, Servicio Geológico y Servicio Forestal de EE. UU."),
                T("Peak heights: U.S. Geological Survey; National Geodetic Survey. Peak names: Indian Peaks Wilderness Alliance.",
                  "Alturas de las cumbres: Servicio Geológico de EE. UU.; National Geodetic Survey. Nombres: Indian Peaks Wilderness Alliance."),
                T("Eldora's history and size: Colorado Ski Country USA; Colorado Ski History.",
                  "Historia y tamaño de Eldora: Colorado Ski Country USA; Colorado Ski History."),
                T("Where the water goes: Continental Divide Trail Coalition.",
                  "Hacia dónde va el agua: Continental Divide Trail Coalition."),
                T("Sounds (shortened and mixed): Ted Floyd, Sue Riffe (xeno-canto, CC BY-NC-SA 4.0); "
                  "Brown_Sound, newlocknew, volivieri (Freesound, CC BY 4.0).",
                  "Sonidos (acortados y mezclados): Ted Floyd, Sue Riffe (xeno-canto, CC BY-NC-SA 4.0); "
                  "Brown_Sound, newlocknew, volivieri (Freesound, CC BY 4.0)."),
            ],
            "more": [
                T("Arapaho and Roosevelt National Forests: fs.usda.gov/arp",
                  "Bosques Nacionales Arapaho y Roosevelt: fs.usda.gov/arp"),
                T("U.S. Geological Survey: usgs.gov", "Servicio Geológico de EE. UU.: usgs.gov"),
            ],
        },
    },
]


def _selftest(views=range(0, 34)):
    """Run by scripts/update_from_github.sh before an update is installed:
    a slip here would otherwise reach the exhibit as a crash on a visitor's tap."""
    styles = {"solid", "line", "dash", "hatch", "outline", "outline_fill", "dot", "gradient", "calendar"}
    both = lambda t: isinstance(t, dict) and all(isinstance(t.get(k), str) and t[k].strip() for k in ("en", "es"))  # noqa: E731
    hexc = lambda c: len(c) == 7 and c[0] == "#" and int(c[1:], 16) >= 0  # noqa: E731
    assert [t["id"] for t in TOPICS] == list(range(1, len(TOPICS) + 1))
    for t in TOPICS:
        assert hexc(t["color"]) and both(t["title"]) and both(t["short"]) and t["slides"], t["id"]
        for s in t["slides"]:
            where = (t["id"], s["head"]["en"])
            assert s["view"] in views and both(s["head"]), where
            assert s["text"] is None or both(s["text"]), where
            assert s["text"] is not None or s.get("key"), where
            assert s.get("timeline") in (None, "arapaho"), where
            for k in s.get("key") or []:
                assert hexc(k["color"]) and k["style"] in styles and k["en"] and k["es"], where
            grad = [k["style"] == "gradient" for k in s.get("key") or []]
            assert not any(grad) or (all(grad) and len(grad) >= 2), where   # a bar needs 2+ stops and nothing else
            for lang in ("en", "es"):
                text = s["head"][lang] + (s["text"] or {}).get(lang, "")
                assert "\u2014" not in text and "\u2013" not in text, where
                for tag in ("{now}", "{wind}", "{precip}"):
                    assert (tag in text) <= bool(t.get("live")), where
        for group in ("from", "more"):
            assert all(both(line) for line in t["sources"][group]), t["id"]
        assert all(": " in line[k] for line in t["sources"]["more"] for k in ("en", "es")), t["id"]   # "Name: site"
        assert "sounds" not in t["sources"], t["id"]   # required sound credits are lines in "from"
    print("exhibit_content ok: %d topics, %d slides" % (len(TOPICS), sum(len(t["slides"]) for t in TOPICS)))


if __name__ == "__main__":
    _selftest()
