"""The RC car (WLtoys 144001 with metal parts): masses, strength of its front, springs, and the MuJoCo model.

Origin: middle between the axles, on the ground. x forward, y left, z up. SI units.
"""
import csv
from pathlib import Path

import numpy as np

from .signals import G

INPUTS = Path(__file__).resolve().parent.parent / "inputs"

# ---------------------------------------------------------------- size (photos, shop listing)
WHEEL_R = 0.036            # wheels are 72 mm in diameter
WHEEL_W = 0.014            # half of the tyre width
AXLE_X = 0.090             # half of the wheelbase
WHEEL_Y = 0.0885           # so the car is 205 mm wide
WHEEL_KG = 0.062           # tyre, rim, hub
NOSE_X = 0.108             # gearbox and shock tops are 18 mm behind the front of the tyres
IMU_Z = 0.100              # RODIA sits in the middle of the top plate
BUMPER_Z = 0.0228          # the bumper is screwed under the chassis plate and pushes about 7 mm above its own lower edge

# ---------------------------------------------------------------- printed mount
# From a calculation with the real STL files of both brackets, cut into 1 mm cubes: x, y, z
MOUNT_KG = 0.054
MOUNT_HZ = (507.0, 143.0, 192.0)
MOUNT_DAMPING = 0.05       # typical for bolted plastic parts

# ---------------------------------------------------------------- suspension
SPRING = 530.0             # N/m at each wheel (estimate); the car sits 7 mm deep in its springs, 14 mm more are left
SPRINGS = {"soft": 0.5, "normal": 1.0, "stiff": 2.0}
SHOCK = 0.35               # damping ratio of the oil-filled shocks; the oil is matched to the spring
STOP, ARM_FLEX = 0.014, 6.5e4  # m, N/m: when the travel is used up, the nylon arm bends on (3 E I / L3)

# Share of the force left while springing back: rubber with foam, nylon, bolted metal, soft TPU
BACK = {"rubber": 0.35, "nylon": 0.5, "metal": 0.35, "tpu": 0.4}


def crush_from_materials():
    """Strength of the car's front, worked out from sizes and materials. N and m."""
    mm = 1e-3
    # Tyre: rubber over a foam insert, 8 mm until the rim touches.
    tyre = {"c": 15 / mm ** 1.5, "rim": 8 * mm, "k_rim": 800 / mm}
    # Arm: nylon, a tapered plate with cut-outs, bent backwards by the wheel.
    e, strength = 2300.0, 65.0                       # MPa
    length, thick, base, tip, solid = 52, 5.5, 28, 12, 0.6   # mm, last one: share of solid material
    i_mean = solid * thick * (base ** 3 + tip ** 3) / 24
    k_arm = 1 / (length ** 3 / (3 * e * i_mean) + 1 / 200)   # 200 N/mm: hinge pin and play
    f_arm = 1.2 * strength * solid * thick * base ** 2 / 6 / length
    # Nose: the aluminium gearbox pushes into a 2.5 mm aluminium chassis plate held by the
    # printed middle plate. Both give way together at about 4 kN.
    plate = 60 * 2.5 ** 2 / 4 * 240 / 8              # plastic bending of the plate, 8 mm off-centre
    braces = 2 * 600.0                               # screws in the printed middle plate
    f_low = plate + braces
    # Shock towers: 3 mm aluminium plate, 45 mm tall, bending backwards.
    f_top = 40 * 3 ** 2 / 4 * 240 / 45
    return {
        "tyre": tyre,
        "arm": {"k": k_arm / mm, "fy": f_arm, "breaks": 40 * mm},
        # kh: the deeper the crush, the more parts take part in it
        "low": {"k": 3000 / mm, "fy": f_low, "kh": 50 / mm},
        "top": {"k": 300 / mm, "fy": f_top, "kh": 10 / mm},
        "belly": {"k": 300 / mm, "fy": 800.0, "kh": 5 / mm},     # edge of the chassis plate
        "roof": {"k": 100 / mm, "fy": 250.0, "kh": 2 / mm},      # printed top plate
    }


def contact_points():
    """Points of the body that can hit the obstacle: (position, which crush law, share of it)."""
    pts = []
    for end in (1, -1):
        for side in (1, -1):
            pts += [((end * NOSE_X, side * 0.018, 0.027), "low", 0.5),
                    ((end * NOSE_X, side * 0.035, 0.074), "top", 0.5),
                    ((end * 0.060, side * 0.042, 0.018), "belly", 1.0),
                    ((end * 0.098, side * 0.015, 0.1025), "roof", 1.0)]
    return pts


def parts():
    with open(INPUTS / "car_parts.csv", encoding="utf-8") as f:
        return list(csv.DictReader(row for row in f if not row.startswith("#")))


def body_mass(bumper_kg=0.0):
    """Mass, centre of gravity and inertia of the car without wheels and mount."""
    all_parts = parts()
    if bumper_kg:
        all_parts.append({"mass_g": 1000 * bumper_kg, "x": 126, "y": 0, "z": 24, "lx": 27, "ly": 111, "lz": 22})
    m = np.array([float(p["mass_g"]) for p in all_parts]) / 1000
    c = np.array([[float(p[a]) for a in "xyz"] for p in all_parts]) / 1000
    s = np.array([[float(p["l" + a]) for a in "xyz"] for p in all_parts]) / 1000
    cg = (m[:, None] * c).sum(0) / m.sum()
    inertia = np.zeros((3, 3))
    for mi, ci, si in zip(m, c - cg, s):
        inertia += mi * (np.diag((si ** 2).sum() - si ** 2) / 12
                         + (ci @ ci) * np.eye(3) - np.outer(ci, ci))
    return m.sum(), cg, inertia


