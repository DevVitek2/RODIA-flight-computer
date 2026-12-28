"""The Trinity rocket on its H233 motor: launch, climb and the opening of the parachute.

The rocket is a rigid body that moves and turns freely in 3D. The parachute is a second mass on an elastic cord.
World axes: z up. Rocket axes: x towards the nose. SI units.

Compare the flight with OpenRocket:  python -m sim.rocket
"""
import csv
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp
from scipy.signal import butter, sosfiltfilt

from .body import cross, matrix
from .signals import G

INPUTS = Path(__file__).resolve().parent.parent / "inputs"
# ------------------------------------------------- from Trinity's design document
LENGTH, DIAMETER = 1.000, 0.082
MASS_START, MASS_EMPTY = 2.915, 2.671
CG = 0.600                                     # from the nose tip
CD_SPEED, CD = [40, 80, 120], [0.394, 0.371, 0.360]
RAIL = 2.0
IMU_X = 0.311                                  # middle of the avionics bay, from the nose tip
CORD_X = 0.240                                 # floor of the parachute chamber, from the nose tip
CHUTE_KG, CHUTE_DIAMETER = 0.088, 1.6
CHUTE_DRAG_AREA = 1.41                         # gives the document's descent speed of 5.5 m/s
# ------------------------------------------------- worked out from the fin and nose shape (Barrowman)
AREA = np.pi * DIAMETER ** 2 / 4
NOSE_CN, NOSE_CP = 2.0, 0.083                  # lift slope per rad, where it acts
FIN_CN, FIN_CP = 7.2, 0.897
FIN_Y = 0.0725                                 # distance of the fins' lift from the axis
# ------------------------------------------------- estimates
I_ROLL, I_PITCH = 0.0045, 0.22                 # kg m2
CORD_LENGTH, CORD_K = 2.5, 4000.0              # m, N/m: cord and parachute lines together
FILL = 8.0                                     # the parachute fills over 8 diameters of travel
RHO0 = 1.19                                    # kg/m3 at the launch site
FINS = np.radians(0.5)                         # a usual building error; it makes the rocket roll
CALM, WINDY = 2.0, 8.0                         # m/s, wind at 10 m
SIDE = (0.30, 0.03)                            # weight off-centre: 0.3 kg of the electronics sits 3 cm beside the axis
# How the burning motor shakes the rocket: ASSUMED, not calculated. g rms on each axis at average thrust, 20 to 2000 Hz.
SHAKE = 3.0
# How the air shakes it: the pressure under the turbulent layer flickers by 0.6 % of the dynamic pressure, in about 500
# independent patches of 5 cm2. At 4800 Pa (90 m/s) that adds up to 0.3 N, or 0.012 g on each axis.
AIR_SHAKE = 0.006 * 5e-4 * np.sqrt(500)        # N per Pa
FS = 16000                                     # Hz, rate of the stored motion

with open(INPUTS / "h233_thrust.csv", encoding="utf-8") as _f:
    THRUST = np.array([[float(r["time_s"]), float(r["thrust_N"])]
                       for r in csv.DictReader(row for row in _f if not row.startswith("#"))])
BURN = THRUST[-1, 0]
_pushed = np.r_[0, np.cumsum(0.5 * (THRUST[1:, 1] + THRUST[:-1, 1]) * np.diff(THRUST[:, 0]))]
IMPULSE = float(_pushed[-1])
BURNT = _pushed / IMPULSE                      # share of the propellant used at the times of THRUST


def steady(speed):
    """The same wind at every height."""
    return lambda height: np.array([speed, 0.0, 0.0])


def gusty(speed, seed=1, top=1200):
    """Stronger wind higher up, with gusts about 100 m long."""
    rng = np.random.default_rng(seed)
    keep, g, out = np.exp(-1 / 100), rng.standard_normal(3), np.empty((top, 3))
    for i in range(top):
        out[i] = g
        g = keep * g + np.sqrt(1 - keep ** 2) * rng.standard_normal(3)
    mean = speed * (np.maximum(np.arange(top), 1) / 10) ** (1 / 7)
    out = out * mean[:, None] * np.array([0.15, 0.15, 0.08])
    out[:, 0] += mean

    def air(height):
        h = min(max(height, 0.0), top - 2.0)
        k = int(h)
        return out[k] * (1 - h + k) + out[k + 1] * (h - k)
    return air


