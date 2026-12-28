"""The RC car drives into a solid wall with its bumper v2, printed in hard PLA or, as designed, in soft TPU.

MuJoCo moves the car (body, four sprung wheels, RODIA on its flexible mount). This file adds the forces of the wall:
first the bumper is squashed (sim/bumper.py), then the tyres touch, the arms bend back and the nose gives way. Most of
the deformation is permanent, so most of the energy is lost, as in a real crash.
"""
import math

import mujoco
import numpy as np

from . import bumper, car
from .materials import Bumper, Crush, Hinge, springback

DT = 2e-5                                      # s, simulation step
T_HIT = 0.5                                    # s, the bumper touches the wall here
MU_TYRE, MU_NOSE = 0.6, 0.3                    # friction against the wall
FRONT = car.NOSE_X + bumper.FREE / 1000        # m, the bumper's front edge: 18 mm ahead of the tyres


def simulate(speed, material, seconds=4.0, dt=DT):
    """Drive into the wall and return the true motion at RODIA."""
    m = mujoco.MjModel.from_xml_string(car.model_xml(dt, bumper_kg=bumper.kilograms(material)))
    d = mujoco.MjData(m)
    joint = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, n)
    body = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, n)
    names = ["fl", "fr", "rl", "rr"]
    arm_q, arm_v = ([a[joint("arm_" + n)] for n in names] for a in (m.jnt_qposadr, m.jnt_dofadr))
    spr_q, spr_v = ([a[joint("spring_" + n)] for n in names] for a in (m.jnt_qposadr, m.jnt_dofadr))
    spin_v = [m.jnt_dofadr[joint("spin_" + n)] for n in names]
    car_id, site, wheel_id = body("car"), m.site("imu").id, [body("wheel_" + n) for n in names]
    q0, v0 = m.jnt_qposadr[joint("car")], m.jnt_dofadr[joint("car")]
    wall = FRONT + speed * T_HIT

    law, tyre = car.crush_from_materials(), car.crush_from_materials()["tyre"]
    arms = [Hinge(law["arm"]["k"], law["arm"]["fy"], car.BACK["nylon"]) for _ in names]
    points, noses = [], []
    for local, name, share in car.contact_points():
        part = Crush(share * law[name]["k"], share * law[name]["fy"], share * law[name]["kh"], car.BACK["metal"])
        if name == "low" and local[0] > 0:                             # the bumper sits in front of the nose
            part = Bumper(material, speed, part, car.BACK["tpu"])
            local = (FRONT, math.copysign(0.025, local[1]), car.BUMPER_Z)
            noses.append(part)
        points.append((np.array(local), part))

    m.opt.timestep = 1e-4                                              # let the car settle on its springs
    for _ in range(6000):
        for i in range(4):
            d.qfrc_applied[arm_v[i]] = arms[i].force(float(d.qpos[arm_q[i]]), 0.0)
        mujoco.mj_step(m, d)
    m.opt.timestep = dt
    d.qvel[:] = 0
    d.qpos[q0:q0 + 2] = 0
    d.qvel[v0] = speed
    for a in spin_v:
        d.qvel[a] = speed / car.WHEEL_R
    d.time = 0.0

    n, every = int(round(seconds / dt)), int(round(1e-3 / dt))
    acc, gyr, pos, vel, quat, push = np.empty((n, 3)), np.empty((n, 3)), np.empty((n, 3)), np.empty((n, 3)), np.empty((n, 4)), np.zeros(n)
    frames, momentum, broken, zero3, r = [], [], [False] * 4, np.zeros((3, 1)), car.WHEEL_R
    for step in range(n):
        mujoco.mj_step1(m, d)
        q = d.qfrc_applied
        q[:] = 0
        for i in range(4):
            q[arm_v[i]] = arms[i].force(float(d.qpos[arm_q[i]]), float(d.qvel[arm_v[i]]))
            over = float(d.qpos[spr_q[i]]) - car.STOP
            if over > 0:                                               # the springs are at their end
                q[spr_v[i]] = -car.ARM_FLEX * over * springback(-float(d.qvel[spr_v[i]]), car.BACK["nylon"])
        origin = d.xpos[car_id]
        if wall - float(origin[0]) < 0.3:                              # near the wall
            rot, v_car = d.xmat[car_id].reshape(3, 3), d.qvel[v0:v0 + 3]
            omega = rot @ d.qvel[v0 + 3:v0 + 6]
            for i in range(4):
                if not broken[i] and arms[i].set < -law["arm"]["breaks"]:
                    broken[i] = True                                   # the arm has snapped, the wheel is gone
                c = d.xpos[wheel_id[i]]
                depth = min(float(c[0]) + r - wall, r)
                if broken[i] or depth <= 0:
                    continue
                v = v_car + np.cross(omega, c - origin) + rot @ (float(d.qvel[arm_v[i]]), 0.0, float(d.qvel[spr_v[i]]))
                v = v + np.cross(rot[:, 1] * float(d.qvel[spin_v[i]]) + omega, (r - depth, 0.0, 0.0))
                f = tyre["c"] * min(depth, tyre["rim"]) ** 1.5 + tyre["k_rim"] * max(depth - tyre["rim"], 0.0)
                f *= springback(-float(v[0]), car.BACK["rubber"])
                slip = max(math.hypot(v[1], v[2]), 0.05)
                pull = np.array([[-f], [-MU_TYRE * f * v[1] / slip], [-MU_TYRE * f * v[2] / slip]])
                mujoco.mj_applyFT(m, d, pull, zero3, np.array([[wall], [c[1]], [c[2]]]), wheel_id[i], q)
                push[step] += f
            for local, part in points:
                arm = rot @ local
                depth = float(origin[0] + arm[0]) - wall
                if depth <= 0 and not isinstance(part, Bumper):
                    continue
                v = v_car + np.cross(omega, arm)
                f = part.force(depth, -float(v[0]), dt) if isinstance(part, Bumper) else part.force(depth, -float(v[0]))
                if f <= 0:
                    continue
                slip = max(math.hypot(v[1], v[2]), 0.05)
                pull = np.array([[-f], [-MU_NOSE * f * v[1] / slip], [-MU_NOSE * f * v[2] / slip]])
                mujoco.mj_applyFT(m, d, pull, zero3, (origin + arm)[:, None], car_id, q)
                push[step] += f
        mujoco.mj_step2(m, d)
        s = d.sensordata
        acc[step], gyr[step], vel[step], pos[step] = s[0:3], s[3:6], s[6:9], d.site_xpos[site]
        mujoco.mju_mat2Quat(quat[step], d.site_xmat[site])
        if step % every == 0:                                          # for the 3D view: wheels back and forth, up and down, bumper, nose
            squashed = [max(b.squashed, b.deepest) for b in noses]
            frames.append(np.r_[[d.qpos[a] for a in arm_q], [d.qpos[a] for a in spr_q], max(squashed), max(b.pushed for b in noses)])
            mujoco.mj_subtreeVel(m, d)
            momentum.append(d.subtree_linvel[car_id, 0] * m.body_subtreemass[car_id])
    return {"dt": dt, "acc": acc, "gyr": gyr, "pos": pos, "vel": vel, "quat": quat, "frames": np.array(frames), "push": push, "wall": wall,
            "momentum": np.array(momentum), "broken": np.array(broken), "arm_set": np.array([a.set for a in arms]), "nose": max(b.nose.deepest for b in noses)}
