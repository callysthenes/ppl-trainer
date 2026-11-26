"""Pack: Air Law Essentials — light gun signals, squawk codes,
semi-circular cruising levels, and VFR (VMC) minima.

Facts follow ICAO Annex 2 / 14 CFR 91.125 (AIM 4-3-13) for light signals
and SERA.5001 Table S5-1 for VMC minima (with the UK Class D / F-G notes).
"""

import random

from trainer.engine import S, header, input_pause

# ---------------------------------------------------------------- light gun signals

# context: "ground" (aircraft on the surface) or "air" (aircraft in flight)
SIGNALS = {
    "steady-green": {
        "display": "Steady green", "emo": "🟢",
        "ground": "Cleared for takeoff",
        "air": "Cleared to land",
        "note": "green = go — the steady version grants the clearance",
    },
    "flashing-green": {
        "display": "Flashing green", "emo": "🟢✨",
        "ground": "Cleared to taxi",
        "air": "Return for landing (steady green will follow)",
        "note": "flashing = come back; green = proceed — taxi now, land soon",
    },
    "steady-red": {
        "display": "Steady red", "emo": "🔴",
        "ground": "Stop",
        "air": "Give way to other aircraft and continue circling",
        "note": "steady red = hold — freeze on the ground, keep circling in the air",
    },
    "flashing-red": {
        "display": "Flashing red", "emo": "🔴✨",
        "ground": "Taxi clear of the runway in use",
        "air": "Airport unsafe — do not land",
        "note": "flashing red = danger! get clear / stay away",
    },
    "flashing-white": {
        "display": "Flashing white", "emo": "⚪✨",
        "ground": "Return to starting point on the airport",
        "air": "Not used in flight (ICAO: land and proceed to the apron)",
        "note": "white-out — back to where you began",
    },
    "alternating-red-green": {
        "display": "Alternating red and green", "emo": "🔴🟢",
        "ground": "Exercise extreme caution",
        "air": "Exercise extreme caution",
        "note": "mixed colours = mixed message — heads up, watch out",
    },
}

# Quizable signal/context pairs (flashing white in flight is excluded —
# it's a trick question, kept for flashcards and the study sheet only).
SIGNAL_PAIRS = [
    f"{sig}-{ctx}"
    for sig in SIGNALS
    for ctx in ("ground", "air")
    if not (sig == "flashing-white" and ctx == "air")
]

# Generous synonyms so typed meanings aren't marked wrong for phrasing.
SIGNAL_ALIASES = {
    "steady-green-ground": ["takeoff clearance", "cleared to take off"],
    "steady-green-air": ["landing clearance", "cleared to land"],
    "flashing-green-ground": ["taxi clearance", "cleared to taxi"],
    "flashing-green-air": ["return to land", "return to the airport for landing", "come back for landing"],
    "steady-red-ground": ["hold position"],
    "steady-red-air": ["give way", "continue circling", "circle and give way to other aircraft"],
    "flashing-red-ground": ["clear the runway", "taxi off the runway"],
    "flashing-red-air": ["do not land", "airport unsafe"],
    "flashing-white-ground": ["return to your starting point", "return to start"],
    "alternating-red-green-ground": ["extreme caution", "be extremely careful", "exercise caution"],
    "alternating-red-green-air": ["extreme caution", "be extremely careful", "exercise caution"],
}


def _signal_parts(pair_id):
    # ids look like "steady-green-ground" → the last token is the context
    sig_id = pair_id[: pair_id.rfind("-")]
    ctx = pair_id.rsplit("-", 1)[1]
    return SIGNALS[sig_id], sig_id, ctx