def weights(side):
    """Where the centre of gravity is (y, from the axis) and the inertia, with a part of the weight beside the axis."""
    kg, off = side
    inertia = np.diag([I_ROLL, I_PITCH, I_PITCH])
    y = kg * off / MASS_START
    spread = lambda r: (r @ r) * np.eye(3) - np.outer(r, r)
    x = CG - IMU_X                                                     # the part sits in the avionics bay
    inertia = inertia + kg * (spread(np.array([x, off, 0.0])) - spread(np.array([x, 0.0, 0.0]))) - MASS_START * spread(np.array([0.0, y, 0.0]))
    return y, inertia


def air_forces(u, w, height, fin_angle):
    """Force and torque of the air on the rocket (rocket axes). u: speed through the air."""
    rho = RHO0 * np.exp(-max(height, 0) / 9000)
    speed = np.sqrt(u @ u) + 1e-9
    qa = 0.5 * rho * speed * AREA
    cd = np.interp(speed, CD_SPEED, CD)
    force = np.array([-qa * cd * u[0], 0.0, 0.0])
    torque = np.zeros(3)
    # Nose, fins and the side of the body: each feels its own sideways wind, which also damps turning.
    side = LENGTH * DIAMETER / AREA * 1.1
    for cn, x in ((NOSE_CN, NOSE_CP), (FIN_CN, FIN_CP)):
        arm = CG - x
        vy, vz = u[1] + w[2] * arm, u[2] - w[1] * arm
        k = qa * cn * abs(u[0]) / speed
        force[1] -= k * vy
        force[2] -= k * vz
        torque[1] += arm * k * vz
        torque[2] -= arm * k * vy
    for x in (0.1, 0.3, 0.5, 0.7, 0.9):
        arm = CG - x
        vy, vz = u[1] + w[2] * arm, u[2] - w[1] * arm
        k = 0.5 * rho * AREA * side / 5 * np.hypot(vy, vz)
        force[1] -= k * vy
        force[2] -= k * vz
        torque[1] += arm * k * vz
        torque[2] -= arm * k * vy
    # Four fins set at a small angle spin the rocket until they slip through the air cleanly.
    torque[0] += 2 * FIN_CN * qa * FIN_Y * (fin_angle * u[0] - w[0] * FIN_Y)
    return force, torque


