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

GRID_W, GRID_H = 100, 26
PLANE_X, PLANE_Y = 50, 11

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
    state["gamma_deg"] = max(-45.0, min(45.0, state["gamma_deg"]))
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


def draw_vector(c, x0, y0, dx, dy, ch, color, label="", label_color="", label_y_max=None):
    """Draw an arrow from (x0,y0) in the direction (dx,dy); length = magnitude."""
    length = math.hypot(dx, dy)
    if length < 1.5:
        return
    xe, ye = x0 + dx, y0 + dy
    if abs(dx) >= abs(dy):
        chs, head = "═", "▶" if dx > 0 else "◀"
    elif dy < 0:
        chs, head = "║", "▲"
    else:
        chs, head = "║", "▼"
    c.line(x0, y0, xe, ye, chs, color)
    c.put(round(xe), round(ye), head, S.bold + color)
    if label:
        ly = max(0, min(c.h - 1 if label_y_max is None else label_y_max, round(ye)))
        lx = max(0, min(c.w - len(label) - 1, round(xe) + (2 if dx >= 0 else -len(label) - 2)))
        c.text(lx, ly, label, S.bold + (label_color or color))

# ---------------------------------------------------------------- art

PLANE_FRAMES = {
    "level": [
        "            ______                ",
        "   ________|      |________       ",
        "  (____________________|=≡≈≈≈     ",
        "      ▛▛               ▜▜        ",
    ],
    "up": [
        "         \\                        ",
        "          \\   ______              ",
        "   ________\\|      |________      ",
        "  (____________________|=≡≈≈≈     ",
        "      ▛▛               ▜▜        ",
    ],
    "steep": [
        "           \\                      ",
        "            \\    ______           ",
        "    _________\\|      |______      ",
        "   (__________________|=≡≈≈≈      ",
        "      ▛▛               ▜▜        ",
    ],
    "down": [
        "             ______               ",
        "   ________|      |________       ",
        "  (____________________|=≡≈≈≈╲    ",
        "      ▛▛          ╲______▜▜      ",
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


def draw_plane(c, state):
    frame = PLANE_FRAMES[plane_frame(state)]
    x0 = PLANE_X - 18
    y0 = PLANE_Y - 2
    for dy, row in enumerate(frame):
        c.text(x0, y0 + dy, row, S.bold + S.cyan)

# ---------------------------------------------------------------- scenes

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


def draw_vectors(c, st):
    """Lift, weight, thrust, drag and the net force as arrows."""
    lift, drag, thrust = st["lift"], st["drag"], st["thrust"]
    v_scale = 9.0 / W         # weight maps to 9 rows: vertical arrows fit
    h_scale = 9.0 / 500.0     # thrust/drag map to ~9 cells at cruise
    g = math.radians(st["gamma_deg"])
    cx, cy = PLANE_X + 6, PLANE_Y
    # net force first, so the four labelled vectors draw over it
    along = thrust - drag - W * math.sin(g)
    perp = lift - W * math.cos(g)
    nx = along * math.cos(g) - perp * math.sin(g)
    ny = along * math.sin(g) + perp * math.cos(g)
    if math.hypot(nx, ny) > 40:
        draw_vector(c, cx + 4, cy + 4, nx * h_scale * 0.6, ny * h_scale * 0.6, "░", S.blue,
                    "NET FORCE", S.blue, label_y_max=GRID_H - 7)
    lx, ly = -math.sin(g) * lift * v_scale, -math.cos(g) * lift * v_scale
    draw_vector(c, cx - 9, cy, lx, ly, "║", S.green, f"LIFT {lift:,.0f}", S.green)
    draw_vector(c, cx - 9, cy, 0, W * v_scale, "║", S.red, f"WEIGHT {W:,.0f}", S.red)
    tx = math.cos(g) * thrust * h_scale
    ty = -math.sin(g) * thrust * h_scale
    draw_vector(c, cx + 15, cy + 1, tx, ty, "═", S.yellow, f"THRUST {thrust:,.0f}", S.yellow)
    draw_vector(c, cx + 15, cy + 1, -tx, -ty, "═", S.magenta, f"DRAG {drag:,.0f}", S.magenta)


def hud(c, st, title, controls, teaching, extra=""):
    status, color = flight_status(st)
    c.text(1, 0, title, S.bold + S.cyan)
    line = (f" SPEED {st['v'] * KT:3.0f} kt   ALT {st['alt']:,.0f} ft   VSI {st['vs_fpm']:+5.0f} fpm   "
            f"AOA {st['alpha']:4.1f}°   PWR {st['power'] * 100:3.0f}%")
    c.text(1, GRID_H - 5, line, S.bold)
    if extra:
        c.text(1, GRID_H - 4, extra, S.dim)
    c.text(1, GRID_H - 3, f" {status}", color)
    c.text(1, GRID_H - 2, controls, S.dim)
    c.text(1, GRID_H - 1, teaching, S.dim)


def scene_four_forces(c, st):
    draw_plane(c, st)
    draw_vectors(c, st)
    hud(c, st, "MODE 1 · THE FOUR FORCES",
        " ←/→ pitch (AoA)   ↑/↓ power   SPACE reset   1/2/3 scenes   Q quit",
        "Lift = ½ρ·v²·S·CL(AoA) — more speed or more AoA means more lift. "
        "Climbs need excess thrust; in a descent drag beats thrust.")


def scene_aoa_stall(c, st):
    x0, y0 = 14, 8
    c.text(x0 - 2, y0 - 4, "relative wind  ─────────────────────────────▶", S.dim)
    c.text(x0 - 2, y0 - 3, "chord line", S.dim)
    curve = ["        ____                    ", "   ____/    \\____               ",
             "__/              \\______________", "                      \\___       "]
    tilt = max(-2, min(2, round(-st["alpha"] / 6)))
    for dy, row in enumerate(curve):
        c.text(x0 + tilt, y0 + dy, row, S.bold + S.cyan)
    c.line(x0 - 4, y0 + 1, x0 + 34, y0 + 1 + tilt, "·", S.dim)
    if st["stall"]:
        c.text(x0 + 2, y0 + 5, "≈≈≈≈≈ airflow separated — lift collapsed ≈≈≈≈≈", S.bold + S.red)
    elif st["buffet"]:
        c.text(x0 + 2, y0 + 5, "≈≈ burbling — stall warning ≈≈", S.yellow)

    # CL vs AoA mini-plot
    px, py, pw, ph = 58, 4, 34, 13
    c.text(px, py - 1, "COEFFICIENT OF LIFT vs ANGLE OF ATTACK", S.bold)
    c.text(px + pw - 14, py - 1 + 0, f"critical AoA ≈ {CL_MAX_AOA:.0f}°", S.red)
    amin, amax, clmax = -4, 20, 2.0
    for gy in range(ph + 1):
        c.put(px, py + gy, "│", S.dim)
    c.put(px, py + ph, "└", S.dim)
    for gx in range(1, pw + 1):
        c.put(px + gx, py + ph, "─", S.dim)
    for aa in range(amin, amax + 1):
        cx_ = px + 1 + round((aa - amin) / (amax - amin) * (pw - 1))
        cy_ = py + ph - 1 - round(lift_coeff(aa) / clmax * (ph - 1))
        c.put(cx_, cy_, "·", S.cyan)
    for aa in (0, 8, 16):
        cx_ = px + 1 + round((aa - amin) / (amax - amin) * (pw - 1))
        c.text(cx_ - 1, py + ph + 1, str(aa), S.dim)
    ax = px + 1 + round((st["alpha"] - amin) / (amax - amin) * (pw - 1))
    ay = py + ph - 1 - round(min(st["cl"], clmax) / clmax * (ph - 1))
    c.put(ax, ay, "●", S.bold + S.yellow)
    c.text(min(ax + 1, px + pw - 9), max(py, ay - 1), f"CL {st['cl']:.2f}", S.bold + S.yellow)

    draw_plane(c, st)
    hud(c, st, "MODE 2 · ANGLE OF ATTACK & THE STALL",
        " ↑/↓ angle of attack   SPACE reset   1/2/3 scenes   Q quit",
        "CL grows with AoA up to ~16°, then the airflow separates and lift collapses — "
        "a stall is an AoA problem, not a speed problem.",
        extra=f" LIFT {st['lift']:,.0f} lb   DRAG {st['drag']:,.0f} lb")


def scene_p_factor(c, st):
    # side view of the propeller disc: the descending blade bites more air
    px, py = PLANE_X + 28, PLANE_Y + 3
    c.text(px - 4, py - 6, "PROPELLER DISC, SEEN FROM THE SIDE (flight path →)", S.bold)
    c.text(px, py - 3, "        ╭───────────╮        ", S.cyan)
    for i in range(4):
        c.put(px + 12, py - 2 + i, "│", S.cyan)
    c.text(px, py + 2, "        ╰───────────╯        ", S.cyan)
    pfac = min(1.0, (st["alpha"] / 16.0) * st["power"])
    dl = 3 + round(pfac * 7)
    draw_vector(c, px + 16, py - 2, 0, dl, "║", S.yellow, "down-going blade: MORE thrust", S.yellow)
    draw_vector(c, px + 5, py - 2, 0, -3, "║", S.dim, "up-going blade", S.dim)
    c.text(px - 2, py + 4, f"asymmetric thrust: {pfac * 100:3.0f}%", S.bold + S.yellow)

    # top view inset with yaw arrow
    tx, ty = 6, 4
    c.text(tx, ty - 1, "SEEN FROM ABOVE", S.bold)
    c.text(tx, ty, "        ___        ", S.bold + S.cyan)
    c.text(tx, ty + 1, "  _____/o≈≈        ", S.bold + S.cyan)
    c.text(tx, ty + 2, " |__________       ", S.bold + S.cyan)
    yaw_len = 2 + round(pfac * 8)
    draw_vector(c, tx + 12, ty + 1, -yaw_len, -2, "═", S.red, "nose yaws LEFT", S.red)
    c.text(tx, ty + 4, "other left-turners:", S.dim)
    c.text(tx, ty + 5, " torque → rolls right ●●●○○", S.dim)
    c.text(tx, ty + 6, " slipstream → spirals up to the tail ●●○○○", S.dim)

    draw_plane(c, st)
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