def _q_signal_meaning(pair_id):
    signal, _, ctx = _signal_parts(pair_id)
    where = "on the ground" if ctx == "ground" else "in flight"
    meaning = signal[ctx]
    return {
        "text": f"You are {where} and see a {S.magenta}{signal['display']} "
                f"{signal['emo']}{S.reset} light gun signal. What does it mean?",
        "inline": f"{signal['emo']} {signal['display']}, {where} — meaning?",
        "answers": [meaning] + SIGNAL_ALIASES.get(pair_id, []),
        "reveal": f"{signal['emo']}  {signal['display']}, {where}: "
                  f"{S.bold}{meaning}{S.reset}  {S.dim}({signal['note']}){S.reset}",
    }


def _q_signal_name(pair_id):
    signal, sig_id, ctx = _signal_parts(pair_id)
    where = "on the ground" if ctx == "ground" else "in flight"
    meaning = signal[ctx]
    return {
        "text": f"Which light gun signal tells an aircraft {where} to: "
                f"{S.magenta}{meaning}{S.reset}?",
        "inline": f"Signal for “{meaning}” ({where})?",
        "answers": [signal["display"], sig_id.replace("-", " ")],
        "reveal": f"{signal['emo']}  {S.bold}{signal['display']}{S.reset}, {where}: {meaning}  "
                  f"{S.dim}({signal['note']}){S.reset}",
    }


def _q_signal_mc(pair_id):
    signal, _, ctx = _signal_parts(pair_id)
    where = "on the ground" if ctx == "ground" else "in flight"
    meaning = signal[ctx]
    distractors = []
    pool = [s[ctx] for s in SIGNALS.values() if s[ctx] != meaning and s[ctx] not in distractors]
    # Wording variants of the same rule are the classic exam trap —
    # pull them from the same colour family first.
    same_colour = [s[ctx] for other_id, s in SIGNALS.items()
                   if s[ctx] != meaning and s["display"].split()[0] == signal["display"].split()[0]]
    distractors = list(dict.fromkeys(same_colour + pool))[:3]
    choices = [meaning] + distractors
    random.shuffle(choices)
    return {
        "text": f"You are {where} and see a {S.magenta}{signal['display']} {signal['emo']}{S.reset} "
                f"light gun signal. What does it mean?",
        "choices": choices,
        "answers": [meaning],
        "reveal": f"{signal['emo']}  {signal['display']}, {where}: {S.bold}{meaning}{S.reset}  "
                  f"{S.dim}({signal['note']}){S.reset}",
    }


def _signal_label(pair_id):
    signal, _, ctx = _signal_parts(pair_id)
    where = "ground" if ctx == "ground" else "air"
    return f"{signal['emo']} {signal['display']} ({where})"


# ---------------------------------------------------------------- squawk codes

SQUAWKS = {
    "7500": {"meaning": "Hijack / unlawful interference", "emo": "🔪",
             "note": "75 — man with a knife"},
    "7600": {"meaning": "Radio failure", "emo": "📻",
             "note": "76 — radio needs a fix"},
    "7700": {"meaning": "General emergency", "emo": "🚨",
             "note": "77 — falling from heaven"},
    "7000": {"meaning": "Conspicuity (default in uncontrolled airspace)", "emo": "👀",
             "note": "7000 — just being seen"},
}
SQUAWK_IDS = list(SQUAWKS)
SQUAWK_ALIASES = {
    "7500": ["hijack", "unlawful interference", "hijacking"],
    "7600": ["radio failure", "communication failure", "lost communications", "comms failure"],
    "7700": ["emergency", "general emergency"],
    "7000": ["conspicuity", "conspicuity code", "being seen"],
}


def _q_squawk_meaning(code):
    sq = SQUAWKS[code]
    return {
        "text": f"You squawk {S.magenta}{S.bold}{code}{S.reset}. What does it mean?",
        "inline": f"Squawk {code} — meaning?",
        "answers": [sq["meaning"]] + SQUAWK_ALIASES[code],
        "reveal": f"{sq['emo']}  {code} — {S.bold}{sq['meaning']}{S.reset}  {S.dim}({sq['note']}){S.reset}",
    }


