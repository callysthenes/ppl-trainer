"""Pack: Aerodynamics Visual Lab — a 2D retro simulator for PPL principles
of flight: the four forces, angle of attack & stall, and P-factor."""

from trainer import simulator


def _run(mode):
    def play():
        simulator.run_sim(mode)
    return play


PACK = {
    "key": "simlab",
    "title": "Aerodynamics Visual Lab",
    "icon": "🎮",
    "tagline": "2D retro simulator — four forces · AoA & stall · P-factor",
    "games": [
        {
            "type": "sim", "key": "sim-forces",
            "name": "The Four Forces", "desc": "pitch & power — watch lift, weight, thrust, drag balance",
            "run": _run(1),
        },
        {
            "type": "sim", "key": "sim-stall",
            "name": "Angle of Attack & Stall", "desc": "pull past 16° and watch the CL curve collapse",
            "run": _run(2),
        },
        {
            "type": "sim", "key": "sim-pfactor",
            "name": "P-Factor & Left-Turning Tendencies", "desc": "high nose, high power → the nose yaws left",
            "run": _run(3),
        },
    ],
}
