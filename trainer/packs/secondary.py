#!/usr/bin/env python3
"""Pack: Primary & Secondary Controls — what the pilot commands, what is
built in, and real aircraft examples.

Layers (colour-coded in the lab):
  PRIMARY  (active, green)  — ailerons, elevator, rudder: steer the aircraft
  SECONDARY(active, yellow) — flaps, slats, spoilers, trim: refine lift, drag,
                              and control feel. The pilot moves them, but they
                              refine flight rather than steer it
  PASSIVE  (fixed/automatic, magenta) — winglets, dihedral, washout, fixed
                              slots, dorsal fin, mass balance: the pilot never
                              moves them; they are designed into the airframe

Real examples (press E in the lab): Piper J-3 Cub (no flaps at all), Piper
PA-28 (stabilator instead of elevator), Cessna 172 (electric flaps, nosewheel
steering by rudder pedals), Messerschmitt Bf 109 (automatic slats), Boeing
737 (pitch trim moves the whole stabilizer, yaw damper is automatic),
Concorde (elevons — aileron + elevator combined).
"""

import select
import sys
import termios
import time

from trainer.engine import S, check_answer
from trainer.simulator import Canvas

PRIMARY_C = S.bold + S.green
SECOND_C = S.bold + S.yellow
PASSIVE_C = S.bold + S.magenta

# ---------------------------------------------------------------- drill facts