def _q_squawk_code(code):
    sq = SQUAWKS[code]
    return {
        "text": f"Which transponder code means {S.magenta}{sq['meaning']}{S.reset}?",
        "inline": f"Code for “{sq['meaning']}”?",
        "answers": [code],
        "reveal": f"{sq['emo']}  {S.bold}{code}{S.reset} — {sq['meaning']}  {S.dim}({sq['note']}){S.reset}",
    }


def _squawk_label(code):
    return f"{code} {SQUAWKS[code]['emo']}"


# ---------------------------------------------------------------- semi-circular rule

def _semi_generate(vfr):
    """Random heading → the correct VFR/IFR cruising level."""
    track = random.randint(0, 359)
    east = track < 180  # 000–179° MAG = eastbound → odd thousands
    thousands = random.choice([3, 5, 7] if east else [4, 6])  # rule applies above 3,000 ft
    level = thousands * 1000 + (500 if vfr else 0)
    rule = "VFR" if vfr else "IFR"
    hemi = "east" if east else "west"
    item_id = f"{'E' if east else 'W'}-{rule}"
    plus = " + 500 ft for VFR" if vfr else ""
    return item_id, {
        "text": (f"Magnetic track {S.magenta}{track:03d}°{S.reset}, flying {S.bold}{rule}{S.reset} "
                 f"below the transition altitude. Which cruising level?"),
        "inline": f"Track {track:03d}° {rule}: level?",
        "answers": [f"{level} ft", f"FL{level // 100}"],
        "reveal": (f"{track:03d}° = {hemi} → {S.bold}{'odd' if east else 'even'} thousands{S.reset}"
                   f"{plus} → {S.bold}{level:,} ft{S.reset}  "
                   f"{S.dim}(East is odd, VFR adds five hundred){S.reset}"),
    }


def _semi_label(item_id):
    return f"Semi-circular {item_id.replace('-', ' · ')}"


# ---------------------------------------------------------------- VFR (VMC) minima

MINIMA = [
    {
        "id": "class-a",
        "q": "You fancy a VFR sightseeing flight through Class A airspace. Allowed?",
        "choices": ["Yes, with 8 km visibility", "Yes, with 5 km visibility", "No — VFR is not permitted"],
        "answers": ["No — VFR is not permitted", "no"],
        "reveal": f"🚫 {S.bold}Class A is IFR-only{S.reset} — VFR is not permitted "
                  f"{S.dim}(VMC minima are quoted for guidance only){S.reset}",
        "note": "A is for Airliners — airline crews only",
    },
    {
        "id": "above-fl100",
        "q": "Cruising at FL125: what is the minimum flight visibility for VFR (any class)?",
        "choices": ["5 km", "8 km", "10 km"],
        "answers": ["8 km"],
        "reveal": f"Visibility {S.bold}8 km{S.reset} at and above FL100, plus 1,500 m horizontally "
                  f"and 1,000 ft vertically from cloud  {S.dim}(the higher you fly, the farther you must see){S.reset}",
        "note": "above FL100 → 8 km; below → 5 km",
    },
    {
        "id": "below-fl100",
        "q": "Below FL100 but above 3,000 ft AMSL: minimum VFR flight visibility?",
        "choices": ["5 km", "8 km", "1,500 m"],
        "answers": ["5 km"],
        "reveal": f"Visibility {S.bold}5 km{S.reset} below FL100, with 1,500 m horizontally and "
                  f"1,000 ft vertically from cloud",
        "note": "above FL100 → 8 km; below → 5 km",
    },
    {
        "id": "cloud-sep",
        "q": "Above 3,000 ft: what minimum distance from cloud must a VFR flight keep?",
        "choices": ["1,500 m horizontally / 1,000 ft vertically",
                    "600 m horizontally / 500 ft vertically",
                    "Clear of cloud only"],
        "answers": ["1,500 m horizontally / 1,000 ft vertically"],
        "reveal": f"{S.bold}1,500 m horizontally, 1,000 ft vertically{S.reset} — "
                  f"{S.dim}(“fifteen across, ten up”){S.reset}",
        "note": "1,500 m / 1,000 ft above 3,000 ft — in F/G at/below 3,000 ft it's just “clear of cloud”",
    },
    {
        "id": "fg-low",
        "q": "Class G airspace at 2,000 ft AMSL with the surface in sight: what are the VFR minima?",
        "choices": ["5 km, clear of cloud with surface in sight",
                    "5 km, 1,500 m / 1,000 ft from cloud",
                    "8 km, clear of cloud with surface in sight"],
        "answers": ["5 km, clear of cloud with surface in sight"],
        "reveal": f"{S.bold}5 km visibility, clear of cloud, surface in sight{S.reset} "
                  f"{S.dim}(UK bonus: ≤140 kts may reduce to 1,500 m){S.reset}",
        "note": "F/G at/below 3,000 ft: 5 km + clear of cloud + surface in sight",
    },
    {
        "id": "uk-d",
        "q": "UK Class D, by day at 2,500 ft, ≤140 kts: what lets you fly “clear of cloud”?",
        "choices": ["5 km vis, surface in sight", "8 km vis, VMC distances", "No such exemption"],
        "answers": ["5 km vis, surface in sight"],
        "reveal": f"UK Class D exemption: day, ≤3,000 ft, ≤140 kts, clear of cloud, "
                  f"surface in sight, {S.bold}5 km vis{S.reset} {S.dim}(helicopters 1,500 m){S.reset}",
        "note": "UK Class D exemption — a national difference from SERA",
    },
]
MINIMA_IDS = [m["id"] for m in MINIMA]


