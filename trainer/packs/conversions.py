"""Pack: Conversions — Spain/EASA (metric) ↔ USA units for PPL(A).

Drills the conversions a Spanish student meets in US material (and vice
versa): feet/metres, NM/km, SM/km, knots/km/h, mph/km/h, °C/°F, hPa/inHg,
kg/lb, litres/US gallons, ft/min ↔ m/s, runway lengths.

Answers are accepted within a small tolerance because pilots convert with
mental shortcuts ("ft × 0.3 ≈ m") — the engine grades on a percentage.
"""

import random

from trainer.engine import S, header, input_pause

def _ft_m(v, to_us):   return v * 3.28084 if to_us else v * 0.3048
def _nm_km(v, to_us):  return v / 1.852 if to_us else v * 1.852      # to_us: km→NM
def _sm_km(v, to_us):  return v / 1.609344 if to_us else v * 1.609344
def _kt_kmh(v, to_us): return v / 1.852 if to_us else v * 1.852      # to_us: km/h→kt
def _mph_kmh(v, to_us): return v / 1.609344 if to_us else v * 1.609344
def _c_f(v, to_us):    return v * 1.8 + 32 if to_us else (v - 32) / 1.8
def _inhg_hpa(v, to_us): return v * 0.0295299 if to_us else v * 33.8639  # to_us: hPa→inHg
def _kg_lb(v, to_us):  return v * 2.20462 if to_us else v / 2.20462
def _l_gal(v, to_us):  return v / 3.78541 if to_us else v * 3.78541  # to_us: L→US gal
def _fpm_ms(v, to_us): return v * 196.85 if to_us else v / 196.85    # to_us: m/s→fpm