# (id, kind, stem, choices or answers, correct)
#  kind: "mc"  -> choices + answer index letter
#        "txt" -> answers list (lenient text match)
DRILL = [
    ("flaps-class", "mc", "Flaps are best classified as:",
     ["A primary flight control", "A secondary flight control (pilot-operated)",
      "A passive fixed device", "An engine control"], "B",
     "Flaps are pilot-operated, but they refine lift and drag for take-off and "
     "landing instead of steering the aircraft."),
    ("flaps-effect", "txt", "Deploying flaps primarily does what to the wing?",
     ["increases lift and increases drag", "increases lift", "increases lift and drag",
      "more lift", "more lift, more drag", "increase lift"], None,
     "Flaps increase camber: more lift at a given speed and angle of attack, "
     "plus more drag — allowing slower, steeper approaches."),
    ("slats-effect", "txt", "Leading-edge slats mainly:",
     ["delay the stall by energising the airflow over the wing", "reduce wing weight",
      "increase the cruise speed"], None,
     "Slats re-energise the boundary layer over the wing, letting it keep "
     "attached at higher angles of attack — the stall is postponed."),
    ("spoilers-job", "txt", "Ground spoilers deploying right after touchdown:",
     ["destroy lift and increase drag to help braking", "spoil lift", "destroy lift",
      "reduce lift and increase drag"], None,
     "Spoilers 'spoil' the upper-wing airflow: lift collapses onto the wheels "
     "and drag rises, so the brakes work better."),
    ("trim-purpose", "txt", "What is the purpose of trim tabs?",
     ["relieve control pressures and hold a set attitude hands-free",
      "relieve control pressure", "reduce control pressure",
      "hold a set attitude hands-free",
      "make the aircraft roll faster", "cool the engine"], None,
     "Trim tabs hold the aircraft in a set attitude without constant control "
     "pressure, so the pilot flies hands-off in steady flight."),
    ("winglets-class", "mc", "Winglets are:",
     ["A passive fixed feature — the pilot cannot move them",
      "A primary control", "A secondary control the pilot extends in flight",
      "An engine part"], "A",
     "Winglets reduce induced (vortex) drag. They are fixed to the wingtip: "
     "designed in, never commanded."),
    ("winglets-effect", "txt", "What do winglets reduce?",
     ["induced drag (wingtip vortices)", "induced drag", "reduce induced drag",
      "wingtip vortices", "drag from wingtip vortices"], None,
     "They weaken the wingtip vortices, cutting induced drag — a small fuel "
     "saving on every flight."),
    ("dihedral-effect", "txt", "Dihedral (wings angled up) mainly provides:",
     ["lateral (roll) stability", "pitch stability", "more thrust"], None,
     "After a slip, the down-going wing meets the airflow at a larger angle "
     "and lifts more, rolling the aircraft level — passive lateral stability."),
    ("washout-effect", "txt", "Washout (wing twist, tips at a lower angle) ensures:",
     ["the wing root stalls before the tips, keeping ailerons effective",
      "the wing tips stall first", "equal lift along the whole span"], None,
     "With the tips washed out, the root reaches the critical angle first: "
     "the stall stays near the centreline and the ailerons keep working."),
    ("slot-class", "mc", "Fixed leading-edge slots are:",
     ["Passive — always open, working only at high angles of attack",
      "Pilot-retracted like flaps", "Automatic like the Bf 109's slats",
      "Part of the fuel system"], "A",
     "Fixed slots are permanent gaps that re-energise the wing's upper "
     "surface at high angles of attack — nothing moves."),
    ("dorsal-fin", "txt", "A dorsal fin (strake ahead of the vertical stabilizer) improves:",
     ["directional stability at large sideslip angles", "cruise speed only",
      "roll rate"], None,
     "It extends the fin's effective area progressively, keeping directional "
     "stability strong even at big sideslip angles."),
    ("mass-balance", "txt", "Mass balance weights inside control surfaces prevent:",
     ["flutter", "icing", "corrosion"], None,
     "They shift the surface's centre of gravity ahead of its hinge, "
     "preventing flutter — an oscillation that can destroy a control surface."),
    ("pa28-elevator", "txt", "The Piper PA-28 Cherokee uses, instead of a conventional elevator:",
     ["a stabilator (an all-moving horizontal tailplane)", "no pitch control at all",
      "wing spoilers for pitch"], None,
     "The whole tailplane pivots: a stabilator. Its anti-servo tab also acts "
     "as the trim tab, adding resistance so it doesn't feel over-sensitive."),
    ("cub-flaps", "mc", "Which famous trainer has NO flaps and NO trim at all?",
     ["Piper J-3 Cub", "Cessna 172", "Piper PA-28", "Diamond DA-40"], "A",
     "The classic J-3 Cub has only the three primary controls — a reminder "
     "that flaps are optional, not essential."),
    ("c172-nosewheel", "txt", "On a Cessna 172 on the ground, which control steers the nosewheel?",
     ["the rudder pedals"], None,
     "The rudder pedals steer the nosewheel through a linkage — the same "
     "pedals steer in the air and taxi on the ground."),
    ("b737-trim", "txt", "On a Boeing 737, pitch trim is applied by moving:",
     ["the entire horizontal stabilizer", "only the elevator", "the ailerons"], None,
     "At airliner loads the elevator alone isn't enough: the whole "
     "stabilizer angle changes to trim the aircraft for the phase of flight."),
    ("b737-yawdamper", "mc", "A yaw damper (e.g. on a Boeing 737) is:",
     ["An automatic system that damps Dutch roll — the pilot doesn't command it",
      "A secondary control the pilot moves with the rudder",
      "A passive fixed fin"], "A",
     "It senses and corrects yaw oscillations automatically — an example of a "
     "'passive-to-the-pilot' aid: built in, always working."),
    ("concorde-elevons", "txt", "Concorde's delta wing had no separate ailerons and elevator. The combined surfaces are called:",
     ["elevons"], None,
     "Elevons perform both jobs: deflecting together they pitch the aircraft, "
     "deflecting differentially they roll it."),
    ("bf109-slats", "mc", "The Messerschmitt Bf 109's leading-edge slats deployed:",
     ["Automatically, moved by aerodynamic suction — no pilot input",
      "Only electrically", "Never — they were fixed"], "A",
     "Automatic slats slide out on their own when the angle of attack grows, "
     "delaying the wingtip stall."),
    ("throttle-class", "mc", "The throttle is usually classified as:",
     ["A powerplant (engine) control — not an aerodynamic surface control",
      "A primary aerodynamic control", "A passive device", "A trim device"], "A",
     "It commands engine power, not a surface deflection. Aerodynamically the "
     "aircraft responds through speed, which changes lift and drag."),
    ("cowl-flaps", "txt", "Cowl flaps around the engine cowling control:",
     ["engine cooling airflow", "cabin heating only", "the fuel mixture"], None,
     "Open them in climb (more cooling), close them in cruise (less drag) — "
     "a secondary powerplant control found on many trainers."),
]