def _minima_item(item_id):
    return next(m for m in MINIMA if m["id"] == item_id)


def _q_minima(item_id):
    m = _minima_item(item_id)
    choices = list(m["choices"])
    random.shuffle(choices)
    return {
        "text": m["q"],
        "choices": choices,
        "answers": m["answers"],
        "reveal": f"{m['reveal']}  {S.dim}(“{m['note']}”){S.reset}",
    }


# ---------------------------------------------------------------- flashcards & study sheet

def _cards():
    cards = []
    for sig_id, sig in SIGNALS.items():
        cards.append({
            "big": f"{sig['display']} {sig['emo']}",
            "emo": sig["emo"],
            "lines": [f"On ground: {sig['ground']}", f"In flight: {sig['air']}"],
            "note": sig["note"],
        })
    for code, sq in SQUAWKS.items():
        cards.append({
            "big": code, "emo": sq["emo"], "lines": [sq["meaning"]], "note": sq["note"],
        })
    cards.append({
        "big": "Semi-circular rule", "emo": "🧭",
        "lines": ["Track 000–179° (east): odd thousands", "Track 180–359° (west): even thousands",
                  "VFR: add 500 ft"],
        "note": "East is odd — VFR adds five hundred",
    })
    cards.append({
        "big": "VMC minima (SERA)", "emo": "☁️",
        "lines": ["At/above FL100: 8 km vis", "Below FL100: 5 km vis",
                  "Above 3,000 ft: 1,500 m / 1,000 ft from cloud",
                  "F/G ≤3,000 ft: 5 km, clear of cloud, surface in sight",
                  "Class A: no VFR"],
        "note": "the higher you fly, the farther you must see",
    })
    return cards


