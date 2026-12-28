"""The RC car drives straight on concrete, gravel and soil, with soft, normal and stiff springs.

The road is made from the roughness standard ISO 8608 plus small stones or lumps. It pushes on the four tyres; what
reaches RODIA has gone through tyre, spring, chassis and the printed mount. Nothing here is measured on the real car.
"""
import mujoco
import numpy as np

from . import car
from .body import cross
from .materials import Hinge, OnGround, springback

# ------------------------------------------------------------------ the ground
# rough: ISO 8608 roughness at 0.1 waves per metre, in m3: concrete is the middle of class B (good road), gravel
#        between C and D, soil the middle of D (poor, unpaved). One level up or down is one class rougher or
#        smoother. The standard is made for cars; here it is continued down to bumps of a few mm.
# grains: height in m (rms) and usual spacing in m of what lies on top and a 28 mm wide tyre still feels:
#        broomed concrete, small stones, lumps of earth (estimates)
# soft: how stiff the tyre together with the ground is, compared with the tyre on something hard
# under: when the chassis itself touches down: N/m of the ground under a corner of the plate, and N at which it gives
#        way (estimates)
SURFACES = {"concrete": {"rough": 64e-6, "grains": (0.0002, 0.012), "soft": 1.0, "under": (1e9, 1e9)},
            "gravel": {"rough": 512e-6, "grains": (0.0015, 0.030), "soft": 0.8, "under": (1.0e5, 800)},
            "soil": {"rough": 1024e-6, "grains": (0.0020, 0.100), "soft": 0.4, "under": (6.0e4, 400)}}
STEP = 0.002                                   # m between points of the road
START = 0.5                                    # m of smooth ground before the bumps begin
WHEEL_OFF_CENTRE = 0.0003                      # m, imbalance of a wheel (estimate)
GRIP = 0.8
# A 72 mm rubber tyre with foam in it, rolling: 5 N squash it 1 mm, 26 N 3 mm (estimate from foam and rubber; to check,
# press a wheel on a kitchen scale). Against a wall sim/car.py uses a stiffer law, because there the tyre is squashed at once.
TYRE = 5 / 1e-3 ** 1.5                         # N/m^1.5
SIDE = (2.7e3, 0.03)                           # it also bends sideways: N/m, and rolling this far (m) straightens it (estimates)
# Air on the open car, m2 (estimates): wheels, gearboxes and shock towers seen from the front are about 0.011 m2, the
# rear ones stand half in their shadow. The flat plates lift a little, and more when the nose points up.
DRAG, LIFT, PLATES = 0.018, 0.004, 0.014
AIR = 1.2                                      # kg/m3
AIR_AT = np.array([0.0, 0.0, 0.055])           # m, where the drag acts; the plates lift 5 cm further forward


def profile(surface, length, seed=1):
    """Heights of the road under the left and the right wheels, every STEP metres."""
    s, rng = SURFACES[surface], np.random.default_rng(seed)
    n = int(length / STEP)
    waves = np.fft.rfftfreq(n, STEP)                                   # waves per metre
    dn = waves[1]
    power = np.where(waves >= 0.05, s["rough"] * (np.maximum(waves, 0.05) / 0.1) ** -2, 0.0)
    height, spacing = s["grains"]
    bump = np.exp(-0.5 * (np.log(np.maximum(waves, 1e-3) * spacing) / 0.5) ** 2)
    power = power + height ** 2 * bump / (bump.sum() * dn)
    noise = lambda: np.exp(2j * np.pi * rng.random(len(waves)))
    both, left, right = noise(), noise(), noise()
    share = 1 / (1 + (waves * 0.4) ** 2)                               # long waves lift both sides together
    out = []
    for own in (left, right):
        spectrum = np.sqrt(power * dn / 2) * (np.sqrt(share) * both + np.sqrt(1 - share) * own) * n
        spectrum[0] = 0
        out.append(np.fft.irfft(spectrum, n))
    x = np.arange(n) * STEP
    fade = np.clip((x - START) / 1.0, 0, 1)                            # the bumps grow over the first metre
    return np.array(out) * fade