def _drill_items():
    items = []
    for qid, kind, stem, choices, answer, explanation in DRILL:
        if kind == "mc":
            items.append({"id": qid, "kind": "mc", "text": stem, "choices": list(choices),
                          "answers": [choices[ord(answer) - 65]], "answer": answer})
        else:
            items.append({"id": qid, "kind": "txt", "text": stem,
                          "answers": list(choices), "answer": None})
        items[-1]["explanation"] = explanation
    return items


DRILL_ITEMS = _drill_items()

# extra accepted phrasings a student would naturally type
EXTRA_VARIANTS = {
    "dihedral-effect": ["lateral stability", "roll stability", "lateral"],
    "pa28-elevator": ["stabilator", "all-moving tailplane", "all-moving horizontal tailplane"],
    "b737-trim": ["stabilizer", "the whole stabilizer"],
    "slats-effect": ["delay the stall", "energise the airflow over the wing",
                    "energise the airflow"],
    "washout-effect": ["the wing root stalls first", "wing root stalls first",
                      "root stalls first"],
    "dorsal-fin": ["directional stability", "directional"],
    "flaps-effect": ["more lift", "increases lift"],
    "winglets-effect": ["induced drag", "reduce induced drag", "wingtip vortices"],
    "spoilers-job": ["spoil lift", "destroy lift", "reduce lift"],
    "trim-purpose": ["relieve control pressure", "reduce control pressure"],
    "concorde-elevons": ["elevon surfaces"],
    "b737-yawdamper": ["automatic", "yaw damper"],
    "slot-class": ["passive", "a"],
    "throttle-class": ["a", "powerplant", "engine control"],
}
for _item in DRILL_ITEMS:
    _item["answers"].extend(EXTRA_VARIANTS.get(_item["id"], []))

# ---------------------------------------------------------------- lab art

def draw_side(c, layer):
    c.text(4, 4, "SIDE VIEW", S.bold + S.cyan)
    # fin + rudder (primary)
    c.text(60, 5, "▐█▌", PRIMARY_C if layer in (0, 1) else S.cyan)
    c.text(60, 6, "▐█▌", PRIMARY_C if layer in (0, 1) else S.cyan)
    c.text(65, 6, "RUDDER · yaw (primary)", PRIMARY_C if layer in (0, 1) else S.dim)
    # dorsal fin (passive)
    c.text(56, 4, "╱╱", PASSIVE_C if layer in (0, 2) else S.dim)
    c.text(59, 3, "dorsal fin (passive · directional stability)",
           PASSIVE_C if layer in (0, 2) else S.dim)
    # airframe
    c.text(4, 8, "______", S.bold + S.cyan)
    c.text(1, 9, "____/       \\____", S.bold + S.cyan)
    c.text(0, 10, ">( o )__________________\\____", S.bold + S.cyan)
    c.text(8, 11, "o          o", S.dim)
    # horizontal stabilizer + elevator (primary)
    c.text(38, 8, "──────┌────────┐", PRIMARY_C if layer in (0, 1) else S.cyan)
    c.text(38, 9, "──────│ ELEVATOR│ ◀ primary · pitch", PRIMARY_C if layer in (0, 1) else S.cyan)
    c.text(38, 10, "──────└────────┘", PRIMARY_C if layer in (0, 1) else S.cyan)
    c.text(56, 9, "+ TRIM TAB (secondary)", SECOND_C if layer in (0, 1) else S.dim)
    # wing with slat, spoiler, flap
    c.text(18, 12, "slat ─▶ ▄▄▄▄▄", SECOND_C if layer in (0, 1) else S.dim)
    c.text(10, 13, "WING:", S.bold + S.cyan)
    c.line(8, 14, 52, 14, "▬", S.cyan)
    c.text(20, 14, "▄ SPOILER (secondary)", SECOND_C if layer in (0, 1) else S.dim)
    c.text(16, 15, "FLAP ▼ deflected 30°", SECOND_C if layer in (0, 1) else S.dim)
    c.line(30, 16, 44, 19, "◣", SECOND_C if layer in (0, 1) else S.dim)
    c.text(45, 19, "◀ flap goes DOWN → more lift + drag (secondary)", SECOND_C if layer in (0, 1) else S.dim)
    c.text(6, 18, "aileron (primary · roll) further out along the wing ▸", PRIMARY_C if layer in (0, 1) else S.dim)
    c.text(4, 21, "washout: wing TIPS built at a lower angle (passive — root stalls first)",
           PASSIVE_C if layer in (0, 2) else S.dim)


