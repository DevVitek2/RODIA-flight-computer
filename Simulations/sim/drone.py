"""A 5-inch FPV drone, flying straight and through a turn, with healthy propellers and with a damaged one.

A typical freestyle quad: 0.70 kg with battery, 225 mm between opposite motors. The team's test drone (Rocky 5 frame,
2306 motors, 51433 propellers) fits it: its listed parts add up to about 0.64 kg. Four motors push along the drone's z
axis; a rate controller like the one in Betaflight or ArduPilot follows the pilot. Body axes: x forward, y left, z up.
"""
import numpy as np

from . import body
from .signals import G

# ------------------------------------------------- typical 5-inch freestyle drone (estimates)
M = 0.0795                                     # motors sit at (+-M, +-M)
PARTS = [(0.040, (sx * M, sy * M, 0.008), (0.028, 0.028, 0.030)) for sx in (1, -1) for sy in (1, -1)]
PARTS += [(0.014, (sx * M / 2, sy * M / 2, 0.0), (0.08, 0.02, 0.005)) for sx in (1, -1) for sy in (1, -1)]
PARTS += [(0.210, (0.0, 0.0, 0.052), (0.078, 0.038, 0.045)),       # 6S 1300 mAh battery on top
          (0.274, (0.0, 0.0, 0.013), (0.160, 0.045, 0.030))]       # plates, camera, electronics
TOP_THRUST = 14.0                              # N per motor at full throttle, standing still
OUT_SPEED = 45.0                               # m/s along the axis at which the propeller stops pushing
TORQUE = 0.013                                 # N m of twist per N of thrust
LAG = 0.025                                    # s, motors follow with this delay
DRAG = np.array([0.018, 0.018, 0.030])         # m2, drag area along x, y, z
TURN_DRAG = np.array([2e-5, 2e-5, 3e-5])       # N m s2
RHO = 1.2
SPIN = np.array([-1.0, 1.0, 1.0, -1.0])        # turning direction of the twist: fl, fr, rl, rr
PLACE = np.array([[M, M], [M, -M], [-M, M], [-M, -M]])
# ------------------------------------------------- how the propellers shake the drone
TOP_TURNS = 494.0                              # turns per second at full thrust: 14 N = 0.17 rho n2 D4 for a 5.1-inch propeller
TIP = 0.065                                    # m, propeller radius
BALANCE = 5e-7                                 # kg m, a healthy motor with propeller: 5 g turning 0.1 mm off its axis (estimate)
DAMAGE = 5.5e-6                                # kg m: 0.1 g broken off the tip of one blade
RIPPLE = (0.03, 0.3)                           # share of the thrust that beats as a blade passes: standing, and per v / tip speed
MOUNT = (0.030, 150.0, 0.15)                   # electronics on rubber rings: mass kg, frequency Hz, damping ratio
# ------------------------------------------------- the flights
SPEED = 15.0                                   # m/s
BANK = 60.0                                    # deg, how far it leans into the turn: 2 g, radius 13 m
STARTS, ROLLS_IN = 0.5, 0.35                   # s: straight ahead first, then it takes this long to lean over
SETTLE = 1.5                                   # s before the recording, until the flight is steady


def mass_data():
    m = np.array([p[0] for p in PARTS])
    c, s = np.array([p[1] for p in PARTS]), np.array([p[2] for p in PARTS])
    cg = (m[:, None] * c).sum(0) / m.sum()
    inertia = np.zeros((3, 3))
    for mi, ci, si in zip(m, c - cg, s):
        inertia += mi * (np.diag((si ** 2).sum() - si ** 2) / 12 + (ci @ ci) * np.eye(3) - np.outer(ci, ci))
    return m.sum(), cg, inertia


MASS, CG, INERTIA = mass_data()
IMU = np.array([0.0, 0.0, 0.018]) - CG
ARMS = np.c_[PLACE, np.full(4, 0.027)] - CG    # the propellers


