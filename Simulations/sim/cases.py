"""The 25 simulations: what RODIA should be able to measure on the rocket, the drone and the RC car.

    python -m sim.cases        simulate all of them once and write results/results.csv (about two minutes on 4 cores)

Each one shows 4 seconds.
"""
import csv
import hashlib
from dataclasses import dataclass
from multiprocessing import Pool
from pathlib import Path
from typing import Callable

import numpy as np

from . import car, crash, drone, road, rocket, signals

HERE = Path(__file__).resolve().parent
CACHE, RESULTS = HERE.parent / "cache", HERE.parent / "results"
KEY = hashlib.sha1(b"".join(p.read_bytes() for p in [*sorted(HERE.glob("*.py")), *sorted((HERE.parent / "inputs").iterdir())])).hexdigest()[:8]
SECONDS = 4.0


@dataclass(frozen=True)
class Case:
    key: str
    vehicle: str
    group: str
    title: str
    make: Callable


def _climb(**how):
    return rocket.cut(rocket.climb(until=SECONDS + 0.01, **how), 0.0, SECONDS)


ALL = [
    Case("launch_calm", "rocket", "launch", "Launch, calm", lambda: _climb()),
    Case("launch_wind", "rocket", "launch", "Launch, windy", lambda: _climb(wind=rocket.WINDY, gusts=True)),
    Case("launch_side", "rocket", "launch", "Launch, weight off-centre", lambda: _climb(side=rocket.SIDE)),
    Case("climb", "rocket", "climb", "Climb after the motor has burnt out", lambda: rocket.cut(rocket.climb(until=4 + SECONDS + 0.01), 4.0, SECONDS)),
    Case("chute_ontime", "rocket", "parachute", "Parachute on time, 5 m/s", lambda: rocket.parachute(5.0)),
    Case("chute_late", "rocket", "parachute", "Parachute 1.5 s late, 15 m/s", lambda: rocket.parachute(15.0)),
    Case("fly_healthy", "drone", "straight", "Straight, healthy propellers", lambda: drone.fly()),
    Case("fly_damaged", "drone", "straight", "Straight, damaged propeller", lambda: drone.fly(damaged=True)),
    Case("turn_healthy", "drone", "turn", "Turn, healthy propellers", lambda: drone.fly(turning=True)),
    Case("turn_damaged", "drone", "turn", "Turn, damaged propeller", lambda: drone.fly(turning=True, damaged=True)),
    *[Case(f"{g}_{s}", "car", g, f"{g.capitalize()}, {s} springs", lambda g=g, s=s: road.drive(g, s)) for g in road.SURFACES for s in car.SPRINGS],
    *[Case(f"wall_{b.lower()}_{v}", "car", "wall", f"{b} bumper, {v} m/s", lambda b=b, v=v: crash.simulate(v, b)) for v in (5, 10, 20) for b in ("PLA", "TPU")],
]
BY_KEY = {c.key: c for c in ALL}


def load(c):
    """The true motion of one case, from cache/ if it is there."""
    name = CACHE / f"{KEY}_{c.key}.npz"
    if not name.exists():
        CACHE.mkdir(exist_ok=True)
        np.savez(name, **{k: np.asarray(v, np.float32) if k in ("acc", "gyr", "pos", "vel", "push") else np.asarray(v) for k, v in c.make().items()})
    with np.load(name) as saved:
        return dict(saved)


def numbers(key):
    """What the report says about one case."""
    c = BY_KEY[key]
    m = load(c)
    fs = 1 / float(m["dt"])
    one, turn, fast = signals.felt(m), signals.turning(m), signals.shaking(m)
    burning = slice(0, int(rocket.BURN * fs)) if c.group == "launch" else slice(None)
    _, strongest, high = signals.bands(fast[burning], fs)
    size = lambda x: np.linalg.norm(x, axis=1)
    return {"key": key, "vehicle": c.vehicle, "case": c.title, "seconds": round(len(one) / fs, 2),
            "strongest_g": round(float(size(one).max()), 2), "on_one_axis_g": round(float(np.abs(one).max()), 2),
            "fastest_rev_s": round(float(size(turn).max()), 3), "about_one_axis_deg_s": round(float(np.abs(turn).max()) * 360),
            "vibration_g_rms": round(float(np.sqrt((fast[burning] ** 2).sum(1).mean())), 3),
            "strongest_vibration_g_rms": round(float(signals.strength(fast, fs).max()), 2),
            "main_hz": round(strongest), "90_percent_below_hz": round(high), "top_speed_ms": round(float(size(m["vel"]).max()), 1)}


def main():
    with Pool(4) as pool:                                              # the long ones first
        rows = pool.map(numbers, [c.key for c in sorted(ALL, key=lambda c: c.vehicle != "car")], chunksize=1)
    rows.sort(key=lambda r: [c.key for c in ALL].index(r["key"]))
    RESULTS.mkdir(exist_ok=True)
    with open(RESULTS / "results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(" | ".join(str(x) for x in r.values()))


if __name__ == "__main__":
    main()