def model_xml(dt, spring=1.0, bumper_kg=0.0, on_ground=True):
    """MuJoCo model: body on four sprung wheels, RODIA on its flexible mount.

    spring: how many times stiffer than normal. The springs are always set so that the car stands at the same height.
    on_ground: MuJoCo handles everything that touches the flat ground. Without it, sim/road.py does.
    What hits a wall is not in this model: sim/crash.py adds the crush forces.
    """
    m, cg, inertia = body_mass(bumper_kg)
    ks = SPRING * spring
    sag = (m + MOUNT_KG) * G / 4 / ks
    cs = 2 * SHOCK * np.sqrt(ks * (m + MOUNT_KG) / 4)
    wm = [MOUNT_KG * (2 * np.pi * f) ** 2 for f in MOUNT_HZ]
    wc = [2 * MOUNT_DAMPING * np.sqrt(k * MOUNT_KG) for k in wm]
    wheels, pairs = "", ""
    iw = WHEEL_KG * WHEEL_R ** 2
    for name, sx, sy in (("fl", 1, 1), ("fr", 1, -1), ("rl", -1, 1), ("rr", -1, -1)):
        wheels += f"""
      <body name="wheel_{name}" pos="{sx * AXLE_X} {sy * WHEEL_Y} {WHEEL_R}">
        <inertial pos="0 0 0" mass="{WHEEL_KG}" diaginertia="{0.5 * iw} {0.8 * iw} {0.5 * iw}"/>
        <joint name="arm_{name}" type="slide" axis="1 0 0" range="-0.045 0.045" damping="6"/>
        <joint name="spring_{name}" type="slide" axis="0 0 1" range="-0.010 0.035"
               stiffness="{ks}" springref="{-sag}" damping="{cs}"/>
        <joint name="spin_{name}" type="hinge" axis="0 1 0" armature="4e-5" damping="2e-5"/>
        <geom name="tyre_{name}" type="cylinder" size="{WHEEL_R} {WHEEL_W}" zaxis="0 1 0"/>
      </body>"""
        pairs += f"""
    <pair geom1="ground" geom2="tyre_{name}" friction="0.9 0.9 0.003 0.0002 0.0002"
          solref="0.005 0.7" condim="6"/>"""
    body_geoms = {
        "belly_f": ("0.050 0.040 0.012", "0.050 0 0.030"),
        "belly_r": ("0.050 0.040 0.012", "-0.050 0 0.030"),
        "gear_f": ("0.017 0.018 0.018", "0.091 0 0.038"),
        "gear_r": ("0.017 0.018 0.018", "-0.091 0 0.038"),
        "tower_f": ("0.005 0.045 0.018", "0.103 0 0.064"),
        "tower_r": ("0.005 0.045 0.018", "-0.103 0 0.064"),
        "top_f": ("0.012 0.015 0.004", "0.086 0 0.0985"),
        "top_r": ("0.012 0.015 0.004", "-0.086 0 0.0985"),
        "core": ("0.060 0.048 0.016", "-0.005 0 0.052"),
    }
    geoms = "".join(f'\n      <geom name="{n}" type="box" size="{s}" pos="{p}"/>'
                    for n, (s, p) in body_geoms.items())
    for n in body_geoms:
        pairs += f"""
    <pair geom1="ground" geom2="{n}" friction="0.4 0.4 0.002 0.0001 0.0001"
          solref="0.003 0.6" condim="4"/>"""
    pairs = pairs if on_ground else ""
    ixx, iyy, izz = inertia[0, 0], inertia[1, 1], inertia[2, 2]
    ixy, ixz, iyz = inertia[0, 1], inertia[0, 2], inertia[1, 2]
    return f"""
<mujoco model="rc_car">
  <option timestep="{dt}" gravity="0 0 {-G}" integrator="implicitfast" cone="elliptic"/>
  <size memory="4M"/>
  <default>
    <geom contype="0" conaffinity="0"/>
    <joint solreflimit="0.0015 0.7" solimplimit="0.95 0.99 0.0005"/>
  </default>
  <worldbody>
    <geom name="ground" type="plane" size="60 60 0.1"/>
    <body name="car" pos="0 0 0">
      <freejoint name="car"/>
      <inertial pos="{cg[0]} {cg[1]} {cg[2]}" mass="{m}"
                fullinertia="{ixx} {iyy} {izz} {ixy} {ixz} {iyz}"/>{geoms}
      <body name="mount" pos="0 0 {IMU_Z}">
        <inertial pos="0 0 0" mass="{MOUNT_KG}" diaginertia="0.0001 0.00018 0.00018"/>
        <joint name="mount_x" type="slide" axis="1 0 0" stiffness="{wm[0]}" damping="{wc[0]}"/>
        <joint name="mount_y" type="slide" axis="0 1 0" stiffness="{wm[1]}" damping="{wc[1]}"/>
        <joint name="mount_z" type="slide" axis="0 0 1" stiffness="{wm[2]}" damping="{wc[2]}"/>
        <geom name="plate" type="box" size="0.070 0.015 0.0025"/>
        <site name="imu" pos="0 0 0"/>
      </body>{wheels}
    </body>
  </worldbody>
  <contact>{pairs}
  </contact>
  <sensor>
    <accelerometer site="imu"/>
    <gyro site="imu"/>
    <framelinvel objtype="site" objname="imu"/>
  </sensor>
</mujoco>"""
