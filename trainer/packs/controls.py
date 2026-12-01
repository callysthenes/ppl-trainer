#!/usr/bin/env python3
"""Pack: Controls & Axes — the primary flight controls, their surfaces,
movements, axes and stability contributions.

Two ways to learn:
  · an interactive terminal diagram lab (three views of the aircraft with
    the three axes drawn, ←/→ to cycle views, 1/2/3 to highlight each
    control's full chain, T for the must-learn table)
  · a mastery drill asking every mapping direction

The classic trap this teaches: the axis and stability names are "crossed" —
the elevator pitches about the LATERAL axis but gives LONGITUDINAL stability;
the ailerons roll about the LONGITUDINAL axis and give LATERAL stability.
"""

import math
import random
import select
import sys
import termios
import time
import tty

from trainer.engine import S
from trainer.simulator import Canvas

# ---------------------------------------------------------------- the facts

GROUPS = [
    {
        "key": "aileron",
        "control": "Ailerons",
        "control_s": "aileron",
        "surface_short": "wings",
        "surface": "the wings (outer trailing edge)",
        "movement": "roll (banking)",
        "axis": "longitudinal",
        "stability": "lateral",
    },
    {
        "key": "elevator",
        "control": "Elevator",
        "control_s": "elevator",
        "surface_short": "horizontal stabilizer",
        "surface": "the horizontal stabilizer (tailplane)",
        "movement": "pitch",
        "axis": "lateral",
        "stability": "longitudinal",
    },
    {
        "key": "rudder",
        "control": "Rudder",
        "control_s": "rudder",
        "surface_short": "vertical stabilizer",
        "surface": "the vertical stabilizer (fin)",
        "movement": "yaw",
        "axis": "vertical",
        "stability": "directional",
    },
]

AXIS_LABEL = {
    "longitudinal": "LONGITUDINAL axis · ROLL",
    "lateral": "LATERAL axis · PITCH",
    "vertical": "VERTICAL axis · YAW",
}

ACCEPT = {
    "aileron": ["aileron", "ailerons"],
    "elevator": ["elevator", "elevators"],
    "rudder": ["rudder"],
    "roll (banking)": ["roll", "banking", "bank"],
    "pitch": ["pitch"],
    "yaw": ["yaw"],
    "longitudinal": ["longitudinal", "longitudinal axis", "roll axis"],
    "lateral": ["lateral", "lateral axis", "pitch axis", "transverse", "transverse axis"],
    "vertical": ["vertical", "vertical axis", "yaw axis", "normal", "normal axis"],
    "lateral-st": ["lateral", "lateral stability"],
    "longitudinal-st": ["longitudinal", "longitudinal stability"],
    "directional-st": ["directional", "directional stability", "vertical stability"],
    "wings": ["wing", "wings"],
    "horizontal stabilizer": ["horizontal stabilizer", "tailplane", "horizontal tailplane",
                              "horizontal stabiliser"],
    "vertical stabilizer": ["vertical stabilizer", "fin", "vertical stabiliser"],
}


def answers_for(*variants):
    out = []
    for v in variants:
        out.extend(ACCEPT.get(v, [v]))
    return out


# 12 facts: (id, group key, aspect, acceptable answers)
def _facts():
    facts = []
    for g in GROUPS:
        key = g["key"]
        facts.extend([
            (f"{key}-surface", key, "surface", answers_for(g["surface_short"])),
            (f"{key}-movement", key, "movement",
             answers_for(g["movement"].split(" (")[0], g["movement"])),
            (f"{key}-axis", key, "axis", answers_for(g["axis"])),
            (f"{key}-stability", key, "stability", answers_for(g["stability"] + "-st")),
        ])
    return facts


FACT_LIST = _facts()
FACT_BY_ID = {fid: (gid, aspect) for fid, gid, aspect, _ans in FACT_LIST}