CONVERSIONS = {
    "ft-m": {
        "emo": "🦶", "label": "feet ↔ metres", "tol": 0.02, "f": _ft_m,
        "eu": "m", "us": "ft",
        "pool_eu": [300, 600, 900, 1500, 3000], "pool_us": [1000, 2000, 3000, 5000, 10000],
        "mn": "ft × 0.3 ≈ m · m × 3.3 ≈ ft · anchor: 1,000 ft ≈ 300 m",
        "factor_lines": ["1 ft = 0.3048 m", "1 m = 3.28 ft"],
    },
    "rwy-ft-m": {
        "emo": "🛬", "label": "runway m ↔ ft", "tol": 0.02, "f": _ft_m,
        "eu": "m", "us": "ft",
        "pool_eu": [1000, 1200, 1500, 1800, 2000, 2500], "pool_us": [3000, 4000, 5000, 6000, 8000],
        "mn": "same as feet/metres: m × 3.3 ≈ ft · 1,800 m ≈ 6,000 ft",
        "factor_lines": ["1 ft = 0.3048 m", "1 m = 3.28 ft"],
    },
    "nm-km": {
        "emo": "🌍", "label": "nautical miles ↔ km", "tol": 0.04, "f": _nm_km,
        "eu": "km", "us": "NM",
        "pool_eu": [5, 10, 20, 50, 100, 185], "pool_us": [10, 20, 30, 60, 100],
        "mn": "NM × 2 − 10% ≈ km (60 NM ≈ 111 km) · km ÷ 2 + 10% ≈ NM · anchor: 1 NM = 1.852 km",
        "factor_lines": ["1 NM = 1.852 km", "1 km = 0.54 NM"],
    },
    "sm-km": {
        "emo": "🛣️", "label": "statute miles ↔ km", "tol": 0.04, "f": _sm_km,
        "eu": "km", "us": "SM",
        "pool_eu": [3, 5, 8, 10, 16], "pool_us": [2, 3, 5, 6, 10],
        "mn": "US visibility unit · anchors: 5 km ≈ 3 SM · 8 km ≈ 5 SM",
        "factor_lines": ["1 SM = 1.609 km", "1 km = 0.62 SM"],
    },
    "kt-kmh": {
        "emo": "💨", "label": "knots ↔ km/h", "tol": 0.04, "f": _kt_kmh,
        "eu": "km/h", "us": "kt",
        "pool_eu": [100, 150, 185, 200, 250], "pool_us": [60, 80, 100, 110, 120, 140],
        "mn": "kt × 2 − 10% ≈ km/h (100 kt ≈ 185) · km/h ÷ 2 + 10% ≈ kt · anchor: 1 kt = 1.852 km/h",
        "factor_lines": ["1 kt = 1.852 km/h", "1 km/h = 0.54 kt"],
    },
    "mph-kmh": {
        "emo": "🚗", "label": "mph ↔ km/h", "tol": 0.02, "f": _mph_kmh,
        "eu": "km/h", "us": "mph",
        "pool_eu": [50, 80, 100, 120], "pool_us": [30, 40, 60, 75],
        "mn": "old US POHs use mph · mph × 1.6 ≈ km/h · anchor: 60 mph ≈ 97 km/h",
        "factor_lines": ["1 mph = 1.609 km/h", "1 km/h = 0.62 mph"],
    },
    "c-f": {
        "emo": "🌡️", "label": "°C ↔ °F", "tol": 0.02, "f": _c_f,
        "eu": "°C", "us": "°F",
        "pool_eu": [-10, -5, 0, 5, 10, 15, 20, 25, 30, 35],
        "pool_us": [14, 23, 32, 41, 50, 59, 68, 77, 86, 95],
        "mn": "quick: °C × 2 + 30 ≈ °F · exact: ×1.8 + 32 · −40 is the same on both scales!",
        "factor_lines": ["°F = °C × 1.8 + 32", "°C = (°F − 32) ÷ 1.8", "−40 °C = −40 °F"],
    },
    "hpa-inhg": {
        "emo": "🎚️", "label": "hPa ↔ inHg", "tol": 0.005, "f": _inhg_hpa,
        "eu": "hPa", "us": "inHg",
        "pool_eu": [995, 1013, 1020, 1030], "pool_us": [29.92, 29.8, 30.1, 30.4],
        "mn": "inHg × 34 ≈ hPa · hPa ÷ 34 ≈ inHg · anchor: 1013 hPa = 29.92 inHg",
        "factor_lines": ["1 inHg = 33.86 hPa", "1 hPa = 0.0295 inHg", "1013.25 hPa = 29.92 inHg (standard)"],
    },
    "kg-lb": {
        "emo": "🏋️", "label": "kg ↔ lb", "tol": 0.02, "f": _kg_lb,
        "eu": "kg", "us": "lb",
        "pool_eu": [60, 70, 75, 80, 90], "pool_us": [150, 170, 200, 240],
        "mn": "kg × 2.2 = lb · lb ÷ 2 − 10% ≈ kg (200 lb ≈ 90 kg)",
        "factor_lines": ["1 kg = 2.205 lb", "1 lb = 0.454 kg"],
    },
    "l-gal": {
        "emo": "⛽", "label": "litres ↔ US gallons", "tol": 0.02, "f": _l_gal,
        "eu": "L", "us": "US gal",
        "pool_eu": [30, 40, 60, 100, 120], "pool_us": [10, 15, 20, 30, 40],
        "mn": "L ÷ 4, then +5% ≈ gal (40 L ≈ 10.5 gal) · gal × 4 − 5% ≈ L",
        "factor_lines": ["1 US gal = 3.785 L", "1 L = 0.264 US gal"],
    },
    "fpm-ms": {
        "emo": "📈", "label": "ft/min ↔ m/s", "tol": 0.03, "f": _fpm_ms,
        "eu": "m/s", "us": "ft/min",
        "pool_eu": [1.5, 2, 2.5, 3, 5], "pool_us": [300, 500, 700, 1000],
        "mn": "m/s × 200 = fpm (2.5 m/s ≈ 500 fpm) · fpm ÷ 200 = m/s",
        "factor_lines": ["1 m/s = 196.85 ft/min", "1 ft/min = 0.00508 m/s"],
    },
}