class Pilot:
    """Wanted turning rates and throttle, rate controller, mixer, motor lag, and the shaking propellers."""

    def __init__(self, sticks, dt, unbalance, throttle=0.15):
        """unbalance: kg m of each motor."""
        self.sticks, self.dt = sticks, dt
        self.motor = np.full(4, throttle)      # share of full thrust, really turning now
        self.sum = np.zeros(3)
        self.unbalance = np.broadcast_to(np.asarray(unbalance, float), 4)
        self.angle = np.array([0.3, 1.9, 3.7, 5.2])                    # of the propellers, any start will do

    def __call__(self, t, pos, vel, r, w):
        want, throttle = self.sticks(t, pos, vel, r)
        error = want - w
        self.sum = np.clip(self.sum + error * self.dt, -0.3, 0.3)
        turn = np.array([90.0, 80.0, 40.0]) * error + np.array([200.0, 200.0, 80.0]) * self.sum
        need = INERTIA @ np.clip(turn, -900, 900)                      # rad/s2
        mix = (need[0] * np.sign(PLACE[:, 1]) - need[1] * np.sign(PLACE[:, 0])) / (4 * M * TOP_THRUST)
        twist = 4 * TORQUE * TOP_THRUST
        mix = mix + need[2] * SPIN / twist * min(1.0, 0.25 / (abs(need[2]) / twist + 1e-9))
        order = throttle + mix
        order = order - max(order.max() - 1, 0) + max(-(order.min() - 0.04), 0)   # keep steering at the limits
        self.motor = self.motor + (np.clip(order, 0.04, 1.0) - self.motor) * self.dt / LAG
        u = r.T @ vel
        thrust = TOP_THRUST * self.motor * np.clip(1 - u[2] / OUT_SPEED, 0.0, 1.3)
        f = -0.5 * RHO * DRAG * np.abs(u) * u
        f[2] += thrust.sum()
        torque = np.array([thrust @ (PLACE[:, 1] - CG[1]), -thrust @ (PLACE[:, 0] - CG[0]), TORQUE * thrust @ SPIN]) - TURN_DRAG * np.abs(w) * w
        torque += np.array([-f[1], f[0], 0.0]) * 0.03                  # the air pushes above the centre of gravity, on battery and propellers
        shake = self.shaking(thrust, np.hypot(u[0], u[1]))
        return f + shake.sum(0), torque + body.rows_cross(ARMS, shake).sum(0)

    def shaking(self, thrust, sideways):
        """Forces at the four motors: the unbalanced mass turning, and the thrust beating three times per turn."""
        turn = 2 * np.pi * TOP_TURNS * np.sqrt(np.maximum(self.motor, 0))
        self.angle = self.angle + turn * self.dt
        a, pull = -SPIN * self.angle, self.unbalance * turn ** 2
        beat = RIPPLE[0] + RIPPLE[1] * sideways / np.maximum(turn * TIP, 5.0)
        return np.stack([pull * np.cos(a), pull * np.sin(a), thrust * np.minimum(beat, 0.3) * np.cos(3 * a)], 1)


def course(turning):
    """Direction of the flight (rad), how fast it changes (rad/s) and the pull to the inside (m/s2) at time t.

    Straight ahead, then a level turn to the left at constant speed.
    """
    pull = G * np.tan(np.radians(BANK)) if turning else 0.0

    def at(t):
        x = np.clip((t - STARTS) / ROLLS_IN, 0, 1)
        share = x * x * (3 - 2 * x)
        done = max(t - STARTS - ROLLS_IN, 0.0) + ROLLS_IN * (x ** 3 - 0.5 * x ** 4)
        return pull / SPEED * done, pull / SPEED * share, pull * share
    return at


def fly(turning=False, damaged=False, seconds=4.0, dt=5e-5):
    """15 m/s, 10 m above the ground."""
    unbalance = np.full(4, BALANCE)
    if damaged:
        unbalance[0] += DAMAGE                                         # front left
    path = course(turning)

    def sticks(t, pos, vel, r):
        """The pilot leans the drone so that its thrust gives the wanted path, and looks where he flies."""
        way, rate, pull = path(t - SETTLE)
        ahead, left = np.array([np.cos(way), np.sin(way), 0.0]), np.array([-np.sin(way), np.cos(way), 0.0])
        u = r.T @ vel
        drag = r @ (0.5 * RHO * DRAG * np.abs(u) * u) / MASS
        want = pull * left + 4.0 * (SPEED * ahead - vel) + drag + np.array([0.0, 0.0, G + 2.0 * (10 - pos[2])])
        up = want / np.sqrt(want @ want)
        side = body.cross(up, ahead)
        side /= np.sqrt(side @ side)
        aim = np.stack([body.cross(side, up), side, up], 1)            # where the drone should point
        e = 0.5 * (r.T @ aim - aim.T @ r)
        rates = 8.0 * np.array([e[2, 1], e[0, 2], e[1, 0]]) + r.T @ np.array([0.0, 0.0, rate])
        inflow = np.clip(1 - u[2] / OUT_SPEED, 0.3, 1.3)
        return rates, np.clip(MASS * (want @ r[:, 2]) / (4 * TOP_THRUST * inflow), 0.04, 1.0)
    lean = np.arctan2(0.5 * RHO * DRAG[0] * SPEED ** 2, MASS * G) / 2
    p = Pilot(sticks, dt, unbalance)
    start = [(-SETTLE * SPEED, 0, 10.0), (SPEED, 0, 0), (np.cos(lean), 0, np.sin(lean), 0), (0, 0, 0)]
    m = body.fly(start, seconds + SETTLE, dt, MASS, INERTIA, p, IMU, MOUNT, extra=lambda: p.motor)
    k = int(round(SETTLE / dt))
    out = {n: (v[k:] if n in ("acc", "gyr", "pos", "vel", "quat") else v) for n, v in m.items()}
    return {**out, "frames": m["frames"][int(SETTLE * 1000):, 7:]}      # how fast each motor turns
