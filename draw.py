#!/usr/bin/env python3
"""Render the news-image-20261128 front page: one 1024x1024 PNG summing
up the verified world news of Saturday 28 November 2026.

Deterministic: no randomness, no timestamps, no network calls. Fonts are
loaded from the fonts/ folder beside this script. Run:
    python3 draw.py
which writes entry.png next to this script.
"""
import os
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(BASE, "fonts")
W, H = 1024, 1024
MAX_BYTES = 1048576

PAPER = (250, 246, 236)
INK = (24, 24, 24)
NAVY = (18, 32, 64)
RED = (178, 34, 34)
GREY = (90, 90, 90)
LIGHT_GREY = (220, 216, 206)
CARD = (255, 253, 247)
OCEAN = (214, 231, 240)
LAND = (216, 210, 192)

# Region -> colour (used in the tally bar, panel accents, map pins, legend).
REGIONS = [
    ("N. AMERICA", 8, (138, 109, 31)),
    ("EUROPE", 7, (31, 78, 156)),
    ("MIDDLE EAST", 5, (176, 48, 48)),
    ("LATIN AMERICA", 5, (121, 85, 72)),
    ("E. EUROPE", 4, (106, 27, 154)),
    ("OCEANIA", 3, (0, 131, 143)),
    ("S. ASIA", 2, (194, 24, 91)),
    ("E. ASIA", 2, (230, 110, 0)),
    ("AFRICA", 2, (46, 125, 50)),
    ("SE ASIA", 1, (255, 143, 0)),
    ("GLOBAL", 1, (120, 120, 120)),
]
REGION_COLOR = {name: color for name, _n, color in REGIONS}

CERT_COLOR = {
    "OFFICIAL": (31, 78, 156),
    "CONFIRMED": (46, 125, 50),
    "REPORTED": (176, 124, 0),
    "CLAIM": (176, 48, 48),
}


def serif(size):
    return ImageFont.truetype(os.path.join(FONT_DIR, "DejaVuSerif-Bold.ttf"), size)


def sans(size):
    return ImageFont.truetype(os.path.join(FONT_DIR, "DejaVuSans.ttf"), size)