def question_for(fid):
    """Build a question for a fact id, in a random direction."""
    gid, aspect = FACT_BY_ID[fid]
    g = next(x for x in GROUPS if x["key"] == gid)
    ctl = g["control"].lower()
    chain = (f"{g['control']} (hinged on {g['surface']}) → {g['movement'].upper()} → "
             f"about the {g['axis'].upper()} axis → {g['stability'].upper()} stability")
    reveal = f"{S.bold}{chain}{S.reset}"

    if aspect == "surface":
        return {"text": f"The {ctl}s are hinged on which surface of the aircraft?",
                "answers": answers_for(g["surface_short"]), "reveal": reveal, "pause_after": True}
    if aspect == "movement":
        return {"text": f"What movement do the {ctl}s produce?",
                "answers": answers_for(g["movement"].split(" (")[0], g["movement"]),
                "reveal": reveal, "pause_after": True}
    if aspect == "axis":
        return {"text": f"The {ctl}s rotate the aircraft about which axis?",
                "answers": answers_for(g["axis"]), "reveal": reveal, "pause_after": True}
    return {"text": f"Which stability do the {ctl}s primarily contribute to?",
            "answers": answers_for(g["stability"] + "-st"), "reveal": reveal,
            "pause_after": True}


def _reverse_question(fid):
    """Same fact asked from the other end."""
    gid, aspect = FACT_BY_ID[fid]
    g = next(x for x in GROUPS if x["key"] == gid)
    ctl = g["control"].lower()
    ctl_answers = answers_for(g["key"])
    chain = (f"{g['control']} (hinged on {g['surface']}) → {g['movement'].upper()} → "
             f"about the {g['axis'].upper()} axis → {g['stability'].upper()} stability")
    reveal = f"{S.bold}{chain}{S.reset}"
    if aspect == "surface":
        return {"text": f"Which primary control is hinged on {g['surface']}?",
                "answers": ctl_answers, "reveal": reveal, "pause_after": True}
    if aspect == "movement":
        return {"text": f"Which primary control produces {g['movement']}?",
                "answers": ctl_answers, "reveal": reveal, "pause_after": True}
    if aspect == "axis":
        return {"text": f"Which primary control rotates the aircraft about the {g['axis']} axis?",
                "answers": ctl_answers, "reveal": reveal, "pause_after": True}
    return {"text": f"Which primary control contributes to {g['stability']} stability?",
            "answers": ctl_answers, "reveal": reveal, "pause_after": True}


# ---------------------------------------------------------------- lab art

VIEWS = ["top", "front", "side"]
VIEW_TITLES = {
    "top": "TOP VIEW — plan form (nose away from you)",
    "front": "FRONT VIEW — looking at the aircraft from behind",
    "side": "SIDE VIEW — looking at the aircraft from its left",
}
CHAIN_COLORS = {"aileron": S.green, "elevator": S.yellow, "rudder": S.magenta}


def chain_line(g):
    return (f"{g['control'].upper()}: hinged on {g['surface_short'].upper()} → "
            f"{g['movement'].split(' (')[0].upper()} → {g['axis'].upper()} AXIS → "
            f"{g['stability'].upper()} STABILITY")


def draw_top(c, hi):
    ax = S.magenta
    c.text(37, 2, "▲ NOSE", S.bold)
    c.line(41, 3, 41, 16, "│", ax)
    c.text(43, 6, "LONGITUDINAL axis · ROLL", ax)
    wingc = S.bold + (CHAIN_COLORS["aileron"] if hi == "aileron" else S.cyan)
    c.text(20, 8, "╔══════════════╗", wingc)
    c.text(56, 8, "╔══════════════╗", wingc)
    c.text(20, 9, "╢AILERON        ╟", wingc)
    c.text(56, 9, "        AILERON╟", wingc)
    c.text(20, 10, "╚══════════════╝", wingc)
    c.text(56, 10, "╚══════════════╝", wingc)
    c.line(4, 9, 96, 9, "═", S.cyan)
    c.put(3, 9, "◀", S.bold + S.cyan)
    c.put(97, 9, "▶", S.bold + S.cyan)
    c.text(5, 11, "LATERAL axis · PITCH", S.cyan)
    c.line(41, 11, 41, 16, "│", ax)
    c.text(43, 14, "fuselage", S.dim)
    c.text(37, 17, "┌──┴──┐", S.bold + (CHAIN_COLORS["rudder"] if hi == "rudder" else S.cyan))
    c.text(37, 18, "│TAIL │", S.bold + (CHAIN_COLORS["rudder"] if hi == "rudder" else S.cyan))
    c.text(37, 19, "└─────┘", S.dim)
    c.text(44, 20, "◀ RUDDER on the fin (vertical stabilizer) · yaw",
           CHAIN_COLORS["rudder"] if hi == "rudder" else S.dim)