def draw_top(c, layer):
    c.text(4, 4, "TOP VIEW", S.bold + S.cyan)
    c.text(30, 6, "winglets (passive · less induced drag) ▐▌     ▐▌",
           PASSIVE_C if layer in (0, 2) else S.dim)
    c.text(8, 8, "▄▄▄ SLATS (secondary · leading edge)", SECOND_C if layer in (0, 1) else S.dim)
    c.line(6, 10, 90, 10, "▬", S.cyan)
    c.text(10, 11, "▀▀ SPOILERS (secondary · spoil lift on landing)",
           SECOND_C if layer in (0, 1) else S.dim)
    c.text(14, 13, "FLAPS ▼▼ (secondary · inboard trailing edge)",
           SECOND_C if layer in (0, 1) else S.dim)
    c.text(58, 13, "AILERONS ▶ (primary · roll, outboard)",
           PRIMARY_C if layer in (0, 1) else S.cyan)
    c.line(10, 15, 60, 15, "▬", S.cyan)
    c.text(30, 17, "fuselage", S.dim)
    c.text(20, 19, "dihedral is invisible from above — see the FRONT view (passive · lateral stability)",
           PASSIVE_C if layer in (0, 2) else S.dim)
    c.text(4, 23, "◀ WINGTIP", S.dim)
    c.text(88, 23, "WINGTIP ▶", S.dim)


def draw_front(c, layer):
    c.text(4, 4, "FRONT VIEW (from behind)", S.bold + S.cyan)
    c.line(40, 2, 40, 10, "│", S.dim)
    c.text(42, 2, "VERTICAL axis", S.dim)
    # dihedral: wings angled up
    c.line(10, 12, 40, 10, "▬", S.cyan)
    c.line(41, 10, 70, 12, "▬", S.cyan)
    c.text(10, 13, "DIHEDRAL angle (passive · lateral stability)",
           PASSIVE_C if layer in (0, 2) else S.dim)
    c.put(8, 11, "▐▌", PASSIVE_C if layer in (0, 2) else S.dim)
    c.put(72, 11, "▐▌", PASSIVE_C if layer in (0, 2) else S.dim)
    c.text(5, 14, "winglets ▐▌ (passive · less induced drag)",
           PASSIVE_C if layer in (0, 2) else S.dim)
    c.text(20, 9, "AILERONS at the tips ▸ roll (primary)",
           PRIMARY_C if layer in (0, 1) else S.cyan)
    c.text(30, 16, "fuselage", S.dim)


LAYERS = [
    ("ALL layers", 0),
    ("PRIMARY only (active — ailerons, elevator, rudder)", 1),
    ("PASSIVE / fixed only (winglets, dihedral, slots, washout...)", 2),
]

EXAMPLES = [
    " Piper J-3 Cub   — NO flaps, NO trim: only the three primary controls",
    " Piper PA-28     — STABILATOR instead of an elevator; manual flaps (the Johnson bar)",
    " Cessna 172      — electric flaps up to 40°; rudder pedals steer the nosewheel",
    " Bf 109          — AUTOMATIC leading-edge slats: moved by airflow, not by the pilot",
    " Boeing 737      — trim moves the WHOLE stabilizer; spoilers + automatic yaw damper",
    " Concorde        — ELEVONS: ailerons and elevator combined on a delta wing",
]

TABLE = [
    ("", "PRIMARY (active)", "SECONDARY (active)", "PASSIVE (fixed/automatic)"),
    ("Job", "steer the aircraft", "refine lift, drag, feel", "built-in stability & efficiency"),
    ("Surfaces", "aileron · elevator · rudder", "flaps · slats · spoilers · trim",
     "winglets · dihedral · washout · fixed slots · dorsal fin · mass balance"),
    ("Examples", "C172 ailerons/elevator/rudder", "C172 flaps 40° · PA-28 trim tab",
     "737 winglets · PA-28 dihedral · Bf 109 auto-slats"),
]


