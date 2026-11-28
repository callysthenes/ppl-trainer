#!/usr/bin/env python3
"""2D retro flight lab — the four forces, angle of attack & stall, P-factor.

A tiny terminal simulator in the spirit of old 8-bit flight games: a canvas
of coloured characters, arrow-key controls and a (very) simplified flight
model, so you can SEE what lift, thrust, drag, weight, angle of attack and
P-factor do.

Needs a real terminal (keyboard input via termios). All rendering is done
by pure functions — draw_scene() returns text, which keeps it testable.
"""

import math
import select
import sys
import termios
import tty
import time

from trainer.engine import S

W = 2400.0            # aircraft weight, lb
MASS = W / 32.2       # slugs
WING_AREA = 157.0     # ft² (PA-28-ish)
RHO = 0.00238         # air density, slugs/ft³ (sea level)
CL0, CL_ALPHA, CL_MAX_AOA = 0.25, 0.085, 16.0   # per degree
STALL_DROP = 1.1      # CL lost per degree past critical AoA
CD0, K_INDUCED = 0.032, 0.055
KT = 0.592484         # ft/s -> kt

GRID_W, GRID_H = 100, 30
PLANE_X, PLANE_Y = 24, 13       # nose reference for mode 1
HUD_TOP = GRID_H - 5            # first HUD row (25 with H=30)

# ---------------------------------------------------------------- physics

def lift_coeff(alpha):
    """CL for a given AoA (degrees) — linear, then a drop past CLmax to a
    post-stall plateau (a stalled wing still makes some lift)."""
    if alpha <= CL_MAX_AOA:
        return CL0 + CL_ALPHA * alpha
    return max(0.45, CL0 + CL_ALPHA * CL_MAX_AOA - STALL_DROP * (alpha - CL_MAX_AOA))


def forces(state):
    """Return (lift, drag, thrust) in lb for the current state."""
    cl = lift_coeff(state["alpha"])
    q = 0.5 * RHO * state["v"] ** 2
    lift = q * WING_AREA * cl
    cd = CD0 + K_INDUCED * cl ** 2
    if state["alpha"] > CL_MAX_AOA:
        cd += 0.28                     # separated, burbling flow: drag explodes
    drag = q * WING_AREA * cd
    thrust = max(0.0, state["power"] * 620.0 * max(0.15, 1.0 - state["v"] / 420.0))
    return lift, drag, thrust


def step(state, dt):
    """Advance the (very) simplified flight model by dt seconds."""
    lift, drag, thrust = forces(state)
    g = math.radians(state["gamma_deg"])
    dv = (thrust - drag - W * math.sin(g)) / MASS
    state["v"] = max(25.0, state["v"] + dv * dt)
    if state["v"] > 5:
        dgamma = math.degrees((lift - W * math.cos(g)) / (MASS * state["v"]))
        state["gamma_deg"] += dgamma * dt
    state["gamma_deg"] = max(-30.0, min(30.0, state["gamma_deg"]))
    state["alt"] += state["v"] * math.sin(g) * dt
    state["vs_fpm"] = state["v"] * math.sin(g) * 60
    stalling = state["alpha"] > CL_MAX_AOA
    state["stall"] = stalling
    state["buffet"] = state["alpha"] > CL_MAX_AOA - 3
    state["cl"] = lift_coeff(state["alpha"])
    state["lift"], state["drag"], state["thrust"] = lift, drag, thrust
    state["t"] += dt


def default_state(mode):
    # trimmed for steady level cruise at ~110 kt: alpha 1.5°, power ~74%
    s = {"mode": mode, "v": 110 * 1.68781, "gamma_deg": 0.0, "alt": 2000.0,
         "alpha": 1.5, "power": 0.74, "vs_fpm": 0.0, "stall": False,
         "buffet": False, "cl": 0.0, "lift": 0.0, "drag": 0.0,
         "thrust": 0.0, "t": 0.0}
    if mode == 2:
        s.update({"power": 1.0})
    if mode == 3:
        s.update({"power": 0.9, "alpha": 10.0})
    return s

# ---------------------------------------------------------------- canvas