def study_sheet():
    header("🚦 Air Law Essentials — reference")
    print(f"{S.bold}Light gun signals{S.reset}  (14 CFR 91.125 / AIM 4-3-13)")
    print(f"  {'Signal':<28}{'On the ground':<38}In flight")
    for sig in SIGNALS.values():
        print(f"  {sig['emo']} {sig['display']:<24}{sig['ground']:<38}{sig['air']}")
    print(f"\n{S.bold}Transponder codes{S.reset}")
    for code, sq in SQUAWKS.items():
        print(f"  {code} {sq['emo']}  {sq['meaning']}   {S.dim}({sq['note']}){S.reset}")
    print(f"\n{S.bold}Semi-circular rule{S.reset}")
    print("  Track 000–179° MAG (east) → odd thousands   |  VFR: odd thousands + 500 ft")
    print("  Track 180–359° MAG (west) → even thousands  |  VFR: even thousands + 500 ft")
    print(f"\n{S.bold}VMC minima — SERA.5001{S.reset}")
    print("  At/above FL100:            8 km vis  · 1,500 m h / 1,000 ft v from cloud")
    print("  Below FL100, above 3,000:  5 km vis  · 1,500 m h / 1,000 ft v from cloud")
    print("  A–E at/below 3,000 ft:     5 km vis  · 1,500 m h / 1,000 ft v from cloud")
    print("  F/G at/below 3,000 ft:     5 km vis  · clear of cloud, surface in sight")
    print(f"  {S.dim}Class A: no VFR. UK: Class D day/≤3,000 ft/≤140 kts exemption; F/G may drop to 1,500 m.{S.reset}")
    input_pause()


# ---------------------------------------------------------------- pack

PACK = {
    "key": "airlaw",
    "title": "Air Law Essentials",
    "icon": "🚦",
    "tagline": "light signals · squawks · cruising levels · VMC minima",
    "study": study_sheet,
    "games": [
        {
            "type": "quiz", "key": "airlaw-signal-meaning",
            "name": "Signal → Meaning", "desc": "🟢 light gun signal → what you do",
            "ids": SIGNAL_PAIRS, "make_question": _q_signal_meaning, "label": _signal_label,
        },
        {
            "type": "quiz", "key": "airlaw-signal-name",
            "name": "Meaning → Signal", "desc": "“Airport unsafe” → which signal?",
            "ids": SIGNAL_PAIRS, "make_question": _q_signal_name, "label": _signal_label,
        },
        {
            "type": "quiz", "key": "airlaw-signal-mc",
            "name": "Signal multiple choice", "desc": "spot the right meaning — watch the traps",
            "ids": SIGNAL_PAIRS, "make_question": _q_signal_mc, "label": _signal_label,
        },
        {
            "type": "quiz", "key": "airlaw-squawk-meaning",
            "name": "Squawk → Meaning", "desc": "7600 📻 → radio failure",
            "ids": SQUAWK_IDS, "make_question": _q_squawk_meaning, "label": _squawk_label,
        },
        {
            "type": "quiz", "key": "airlaw-squawk-code",
            "name": "Meaning → Squawk", "desc": "“general emergency” → 7700",
            "ids": SQUAWK_IDS, "make_question": _q_squawk_code, "label": _squawk_label,
        },
        {
            "type": "quiz", "key": "airlaw-semi-vfr",
            "name": "Semi-circular (VFR)", "desc": "track 135° → 3,500 ft — endless headings",
            "ids": ["E-VFR", "W-VFR"], "generate": lambda: _semi_generate(vfr=True),
            "label": _semi_label,
        },
        {
            "type": "quiz", "key": "airlaw-semi-ifr",
            "name": "Semi-circular (IFR)", "desc": "odd/even thousands without the +500",
            "ids": ["E-IFR", "W-IFR"], "generate": lambda: _semi_generate(vfr=False),
            "label": _semi_label,
        },
        {
            "type": "quiz", "key": "airlaw-minima",
            "name": "VFR minima quiz", "desc": "VMC scenarios — vis, cloud, airspace classes",
            "ids": MINIMA_IDS, "make_question": _q_minima,
            "label": lambda i: f"VMC: {_minima_item(i)['note']}",
        },
        {
            "type": "flashcards", "key": "airlaw-cards",
            "name": "Flashcards", "desc": "signals, squawks & rules with memory hooks",
            "cards": _cards,
        },
    ],
}