def draw_lab(state):
    c = Canvas(100, 30)
    layer = state["layer"]
    c.text(1, 0, "MODE · PRIMARY vs SECONDARY FLIGHT CONTROLS — " + LAYERS[layer][0],
           S.bold + S.cyan)
    scene = {"side": draw_side, "top": draw_top, "front": draw_front}[state["view"]]
    scene(c, layer)
    # legend
    c.text(1, 26, " ■ PRIMARY (pilot steers)  ", PRIMARY_C)
    c.text(27, 26, " ■ SECONDARY (pilot adjusts lift/drag/feel)  ", SECOND_C)
    c.text(66, 26, " ■ PASSIVE (fixed/automatic)", PASSIVE_C)
    if state["examples"]:
        for i, line in enumerate(EXAMPLES):
            c.text(1, 20 + i, line, S.dim)
    if state["table"]:
        tx, ty = 6, 8
        c.text(tx, ty - 1, " COMPARISON TABLE", S.bold + S.yellow)
        for i, row in enumerate(TABLE):
            style = S.bold + S.yellow if i == 0 else S.reset
            c.text(tx, ty + i, f" {row[0]:<10}{row[1]:<24}{row[2]:<28}{row[3]}", style)
    c.text(1, 27, " ←/→ views (side/top/front)   1 all · 2 primary · 3 secondary · "
                  "4 passive   E examples   T table   Q quit", S.dim)
    return c.render()


def run_lab(start_layer=0):
    if not sys.stdin.isatty():
        print("The controls lab needs an interactive terminal.")
        print("Run: python3 ppl_trainer.py → 🎛️ Primary & Secondary Controls → lab")
        return
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    state = {"view": "side", "layer": start_layer, "examples": False, "table": False}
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
                if key == "\x1b[C":
                    state["view"] = {"side": "top", "top": "front", "front": "side"}[state["view"]]
                elif key == "\x1b[D":
                    state["view"] = {"side": "front", "top": "side", "front": "top"}[state["view"]]
                elif key in ("1", "2", "3", "4"):
                    state["layer"] = int(key) - 1
                elif key in ("e", "E"):
                    state["examples"] = not state["examples"]
                elif key in ("t", "T"):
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
    print(f"{S.dim}Recap: PRIMARY controls steer the aircraft (aileron/elevator/rudder); "
          f"SECONDARY controls are pilot-operated refinements (flaps, slats, spoilers, trim); "
          f"PASSIVE features are designed in (winglets, dihedral, slots, washout).{S.reset}")

# ---------------------------------------------------------------- pack

def _run(layer):
    def play():
        run_lab(layer)
    return play


def _make_drill():
    def make_question(qid):
        import random
        item = next(x for x in DRILL_ITEMS if x["id"] == qid)
        q = {"text": item["text"], "answers": item["answers"],
             "reveal": f"{S.bold}{item['explanation']}{S.reset}", "pause_after": True}
        if item["kind"] == "mc":
            choices = list(item["choices"])
            random.shuffle(choices)
            q["choices"] = choices
        return q
    return make_question


PACK = {
    "key": "psec",
    "title": "Primary & Secondary Controls",
    "icon": "🎛️",
    "tagline": "active vs passive surfaces, with real aircraft examples",
    "games": [
        {
            "type": "sim", "key": "psec-lab",
            "name": "Interactive Controls Lab",
            "desc": "3 views · colour layers: primary / secondary / passive · E = real planes",
            "run": _run(0),
        },
        {
            "type": "quiz", "key": "psec-drill",
            "name": "Primary vs Secondary — drill",
            "desc": "classification, effects and real-aircraft trivia",
            "ids": [item["id"] for item in DRILL_ITEMS],
            "make_question": _make_drill(),
            "label": lambda qid: next(x["text"][:40] for x in DRILL_ITEMS if x["id"] == qid),
        },
    ],
}