def under_wheel(z):
    """Height that a rolling wheel feels: it touches stones but does not fall into narrow gaps."""
    out = np.full_like(z, -np.inf)
    reach = int(0.9 * car.WHEEL_R / STEP)
    for k in range(-reach, reach + 1):
        s = k * STEP
        out = np.maximum(out, np.roll(z, -k, axis=-1) + np.sqrt(car.WHEEL_R ** 2 - s * s) - car.WHEEL_R)
    patch = np.ones(5) / 5                                             # the tyre is flat over about 1 cm
    return np.array([np.convolve(row, patch, "same") for row in out])


class Road:
    """Pushes on the four tyres. The driver keeps the speed and steers straight."""

    def __init__(self, surface, length, seed=1):
        self.soft, (self.firm, self.bears) = (SURFACES[surface][k] for k in ("soft", "under"))
        self.ground = profile(surface, length, seed)
        self.feel = under_wheel(self.ground)
        self.slope = np.gradient(self.feel, STEP, axis=1)
        self.rim = car.crush_from_materials()["tyre"]
        self.air_at = AIR_AT - car.body_mass()[1]
        self.bent = [0.0] * 4                                          # m, sideways bend of each tyre
        self.lift = 0                                                  # moments with a wheel in the air

    def squash(self, depth):
        """Tyre force (N) for this depth."""
        f = self.soft * (TYRE * min(depth, self.rim["rim"]) ** 1.5 + self.rim["k_rim"] * max(depth - self.rim["rim"], 0.0))
        return min(f, 1.75 * self.bears)                               # a tyre stands on more ground than a corner of the plate

    def under(self, p):
        """How deep points of the body are in the ground, for the crush laws."""
        k = np.clip((p[:, 0] / STEP).astype(int) + 100, 0, self.ground.shape[1] - 1)
        out = np.zeros_like(p)
        out[:, 2] = 1.0
        return self.ground[:, k].mean(0) - p[:, 2], out

    def clear(self, at, r):
        """True while the car stands on its wheels and nothing but the tyres can touch the ground."""
        k = min(max(int(at[0] / STEP) + 100, 0), self.ground.shape[1] - 1)
        return r[2, 2] > 0.95 and at[2] - self.ground[:, k].max() > 0.0

    def settle(self, m, d, wheels):
        """Standing on the smooth start."""
        d.xfrc_applied[:] = 0
        for i, w in enumerate(wheels):
            depth = car.WHEEL_R - float(d.xpos[w][2])
            if depth > 0:
                d.xfrc_applied[w][2] = self.squash(depth) - 10 * float(d.cvel[w][5])

    def blow(self, d, r, car_id, v0):
        """Drag and lift of the air on the body."""
        v = d.qvel[v0:v0 + 3]
        fast = float(v @ v) ** 0.5
        if fast < 0.5:
            return
        half = 0.5 * AIR * fast
        up, ahead = float(v @ r[:, 2]) / fast, float(v @ r[:, 0]) / fast
        plates = -half * fast * PLATES * up * ahead                    # nose up: the air comes from below
        f = -half * DRAG * v + (half * fast * LIFT * max(float(r[2, 2]), 0.0)) * r[:, 2]
        lift = plates * r[:, 2]
        d.xfrc_applied[car_id][:3] = f + lift
        d.xfrc_applied[car_id][3:] = cross(r @ self.air_at, f) + cross(r @ (self.air_at + [0.05, 0, 0]), lift)

    def push(self, m, d, wheels, spins, car_id, v0, speed):
        d.xfrc_applied[:] = 0
        r = d.xmat[car_id].reshape(3, 3)
        vx = float(d.qvel[v0])
        turn = float(d.xmat[car_id][3])                                # how far the nose points to the left
        # The faster, the gentler the driver steers. These gains bring the car back without swerving at every speed.
        steer = (-min(1.5, 30 / speed ** 2) * float(d.xpos[car_id][1]) - min(1.2, 20 / speed ** 1.2) * turn
                 - 0.02 * float(d.qvel[v0 + 5]))
        steer = min(max(steer, -0.35), 0.35)
        gas = 8.0 * (speed - vx) if r[2, 2] > 0.5 else 0.0             # turned over: the driver lets go
        self.blow(d, r, car_id, v0)
        speeds = np.zeros(6)
        for i, w in enumerate(wheels):
            x, y, z = d.xpos[w].tolist()
            at = max(x / STEP + 100, 0.0)
            k, side = int(at), i % 2
            u = at - k
            high = self.feel[side, k] * (1 - u) + self.feel[side, k + 1] * u
            slope = self.slope[side, k] * (1 - u) + self.slope[side, k + 1] * u
            size = (1 + slope * slope) ** 0.5
            depth = (high + car.WHEEL_R - z) / size
            f = np.zeros(3)
            if depth > 0:
                mujoco.mj_objectVelocity(m, d, mujoco.mjtObj.mjOBJ_BODY, w, speeds, 0)
                wx, wy, wz = speeds[3:].tolist()
                away = (wz - slope * wx) / size                        # speed out of the ground
                f1 = self.squash(depth) * springback(away, car.BACK["rubber"])
                slip = wx * r[0, 1] + wy * r[1, 1] - (speed * steer if i < 2 else 0.0)      # sideways, in the car's axes
                most, dt = GRIP * f1 / SIDE[0], m.opt.timestep
                bend = self.bent[i] + (slip - speed / SIDE[1] * self.bent[i]) * dt
                self.bent[i] = min(max(bend, -most), most)
                hold = -SIDE[0] * self.bent[i]
                drive = min(max(gas, -GRIP * f1), GRIP * f1)
                f[:] = (-slope / size * f1 + drive * r[0, 0] + hold * r[0, 1], drive * r[1, 0] + hold * r[1, 1], f1 / size)
            else:
                self.lift += 1
                self.bent[i] = 0.0
            a = float(d.qpos[m.jnt_qposadr[m.dof_jntid[spins[i]]]]) + 1.7 * i
            if depth > 0:                                              # rolling: the ground keeps it turning with the speed
                d.qfrc_applied[spins[i]] += 1e-3 * (vx / car.WHEEL_R - float(d.qvel[spins[i]]))
            pull = car.WHEEL_KG * WHEEL_OFF_CENTRE * float(d.qvel[spins[i]]) ** 2
            f[0] += pull * np.cos(a)
            f[2] -= pull * np.sin(a)
            d.xfrc_applied[w][:3] = f


