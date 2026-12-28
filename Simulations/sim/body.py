"""A rigid body that flies and carries RODIA on a springy mount. World axes: z up. SI units."""
import numpy as np

from .signals import G


def matrix(q):
    """Turns body axes into world axes."""
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                     [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


def turned(q, angle):
    """Orientation q after a further small rotation in body axes."""
    size = np.sqrt(angle @ angle) + 1e-15
    d, (a, b, c) = np.cos(size / 2), np.sin(size / 2) / size * angle
    w, x, y, z = q
    out = np.array([w * d - x * a - y * b - z * c, w * a + x * d + y * c - z * b,
                    w * b - x * c + y * d + z * a, w * c + x * b - y * a + z * d])
    return out / np.sqrt(out @ out)


def cross(a, b):
    return np.array([a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]])


def rows_cross(a, b):
    """Cross product of rows; much faster than np.cross for a few rows."""
    return np.stack([a[..., 1] * b[..., 2] - a[..., 2] * b[..., 1],
                     a[..., 2] * b[..., 0] - a[..., 0] * b[..., 2],
                     a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]], -1)


def fly(start, seconds, dt, mass, inertia, forces, imu, mount, every=1e-3, extra=None):
    """Move the body and record what RODIA feels.

    start: position of the centre of gravity, speed (world), orientation, rotation (body axes)
    forces(t, pos, vel, r, w) -> force and torque without gravity, both in body axes
    imu: where RODIA sits (body axes, from the centre of gravity)
    mount: its mass, frequency in Hz, damping ratio
    """
    p, v, q, w = (np.array(x, float) for x in start)
    full = np.asarray(inertia, float)
    inverse = np.linalg.inv(full)
    m2, hz, ratio = mount
    k, c = m2 * (2 * np.pi * hz) ** 2, 2 * ratio * m2 * 2 * np.pi * hz
    m1 = mass - m2
    r = matrix(q)
    f0, _ = forces(0.0, p, v, r, w)
    # The mount starts where the steady push at the start holds it.
    at = np.asarray(imu, float) - f0 / mass * m2 / k
    p2, v2 = p + r @ at, v + r @ cross(w, at)
    n, step = int(round(seconds / dt)), max(1, int(round(every / dt)))
    acc, gyr, pos, vel, quat = (np.empty((n, j)) for j in (3, 3, 3, 3, 4))
    frames = []
    down = np.array([0, 0, -G])
    for i in range(n):
        t = i * dt
        if i % step == 0:
            frames.append(np.r_[p, q, extra() if extra else []])
        d = r.T @ (p2 - p) - imu
        spring = -k * d - c * (r.T @ (v2 - v) - cross(w, imu + d))
        felt = spring / m2
        acc[i], gyr[i], pos[i], vel[i], quat[i] = felt, w, p2, v2, q
        f, torque = forces(t, p, v, r, w)
        f, torque = f - spring, torque - cross(imu + d, spring)
        w2 = w + inverse @ (torque - cross(w, full @ w)) * dt
        v = v + (r @ f / m1 + down) * dt
        v2 = v2 + (r @ felt + down) * dt
        p, p2 = p + v * dt, p2 + v2 * dt
        q = turned(q, 0.5 * (w + w2) * dt)
        r, w = matrix(q), w2
    return {"dt": dt, "acc": acc, "gyr": gyr, "pos": pos, "vel": vel, "quat": quat, "frames": np.array(frames)}