def draw_front(c, hi):
    ax = S.green
    c.line(41, 2, 41, 6, "│", ax)
    c.put(41, 2, "▲", S.bold + ax)
    c.text(43, 3, "VERTICAL axis · YAW", ax)
    c.line(6, 7, 95, 7, "═", S.cyan)
    c.put(5, 7, "◀", S.bold + S.cyan)
    c.put(96, 7, "▶", S.bold + S.cyan)
    c.text(7, 8, "LATERAL axis · PITCH", S.cyan)
    wingc = S.bold + (CHAIN_COLORS["aileron"] if hi == "aileron" else S.cyan)
    c.text(14, 9, "╔══════════════════════════════════╗", wingc)
    c.text(14, 10, "╢AILERON      ○ fuselage   AILERON ╟", wingc)
    c.text(14, 11, "╚══════════════════════════════════╝", wingc)
    c.text(8, 12, "ailerons at the wing TIPS — roll", wingc)
    c.line(41, 12, 41, 16, "│", S.dim)
    c.text(43, 15, "the fin (vertical stabilizer) stands on this axis — yaw",
           CHAIN_COLORS["rudder"] if hi == "rudder" else S.dim)


def draw_side(c, hi):
    ax = S.cyan
    elev = S.bold + (CHAIN_COLORS["elevator"] if hi == "elevator" else S.cyan)
    rud = S.bold + (CHAIN_COLORS["rudder"] if hi == "rudder" else S.magenta)
    # fin + rudder sit at the tail
    c.text(42, 5, "▐█▌", rud)
    c.text(42, 6, "▐█▌", rud)
    c.text(47, 6, "◀ FIN + RUDDER (vertical stabilizer) · yaw", rud)
    # airframe
    c.text(8, 7, "________", S.bold + S.cyan)
    c.text(4, 8, "____/         \\______", S.bold + S.cyan)
    c.text(2, 9, ">( o )_________________\\____", S.bold + S.cyan)
    c.text(10, 10, "o          o", S.dim)
    # horizontal stabilizer + elevator behind the tail
    c.text(36, 8, "─────┌──────────┐", elev)
    c.text(36, 9, "─────│ [ELEVATOR]│", elev)
    c.text(36, 10, "─────└──────────┘", elev)
    c.text(58, 9, "◀ on the horizontal stabilizer · pitch", elev)
    # longitudinal axis through the fuselage
    c.line(4, 12, 88, 12, "─", ax)
    c.put(88, 12, "▶", S.bold + ax)
    c.text(30, 13, "LONGITUDINAL axis · ROLL", ax)


RENDER = {"top": draw_top, "front": draw_front, "side": draw_side}