def sans_b(size):
    return ImageFont.truetype(os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf"), size)


def tw(draw, text, font):
    """Pixel width of text with the given font."""
    return draw.textlength(text, font=font)


def wrap(draw, text, font, max_w):
    """Wrap text to fit max_w, returning a list of lines."""
    lines = []
    for para in text.split("\n"):
        words = para.split()
        if not words:
            lines.append("")
            continue
        cur = words[0]
        for word in words[1:]:
            trial = cur + " " + word
            if tw(draw, trial, font) <= max_w:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        lines.append(cur)
    return lines


def wrap_limit(draw, text, font, max_w, max_lines):
    """Wrap text, truncating to max_lines with an ellipsis if needed."""
    lines = wrap(draw, text, font, max_w)
    if len(lines) <= max_lines:
        return lines
    lines = lines[:max_lines]
    while lines and tw(draw, lines[-1] + " ...", font) > max_w:
        lines[-1] = lines[-1][:-1]
    lines[-1] = lines[-1].rstrip() + " ..."
    return lines


def fit_font(draw, text, start_size, max_w, min_size, bold=True):
    """Largest font size (bold sans unless asked) that fits text on one line."""
    size = start_size
    while size > min_size:
        font = sans_b(size) if bold else sans(size)
        if tw(draw, text, font) <= max_w:
            return font
        size -= 1
    return sans_b(min_size) if bold else sans(min_size)


def center(draw, x0, x1, y, text, font, fill):
    w = tw(draw, text, font)
    draw.text(((x0 + x1 - w) / 2, y), text, font=font, fill=fill)


# ---------------------------------------------------------------- data ----
# 13 main panels: number, location, region, field, certainty, stat, scene
# kind, headline, summary, sources, map pin (lon, lat), plus an optional
# status ribbon on the scene and, for the three lead panels, a one-line
# WHY IT MATTERS.
PANELS = [
    dict(n=1, loc="ASADABAD, AFGHANISTAN", region="S. ASIA", field="DISASTER",
         cert="REPORTED", stat="7+ STUDENTS KILLED", scene="blast",
         ribbon="MORNING BLAST",
         head="Depot blast beside school kills students in Kunar",
         summ="A mining-explosives depot blew up beside a middle school in "
              "Asadabad on Saturday morning; about 100 people were hurt.",
         why="Explosives stored beside a school.",
         src="AP · Reuters", lon=71.2, lat=34.9),
    dict(n=2, loc="KYIV, UKRAINE", region="E. EUROPE", field="WAR",
         cert="CLAIM", stat="1,246 DRONES CLAIMED DOWN", scene="drones",
         ribbon="RECORD CLAIM",
         head="Record drone claims as Kyiv offers Black Sea truce",
         summ="Moscow says it downed 1,246 Ukrainian drones overnight; Kyiv "
              "says it stopped 141 of 162 Russian drones.",
         why="Reopens Black Sea food exports.",
         src="Reuters · RFE/RL", lon=30.5, lat=50.5),
    dict(n=3, loc="RIYADH, SAUDI ARABIA", region="MIDDLE EAST", field="DEFENCE",
         cert="OFFICIAL", stat="3rd WEAPON TYPE IN 72 HOURS", scene="missile",
         ribbon="INTERCEPTED",
         head="Saudi defences destroy Houthi missile aimed at Riyadh",
         summ="The intercepted cruise missile was the third weapon type fired "
              "at the kingdom in 72 hours.",
         why="Yemen's war nears the Saudi capital.",
         src="Saudi-led coalition · Reuters", lon=46.7, lat=24.6),
    dict(n=4, loc="JERUSALEM, ISRAEL", region="MIDDLE EAST", field="POLITICS",
         cert="OFFICIAL", stat="UNITY OFFER", scene="parliament",
         head="Netanyahu offers to let rival Eisenkot lead first",
         summ="Facing a coalition threat, Netanyahu said he would temporarily "
              "relinquish power to a unity government.",
         src="Reuters", lon=35.2, lat=31.8),
    dict(n=5, loc="GAZA CITY", region="MIDDLE EAST", field="WAR",
         cert="REPORTED", stat="17 MSF STAFF KILLED", scene="clinic",
         head="Israeli strike kills two MSF staff outside Gaza clinic",
         summ="MSF condemned the strike outside its Gaza City clinic; its "
              "staff killed in Gaza now number 17.",
         src="MSF · Gulf News", lon=34.5, lat=31.5),
    dict(n=6, loc="TAIPEI, TAIWAN", region="E. ASIA", field="ELECTIONS",
         cert="CONFIRMED", stat="22 CITIES AND COUNTIES VOTE", scene="ballot",
         head="Taiwan votes as China flies 33 jets around island",
         summ="Local elections across the island, plus a nuclear-power "
              "referendum; the opposition held Taipei.",
         src="Reuters · SCMP", lon=121.5, lat=25.0),
    dict(n=7, loc="MELBOURNE, AUSTRALIA", region="OCEANIA", field="ELECTIONS",
         cert="CONFIRMED", stat="12 YEARS OF LABOR ENDED", scene="flag",
         head="Conservatives sweep Victoria in a landslide",
         summ="Premier Carroll conceded to Liberal leader Jess Wilson, set to "
              "be the state's first elected woman premier.",
         src="Reuters · ABC", lon=145.0, lat=-37.8),
    dict(n=8, loc="NEW YORK, USA", region="N. AMERICA", field="RETAIL",
         cert="OFFICIAL", stat="$13.1BN ONLINE RECORD", scene="cart",
         head="Black Friday online sales jump 11% to a record $13.1bn",
         summ="Shoppers snapped up toys and AI gadgets online as inflation "
              "squeezed holiday budgets.",
         src="Adobe Analytics · Reuters", lon=-74.0, lat=40.7),
    dict(n=9, loc="WASHINGTON, USA", region="N. AMERICA", field="CRYPTO",
         cert="REPORTED", stat="-50% OVERNIGHT", scene="coin",
         head="Trump-backed World Liberty token halves overnight",
         summ="The Trump family-backed crypto token lost about half its value "
              "overnight, a warning on political tokens.",
         src="Reuters", lon=-77.0, lat=38.9),
    dict(n=10, loc="MYANMAR", region="SE ASIA", field="WAR",
         cert="REPORTED", stat="30+ KILLED", scene="drone",
         head="Myanmar jets strike a wedding and a market, killing 30+",
         summ="Military airstrikes hit a wedding and a market, killing at "
              "least 30 people, local media reported.",
         src="SCMP", lon=96.2, lat=19.8),
    dict(n=11, loc="VRAEM, PERU", region="LATIN AMERICA", field="DISASTER",
         cert="OFFICIAL", stat="8 KILLED · PILOT SURVIVES", scene="heli",
         head="Peru air force helicopter crash kills eight",
         summ="The helicopter went down in the VRAEM valley on a rescue "
              "mission; the pilot was the sole survivor.",
         src="Peru Air Force · AP", lon=-73.8, lat=-12.8),
    dict(n=12, loc="LOS ANGELES, USA", region="N. AMERICA", field="EARTH",
         cert="OFFICIAL", stat="MAGNITUDE 5.0", scene="quake",
         head="Magnitude 5 earthquake hits the Los Angeles area",
         summ="A magnitude 5 earthquake struck the Los Angeles area "
              "on Saturday.",
         src="USGS", lon=-118.2, lat=34.1),
    dict(n=13, loc="MANCHESTER, ENGLAND", region="EUROPE", field="SPORT",
         cert="CONFIRMED", stat="4-0 ROUT", scene="soccer",
         head="Brentford thrash Man United 4-0 on Pochettino debut",
         summ="Callum Wilson scored twice in the first half as Pochettino's "
              "home debut turned into a rout.",
         src="Reuters", lon=-2.2, lat=53.5),
]

# 27 briefs: (number, bold lead, rest of one-liner, source, region).
BRIEFS = [
    (14, "Madrid:", "Spain votes Sunday in a snap election; People's Party leads final polls", "Reuters", "EUROPE"),
    (15, "Zelensky:", "calls Trump's friendship with Putin strange, likens it to befriending Hitler", "BBC", "E. EUROPE"),
    (16, "Washington:", "Pentagon denies reported breach of Air Force Cloud One platform", "Reuters", "N. AMERICA"),
    (17, "Iowa:", "EPA tests find no lead in drinking water after Army azide detonation", "EPA", "N. AMERICA"),
    (18, "Mexico City:", "UN rapporteur Albanese arrives after Costa Rica barred her entry", "Reuters", "LATIN AMERICA"),
    (19, "Kampala:", "Uganda starts Africa's first mRNA Ebola vaccine trial", "Asharq Al-Awsat", "AFRICA"),
    (20, "Canary Is.:", "eight migrants found dead on a boat off El Hierro", "Al Jazeera", "EUROPE"),
    (21, "Tillaberi:", "at least 13 Niger National Guard members killed in attack", "Reuters", "AFRICA"),
    (22, "Quito:", "El Nino floods kill 34 in Ecuador; Piura in Peru under waist-high water", "AP", "LATIN AMERICA"),
    (23, "Ottawa:", "petition of some 290,000 Canadians to oust US ambassador reaches parliament", "The Guardian", "N. AMERICA"),
    (24, "Mexico:", "government slams US DEA cartel tip line as foreign interference", "Euronews", "LATIN AMERICA"),
    (25, "Buenos Aires:", "Argentina loses bid to halt UK oil drilling near the Falklands", "AP", "LATIN AMERICA"),
    (26, "Brussels:", "EU leaders name Spain's Hernandez de Cos as next ECB president", "Wires", "EUROPE"),
    (27, "Tirana:", "anti-government protests turn violent in Albania", "Reuters", "EUROPE"),
    (28, "Sydney:", "Australia gives its highest honour to the Bondi hero", "ABC", "OCEANIA"),
    (29, "Melbourne:", "WWE star Bronson Reed dies aged 38", "Wires", "OCEANIA"),
    (30, "Goa:", "IFFI closes; Rishab Shetty named best actor", "Festival", "S. ASIA"),
    (31, "London:", "Princess Kate tells her cancer story in an intimate documentary", "BBC", "EUROPE"),
    (32, "Beijing:", "shoppers shun premium puffers; budget down jackets under 500 yuan sell out", "Reuters", "E. ASIA"),
    (33, "Moscow:", "air force deputy chief charged over substantial kickbacks", "Reuters", "E. EUROPE"),
    (34, "Kyiv:", "Ukraine struck military and oil sites in 11 Russian regions in a week", "Reuters", "E. EUROPE"),
    (35, "Beirut:", "UN peacekeepers prepare to leave southern Lebanon", "UN", "MIDDLE EAST"),
    (36, "Gaza:", "Hamas says leader's son survived an Israeli strike", "Al Jazeera", "MIDDLE EAST"),
    (37, "Indiana:", "US regulators take over a troubled state bank", "FDIC", "N. AMERICA"),
    (38, "New York:", "Macy's holds its postponed 100th parade, a first weather delay in its history", "AP", "N. AMERICA"),
    (39, "Science:", "concussion study finds straight-line force, not rotation, the best predictor", "Journal", "GLOBAL"),
    (40, "Prague:", "Czech Gripen jets to get Iris-T missiles; first 40 secured", "Reuters", "EUROPE"),
]

# Saturday timeline: (marker, short label). Only markers the reporting
# supports: Taiwan's polls open 08:00 local (00:00 UTC) and the Macy's
# parade stepped off at 08:30 Eastern (13:30 UTC); the rest are dayparts.
TIMELINE = [
    ("00:00", "Taiwan polls open"),
    ("OVERNIGHT", "record drone claims"),
    ("MORNING", "Kunar depot blast"),
    ("13:30", "Macy's parade, New York"),
    ("EVENING", "Brentford 4-0 at United"),
]

# The day in numbers, for the dark rail beside the lead panels:
# (big figure, caption).
NUMBERS = [
    ("1,246", "drones Russia claims downed overnight"),
    ("$13.1bn", "US Black Friday online sales, a record"),
    ("33", "Chinese warplanes around Taiwan on vote day"),
    ("22", "Taiwan cities and counties voting"),
    ("17", "MSF staff now killed in Gaza"),
    ("4-0", "Brentford's rout at Old Trafford"),
]

EXCLUDED = ("Left out, other days' news: Germany's 556bn euro budget "
            "passed Fri 27 Nov, New Zealand's final count and the EU "
            "summit collapse were Thu-Fri stories, Kenya's Mackenzie "
            "verdict came on Fri 27 Nov. Still to come: Spain votes "
            "Sun 29 Nov.")

LEGEND = ("CONFIRMED = 2+ outlets  ·  OFFICIAL = on the record  ·  "
          "REPORTED = one wire  ·  CLAIM = one side's account")

# Simplified continent outlines as (lon, lat) points, equirectangular.
CONTINENTS = [
    # North America
    [(-168, 66), (-140, 70), (-125, 71), (-110, 73), (-95, 80), (-85, 70),
     (-75, 62), (-60, 55), (-55, 47), (-65, 44), (-75, 35), (-80, 26),
     (-85, 20), (-95, 16), (-105, 20), (-115, 28), (-125, 40), (-125, 49),
     (-140, 60), (-155, 58), (-165, 60)],
    # Greenland
    [(-55, 60), (-45, 60), (-40, 64), (-35, 68), (-25, 70), (-20, 74),
     (-30, 76), (-45, 76), (-55, 72), (-58, 64)],
    # South America
    [(-80, 10), (-75, 5), (-60, 5), (-50, 0), (-35, -8), (-40, -20),
     (-48, -28), (-58, -35), (-65, -45), (-70, -55), (-73, -40),
     (-73, -25), (-80, -15), (-81, -5)],
    # Europe
    [(-10, 36), (-9, 43), (-2, 48), (-5, 50), (0, 51), (5, 53), (8, 57),
     (10, 59), (18, 56), (21, 55), (24, 58), (28, 60), (30, 62), (32, 70),
     (40, 68), (45, 65), (40, 60), (35, 55), (30, 50), (28, 45), (23, 40),
     (20, 40), (15, 38), (12, 44), (8, 44), (3, 42), (0, 38), (-5, 36)],
    # Africa
    [(-6, 35), (-10, 31), (-17, 15), (-17, 5), (-12, -5), (-9, -13),
     (8, -18), (12, -26), (20, -35), (26, -34), (33, -26), (35, -18),
     (40, -10), (42, -1), (48, 5), (51, 11), (43, 12), (38, 18), (35, 28),
     (32, 31), (25, 32), (19, 33), (10, 37), (0, 36)],
    # Asia
    [(40, 68), (50, 70), (60, 70), (70, 73), (80, 73), (90, 75), (100, 77),
     (110, 76), (120, 73), (130, 72), (140, 72), (150, 70), (160, 69),
     (170, 66), (178, 65), (170, 60), (162, 56), (158, 52), (150, 59),
     (142, 55), (140, 45), (135, 43), (130, 40), (127, 38), (122, 32),
     (120, 28), (115, 22), (108, 18), (105, 10), (100, 8), (98, 12),
     (95, 16), (92, 20), (88, 22), (85, 18), (80, 15), (77, 8), (74, 20),
     (70, 23), (66, 25), (62, 25), (57, 26), (52, 27), (48, 30), (44, 29),
     (40, 32), (36, 36), (36, 42), (40, 46), (42, 50), (45, 55), (48, 60),
     (50, 65), (45, 68)],
    # Australia
    [(113, -22), (114, -30), (115, -35), (120, -34), (125, -32), (130, -32),
     (135, -35), (140, -38), (145, -38), (150, -37), (153, -32), (153, -27),
     (150, -22), (146, -19), (142, -15), (142, -11), (137, -12), (135, -15),
     (132, -12), (130, -13), (126, -14), (122, -17), (118, -20)],
]

# ------------------------------------------------------- vector scenes ----
# Each painter draws a simple geometric icon inside (x0, y0, x1, y1), which
# is the scene area above the stat strip. cx/cy = centre, s = scale.

def _star(d, cx, cy, r, fill):
    pts = []
    for i in range(10):
        ang = -90 + i * 36
        rr = r if i % 2 == 0 else r * 0.45
        import math
        pts.append((cx + rr * math.cos(math.radians(ang)),
                    cy + rr * math.sin(math.radians(ang))))
    d.polygon(pts, fill=fill)


def scene_ship(d, x0, y0, x1, y1):
    cx, cy, s = (x0 + x1) / 2, (y0 + y1) / 2, (y1 - y0) / 44.0
    d.rectangle([x0, y0, x1, y1], fill=(52, 96, 140))
    d.rectangle([x0, cy + 12 * s, x1, y1], fill=(30, 70, 110))
    d.polygon([(cx - 52 * s, cy + 2 * s), (cx + 52 * s, cy + 2 * s),
               (cx + 42 * s, cy + 14 * s), (cx - 42 * s, cy + 14 * s)],
              fill=(40, 40, 44))
    for i, col in enumerate([(178, 34, 34), (31, 78, 156), (230, 180, 40)]):
        d.rectangle([cx - 34 * s + i * 20 * s, cy - 12 * s,
                     cx - 18 * s + i * 20 * s, cy + 2 * s], fill=col)
    d.rectangle([cx + 30 * s, cy - 16 * s, cx + 44 * s, cy + 2 * s],
                fill=(240, 240, 235))
    d.line([cx + 44 * s, cy - 16 * s, cx + 44 * s, cy - 26 * s],
           fill=(240, 240, 235), width=2)
    _star(d, cx - 52 * s, cy - 6 * s, 9 * s, (255, 170, 0))


def scene_storm(d, x0, y0, x1, y1):
    cx, cy, s = (x0 + x1) / 2, (y0 + y1) / 2, (y1 - y0) / 44.0
    d.rectangle([x0, y0, x1, y1], fill=(58, 68, 88))
    for dx, dy, r in [(-30, -8, 16), (-8, -12, 19), (16, -8, 15), (34, -4, 11)]:
        d.ellipse([cx + (dx - r) * s, cy + (dy - r) * s,
                   cx + (dx + r) * s, cy + (dy + r) * s], fill=(200, 205, 212))
    d.polygon([(cx + 4 * s, cy + 2 * s), (cx - 4 * s, cy + 14 * s),
               (cx + 1 * s, cy + 14 * s), (cx - 4 * s, cy + 26 * s),
               (cx + 8 * s, cy + 10 * s), (cx + 3 * s, cy + 10 * s)],
              fill=(255, 214, 0))
    for dx in (-28, -14, 0, 14, 28):
        d.line([cx + dx * s, cy + 16 * s, cx + (dx - 3) * s, cy + 24 * s],
               fill=(140, 170, 210), width=2)


def scene_ballot(d, x0, y0, x1, y1):
    cx, cy, s = (x0 + x1) / 2, (y0 + y1) / 2, (y1 - y0) / 44.0
    d.rectangle([x0, y0, x1, y1], fill=(240, 234, 220))
    d.polygon([(cx - 8 * s, cy - 26 * s), (cx + 14 * s, cy - 26 * s),
               (cx + 10 * s, cy - 4 * s), (cx - 12 * s, cy - 4 * s)],
              fill=(255, 255, 255), outline=(24, 24, 24))
    d.line([cx - 4 * s, cy - 18 * s, cx + 2 * s, cy - 12 * s,
            cx + 10 * s, cy - 22 * s], fill=(46, 125, 50), width=3)
    d.rectangle([cx - 30 * s, cy - 4 * s, cx + 30 * s, cy + 22 * s],
                fill=(31, 78, 156))
    d.rectangle([cx - 18 * s, cy - 4 * s, cx + 18 * s, cy - 1 * s],
                fill=(24, 24, 24))
    d.rectangle([cx - 22 * s, cy + 22 * s, cx + 22 * s, cy + 26 * s],
                fill=(24, 24, 24))


def scene_virus(d, x0, y0, x1, y1):
    cx, cy, s = (x0 + x1) / 2, (y0 + y1) / 2, (y1 - y0) / 44.0
    import math
    d.rectangle([x0, y0, x1, y1], fill=(30, 70, 50))
    for i in range(12):
        ang = math.radians(i * 30)
        d.line([cx + 13 * s * math.cos(ang), cy + 13 * s * math.sin(ang),
                cx + 21 * s * math.cos(ang), cy + 21 * s * math.sin(ang)],
               fill=(120, 200, 120), width=3)
        d.ellipse([cx + 21 * s * math.cos(ang) - 3 * s,
                   cy + 21 * s * math.sin(ang) - 3 * s,
                   cx + 21 * s * math.cos(ang) + 3 * s,
                   cy + 21 * s * math.sin(ang) + 3 * s],
                  fill=(120, 200, 120))
    d.ellipse([cx - 14 * s, cy - 14 * s, cx + 14 * s, cy + 14 * s],
              fill=(46, 125, 50), outline=(120, 200, 120), width=2)
    for dx, dy in [(-6, -4), (5, -6), (0, 5), (7, 4), (-7, 6)]:
        d.ellipse([cx + dx * s - 2.5 * s, cy + dy * s - 2.5 * s,
                   cx + dx * s + 2.5 * s, cy + dy * s + 2.5 * s],
                  fill=(180, 230, 180))


def scene_pylon(d, x0, y0, x1, y1):
    cx, cy, s = (x0 + x1) / 2, (y0 + y1) / 2, (y1 - y0) / 44.0
    d.rectangle([x0, y0, x1, y1], fill=(226, 232, 238))
    d.line([cx - 18 * s, cy + 24 * s, cx, cy - 24 * s], fill=(60, 60, 60), width=3)
    d.line([cx + 18 * s, cy + 24 * s, cx, cy - 24 * s], fill=(60, 60, 60), width=3)
    d.line([cx - 12 * s, cy + 8 * s, cx + 12 * s, cy + 8 * s],
           fill=(60, 60, 60), width=2)
    d.line([cx - 6 * s, cy - 8 * s, cx + 6 * s, cy - 8 * s],
           fill=(60, 60, 60), width=2)
    d.line([cx - 26 * s, cy - 18 * s, cx + 26 * s, cy - 18 * s],
           fill=(60, 60, 60), width=3)
    d.polygon([(cx + 30 * s, cy - 14 * s), (cx + 24 * s, cy - 2 * s),
               (cx + 29 * s, cy - 2 * s), (cx + 24 * s, cy + 10 * s),
               (cx + 34 * s, cy - 6 * s), (cx + 29 * s, cy - 6 * s)],
              fill=(255, 180, 0))
    d.line([x0, cy - 18 * s, cx - 26 * s, cy - 18 * s], fill=(90, 90, 90), width=1)
    d.line([cx + 26 * s, cy - 18 * s, x1, cy - 18 * s], fill=(90, 90, 90), width=1)


def scene_parliament(d, x0, y0, x1, y1):
    cx, cy, s = (x0 + x1) / 2, (y0 + y1) / 2, (y1 - y0) / 44.0
    d.rectangle([x0, y0, x1, y1], fill=(238, 232, 214))
    d.polygon([(cx - 34 * s, cy - 6 * s), (cx, cy - 24 * s),
               (cx + 34 * s, cy - 6 * s)], fill=(120, 90, 50))
    d.ellipse([cx - 5 * s, cy - 17 * s, cx + 5 * s, cy - 7 * s],
              fill=(240, 240, 235))
    for i in range(5):
        dx = -28 * s + i * 14 * s
        d.rectangle([dx - 3 * s, cy - 6 * s, dx + 3 * s, cy + 18 * s],
                    fill=(250, 248, 240), outline=(120, 90, 50))
    d.rectangle([cx - 38 * s, cy + 18 * s, cx + 38 * s, cy + 24 * s],
                fill=(120, 90, 50))
    d.line([cx, cy - 24 * s, cx, cy - 32 * s], fill=(60, 60, 60), width=2)
    d.polygon([(cx, cy - 32 * s), (cx, cy - 26 * s), (cx + 10 * s, cy - 29 * s)],
              fill=(31, 78, 156))


def scene_chart(d, x0, y0, x1, y1):
    cx, cy, s = (x0 + x1) / 2, (y0 + y1) / 2, (y1 - y0) / 44.0
    d.rectangle([x0, y0, x1, y1], fill=(255, 255, 255))
    for i, h in enumerate([8, 13, 11, 18, 24]):
        bx = cx - 34 * s + i * 13 * s
        d.rectangle([bx, cy + 16 * s - h * s, bx + 9 * s, cy + 16 * s],
                    fill=(46, 125, 50) if i != 2 else (200, 60, 60))
    pts = [(cx - 34 * s, cy + 10 * s), (cx - 18 * s, cy + 2 * s),
           (cx - 4 * s, cy + 6 * s), (cx + 12 * s, cy - 8 * s),
           (cx + 30 * s, cy - 20 * s)]
    d.line(pts, fill=(31, 78, 156), width=3)
    d.polygon([(cx + 30 * s, cy - 20 * s), (cx + 20 * s, cy - 20 * s),
               (cx + 30 * s, cy - 10 * s)], fill=(31, 78, 156))


def scene_satellite(d, x0, y0, x1, y1):
    cx, cy, s = (x0 + x1) / 2, (y0 + y1) / 2, (y1 - y0) / 44.0
    d.rectangle([x0, y0, x1, y1], fill=(16, 24, 48))
    for dx, dy in [(-40, -18), (-20, -22), (30, -20), (42, 6), (-42, 12), (10, -26)]:
        d.ellipse([cx + dx * s - 1.5 * s, cy + dy * s - 1.5 * s,
                   cx + dx * s + 1.5 * s, cy + dy * s + 1.5 * s],
                  fill=(255, 255, 255))
    d.ellipse([x0 + 4, y0 + 4, x1 - 4, y1 - 4], outline=(90, 120, 180), width=1)
    d.rectangle([cx - 34 * s, cy - 6 * s, cx - 10 * s, cy + 6 * s],
                fill=(31, 78, 156), outline=(120, 170, 220))
    d.rectangle([cx + 10 * s, cy - 6 * s, cx + 34 * s, cy + 6 * s],
                fill=(31, 78, 156), outline=(120, 170, 220))
    d.rectangle([cx - 10 * s, cy - 9 * s, cx + 10 * s, cy + 9 * s],
                fill=(230, 180, 40), outline=(255, 255, 255))
    d.line([cx, cy - 9 * s, cx + 8 * s, cy - 18 * s], fill=(255, 255, 255), width=2)
    d.ellipse([cx + 5 * s, cy - 21 * s, cx + 11 * s, cy - 15 * s],
              outline=(255, 255, 255), width=2)


def scene_scales(d, x0, y0, x1, y1):
    cx, cy, s = (x0 + x1) / 2, (y0 + y1) / 2, (y1 - y0) / 44.0
    d.rectangle([x0, y0, x1, y1], fill=(238, 232, 214))
    d.rectangle([cx - 2 * s, cy - 22 * s, cx + 2 * s, cy + 22 * s],
                fill=(120, 90, 50))
    d.line([cx - 30 * s, cy - 14 * s, cx + 30 * s, cy - 14 * s],
           fill=(120, 90, 50), width=3)
    d.ellipse([cx - 4 * s, cy - 26 * s, cx + 4 * s, cy - 18 * s],
              fill=(230, 180, 40))
    for side in (-1, 1):
        px = cx + side * 30 * s
        d.line([px, cy - 14 * s, px - 10 * s, cy + 2 * s], fill=(120, 90, 50), width=2)
        d.line([px, cy - 14 * s, px + 10 * s, cy + 2 * s], fill=(120, 90, 50), width=2)
        d.pieslice([px - 11 * s, cy - 2 * s, px + 11 * s, cy + 10 * s],
                   0, 180, fill=(230, 180, 40))
    d.rectangle([cx - 14 * s, cy + 22 * s, cx + 14 * s, cy + 26 * s],
                fill=(120, 90, 50))


def scene_drone(d, x0, y0, x1, y1):
    cx, cy, s = (x0 + x1) / 2, (y0 + y1) / 2, (y1 - y0) / 44.0
    d.rectangle([x0, y0, x1, y1], fill=(214, 226, 238))
    d.line([cx - 26 * s, cy - 12 * s, cx + 26 * s, cy + 12 * s],
           fill=(60, 60, 60), width=3)
    d.line([cx - 26 * s, cy + 12 * s, cx + 26 * s, cy - 12 * s],
           fill=(60, 60, 60), width=3)
    d.ellipse([cx - 10 * s, cy - 7 * s, cx + 10 * s, cy + 7 * s],
              fill=(40, 40, 44))
    d.ellipse([cx - 4 * s, cy - 3 * s, cx + 4 * s, cy + 3 * s],
              fill=(178, 34, 34))
    for dx, dy in [(-26, -12), (26, -12), (-26, 12), (26, 12)]:
        d.ellipse([cx + dx * s - 8 * s, cy + dy * s - 2 * s,
                   cx + dx * s + 8 * s, cy + dy * s + 2 * s],
                  outline=(60, 60, 60), width=2)
    _star(d, cx + 40 * s, cy - 14 * s, 7 * s, (255, 170, 0))


def scene_pin(d, x0, y0, x1, y1):
    cx, cy, s = (x0 + x1) / 2, (y0 + y1) / 2, (y1 - y0) / 44.0
    d.rectangle([x0, y0, x1, y1], fill=(226, 236, 226))
    d.ellipse([x0 + 6, y0 + 6, x1 - 6, y1 - 6], outline=(180, 190, 180), width=1)
    d.ellipse([cx - 15 * s, cy - 24 * s, cx + 15 * s, cy + 6 * s],
              fill=(178, 34, 34))
    d.polygon([(cx - 13 * s, cy - 2 * s), (cx + 13 * s, cy - 2 * s),
               (cx, cy + 22 * s)], fill=(178, 34, 34))
    d.ellipse([cx - 6 * s, cy - 15 * s, cx + 6 * s, cy - 3 * s],
              fill=(255, 255, 255))


def scene_tank(d, x0, y0, x1, y1):
    cx, cy, s = (x0 + x1) / 2, (y0 + y1) / 2, (y1 - y0) / 44.0
    d.rectangle([x0, y0, x1, y1], fill=(232, 226, 210))
    d.line([x0, cy + 20 * s, x1, cy + 20 * s], fill=(120, 110, 90), width=2)
    d.rectangle([cx - 34 * s, cy + 2 * s, cx + 30 * s, cy + 16 * s],
                fill=(70, 90, 50))
    d.rectangle([cx - 16 * s, cy - 10 * s, cx + 10 * s, cy + 2 * s],
                fill=(90, 110, 66))
    d.line([cx + 10 * s, cy - 7 * s, cx + 38 * s, cy - 7 * s],
           fill=(60, 60, 60), width=4)
    for i in range(4):
        wx = cx - 26 * s + i * 16 * s
        d.ellipse([wx - 5 * s, cy + 12 * s, wx + 5 * s, cy + 22 * s],
                  fill=(40, 40, 40))
    _star(d, cx - 42 * s, cy - 16 * s, 6 * s, (230, 180, 40))


def scene_skater(d, x0, y0, x1, y1):
    cx, cy, s = (x0 + x1) / 2, (y0 + y1) / 2, (y1 - y0) / 44.0
    d.rectangle([x0, y0, x1, y1], fill=(190, 220, 240))
    d.rectangle([x0, cy + 18 * s, x1, y1], fill=(220, 238, 248))
    d.ellipse([cx - 6 * s, cy - 24 * s, cx + 6 * s, cy - 12 * s],
              fill=(24, 24, 24))
    d.line([cx, cy - 12 * s, cx + 2 * s, cy + 2 * s], fill=(178, 34, 34), width=4)
    d.line([cx, cy - 8 * s, cx - 12 * s, cy + 2 * s], fill=(178, 34, 34), width=3)
    d.line([cx, cy - 8 * s, cx + 12 * s, cy - 12 * s], fill=(178, 34, 34), width=3)
    d.line([cx + 2 * s, cy + 2 * s, cx - 8 * s, cy + 18 * s],
           fill=(24, 24, 24), width=3)
    d.line([cx + 2 * s, cy + 2 * s, cx + 14 * s, cy + 18 * s],
           fill=(24, 24, 24), width=3)
    d.line([cx - 12 * s, cy + 18 * s, cx - 2 * s, cy + 18 * s],
           fill=(120, 120, 120), width=2)
    d.line([cx + 10 * s, cy + 18 * s, cx + 20 * s, cy + 18 * s],
           fill=(120, 120, 120), width=2)
    for dx in (-30, 28):
        d.line([cx + dx * s, cy + 8 * s, cx + (dx + 8) * s, cy + 8 * s],
               fill=(255, 255, 255), width=2)


def scene_blast(d, x0, y0, x1, y1):
    cx, cy, s = (x0 + x1) / 2, (y0 + y1) / 2, (y1 - y0) / 44.0
    d.rectangle([x0, y0, x1, y1], fill=(240, 228, 208))
    # School building on the left
    bx = cx - 34 * s
    d.rectangle([bx - 14 * s, cy - 4 * s, bx + 14 * s, cy + 20 * s],
                fill=(250, 248, 240), outline=(120, 90, 50), width=2)
    d.polygon([(bx - 17 * s, cy - 4 * s), (bx, cy - 16 * s),
               (bx + 17 * s, cy - 4 * s)], fill=(150, 60, 40))
    d.rectangle([bx - 3 * s, cy + 6 * s, bx + 3 * s, cy + 20 * s],
                fill=(120, 90, 50))
    for dx in (-9, 9):
        d.rectangle([bx + dx * s - 3 * s, cy + 2 * s, bx + dx * s + 3 * s,
                     cy + 9 * s], fill=(120, 170, 220))
    # Explosion burst on the right
    ex, ey = cx + 22 * s, cy - 2 * s
    import math
    pts = []
    for i in range(16):
        ang = i * 22.5
        rr = 17 * s if i % 2 == 0 else 8 * s
        pts.append((ex + rr * math.cos(math.radians(ang)),
                    ey + rr * math.sin(math.radians(ang))))
    d.polygon(pts, fill=(255, 140, 0))
    d.ellipse([ex - 7 * s, ey - 7 * s, ex + 7 * s, ey + 7 * s],
              fill=(255, 200, 40))
    for dx, dy, r in [(-16, -14, 5), (14, -16, 6), (24, 8, 4)]:
        d.ellipse([ex + dx * s - r * s, ey + dy * s - r * s,
                   ex + dx * s + r * s, ey + dy * s + r * s],
                  fill=(170, 170, 170))
    d.line([x0 + 4 * s, cy + 22 * s, x1 - 4 * s, cy + 22 * s],
           fill=(120, 90, 50), width=2)


def scene_drones(d, x0, y0, x1, y1):
    cx, cy, s = (x0 + x1) / 2, (y0 + y1) / 2, (y1 - y0) / 44.0
    d.rectangle([x0, y0, x1, y1], fill=(24, 30, 52))
    for dx, dy in [(-38, -16), (-12, -22), (18, -18), (40, -8), (-24, 2),
                   (6, -4), (30, 8), (-44, 10)]:
        d.ellipse([cx + dx * s - 1.2 * s, cy + dy * s - 1.2 * s,
                   cx + dx * s + 1.2 * s, cy + dy * s + 1.2 * s],
                  fill=(255, 255, 255))

    def drone(px, py, sc, col):
        d.line([px - 7 * sc, py - 5 * sc, px + 7 * sc, py + 5 * sc],
               fill=col, width=2)
        d.line([px - 7 * sc, py + 5 * sc, px + 7 * sc, py - 5 * sc],
               fill=col, width=2)
        d.ellipse([px - 3 * sc, py - 3 * sc, px + 3 * sc, py + 3 * sc],
                  fill=col)
        for ox, oy in [(-7, -5), (7, -5), (-7, 5), (7, 5)]:
            d.ellipse([px + ox * sc - 2.4 * sc, py + oy * sc - 2.4 * sc,
                       px + ox * sc + 2.4 * sc, py + oy * sc + 2.4 * sc],
                      outline=(200, 200, 200), width=1)

    drone(cx - 26 * s, cy - 6 * s, s, (220, 220, 220))
    drone(cx + 2 * s, cy + 6 * s, s * 1.25, (255, 180, 0))
    drone(cx + 28 * s, cy - 10 * s, s * 0.85, (220, 220, 220))
    drone(cx + 36 * s, cy + 12 * s, s * 0.7, (180, 180, 180))


def scene_missile(d, x0, y0, x1, y1):
    cx, cy, s = (x0 + x1) / 2, (y0 + y1) / 2, (y1 - y0) / 44.0
    d.rectangle([x0, y0, x1, y1], fill=(30, 40, 66))
    for dx, dy in [(-40, -18), (36, -20), (-18, -24), (12, -14)]:
        d.ellipse([cx + dx * s - 1.2 * s, cy + dy * s - 1.2 * s,
                   cx + dx * s + 1.2 * s, cy + dy * s + 1.2 * s],
                  fill=(255, 255, 255))
    # Incoming missile, nose down-left, flame at the tail
    d.polygon([(cx - 26 * s, cy + 14 * s), (cx - 12 * s, cy - 2 * s),
               (cx - 4 * s, cy - 10 * s), (cx + 2 * s, cy - 4 * s),
               (cx - 10 * s, cy + 12 * s)], fill=(210, 210, 215))
    d.polygon([(cx - 4 * s, cy - 10 * s), (cx + 6 * s, cy - 20 * s),
               (cx + 2 * s, cy - 4 * s)], fill=(255, 140, 0))
    d.polygon([(cx + 6 * s, cy - 20 * s), (cx + 12 * s, cy - 26 * s),
               (cx + 4 * s, cy - 12 * s)], fill=(255, 200, 40))
    # Interceptor streak rising from the ground
    d.line([cx + 30 * s, cy + 22 * s, cx + 6 * s, cy - 16 * s],
           fill=(120, 220, 255), width=2)
    # Intercept burst where they meet
    ex, ey = cx + 4 * s, cy - 18 * s
    import math
    pts = []
    for i in range(12):
        ang = i * 30
        rr = 9 * s if i % 2 == 0 else 4 * s
        pts.append((ex + rr * math.cos(math.radians(ang)),
                    ey + rr * math.sin(math.radians(ang))))
    d.polygon(pts, fill=(255, 220, 80))
    # City skyline along the bottom
    for i, hgt in enumerate([10, 16, 8, 13, 9]):
        bx = x0 + 8 * s + i * 19 * s
        d.rectangle([bx, cy + 22 * s - hgt * s, bx + 13 * s, cy + 22 * s],
                    fill=(16, 22, 40))
    d.line([x0, cy + 22 * s, x1, cy + 22 * s], fill=(90, 100, 130), width=2)


def scene_clinic(d, x0, y0, x1, y1):
    cx, cy, s = (x0 + x1) / 2, (y0 + y1) / 2, (y1 - y0) / 44.0
    d.rectangle([x0, y0, x1, y1], fill=(232, 238, 240))
    d.rectangle([cx - 30 * s, cy - 16 * s, cx + 30 * s, cy + 20 * s],
                fill=(252, 252, 250), outline=(140, 140, 140), width=2)
    d.rectangle([cx - 34 * s, cy - 20 * s, cx + 34 * s, cy - 16 * s],
                fill=(120, 120, 120))
    # Red cross
    d.rectangle([cx - 3 * s, cy - 12 * s, cx + 3 * s, cy + 2 * s],
                fill=(200, 40, 40))
    d.rectangle([cx - 7 * s, cy - 8 * s, cx + 7 * s, cy - 2 * s],
                fill=(200, 40, 40))
    for dx in (-22, 22):
        d.rectangle([cx + dx * s - 5 * s, cy + 4 * s, cx + dx * s + 5 * s,
                     cy + 12 * s], fill=(120, 170, 220))
    d.rectangle([cx - 4 * s, cy + 10 * s, cx + 4 * s, cy + 20 * s],
                fill=(110, 110, 110))
    d.line([x0 + 4 * s, cy + 22 * s, x1 - 4 * s, cy + 22 * s],
           fill=(150, 150, 150), width=2)


def scene_flag(d, x0, y0, x1, y1):
    cx, cy, s = (x0 + x1) / 2, (y0 + y1) / 2, (y1 - y0) / 44.0
    d.rectangle([x0, y0, x1, y1], fill=(210, 230, 245))
    d.line([cx - 26 * s, cy - 24 * s, cx - 26 * s, cy + 22 * s],
           fill=(90, 90, 90), width=3)
    # Waving flag: dark blue field, white stars, a red-white corner hint
    d.polygon([(cx - 26 * s, cy - 24 * s), (cx + 28 * s, cy - 20 * s),
               (cx + 28 * s, cy - 2 * s), (cx - 26 * s, cy - 6 * s)],
              fill=(0, 40, 120))
    d.polygon([(cx - 26 * s, cy - 24 * s), (cx - 2 * s, cy - 22 * s),
               (cx - 2 * s, cy - 14 * s), (cx - 26 * s, cy - 15 * s)],
              fill=(160, 30, 40))
    for dx, dy in [(8, -14), (18, -8), (12, -4), (22, -16)]:
        _star(d, cx + dx * s, cy + dy * s, 2.6 * s, (255, 255, 255))
    d.rectangle([x0, cy + 22 * s, x1, y1], fill=(90, 160, 90))


def scene_cart(d, x0, y0, x1, y1):
    cx, cy, s = (x0 + x1) / 2, (y0 + y1) / 2, (y1 - y0) / 44.0
    d.rectangle([x0, y0, x1, y1], fill=(250, 246, 236))
    # Basket
    d.polygon([(cx - 30 * s, cy - 14 * s), (cx + 26 * s, cy - 14 * s),
               (cx + 20 * s, cy + 8 * s), (cx - 24 * s, cy + 8 * s)],
              outline=(60, 60, 60), width=3)
    for i in range(4):
        lx = cx - 26 * s + i * 13 * s
        d.line([lx, cy - 13 * s, lx - 1 * s, cy + 7 * s],
               fill=(120, 120, 120), width=2)
    d.line([cx - 28 * s, cy - 4 * s, cx + 23 * s, cy - 4 * s],
           fill=(120, 120, 120), width=2)
    d.line([cx + 26 * s, cy - 14 * s, cx + 36 * s, cy - 18 * s],
           fill=(60, 60, 60), width=3)
    # Goods in the basket
    d.rectangle([cx - 22 * s, cy - 22 * s, cx - 8 * s, cy - 14 * s],
                fill=(200, 60, 60))
    d.ellipse([cx - 2 * s, cy - 24 * s, cx + 12 * s, cy - 13 * s],
              fill=(255, 180, 0))
    # Legs and wheels
    d.line([cx - 22 * s, cy + 8 * s, cx - 18 * s, cy + 16 * s],
           fill=(60, 60, 60), width=3)
    d.line([cx + 18 * s, cy + 8 * s, cx + 14 * s, cy + 16 * s],
           fill=(60, 60, 60), width=3)
    for wx in (-18, 14):
        d.ellipse([cx + wx * s - 4.5 * s, cy + 15 * s, cx + wx * s + 4.5 * s,
                   cy + 24 * s], fill=(40, 40, 40))
    # Price tag
    d.polygon([(cx + 30 * s, cy + 2 * s), (cx + 44 * s, cy + 2 * s),
               (cx + 44 * s, cy + 14 * s), (cx + 30 * s, cy + 14 * s)],
              fill=(255, 214, 0), outline=(160, 120, 0))
    d.text((cx + 32 * s, cy + 4 * s), "-50%", font=sans_b(int(9 * s) + 4),
           fill=(120, 30, 30))


def scene_coin(d, x0, y0, x1, y1):
    cx, cy, s = (x0 + x1) / 2, (y0 + y1) / 2, (y1 - y0) / 44.0
    d.rectangle([x0, y0, x1, y1], fill=(28, 28, 36))
    d.ellipse([cx - 30 * s, cy - 20 * s, cx + 2 * s, cy + 20 * s],
              fill=(240, 185, 60), outline=(180, 130, 30), width=2)
    d.ellipse([cx - 25 * s, cy - 15 * s, cx - 3 * s, cy + 15 * s],
              outline=(180, 130, 30), width=2)
    d.text((cx - 20 * s, cy - 9 * s), "W", font=sans_b(int(16 * s) + 6),
           fill=(120, 80, 10))
    # Falling chart line across the coin and beyond
    pts = [(cx - 34 * s, cy - 16 * s), (cx - 12 * s, cy - 8 * s),
           (cx + 8 * s, cy + 2 * s), (cx + 30 * s, cy + 16 * s)]
    d.line(pts, fill=(220, 50, 50), width=3)
    d.polygon([(cx + 30 * s, cy + 16 * s), (cx + 19 * s, cy + 15 * s),
               (cx + 29 * s, cy + 6 * s)], fill=(220, 50, 50))
    d.ellipse([cx + 16 * s, cy - 20 * s, cx + 34 * s, cy - 4 * s],
              fill=(200, 200, 205), outline=(140, 140, 145), width=2)


def scene_heli(d, x0, y0, x1, y1):
    cx, cy, s = (x0 + x1) / 2, (y0 + y1) / 2, (y1 - y0) / 44.0
    d.rectangle([x0, y0, x1, y1], fill=(215, 228, 238))
    # Mountain valley backdrop
    d.polygon([(x0, y1), (cx - 20 * s, cy - 6 * s), (cx + 6 * s, y1)],
              fill=(170, 180, 170))
    d.polygon([(cx + 2 * s, y1), (cx + 30 * s, cy - 2 * s), (x1, y1)],
              fill=(150, 165, 150))
    # Body and tail
    d.ellipse([cx - 20 * s, cy - 8 * s, cx + 8 * s, cy + 12 * s],
              fill=(90, 100, 110), outline=(50, 55, 60), width=2)
    d.polygon([(cx - 6 * s, cy - 4 * s), (cx + 4 * s, cy - 4 * s),
               (cx + 2 * s, cy + 6 * s), (cx - 4 * s, cy + 6 * s)],
              fill=(150, 200, 235))
    d.line([cx + 6 * s, cy + 2 * s, cx + 32 * s, cy - 6 * s],
           fill=(90, 100, 110), width=4)
    d.line([cx + 32 * s, cy - 12 * s, cx + 32 * s, cy + 1 * s],
           fill=(90, 100, 110), width=3)
    # Rotor
    d.line([cx - 30 * s, cy - 14 * s, cx + 22 * s, cy - 14 * s],
           fill=(40, 40, 40), width=3)
    d.line([cx - 6 * s, cy - 8 * s, cx - 6 * s, cy - 14 * s],
           fill=(40, 40, 40), width=3)
    # Skids
    d.line([cx - 18 * s, cy + 16 * s, cx + 4 * s, cy + 16 * s],
           fill=(50, 55, 60), width=2)
    d.line([cx - 14 * s, cy + 12 * s, cx - 14 * s, cy + 16 * s],
           fill=(50, 55, 60), width=2)
    d.line([cx - 2 * s, cy + 12 * s, cx - 2 * s, cy + 16 * s],
           fill=(50, 55, 60), width=2)


def scene_quake(d, x0, y0, x1, y1):
    cx, cy, s = (x0 + x1) / 2, (y0 + y1) / 2, (y1 - y0) / 44.0
    d.rectangle([x0, y0, x1, y1], fill=(235, 240, 245))
    gy = cy + 12 * s
    # Two houses, one tilted
    for hx, tilt in [(-28, 0), (16, 3)]:
        d.rectangle([cx + hx * s, gy - 16 * s + tilt * s, cx + hx * s + 20 * s,
                     gy + tilt * s], fill=(250, 248, 240),
                    outline=(120, 90, 50), width=2)
        d.polygon([(cx + hx * s - 3 * s, gy - 16 * s + tilt * s),
                   (cx + hx * s + 10 * s, gy - 26 * s + tilt * s),
                   (cx + hx * s + 23 * s, gy - 16 * s + tilt * s)],
                  fill=(150, 60, 40))
    # Cracked ground
    d.rectangle([x0, gy, x1, y1], fill=(196, 178, 150))
    pts = [(x0 + 6 * s, gy + 2 * s), (cx - 18 * s, gy + 5 * s),
           (cx - 8 * s, gy + 3 * s), (cx + 2 * s, gy + 7 * s),
           (cx + 12 * s, gy + 4 * s), (x1 - 6 * s, gy + 6 * s)]
    d.line(pts, fill=(70, 55, 40), width=3)
    # Motion arcs over the houses
    for r in (26, 33):
        d.arc([cx - r * s, cy - r * s + 6 * s, cx + r * s, cy + r * s + 6 * s],
              start=200, end=340, fill=(200, 60, 60), width=2)


def scene_soccer(d, x0, y0, x1, y1):
    cx, cy, s = (x0 + x1) / 2, (y0 + y1) / 2, (y1 - y0) / 44.0
    d.rectangle([x0, y0, x1, y1], fill=(60, 140, 70))
    d.line([x0, cy + 20 * s, x1, cy + 20 * s], fill=(255, 255, 255), width=2)
    # Goal frame on the right
    d.rectangle([cx + 8 * s, cy - 18 * s, cx + 40 * s, cy + 16 * s],
                outline=(255, 255, 255), width=3)
    for i in range(3):
        d.line([cx + 8 * s, cy - 18 * s + i * 11 * s, cx + 40 * s,
                cy - 18 * s + i * 11 * s], fill=(220, 220, 220), width=1)
    # Ball flying in from the left
    bx, by = cx - 24 * s, cy - 4 * s
    d.ellipse([bx - 11 * s, by - 11 * s, bx + 11 * s, by + 11 * s],
              fill=(255, 255, 255), outline=(30, 30, 30), width=2)
    d.polygon([(bx - 3 * s, by - 4 * s), (bx + 3 * s, by - 4 * s),
               (bx + 5 * s, by + 1 * s), (bx, by + 5 * s),
               (bx - 5 * s, by + 1 * s)], fill=(30, 30, 30))
    for dx, dy in [(-30, -14), (-22, -8)]:
        d.line([cx + dx * s, cy + dy * s, cx + dx * s + 8 * s,
                cy + dy * s], fill=(255, 255, 255), width=2)


SCENES = {
    "ship": scene_ship, "storm": scene_storm, "ballot": scene_ballot,
    "virus": scene_virus, "pylon": scene_pylon, "parliament": scene_parliament,
    "chart": scene_chart, "satellite": scene_satellite, "scales": scene_scales,
    "drone": scene_drone, "pin": scene_pin, "tank": scene_tank,
    "skater": scene_skater, "blast": scene_blast, "drones": scene_drones,
    "missile": scene_missile, "clinic": scene_clinic, "flag": scene_flag,
    "cart": scene_cart, "coin": scene_coin, "heli": scene_heli,
    "quake": scene_quake, "soccer": scene_soccer,
}

# ------------------------------------------------------------- layout -----
MARGIN = 10
CONTENT_W = W - 2 * MARGIN


def draw_cert_badge(d, x1, y, text):
    """Right-aligned certainty badge ending at x1, top at y. Returns its x0."""
    font = sans_b(9)
    w = tw(d, text, font) + 12
    x0 = x1 - w
    col = CERT_COLOR[text]
    d.rounded_rectangle([x0, y, x1, y + 14], radius=3, fill=col)
    d.text((x0 + 6, y + 2), text, font=font, fill=(255, 255, 255))
    return x0


def draw_panel(d, p, x, y, w, h, big):
    """One numbered story panel. big=True for the 3 wide top-row panels."""
    accent = REGION_COLOR[p["region"]]
    d.rectangle([x, y, x + w, y + h], fill=CARD, outline=accent, width=2)
    d.rectangle([x, y, x + w, y + 3], fill=accent)
    px, py = x + 6, y + 7
    # Number badge
    r = 11 if big else 10
    d.ellipse([px, py, px + 2 * r, py + 2 * r], fill=accent)
    num_font = sans_b(12 if big else 11)
    num = str(p["n"])
    d.text((px + r - tw(d, num, num_font) / 2, py + r - 7), num,
           font=num_font, fill=(255, 255, 255))
    # Location + field tag: shrink, then drop the field, then truncate
    tag_x = px + 2 * r + 6
    badge_w = 78 if big else 72
    avail = x + w - 6 - badge_w - tag_x - 4
    tag_size = 10 if big else 9
    tag = "%s · %s" % (p["loc"], p["field"])
    while tag_size > 7 and tw(d, tag, sans_b(tag_size)) > avail:
        tag_size -= 1
    if tw(d, tag, sans_b(tag_size)) > avail:
        tag = p["loc"]
        while tag_size > 7 and tw(d, tag, sans_b(tag_size)) > avail:
            tag_size -= 1
    if tw(d, tag, sans_b(tag_size)) > avail:
        while (tw(d, tag + "...", sans_b(tag_size)) > avail
               and len(tag) > 4):
            tag = tag[:-1]
        tag = tag.rstrip() + "..."
    d.text((tag_x, py + 2), tag, font=sans_b(tag_size), fill=accent)
    draw_cert_badge(d, x + w - 6, py, p["cert"])
    # Scene + stat strip
    scene_y0 = y + 28 if big else y + 26
    scene_h = 54 if big else 42
    if big and p.get("why"):
        scene_h = 44  # make room for the WHY IT MATTERS line below
    scene_y1 = scene_y0 + scene_h
    stat_h = 20 if big else 17
    SCENES[p["scene"]](d, x + 6, scene_y0, x + w - 6, scene_y1 - stat_h)
    # Status ribbon across the top-right corner of the scene
    if p.get("ribbon"):
        rfont = sans_b(8)
        rw = tw(d, p["ribbon"], rfont) + 10
        rx1 = x + w - 6
        d.rectangle([rx1 - rw, scene_y0, rx1, scene_y0 + 13],
                    fill=(150, 25, 25))
        d.text((rx1 - rw + 5, scene_y0 + 2), p["ribbon"], font=rfont,
               fill=(255, 255, 255))
    d.rectangle([x + 6, scene_y1 - stat_h, x + w - 6, scene_y1],
                fill=(24, 24, 24))
    stat_font = fit_font(d, p["stat"], 15 if big else 12,
                         w - 16, 9 if big else 8)
    center(d, x + 6, x + w - 6, scene_y1 - stat_h + (4 if big else 3),
           p["stat"], stat_font, (255, 255, 255))
    # Headline
    head_y = scene_y1 + 4
    head_size = 15 if big else 12
    head_font = sans_b(head_size)
    head_lines = wrap(d, p["head"], head_font, w - 12)
    while len(head_lines) > 2 and head_size > 10:
        head_size -= 1
        head_font = sans_b(head_size)
        head_lines = wrap(d, p["head"], head_font, w - 12)
    for i, line in enumerate(head_lines[:2]):
        d.text((x + 6, head_y + i * (head_size + 2)), line,
               font=head_font, fill=INK)
    head_h = len(head_lines[:2]) * (head_size + 2)
    # Summary
    summ_y = head_y + head_h + 1
    summ_font = sans(11 if big else 9)
    max_summ = 2
    summ_lines = wrap_limit(d, p["summ"], summ_font, w - 12, max_summ)
    for i, line in enumerate(summ_lines):
        d.text((x + 6, summ_y + i * (12 if big else 11)), line,
               font=summ_font, fill=(50, 50, 50))
    # WHY IT MATTERS, one line, lead panels only
    if big and p.get("why"):
        why_y = summ_y + len(summ_lines) * 12 + 2
        lead = "WHY IT MATTERS "
        d.text((x + 6, why_y), lead, font=sans_b(8), fill=RED)
        rest = wrap_limit(d, p["why"], sans(8),
                          w - 12 - tw(d, lead, sans_b(8)), 1)[0]
        d.text((x + 6 + tw(d, lead, sans_b(8)), why_y), rest,
               font=sans(8), fill=(50, 50, 50))
    # Source credit at the bottom
    src_font = sans(8 if big else 8)
    d.text((x + 6, y + h - 12), p["src"], font=src_font, fill=GREY)


def draw_map(d, x, y, w, h):
    """World map with numbered pins 1-13 plus a region colour legend."""
    d.rectangle([x, y, x + w, y + h], fill=CARD, outline=NAVY, width=1)
    d.text((x + 6, y + 5), "WHERE IT HAPPENED · PINS 1-13",
           font=sans_b(10), fill=NAVY)
    mx0, my0 = x + 6, y + 22
    mx1, my1 = x + w - 6, y + h - 100
    d.rectangle([mx0, my0, mx1, my1], fill=OCEAN, outline=LIGHT_GREY)
    # Graticule
    for lon in range(-150, 181, 30):
        gx = mx0 + (lon + 180) / 360.0 * (mx1 - mx0)
        d.line([gx, my0, gx, my1], fill=(200, 216, 226), width=1)
    for lat in (-30, 0, 30, 60):
        gy = my0 + (85 - lat) / 145.0 * (my1 - my0)
        d.line([mx0, gy, mx1, gy], fill=(200, 216, 226), width=1)

    def to_xy(lon, lat):
        return (mx0 + (lon + 180) / 360.0 * (mx1 - mx0),
                my0 + (85 - lat) / 145.0 * (my1 - my0))

    for poly in CONTINENTS:
        d.polygon([to_xy(lon, lat) for lon, lat in poly],
                  fill=LAND, outline=(150, 144, 128))
    # Pins (drawn in panel order so later pins sit on top)
    PIN_NUDGE = {4: (10, -8), 5: (-10, 8), 8: (10, -8), 9: (-9, 8)}
    for p in PANELS:
        px, py = to_xy(p["lon"], p["lat"])
        dx, dy = PIN_NUDGE.get(p["n"], (0, 0))
        px, py = px + dx, py + dy
        col = REGION_COLOR[p["region"]]
        d.ellipse([px - 7, py - 7, px + 7, py + 7], fill=col,
                  outline=(255, 255, 255), width=1)
        num = str(p["n"])
        nf = sans_b(8)
        d.text((px - tw(d, num, nf) / 2, py - 5), num, font=nf,
               fill=(255, 255, 255))
    # Legend: two columns of region colours + counts
    ly = my1 + 5
    d.text((x + 6, ly), "REGIONS:", font=sans_b(9), fill=INK)
    ly += 12
    leg_font = sans(9)
    for i, (name, count, col) in enumerate(REGIONS):
        col_x = x + 6 + (i % 2) * 148
        row_y = ly + (i // 2) * 12
        d.rectangle([col_x, row_y + 1, col_x + 9, row_y + 10], fill=col)
        d.text((col_x + 13, row_y),
               "%s %d" % (name.title(), count), font=leg_font, fill=INK)
    d.text((x + 6, y + h - 13),
           "Pins 1-13 locate the illustrated panels above.",
           font=sans(8), fill=GREY)

# ------------------------------------------------------------- header -----
def draw_header(d):
    # Counter strip
    d.rectangle([MARGIN, 8, W - MARGIN, 30], fill=NAVY)
    center(d, MARGIN, W - MARGIN, 12,
           "40 DATED STORIES · 11 REGIONS · 19 FIELDS · ALL FROM SAT 28 NOV 2026",
           sans_b(14), (255, 255, 255))
    # Giant serif date masthead
    mast = serif(56)
    center(d, MARGIN, W - MARGIN, 34, "Saturday 28 November 2026",
           mast, NAVY)
    # Red sub-headline: the day's four biggest threads
    center(d, MARGIN, W - MARGIN, 98,
           "School depot blast in Kunar · Record drone claims over Ukraine · "
           "Taiwan votes · Black Friday tops $13.1bn",
           sans_b(12), RED)
    # Region tally bar: nine equal coloured segments with counts
    seg_w = CONTENT_W / len(REGIONS)
    y = 118
    for i, (name, count, col) in enumerate(REGIONS):
        x0 = MARGIN + i * seg_w
        d.rectangle([x0, y, x0 + seg_w - 1, y + 24], fill=col)
        label = "%s %d" % (name, count)
        rsize = 11
        while rsize > 9 and tw(d, label, sans_b(rsize)) > seg_w - 4:
            rsize -= 1
        center(d, x0, x0 + seg_w, y + 6, label,
               sans_b(rsize), (255, 255, 255))
    # UTC timeline strip
    y = 146
    d.rectangle([MARGIN, y, W - MARGIN, y + 22], fill=(24, 24, 24))
    d.rectangle([MARGIN, y, MARGIN + 66, y + 22], fill=RED)
    center(d, MARGIN, MARGIN + 66, y + 5, "SAT UTC", sans_b(11),
           (255, 255, 255))
    size = 9
    while size >= 8:
        font = sans(size)
        bfont = sans_b(size)
        parts = []
        total = 0
        for t, label in TIMELINE:
            total += tw(d, t + " ", bfont) + tw(d, label, font)
        total += 7 * tw(d, "  •  ", font)
        if total <= CONTENT_W - 76:
            break
        size -= 1
    tx = MARGIN + 74
    for i, (t, label) in enumerate(TIMELINE):
        d.text((tx, y + 5), t + " ", font=bfont, fill=(255, 214, 0))
        tx += tw(d, t + " ", bfont)
        d.text((tx, y + 5), label, font=font, fill=(255, 255, 255))
        tx += tw(d, label, font)
        if i < len(TIMELINE) - 1:
            d.text((tx, y + 5), "  •  ", font=font, fill=(150, 150, 150))
            tx += tw(d, "  •  ", font)


# ------------------------------------------------------------- briefs -----
def draw_briefs(d, x, y, w, h):
    d.text((x, y), "ALSO ON SATURDAY 28 NOVEMBER — 27 MORE DATED BRIEFS",
           font=sans_b(11), fill=RED)
    col_w = (w - 12) // 2
    row_h = 20
    top = y + 18
    font = sans(9)
    bfont = sans_b(9)
    for idx, (n, lead, rest, src, region) in enumerate(BRIEFS):
        col = idx // 14
        row = idx % 14
        bx = x + col * (col_w + 12)
        by = top + row * row_h
        colr = REGION_COLOR[region]
        # Number badge
        d.rectangle([bx, by, bx + 17, by + 14], fill=colr)
        ns = str(n)
        d.text((bx + 8.5 - tw(d, ns, sans_b(8)) / 2, by + 2), ns,
               font=sans_b(8), fill=(255, 255, 255))
        # One-liner, wrapped to at most two lines, bold lead on line 1
        text = "%s %s — %s" % (lead, rest, src)
        text_w = col_w - 21
        lines = wrap_limit(d, text, font, text_w - 8, 2)
        for li, line in enumerate(lines):
            ly = by + li * 11
            if li == 0 and line.startswith(lead):
                bold_part = lead
                d.text((bx + 21, ly), bold_part, font=bfont, fill=INK)
                rest_part = line[len(bold_part):]
                d.text((bx + 21 + tw(d, bold_part, bfont), ly), rest_part,
                       font=font, fill=INK)
            else:
                d.text((bx + 21, ly), line, font=font, fill=INK)


# --------------------------------------------------------- date check -----
def draw_date_check(d, y, h):
    d.rectangle([MARGIN, y, W - MARGIN, y + h], fill=(255, 250, 244),
                outline=RED, width=2)
    d.rectangle([MARGIN, y, MARGIN + 96, y + h], fill=RED)
    d.text((MARGIN + 48 - tw(d, "DATE", sans_b(14)) / 2, y + 24),
           "DATE", font=sans_b(14), fill=(255, 255, 255))
    d.text((MARGIN + 48 - tw(d, "CHECK", sans_b(14)) / 2, y + 42),
           "CHECK", font=sans_b(14), fill=(255, 255, 255))
    tx = MARGIN + 106
    tw_max = W - MARGIN - tx - 6
    font = sans(10)
    lines = wrap(d, EXCLUDED, font, tw_max)
    for i, line in enumerate(lines[:2]):
        d.text((tx, y + 7 + i * 13), line, font=font, fill=INK)
    d.line([tx, y + 38, W - MARGIN - 6, y + 38], fill=LIGHT_GREY, width=1)
    d.text((tx, y + 44), LEGEND, font=sans_b(9), fill=INK)
    times = "Times UTC · pictures drawn in code, not photos"
    d.text((W - MARGIN - 6 - tw(d, times, sans(9)), y + 44), times,
           font=sans(9), fill=GREY)
    d.text((tx, y + 62),
           "All 40 stories happened or were first reported on Saturday "
           "28 November 2026 (UTC).",
           font=sans(10), fill=INK)


def draw_numbers(d, x, y, w, h):
    """Dark rail: the day in numbers, beside the three lead panels."""
    d.rectangle([x, y, x + w, y + h], fill=NAVY)
    d.text((x + 10, y + 7), "THE DAY IN NUMBERS", font=sans_b(12),
           fill=(255, 214, 0))
    iy = y + 28
    for fig, cap in NUMBERS:
        d.text((x + 10, iy), fig, font=sans_b(15), fill=(255, 255, 255))
        cap_x = x + 10 + tw(d, fig, sans_b(15)) + 8
        lines = wrap_limit(d, cap, sans(9), x + w - cap_x - 6, 2)
        for li, line in enumerate(lines):
            d.text((cap_x, iy + 1 + li * 11), line, font=sans(9),
                   fill=(210, 218, 235))
        iy += 22


# --------------------------------------------------------------- main -----
def render():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    draw_header(d)
    # Row 1: three lead panels plus the day-in-numbers rail
    row1_y, row1_h, row1_w = 172, 162, 243
    for i, p in enumerate(PANELS[:3]):
        draw_panel(d, p, MARGIN + i * (row1_w + 7), row1_y, row1_w, row1_h,
                   big=True)
    draw_numbers(d, MARGIN + 3 * (row1_w + 7), row1_y,
                 W - MARGIN - (MARGIN + 3 * (row1_w + 7)), row1_h)
    # Rows 2-3: five panels each
    row_w = 196
    for r, row in enumerate((PANELS[3:8], PANELS[8:13])):
        ry = 338 + r * 144
        for i, p in enumerate(row):
            draw_panel(d, p, MARGIN + i * (row_w + 6), ry, row_w, 140,
                       big=False)
    # Map (left) + briefs (right)
    draw_map(d, MARGIN, 626, 300, 300)
    draw_briefs(d, 320, 626, W - MARGIN - 320, 300)
    # Date-check footer
    draw_date_check(d, 930, 84)
    return img


if __name__ == "__main__":
    out = os.path.join(BASE, "entry.png")
    img = render()
    img.save(out, optimize=True)
    size = os.path.getsize(out)
    print("wrote %s (%dx%d, %d bytes, limit %d)" % (out, W, H, size, MAX_BYTES))
    assert size <= MAX_BYTES, "entry.png exceeds the 1,048,576 byte limit"