class Flight:
    """One flight with its weather, its building errors and, if it is out, its parachute."""

    def __init__(self, air, fins=0.0, side=(0.0, 0.0), chute=False):
        self.air, self.fins, self.chute = air, fins, chute
        self.y, self.inertia = weights(side)
        self.inverse = np.linalg.inv(self.inertia)
        self.imu = np.array([CG - IMU_X, -self.y, 0.0])                # RODIA sits on the axis

    def rates(self, t, s, on_rail=False):
        """Rates of change of the state, plus what the IMU feels (without gravity)."""
        pos, vel, q, w = s[0:3], s[3:6], s[6:10], s[10:13]
        burnt = 1.0 if self.chute else np.interp(t, THRUST[:, 0], BURNT)
        mass = MASS_START - (MASS_START - MASS_EMPTY) * burnt
        thrust = 0.0 if self.chute else np.interp(t, THRUST[:, 0], THRUST[:, 1], right=0.0)
        r = matrix(q)
        force, torque = air_forces(r.T @ (vel - self.air(pos[2])), w, pos[2], self.fins)
        force[0] += thrust
        torque += cross(np.array([0.0, -self.y, 0.0]), force)          # motor and air push along the axis, not at the weight
        out = np.zeros(len(s))
        if self.chute:
            # parachute: position, speed, how far it is filled (0 to 1)
            cp, cv, fill = s[13:16], s[16:19], min(s[19], 1.0)
            at = np.array([CG - CORD_X, 0.0, 0.0])
            line = cp - (pos + r @ at)
            length = np.sqrt(line @ line) + 1e-9
            line = line / length
            stretch = length - CORD_LENGTH
            closing = line @ (cv - vel - r @ cross(w, at))
            pull = max(CORD_K * stretch + 6.0 * closing, 0.0) if stretch > 0 else 0.0
            f = r.T @ (pull * line)
            force += f
            torque += cross(at, f)
            rel = cv - self.air(cp[2])
            through = np.sqrt(rel @ rel) + 1e-9
            rate = through / (FILL * CHUTE_DIAMETER) if stretch > 0 or s[19] > 0 else 0.0
            area = CHUTE_DRAG_AREA * max(fill, 0.0) ** 2 + 0.01
            # Air caught in the canopy moves with it: 0.39 kg when it is full.
            caught = 0.39 * max(fill, 0.0) ** 3
            filling = 0.39 * 3 * max(fill, 0.0) ** 2 * rate if fill < 1 else 0.0
            drag = 0.5 * RHO0 * area * through * rel + filling * rel
            out[13:16] = cv
            out[16:19] = (-pull * line - drag) / (CHUTE_KG + caught)
            out[18] -= G * CHUTE_KG / (CHUTE_KG + caught)
            out[19] = rate if fill < 1 else 0.0
        acc = force / mass                                             # felt at the centre of gravity
        if on_rail:
            acc = np.array([max(acc[0], G * r[2, 0]), 0.0, 0.0])
            turn = np.zeros(3)
        else:
            turn = self.inverse @ (torque - cross(w, self.inertia @ w))
        a_world = r @ acc
        a_world[2] -= G
        out[0:3], out[3:6] = vel, a_world
        qw, qx, qy, qz = q
        out[6:10] = 0.5 * np.array([-qx * w[0] - qy * w[1] - qz * w[2], qw * w[0] + qy * w[2] - qz * w[1],
                                    qw * w[1] - qx * w[2] + qz * w[0], qw * w[2] + qx * w[1] - qy * w[0]])
        out[10:13] = turn
        return out, acc + cross(turn, self.imu) + cross(w, cross(w, self.imu))

    def solve(self, s, t0, t1, on_rail=False, events=None, rate=2000):
        """Fly from t0 to t1; returns times, states and what the IMU feels at the given rate."""
        sol = solve_ivp(lambda t, y: self.rates(t, y, on_rail)[0], (t0, t1), s, rtol=1e-8, atol=1e-8, max_step=0.004,
                        dense_output=True, events=events)
        n = int(np.floor((sol.t[-1] - t0) * rate)) + 1
        t = t0 + np.arange(n) / rate
        y = sol.sol(t).T
        return t, y, np.array([self.rates(ti, yi, on_rail)[1] for ti, yi in zip(t, y)]), sol

    def motion(self, t, y, felt, **info):
        """Put a flight on the fine time grid, seen from RODIA's place."""
        q = y[:, 6:10] / np.linalg.norm(y[:, 6:10], axis=1, keepdims=True)
        r = np.array([matrix(k) for k in q])
        pos = y[:, 0:3] + r @ self.imu
        vel = y[:, 3:6] + np.einsum("nij,nj->ni", r, np.cross(y[:, 10:13], self.imu))
        fine = np.arange(0, t[-1] - t[0], 1 / FS)
        put = lambda x: np.stack([np.interp(fine, t - t[0], c) for c in x.T], 1)
        q = put(q)
        ms = np.arange(0, t[-1] - t[0], 1e-3)                          # for the 3D view: the parachute and how full it is
        chute = np.stack([np.interp(ms, t - t[0], c) for c in y[:, [13, 14, 15, 19]].T], 1) if self.chute else np.zeros((len(ms), 0))
        return {"dt": 1 / FS, "frames": chute, "acc": put(felt), "gyr": put(y[:, 10:13]), "pos": put(pos), "vel": put(vel),
                "quat": q / np.linalg.norm(q, axis=1, keepdims=True), **info}