def draw_lab(state):
    view = state["view"]
    hi = state["highlight"]
    c = Canvas(100, 34)
    c.text(1, 0, "MODE · CONTROLS, MOVEMENTS, AXES & STABILITY — " + VIEW_TITLES[view],
           S.bold + S.cyan)
    RENDER[view](c, hi)
    if hi:
        g = next(x for x in GROUPS if x["key"] == hi)
        col = CHAIN_COLORS[hi]
        c.text(1, 24, " " + chain_line(g), S.bold + col)
        c.text(1, 25, f" memory hook: {g['movement'].split(' (')[0]} about the {g['axis'].upper()} "
                      f"axis gives {g['stability'].upper()} stability — the names cross!",
               S.dim)
    else:
        c.text(1, 24, " " + "the must-learn table (names CROSS: pitch is about the lateral axis "
                          "but gives LONGITUDINAL stability)", S.dim)
    c.text(1, 26, " ←/→ change view   1 ailerons   2 elevator   3 rudder   "
                  "0 all   T table   Q quit", S.dim)
    if state.get("table"):
        tx, ty = 14, 8
        c.text(tx, ty - 1, " THE MUST-LEARN TABLE", S.bold + S.yellow)
        rows = [
            ("SURFACE", "CONTROL", "MOVEMENT", "AXIS", "STABILITY"),
            ("Wings (trail. edge)", "Ailerons", "Roll", "Longitudinal", "Lateral"),
            ("Horizontal stab.", "Elevator", "Pitch", "Lateral", "Longitudinal"),
            ("Vertical stab.", "Rudder", "Yaw", "Vertical", "Directional"),
        ]
        for i, (a, b, cc, d, e) in enumerate(rows):
            style = S.bold + S.yellow if i == 0 else (S.bold if i else "")
            c.text(tx, ty + i, f" {a:<22}{b:<12}{cc:<10}{d:<15}{e}", style)
        for i in range(1, 4):
            c.text(tx, ty + i, " " + "·" * 8, S.dim)
    return c.render()


def run_lab(start_view="top"):
    if not sys.stdin.isatty():
        print("The controls lab needs an interactive terminal.")
        print("Run: python3 ppl_trainer.py → ✈️ Controls & Axes → lab")
        return
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    state = {"view": start_view, "highlight": None, "table": False}
    try:
        tty.setcbreak(fd)
        sys.stdout.write("\033[?25l\033[2J")
        while True:
            r, _, _ = select.select([sys.stdin], [], [], 0.25)
            if r:
                key = sys.stdin.read(1)
                if key == "\x1b":
                    cont, _, _ = select.select([sys.stdin], [], [], 0.01)
                    if cont:
                        key += sys.stdin.read(2)
                if key in ("\x03", "q", "Q"):
                    break
                if key == "\x1b[C":  # right
                    i = VIEWS.index(state["view"])
                    state["view"] = VIEWS[(i + 1) % len(VIEWS)]
                elif key == "\x1b[D":  # left
                    i = VIEWS.index(state["view"])
                    state["view"] = VIEWS[(i - 1) % len(VIEWS)]
                elif key == "1":
                    state["highlight"] = None if state["highlight"] == "aileron" else "aileron"
                elif key == "2":
                    state["highlight"] = None if state["highlight"] == "elevator" else "elevator"
                elif key == "3":
                    state["highlight"] = None if state["highlight"] == "rudder" else "rudder"
                elif key in ("0", "t", "T"):
                    state["table"] = not state["table"]
            sys.stdout.write("\033[H" + draw_lab(state) + "\n")
            sys.stdout.flush()
            time.sleep(0.02)
    except (KeyboardInterrupt, EOFError):
        pass
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
        sys.stdout.write("\033[?25h\033[2J\033[H")
        sys.stdout.flush()
    print(f"{S.dim}Remember the crossing: ailerons → ROLL → longitudinal axis → lateral "
          f"stability · elevator → PITCH → lateral axis → longitudinal stability · "
          f"rudder → YAW → vertical axis → directional stability.{S.reset}")

# ---------------------------------------------------------------- pack

def _run(view):
    def play():
        run_lab(view)
    return play


def _make_question():
    def make_question(fid):
        q = question_for(fid)
        if random.random() < 0.5:
            q = _reverse_question(fid)
        return q
    return make_question


PACK = {
    "key": "controls",
    "title": "Controls & Axes",
    "icon": "✈️",
    "tagline": "surfaces → controls → movements → axes → stability (interactive lab + drill)",
    "games": [
        {
            "type": "sim", "key": "controls-lab",
            "name": "Interactive Plane Lab", "desc": "3 views · axes · press 1/2/3 to light up each control chain",
            "run": _run("top"),
        },
        {
            "type": "quiz", "key": "controls-drill",
            "name": "The Must-Learn Table — drill",
            "desc": "every surface/control/movement/axis/stability mapping, both directions",
            "ids": [f[0] for f in FACT_LIST],
            "make_question": _make_question(),
            "label": lambda fid: f"{fid}",
        },
    ],
}