TYPE_IDS = list(CONVERSIONS)

CONTEXT = {
    ("ft-m", True):  "The Spanish AIP gives the field elevation as {v} m. What is that in feet?",
    ("ft-m", False): "A US chart lists the field elevation as {v} ft. How many metres is that?",
    ("rwy-ft-m", True):  "A Spanish AIP shows the runway as {v} m long. How many feet is that?",
    ("rwy-ft-m", False): "A US plate shows the runway as {v} ft long. How many metres is that?",
    ("nm-km", True):  "Your flight plan leg is {v} NM. How many km is that?",
    ("nm-km", False): "The leg between two towns is {v} km. How many NM is that?",
    ("sm-km", True):  "A Spanish METAR reports {v} km visibility. How many statute miles is that?",
    ("sm-km", False): "A US METAR reports {v} SM visibility. How many km is that?",
    ("kt-kmh", True):  "Your GPS groundspeed reads {v} kt. What is that in km/h?",
    ("kt-kmh", False): "A police radar shows {v} km/h. How many knots is that?",
    ("mph-kmh", True):  "A Spanish road sign shows {v} km/h. What is that in mph?",
    ("mph-kmh", False): "An old US POH lists cruise as {v} mph. What is that in km/h?",
    ("c-f", True):  "Outside air temperature is {v} °C. What is that in °F?",
    ("c-f", False): "A US weather app shows {v} °F. What is that in °C?",
    ("hpa-inhg", True):  "The Spanish ATIS gives QNH {v} hPa. What is that in inHg?",
    ("hpa-inhg", False): "A US ATIS gives the altimeter setting as {v} inHg. How many hPa?",
    ("kg-lb", True):  "Your baggage weighs {v} kg. How many pounds is that?",
    ("kg-lb", False): "The US weight-and-balance sheet lists {v} lb. How many kg is that?",
    ("l-gal", True):  "You uplift {v} litres of avgas. How many US gallons is that?",
    ("l-gal", False): "A US FBO pumps {v} US gallons of avgas. How many litres is that?",
    ("fpm-ms", True):  "You are climbing {v} m/s. What is that in ft/min?",
    ("fpm-ms", False): "The VSI shows {v} ft/min. What is that in m/s?",
}


def _fmt(v):
    v = round(v, 2)
    if abs(v) >= 100:
        v = round(v)
    if v == int(v):
        return f"{int(v):,}"
    return f"{v:,.2f}".rstrip("0").rstrip(".")


def _generate(to_us=True):
    """One random conversion question. to_us=None flips direction randomly."""
    tkey = random.choice(TYPE_IDS)
    c = CONVERSIONS[tkey]
    if to_us is None:
        to_us = random.random() < 0.5
    if to_us:
        value, unit_in, unit_out = random.choice(c["pool_eu"]), c["eu"], c["us"]
    else:
        value, unit_in, unit_out = random.choice(c["pool_us"]), c["us"], c["eu"]
    answer = c["f"](value, to_us)
    text = CONTEXT[(tkey, to_us)].format(v=_fmt(value))
    return tkey, {
        "text": f"{c['emo']}  {text}",
        "inline": f"{_fmt(value)} {unit_in} = ? {unit_out}",
        "answers": [_fmt(answer)],
        "tolerance": c["tol"],
        "reveal": (f"{c['emo']}  {S.bold}{_fmt(value)} {unit_in} = {_fmt(answer)} {unit_out}{S.reset}  "
                   f"{S.dim}· {c['mn']}{S.reset}"),
    }


def _label(tkey):
    c = CONVERSIONS[tkey]
    return f"{c['emo']} {c['label']}"


# ---------------------------------------------------------------- flashcards & study sheet