class Canvas:
    """A character grid with per-cell colours."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.cells = [[[" ", S.reset] for _ in range(w)] for _ in range(h)]

    def put(self, x, y, ch, color=""):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.cells[y][x] = [ch, color]

    def text(self, x, y, s, color=""):
        for i, ch in enumerate(s):
            self.put(x + i, y, ch, color)

    def line(self, x0, y0, x1, y1, ch, color=""):
        steps = int(max(abs(x1 - x0), abs(y1 - y0), 1))
        if not all(math.isfinite(v) for v in (x0, y0, x1, y1)):
            return
        for i in range(steps + 1):
            x = round(x0 + (x1 - x0) * i / steps)
            y = round(y0 + (y1 - y0) * i / steps)
            self.put(x, y, ch, color)

    def render(self):
        rows = []
        for row in self.cells:
            parts, last = [], None
            for ch, color in row:
                if color != last:
                    parts.append(f"{color}{ch}")
                    last = color
                else:
                    parts.append(ch)
            rows.append("".join(parts) + S.reset + "\033[K")
        return "\n".join(rows)


def arrow(c, x0, y0, x1, y1, ch, color, head, label="", label_at=None):
    """Arrow between two points; optional label at a fixed (x, y)."""
    c.line(x0, y0, x1, y1, ch, color)
    c.put(round(x1), round(y1), head, S.bold + color)
    if label and label_at:
        c.text(*label_at, label, S.bold + color)

# ---------------------------------------------------------------- physics drawing

def draw_forces(c, st):
    """The four force vectors, anchored away from the airframe so nothing
    crosses the aircraft, with labels at fixed slots."""
    lift, drag, thrust = st["lift"], st["drag"], st["thrust"]
    g = math.radians(st["gamma_deg"])
    v_scale = 6.0 / max(lift, W, 1.0)      # the bigger of lift/weight = 6 rows
    h_scale = 7.0 / max(thrust, drag, 1.0)  # the bigger of thrust/drag = 7 cols
    wing_x = PLANE_X - 2                    # anchor column above the wing
    nose_x, tail_x = PLANE_X + 18, PLANE_X - 15
    mid_y = PLANE_Y

    # lift: straight up from the wing
    ll = lift * v_scale
    arrow(c, wing_x, mid_y - 2, wing_x, mid_y - 2 - ll, "║", S.green, "▲",
          f"LIFT {lift:,.0f} lb", (wing_x + 2, int(max(2, mid_y - 3 - ll))))
    # weight: straight down from below the fuselage
    wl = W * v_scale
    y_end = min(HUD_TOP - 2, mid_y + 2 + wl)
    arrow(c, wing_x, mid_y + 2, wing_x, y_end, "║", S.red, "▼",
          f"WEIGHT {W:,.0f} lb", (wing_x + 2, HUD_TOP - 2))
    # thrust: from the nose, along the flight path
    tx = round(math.cos(g) * thrust * h_scale)
    ty = round(-math.sin(g) * thrust * h_scale)
    arrow(c, nose_x, mid_y, nose_x + tx, mid_y + ty, "═", S.yellow, "▶",
          f"THRUST {thrust:,.0f} lb",
          (min(GRID_W - 15, nose_x + tx + 2), max(1, mid_y + ty - 1)))
    # drag: from the tail, against the flight path
    arrow(c, tail_x, mid_y, tail_x - tx, mid_y - ty, "═", S.magenta, "◀",
          f"DRAG {drag:,.0f} lb",
          (max(0, tail_x - tx - 15), mid_y - ty + 1))

# ---------------------------------------------------------------- art

PLANE_FRAMES = {
    "level": [
        "             ______                 ",
        "  __________|      |__________      ",
        " (________________________|=≡≈≈≈    ",
        "     ▛▛                  ▜▜        ",
    ],
    "up": [
        "          \\                         ",
        "           \\    ______              ",
        "  __________\\|      |_________      ",
        " (______________________|=≡≈≈≈      ",
        "     ▛▛                  ▜▜        ",
    ],
    "steep": [
        "            \\                       ",
        "             \\     ______           ",
        "  ____________\\|      |_______      ",
        " (____________________|=≡≈≈≈        ",
        "     ▛▛                  ▜▜        ",
    ],
    "down": [
        "             ______                 ",
        "  __________|      |__________      ",
        " (______________________|=≡≈≈≈╲     ",
        "      ▛▛        ╲_________▜▜      ",
    ],
}


def plane_frame(state):
    if state["stall"]:
        return "down"
    nose = state["gamma_deg"] + state["alpha"] * 0.6
    if nose > 8:
        return "steep"
    if nose < -3:
        return "down"
    return "up" if nose > 2 else "level"


def draw_plane(c, state, x0=PLANE_X - 15, y0=PLANE_Y - 2, color=None):
    frame = PLANE_FRAMES[plane_frame(state)]
    color = color or (S.bold + S.cyan)
    for dy, row in enumerate(frame):
        c.text(x0, y0 + dy, row, color)

# ---------------------------------------------------------------- shared bits

def flight_status(st):
    if st["stall"]:
        return "🚨 STALLED — the wing has passed its critical AoA. Push the nose down!", S.bold + S.red
    lift, drag, thrust = st["lift"], st["drag"], st["thrust"]
    steady_v = abs(st["vs_fpm"]) < 60
    balanced = abs(lift - W) < 0.06 * W and abs(thrust - drag) < 0.06 * W
    if balanced and steady_v and abs(st["gamma_deg"]) < 1:
        return "STEADY, LEVEL FLIGHT — lift = weight, thrust = drag. All forces in balance ✔", S.bold + S.green
    bits = []
    if thrust > drag * 1.05:
        bits.append("thrust > drag → accelerating")
    elif drag > thrust * 1.05:
        bits.append("drag > thrust → decelerating")
    if st["vs_fpm"] > 60:
        bits.append("lift > weight → climbing")
    elif st["vs_fpm"] < -60:
        bits.append("weight wins → descending")
    if st["buffet"]:
        bits.append("airflow burbling — stall warning")
    return " · ".join(bits) or "transitional", S.yellow


def hud(c, st, title, controls, teaching, extra=""):
    status, color = flight_status(st)
    c.text(1, 0, title, S.bold + S.cyan)
    c.text(1, HUD_TOP, f" SPEED {st['v'] * KT:3.0f} kt   ALT {st['alt']:,.0f} ft   "
                       f"VSI {st['vs_fpm']:+5.0f} fpm   AOA {st['alpha']:4.1f}°   "
                       f"PWR {st['power'] * 100:3.0f}%", S.bold)
    if extra:
        c.text(1, HUD_TOP + 1, extra, S.dim)
    c.text(1, HUD_TOP + 2, f" {status}", color)
    c.text(1, HUD_TOP + 3, controls, S.dim)
    c.text(1, HUD_TOP + 4, teaching, S.dim)

# ---------------------------------------------------------------- scenes

def scene_four_forces(c, st):
    draw_forces(c, st)
    draw_plane(c, st)
    hud(c, st, "MODE 1 · THE FOUR FORCES",
        " ←/→ pitch (AoA)   ↑/↓ power   SPACE reset   1/2/3 scenes   Q quit",
        "Lift = ½ρ·v²·S·CL(AoA) — more speed or more AoA means more lift. "
        "Climbs need excess thrust; in a descent drag beats thrust.")


def scene_aoa_stall(c, st):
    # ---- left zone: wing cross-section, relative wind, AoA
    wx, wy = 6, 9
    c.text(wx, wy - 4, "RELATIVE WIND", S.dim)
    arrow(c, wx + 15, wy - 3, wx + 1, wy - 3, "─", S.dim, "◀")
    wing = ["            ______                  ",
            "        ____/    \\____              ",
            "  _____/             \\______        "]
    tilt = max(-2, min(2, round(-st["alpha"] / 6)))
    for dy, row in enumerate(wing):
        c.text(wx + 2 + tilt, wy + dy, row, S.bold + S.cyan)
    c.text(wx + 2, wy + 3, "└" + "─" * 30 + "┘ chord line", S.dim)
    c.text(wx + 2, wy + 5, f"ANGLE OF ATTACK: {st['alpha']:+.1f}°", S.bold + S.yellow)
    c.text(wx + 2, wy + 6, "(angle between relative wind", S.dim)
    c.text(wx + 2, wy + 7, " and the chord line)", S.dim)
    if st["stall"]:
        c.text(wx + 2, wy + 9, "≈≈≈ AIRFLOW SEPARATED —", S.bold + S.red)
        c.text(wx + 2, wy + 10, "≈≈≈ LIFT HAS COLLAPSED ≈≈≈", S.bold + S.red)
    elif st["buffet"]:
        c.text(wx + 2, wy + 9, "≈≈ burbling — stall warning ≈≈", S.yellow)

    # ---- right zone: CL vs AoA plot inside a bordered box
    px, py, pw, ph = 52, 4, 44, 16
    c.text(px, py - 1, "COEFFICIENT OF LIFT  vs  ANGLE OF ATTACK", S.bold + S.cyan)
    c.put(px, py, "┌", S.dim)
    c.put(px + pw, py, "┐", S.dim)
    c.put(px, py + ph, "└", S.dim)
    c.put(px + pw, py + ph, "┘", S.dim)
    for gx in range(1, pw):
        c.put(px + gx, py, "─", S.dim)
        c.put(px + gx, py + ph, "─", S.dim)
    for gy in range(1, ph):
        c.put(px, py + gy, "│", S.dim)
        c.put(px + pw, py + gy, "│", S.dim)

    amin, amax, clmax = -4, 20, 2.0
    inner_w, inner_h = pw - 1, ph - 1

    def ax_(aa):
        return px + 1 + round((aa - amin) / (amax - amin) * (inner_w - 1))

    def ay_(cl):
        return py + ph - 1 - round(min(max(cl, 0.0), clmax) / clmax * (inner_h - 1))

    # critical AoA marker (dashed red)
    c16 = ax_(CL_MAX_AOA)
    for gy in range(1, ph):
        if gy % 2 == 0:
            c.put(c16, py + gy, "¦", S.red)
    c.text(min(c16 + 1, px + pw - 12), py + 1, f"stall ~{CL_MAX_AOA:.0f}°", S.red)

    aa = amin
    while aa <= amax + 0.01:
        c.put(ax_(aa), ay_(lift_coeff(aa)), "·", S.cyan)
        aa += 0.5
    for aa in (0, 8, 16):
        c.text(ax_(aa) - 1, py + ph + 1, str(aa), S.dim)
    c.text(px + 1, py + ph + 1, "AoA →", S.dim)

    cax, cay = ax_(st["alpha"]), ay_(st["cl"])
    c.put(cax, cay, "●", S.bold + S.yellow)
    c.text(min(cax + 1, px + pw - 9), max(py + 1, cay - 1), f"CL {st['cl']:.2f}",
           S.bold + S.yellow)

    hud(c, st, "MODE 2 · ANGLE OF ATTACK & THE STALL",
        " ↑/↓ angle of attack   SPACE reset   1/2/3 scenes   Q quit",
        "CL grows with AoA up to ~16°, then the airflow separates and lift collapses — "
        "a stall is an AoA problem, not a speed problem.",
        extra=f" LIFT {st['lift']:,.0f} lb   DRAG {st['drag']:,.0f} lb")


def scene_p_factor(c, st):
    pfac = min(1.0, (st["alpha"] / 16.0) * st["power"])

    # ---- left zone: the aircraft seen from above, yawing left
    tx, ty = 6, 6
    c.text(tx, ty - 2, "SEEN FROM ABOVE", S.bold)
    c.text(tx, ty, "        ______        ", S.bold + S.cyan)
    c.text(tx, ty + 1, "  _____/ o    ≡≈≈≈≈  ", S.bold + S.cyan)
    c.text(tx, ty + 2, " |__________         ", S.bold + S.cyan)
    yaw_len = 3 + round(pfac * 5)
    arrow(c, tx + 28, ty + 1, tx + 28 - yaw_len, ty + 3, "═", S.red, "◀")
    c.text(tx, ty + 5, f"P-FACTOR YAW: nose pulls LEFT  ({pfac * 100:3.0f}%)", S.bold + S.red)
    c.text(tx, ty + 6, f"correct with RIGHT rudder pressure", S.dim)

    # ---- right zone: propeller disc seen from the side
    dx, dy = 52, 6
    c.text(dx, dy - 2, "PROPELLER DISC · SIDE VIEW", S.bold)
    c.text(dx, dy, "     ╭───────────────╮     ", S.cyan)
    c.text(dx, dy + 1, "    ╱                   ╲   ", S.cyan)
    c.text(dx, dy + 2, "   ║                     ║  ", S.cyan)
    c.text(dx, dy + 3, "   ║                     ║  ", S.cyan)
    c.text(dx, dy + 4, "    ╲                   ╱   ", S.cyan)
    c.text(dx, dy + 5, "     ╰───────────────╯     ", S.cyan)
    blade_len = 1 + round(pfac * 3)
    # down-going blade (right of centre) bites more air
    arrow(c, dx + 13, dy + 1, dx + 13, dy + 1 + blade_len, "║", S.yellow, "▼")
    # up-going blade (left of centre): smaller
    arrow(c, dx + 8, dy + 4, dx + 8, dy + 4 - blade_len // 2 - 1, "║", S.dim, "▲")
    c.text(dx, dy + 7, "▼ down-going blade → MORE thrust", S.bold + S.yellow)
    c.text(dx, dy + 8, "▲ up-going blade → less thrust", S.dim)
    c.text(dx, dy + 10, "at high NOSE-UP attitude the disc is", S.dim)
    c.text(dx, dy + 11, "tilted; the descending blade meets", S.dim)
    c.text(dx, dy + 12, "the airflow at a larger angle", S.dim)

    # ---- bottom: other left-turning tendencies
    c.text(6, 20, "OTHER LEFT-TURNING TENDENCIES", S.bold)
    c.text(6, 21, " torque reaction → rolls right (opposite to prop spin)", S.dim)
    c.text(6, 22, " slipstream → corkscrews around the fuselage, pushing the tail", S.dim)
    c.text(6, 23, " gyroscopic precession → felt on tailwheel raise (not in tricycles)", S.dim)

    hud(c, st, "MODE 3 · P-FACTOR & LEFT-TURNING TENDENCIES",
        " ↑/↓ power   ←/→ angle of attack   SPACE reset   1/2/3 scenes   Q quit",
        "At high AoA the down-going blade (right side) takes a bigger bite of air "
        "than the up-going blade → more thrust on the right → the nose yaws left.",
        extra=f" ASYMMETRIC THRUST {pfac * 100:3.0f}%")


SCENES = {1: scene_four_forces, 2: scene_aoa_stall, 3: scene_p_factor}


def draw_scene(st):
    c = Canvas(GRID_W, GRID_H)
    SCENES[st["mode"]](c, st)
    return c.render()

# ---------------------------------------------------------------- input & loop

def handle_key(st, key):
    if key in ("\x03", "q", "Q"):
        return "quit"
    if key in ("1", "2", "3"):
        new = default_state(int(key))
        new["mode"] = int(key)
        st.clear()
        st.update(new)
        return None
    if key == " ":
        st.update(default_state(st["mode"]))
        return None
    if key in ("\x1b[A", "A"):
        if st["mode"] == 2:
            st["alpha"] = min(24.0, st["alpha"] + 0.5)
        else:
            st["power"] = min(1.0, st["power"] + 0.05)
    elif key in ("\x1b[B", "B"):
        if st["mode"] == 2:
            st["alpha"] = max(-4.0, st["alpha"] - 0.5)
        else:
            st["power"] = max(0.0, st["power"] - 0.05)
    elif key in ("\x1b[C", "C"):
        st["alpha"] = min(24.0, st["alpha"] + 0.5)
    elif key in ("\x1b[D", "D"):
        st["alpha"] = max(-4.0, st["alpha"] - 0.5)
    return None


def run_sim(mode):
    """Run the interactive simulator, starting in one of the three scenes."""
    if not sys.stdin.isatty():
        print("The flight lab needs an interactive terminal for keyboard input.")
        print("Run it inside your terminal: python3 ppl_trainer.py → 🎮 Aerodynamics Lab")
        return
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    st = default_state(mode)
    try:
        tty.setcbreak(fd)
        sys.stdout.write("\033[?25l\033[2J")       # hide cursor, clear screen
        last = time.time()
        while True:
            r, _, _ = select.select([sys.stdin], [], [], 0.03)
            if r:
                key = sys.stdin.read(1)
                if key == "\x1b":                   # arrow keys: ESC [ A/B/C/D
                    cont, _, _ = select.select([sys.stdin], [], [], 0.01)
                    if cont:
                        key += sys.stdin.read(2)
                if handle_key(st, key) == "quit":
                    break
            now = time.time()
            dt = min(0.12, now - last)
            last = now
            step(st, dt)
            sys.stdout.write("\033[H" + draw_scene(st) + "\n")
            sys.stdout.flush()
            time.sleep(0.02)
    except (KeyboardInterrupt, EOFError):
        pass
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
        sys.stdout.write("\033[?25h\033[2J\033[H")
        sys.stdout.flush()
    print(f"{S.dim}Lab closed. Recap: lift comes from AoA and speed; a stall is an "
          f"angle-of-attack event; and at high AoA/power the propeller's down-going "
          f"blade yaws the nose left.{S.reset}")

if __name__ == "__main__":
    st = default_state(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
    for _ in range(30):
        step(st, 0.06)
    print(draw_scene(st))