def shaken(m, seed=1):
    """Add the shaking by the burning motor (assumed) and by the air (calculated, tiny)."""
    n = len(m["acc"])
    t = np.arange(n) / FS
    noise = lambda k: sosfiltfilt(butter(4, (20, 2000), "bandpass", fs=FS, output="sos"),
                                  np.random.default_rng((seed, k)).standard_normal((n, 3)), axis=0)
    motor, air = noise(0), noise(1)
    push = np.interp(t, THRUST[:, 0], THRUST[:, 1], right=0) / (IMPULSE / BURN)
    q = 0.5 * RHO0 * (m["vel"] ** 2).sum(1)
    size = lambda x: x / x.std(0)
    return {**m, "acc": m["acc"] + G * SHAKE * push[:, None] * size(motor) + (AIR_SHAKE * q / MASS_EMPTY)[:, None] * size(air)}


def climb(wind=CALM, gusts=False, side=(0.0, 0.0), until=None, fins=FINS):
    """From ignition up to this time, or to the highest point."""
    f = Flight(gusty(wind) if gusts else steady(wind), fins, side)
    s = np.zeros(13)
    s[6:10] = np.sqrt(0.5) * np.array([1, 0, -1, 0])                   # nose up
    left = lambda t, y: y[2] - RAIL
    left.terminal = True
    top = lambda t, y: y[5] if t > 1 else 1.0
    top.terminal, top.direction = True, -1
    t1, y1, a1, sol = f.solve(s, 0.0, 3.0, True, left)
    rail_speed = float(np.linalg.norm(sol.y[3:6, -1]))
    # the free flight starts on the last point of the time grid on the rail
    t2, y2, a2, sol = f.solve(y1[-1], t1[-1], until or 20.0, False, top)
    m = f.motion(np.r_[t1[:-1], t2], np.r_[y1[:-1], y2], np.r_[a1[:-1], a2], rail_speed=rail_speed, highest=float(y2[-1, 2]), end=float(t2[-1]))
    return shaken(m)


def cut(m, start, seconds):
    """Only this part of a flight."""
    a, n = int(round(start * FS)), int(round(seconds * FS))
    out = {k: v[a:a + n] if k in ("acc", "gyr", "pos", "vel", "quat") else v for k, v in m.items()}
    return {**out, "frames": m["frames"][int(start * 1000):int((start + seconds) * 1000)]}


def parachute(speed, seconds=4.0, tilt=20.0):
    """Falling nose down (tilt degrees from it) at this speed when the parachute comes out."""
    f = Flight(steady(CALM), chute=True)
    s = np.zeros(20)
    s[2], s[3], s[5] = 300.0, CALM, -speed
    a = np.radians(90 - tilt)                                          # rotation about y
    s[6:10] = [np.cos(a / 2), 0, np.sin(a / 2), 0]
    at = s[0:3] + matrix(s[6:10]) @ np.array([CG - CORD_X, 0, 0])
    # The packed parachute has already slowed down and is almost at the end of its cord.
    s[13:16] = at + np.array([0, 0, 1.0]) * (CORD_LENGTH - 0.05 * speed)
    s[16:19] = [CALM, 0, -0.5 * speed]
    t, y, felt, _ = f.solve(s, 0.0, seconds + 0.01, rate=8000)
    m = cut(f.motion(t, y, felt), 0.0, seconds)
    return m


if __name__ == "__main__":
    m = climb()
    print(f"impulse {IMPULSE:.0f} N s (document: 294)")
    print(f"rail exit  {m['rail_speed']:6.1f} m/s     OpenRocket 15.2")
    print(f"top speed  {np.linalg.norm(m['vel'], axis=1).max():6.1f} m/s     OpenRocket 92")
    print(f"apogee     {m['highest']:6.0f} m at {m['end']:.1f} s     OpenRocket 408 m at 9.5 s")