def _cards():
    cards = []
    for tkey, c in CONVERSIONS.items():
        cards.append({
            "big": f"{c['eu']}  ↔  {c['us']}",
            "emo": c["emo"],
            "lines": list(c["factor_lines"]),
            "note": c["mn"],
        })
    return cards


def study_sheet():
    header("🌡️ Conversions — Spain/EASA ↔ USA")
    print(f"  {'Quantity':<22}{'Spain / EU':<12}{'USA':<10}{'Exact factor':<26}Quick mental math")
    rows = [
        ("Altitude / elevation", "m", "ft", "1 ft = 0.3048 m", "ft × 0.3 · m × 3.3"),
        ("Runway length", "m", "ft", "1 ft = 0.3048 m", "same as altitude"),
        ("Distance", "km", "NM", "1 NM = 1.852 km", "NM × 2 − 10%"),
        ("Visibility", "km", "SM", "1 SM = 1.609 km", "5 km ≈ 3 SM · 8 km ≈ 5 SM"),
        ("Airspeed", "km/h", "kt", "1 kt = 1.852 km/h", "kt × 2 − 10%"),
        ("Old POH speeds", "km/h", "mph", "1 mph = 1.609 km/h", "60 mph ≈ 100 km/h"),
        ("Temperature", "°C", "°F", "°F = °C × 1.8 + 32", "×2 + 30 · −40 both equal"),
        ("QNH / altimeter", "hPa", "inHg", "1 inHg = 33.86 hPa", "1013 = 29.92 · ÷ / × 34"),
        ("Vertical speed", "m/s", "ft/min", "1 m/s = 196.85 fpm", "× 200"),
        ("Mass", "kg", "lb", "1 kg = 2.205 lb", "× 2.2"),
        ("Fuel volume", "L", "US gal", "1 US gal = 3.785 L", "÷ 4 then +5%"),
    ]
    for q, eu, us, exact, quick in rows:
        print(f"  {q:<22}{eu:<12}{us:<10}{exact:<26}{S.dim}{quick}{S.reset}")
    print(f"""
{S.bold}Good to know:{S.reset}
  {S.dim}· Aviation METARs report temperature in °C on BOTH sides of the Atlantic.
   · Spain reports visibility in metres (9999 = 10 km or more); the US uses statute miles.
   · US altimeter settings are inches of mercury: "two-niner-ninety-two" = 29.92 inHg = 1013 hPa.
   · Avgas 100LL density ≈ 0.72 kg/L (≈ 6.0 lb per US gallon) — needed for fuel-mass math.
   · Jet A-1 density ≈ 0.80 kg/L.
   · 1 inch = 2.54 cm; 1 US gallon = 3.785 L (a UK imperial gallon is bigger: 4.55 L).{S.reset}""")
    input_pause()


# ---------------------------------------------------------------- pack

PACK = {
    "key": "conversions",
    "title": "Conversions: Spain ↔ USA",
    "icon": "🌡️",
    "tagline": "ft/m · NM/km · °C/°F · hPa/inHg · kt/km/h · kg/lb · L/gal",
    "study": study_sheet,
    "games": [
        {
            "type": "quiz", "key": "conv-eu-to-us",
            "name": "Spain → USA", "desc": "metric question, US-unit answer",
            "ids": TYPE_IDS, "generate": lambda: _generate(to_us=True), "label": _label,
        },
        {
            "type": "quiz", "key": "conv-us-to-eu",
            "name": "USA → Spain", "desc": "US-unit question, metric answer",
            "ids": TYPE_IDS, "generate": lambda: _generate(to_us=False), "label": _label,
        },
        {
            "type": "timed", "key": "conv-timed",
            "name": "Quick-fire 60 s", "desc": "mixed directions — speed under pressure",
            "ids": TYPE_IDS, "generate": lambda: _generate(to_us=None), "label": _label,
        },
        {
            "type": "flashcards", "key": "conv-cards",
            "name": "Factor flashcards", "desc": "learn the exact factors and shortcuts",
            "cards": _cards,
        },
    ],
}