def drive(surface, springs="normal", speed=5.0, seconds=4.0, seed=1, dt=5e-5):
    """Straight ahead. The first moments on smooth ground are cut away. The same piece of road for all springs."""
    skip = (START + 1.2) / speed
    road = Road(surface, speed * (seconds + skip) + 3, seed)
    m = mujoco.MjModel.from_xml_string(car.model_xml(dt, car.SPRINGS[springs], on_ground=False))
    d = mujoco.MjData(m)
    num = lambda kind, n: mujoco.mj_name2id(m, kind, n)
    joint = lambda n: num(mujoco.mjtObj.mjOBJ_JOINT, n)
    names = ["fl", "fr", "rl", "rr"]
    arm_q, arm_v = ([a[joint("arm_" + n)] for n in names] for a in (m.jnt_qposadr, m.jnt_dofadr))
    spr_q, spr_v = ([a[joint("spring_" + n)] for n in names] for a in (m.jnt_qposadr, m.jnt_dofadr))
    spin_v = [m.jnt_dofadr[joint("spin_" + n)] for n in names]
    q0, v0 = m.jnt_qposadr[joint("car")], m.jnt_dofadr[joint("car")]
    car_id, site = num(mujoco.mjtObj.mjOBJ_BODY, "car"), m.site("imu").id
    wheel_id = [num(mujoco.mjtObj.mjOBJ_BODY, "wheel_" + n) for n in names]
    law = car.crush_from_materials()
    arms = [Hinge(law["arm"]["k"], law["arm"]["fy"], car.BACK["nylon"]) for _ in names]
    pts = car.contact_points()
    k, fy, kh = (np.array([share * law[n][x] for _, n, share in pts]) for x in ("k", "fy", "kh"))
    fresh = road.bears < 1e6                                           # gravel and soil give way under the chassis
    if fresh:
        k, fy = k * road.firm / (k + road.firm), np.minimum(fy, road.bears)
    chassis = OnGround([p for p, _, _ in pts], k, fy, kh, road.under, car.BACK["metal"], 0.4, fresh)

    m.opt.timestep = 1e-4                                              # settle on the springs
    mujoco.mj_forward(m, d)
    for _ in range(6000):
        for i in range(4):
            d.qfrc_applied[arm_v[i]] = arms[i].force(float(d.qpos[arm_q[i]]), 0.0)
        road.settle(m, d, wheel_id)
        mujoco.mj_step(m, d)
    m.opt.timestep = dt
    d.qvel[:] = 0
    d.qpos[q0:q0 + 2] = 0
    d.qvel[v0] = speed
    for a in spin_v:
        d.qvel[a] = speed / car.WHEEL_R
    d.time = 0.0
    n, every, cut = int(round((seconds + skip) / dt)), int(round(1e-3 / dt)), int(round(skip / dt))
    acc, gyr, pos, vel, quat = (np.empty((n, j)) for j in (3, 3, 3, 3, 4))
    frames, touched, at_end = [], 0, 0
    for i in range(n):
        mujoco.mj_step1(m, d)
        q = d.qfrc_applied
        q[:] = 0
        for j in range(4):
            q[arm_v[j]] = arms[j].force(float(d.qpos[arm_q[j]]), float(d.qvel[arm_v[j]]))
            over = float(d.qpos[spr_q[j]]) - car.STOP
            if over > 0:                                               # the springs are at their end; half the force on the way back
                q[spr_v[j]] = -car.ARM_FLEX * over * springback(-float(d.qvel[spr_v[j]]), car.BACK["nylon"])
                at_end += i >= cut
        r, at = d.xmat[car_id].reshape(3, 3).copy(), d.xpos[car_id].copy()
        road.push(m, d, wheel_id, spin_v, car_id, v0, speed)
        if not road.clear(at, r):
            hit = chassis.force(at, d.qvel[v0:v0 + 3], r, d.qvel[v0 + 3:v0 + 6])
            if hit is not None:
                mujoco.mj_applyFT(m, d, hit[0][:, None], hit[1][:, None], at[:, None], car_id, q)
                touched += i >= cut
        mujoco.mj_step2(m, d)
        s = d.sensordata
        acc[i], gyr[i], vel[i], pos[i] = s[0:3], s[3:6], s[6:9], d.site_xpos[site]
        mujoco.mju_mat2Quat(quat[i], d.site_xmat[site])
        if i % every == 0:
            frames.append(np.r_[[d.qpos[a] for a in arm_q], [d.qpos[a] for a in spr_q]])
    x = pos[cut:, 0]
    # the drawn road: 2 cm steps
    step = int(round(0.02 / STEP))
    a, b = int((x[0] - 1.0) / STEP) + 100, int((x[-1] + 1.5) / STEP) + 100
    return {"dt": dt, "acc": acc[cut:], "gyr": gyr[cut:], "pos": pos[cut:], "vel": vel[cut:], "quat": quat[cut:], "frames": np.array(frames)[int(round(skip * 1000)):],
            "road": road.ground[:, max(a, 0):b:step], "road_x": max(a - 100, -100) * STEP, "road_step": step * STEP,
            "in_air": road.lift / (4 * n), "chassis_touches": touched / (n - cut), "springs_at_end": at_end / (4 * (n - cut))}
