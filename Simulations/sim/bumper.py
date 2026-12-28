"""How hard does the car's bumper push back while it is squashed against a wall?

The real file (inputs/bumper_v2.stl, from the RC car repository, made for TPU) is cut into 1 mm cubes and pushed
against a flat wall, in hard PLA and in soft TPU, at the three speeds of the crashes. The part behind the chassis edge
is held still. The beam is taller than its mount, so it rolls back: it can touch itself and the gearbox behind it.
The result is the force for every half millimetre, saved in inputs/bumper_crush.csv and used by sim/crash.py.

    python -m sim.bumper        (about five minutes)

Units in this file: mm, N, MPa, ms, g. They fit together: 1 N = 1 g mm / ms2.
"""
import csv
import struct
from pathlib import Path

import numpy as np
from numba import njit, prange

INPUTS = Path(__file__).resolve().parent.parent / "inputs"
STL, CURVES = INPUTS / "bumper_v2.stl", INPUTS / "bumper_crush.csv"
HELD = 10.0                                    # mm: up to here the bumper sits under and against the chassis
LENGTH = 46.0                                  # mm, from its rear edge to its front
FREE = LENGTH - HELD                           # mm that can be squashed
DEEPEST = 20.0                                 # mm: the front of the car gives way long before that
BEHIND = 20.0                                  # mm: half width of the gearbox, which stands behind the bumper at x = HELD
NEAR, REACH = 0.9, 1.25                        # in cubes: two parts of the bumper touch, and are watched
SPEEDS = (5, 10, 20)                           # m/s
# Printed solid. PLA: stiff, gives way at about 60 MPa, breaks when pulled 5 % further. TPU (Shore 95A): rubbery; at the
# speed of a crash about twice as stiff as in a slow test (30 MPa). All of these are typical values, not measured ones.
MATERIALS = {"PLA": {"e": 3300.0, "nu": 0.36, "rho": 1.24e-3, "yields": 60.0},
             "TPU": {"e": 60.0, "nu": 0.45, "rho": 1.21e-3, "yields": 0.0}}
BREAKS = (0.05, 0.60)                          # plastic strain at which PLA breaks: pulled, pressed
CORNERS = np.array([[i, j, k] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
SIGNS = 2.0 * CORNERS - 1
TWISTS = np.stack([SIGNS[:, 1] * SIGNS[:, 2], SIGNS[:, 0] * SIGNS[:, 2], SIGNS[:, 0] * SIGNS[:, 1], SIGNS.prod(1)])


def triangles(path=STL):
    """Triangles of an STL file, shape (n, 3, 3), in mm. x starts at the rear edge."""
    raw = Path(path).read_bytes()
    n = struct.unpack("<I", raw[80:84])[0]
    layout = np.dtype([("normal", "<f4", 3), ("v", "<f4", (3, 3)), ("attr", "<u2")])
    tri = np.frombuffer(raw[84:84 + 50 * n], dtype=layout)["v"].astype(float)
    tri[:, :, 0] -= tri[:, :, 0].min()
    return tri


def volume(tri):
    """Volume of a closed mesh, mm3."""
    return abs(np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum() / 6)


def cubes(tri, h=1.0):
    """Fill a closed mesh with cubes of side h. Returns (filled[x, y, z], corner)."""
    lo, hi = tri.reshape(-1, 3).min(0), tri.reshape(-1, 3).max(0)
    n = np.maximum(np.round((hi - lo) / h).astype(int), 1)
    # The small offsets keep the test rays away from triangle edges.
    zs = lo[2] + (np.arange(n[2]) + 0.5) * h
    filled = np.zeros(n, bool)
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    area2 = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
    ok = np.abs(area2) > 1e-9
    for i in range(n[0]):
        x = lo[0] + (i + 0.5) * h + 1.1e-4
        for j in range(n[1]):
            y = lo[1] + (j + 0.5) * h + 1.7e-4
            wa = (b[:, 0] - x) * (c[:, 1] - y) - (c[:, 0] - x) * (b[:, 1] - y)
            wb = (c[:, 0] - x) * (a[:, 1] - y) - (a[:, 0] - x) * (c[:, 1] - y)
            wc = (a[:, 0] - x) * (b[:, 1] - y) - (b[:, 0] - x) * (a[:, 1] - y)
            hit = ok & (((wa >= 0) & (wb >= 0) & (wc >= 0)) | ((wa <= 0) & (wb <= 0) & (wc <= 0)))
            if hit.any():
                z = np.sort((wa * a[:, 2] + wb * b[:, 2] + wc * c[:, 2])[hit] / area2[hit])
                z = z[np.r_[True, np.diff(z) > 1e-6]]
                filled[i, j] = np.searchsorted(z, zs) % 2 == 1
    return filled, lo


@njit(parallel=True, fastmath=True, cache=True)
def stresses(x, v, cells, stress, strain, damage, alive, f, h, dt, e, nu, yields, soft):
    """Forces of all cubes on their corners (one point in the middle, plus springs against twisting)."""
    mu, lam = e / (2 * (1 + nu)), e * nu / ((1 + nu) * (1 - 2 * nu))
    bend = e * h / 6                                                   # a cube that is bent is as stiff as it should be
    limit = yields * h * h / 8 if yields > 0 else 1e30
    for c in prange(len(cells)):
        if not alive[c]:
            f[c] = 0
            continue
        fm, dv = np.zeros((3, 3)), np.zeros((3, 3))
        for a in range(8):
            p = cells[c, a]
            for i in range(3):
                for j in range(3):
                    fm[i, j] += x[p, i] * SIGNS[a, j] / (4 * h)
                    dv[i, j] += v[p, i] * SIGNS[a, j] / (4 * h)
        jac = (fm[0, 0] * (fm[1, 1] * fm[2, 2] - fm[1, 2] * fm[2, 1]) - fm[0, 1] * (fm[1, 0] * fm[2, 2] - fm[1, 2] * fm[2, 0])
               + fm[0, 2] * (fm[1, 0] * fm[2, 1] - fm[1, 1] * fm[2, 0]))
        if jac < 0.05:                                                 # squashed flat: gone
            alive[c] = False
            f[c] = 0
            continue
        inv = np.empty((3, 3))
        for i in range(3):
            for j in range(3):
                a1, a2, b1, b2 = (j + 1) % 3, (j + 2) % 3, (i + 1) % 3, (i + 2) % 3
                inv[i, j] = (fm[a1, b1] * fm[a2, b2] - fm[a1, b2] * fm[a2, b1]) / jac
        grow = np.zeros((3, 3))
        for i in range(3):
            for j in range(3):
                for k in range(3):
                    grow[i, j] += dv[i, k] * inv[k, j]
        s = stress[c]
        if soft:                                                       # rubber (neo-Hooke)
            press = lam * np.log(jac)
            for i in range(3):
                for j in range(3):
                    b = 0.0
                    for k in range(3):
                        b += fm[i, k] * fm[j, k]
                    s[i, j] = (mu * (b - (i == j)) + press * (i == j)) / jac
        else:                                                          # hard plastic: elastic up to its strength
            old = s.copy()
            for i in range(3):
                for j in range(3):
                    turn = 0.0
                    for k in range(3):
                        turn += 0.5 * (grow[i, k] - grow[k, i]) * old[k, j] - old[i, k] * 0.5 * (grow[k, j] - grow[j, k])
                    s[i, j] = old[i, j] + dt * (turn + mu * (grow[i, j] + grow[j, i]) + (i == j) * lam * (grow[0, 0] + grow[1, 1] + grow[2, 2]))
            mean = (s[0, 0] + s[1, 1] + s[2, 2]) / 3
            size = 0.0
            for i in range(3):
                for j in range(3):
                    size += (s[i, j] - (i == j) * mean) ** 2
            size = np.sqrt(1.5 * size)
            if size > yields:
                more = (size - yields) / (3 * mu)
                strain[c] += more
                pressed = min(max(-3 * mean / yields, 0.0), 1.0)
                damage[c] += more / (BREAKS[0] + (BREAKS[1] - BREAKS[0]) * pressed)
                for i in range(3):
                    for j in range(3):
                        s[i, j] = mean * (i == j) + (s[i, j] - (i == j) * mean) * yields / size
                if damage[c] > 1:
                    alive[c] = False
                    f[c] = 0
                    continue
        # a little friction inside, only against fast ringing
        rate = grow[0, 0] + grow[1, 1] + grow[2, 2]
        drag = 0.03 * np.sqrt(e * RHO[0]) * h * rate
        for a in range(8):
            g = np.zeros(3)
            for j in range(3):
                for k in range(3):
                    g[j] += SIGNS[a, k] / (4 * h) * inv[k, j]
            for i in range(3):
                f[c, a, i] = -h ** 3 * jac * (s[i, 0] * g[0] + s[i, 1] * g[1] + s[i, 2] * g[2] + drag * g[i])
        for m in range(4):
            q = np.zeros(3)
            for a in range(8):
                for i in range(3):
                    q[i] += TWISTS[m, a] * x[cells[c, a], i] / 8
            far = bend * np.sqrt(q[0] ** 2 + q[1] ** 2 + q[2] ** 2)
            k = bend * min(1.0, limit / (far + 1e-12))
            for a in range(8):
                for i in range(3):
                    f[c, a, i] -= k * TWISTS[m, a] * q[i]


RHO = np.array([1.24e-3])                      # g/mm3, only for the friction term above


@njit(fastmath=True, cache=True)
def gather(f, cells, total):
    total[:] = 0
    for c in range(len(cells)):
        for a in range(8):
            for i in range(3):
                total[cells[c, a], i] += f[c, a, i]


@njit(cache=True)
def close_pairs(x, x0, used, h, pairs):
    """Corners that have come close to each other although they were not neighbours in the unloaded bumper."""
    size = REACH * h
    lo = np.array([x[used, i].min() for i in range(3)])
    n = np.array([int((x[used, i].max() - lo[i]) / size) + 1 for i in range(3)])
    first, after, box = np.full(n[0] * n[1] * n[2], -1), np.full(len(x), -1), np.zeros((len(x), 3), np.int64)
    found = 0
    for p in used:
        for i in range(3):
            box[p, i] = int((x[p, i] - lo[i]) / size)
        for a in range(max(box[p, 0] - 1, 0), min(box[p, 0] + 2, n[0])):
            for b in range(max(box[p, 1] - 1, 0), min(box[p, 1] + 2, n[1])):
                for c in range(max(box[p, 2] - 1, 0), min(box[p, 2] + 2, n[2])):
                    q = first[(a * n[1] + b) * n[2] + c]
                    while q >= 0:
                        far = (x[p, 0] - x[q, 0]) ** 2 + (x[p, 1] - x[q, 1]) ** 2 + (x[p, 2] - x[q, 2]) ** 2
                        old = (x0[p, 0] - x0[q, 0]) ** 2 + (x0[p, 1] - x0[q, 1]) ** 2 + (x0[p, 2] - x0[q, 2]) ** 2
                        if far < size ** 2 and old > (2.1 * h) ** 2 and found < len(pairs):
                            pairs[found, 0], pairs[found, 1] = p, q
                            found += 1
                        q = after[q]
        k = (box[p, 0] * n[1] + box[p, 1]) * n[2] + box[p, 2]
        after[p], first[k] = first[k], p
    return found


@njit(fastmath=True, cache=True)
def touch(x, v, total, pairs, found, h, stiff, drag):
    """Parts of the bumper that touch each other push each other away."""
    for k in range(found):
        p, q = pairs[k]
        d0, d1, d2 = x[p, 0] - x[q, 0], x[p, 1] - x[q, 1], x[p, 2] - x[q, 2]
        far = np.sqrt(d0 * d0 + d1 * d1 + d2 * d2) + 1e-9
        if far < NEAR * h:
            d0, d1, d2 = d0 / far, d1 / far, d2 / far
            f = stiff * (NEAR * h - far) - drag * ((v[p, 0] - v[q, 0]) * d0 + (v[p, 1] - v[q, 1]) * d1 + (v[p, 2] - v[q, 2]) * d2)
            f = max(f, 0.0)
            total[p, 0] += f * d0
            total[p, 1] += f * d1
            total[p, 2] += f * d2
            total[q, 0] -= f * d0
            total[q, 1] -= f * d1
            total[q, 2] -= f * d2


@njit(fastmath=True, cache=True)
def move(x, v, total, mass, held, wall, behind, speed, stiff, dt, calm):
    """One step. Returns the force on the wall and its height times the force."""
    push = high = 0.0
    for p in range(len(x)):
        if held[p]:
            continue
        deep = x[p, 0] - wall
        if deep > 0:
            f = stiff * deep
            total[p, 0] -= f
            push += f
            high += f * x[p, 2]
            slip = np.sqrt(v[p, 1] ** 2 + v[p, 2] ** 2) + 0.05
            total[p, 1] -= 0.3 * f * v[p, 1] / slip
            total[p, 2] -= 0.3 * f * v[p, 2] / slip
        if x[p, 0] < behind and abs(x[p, 1]) < BEHIND:                 # the gearbox
            total[p, 0] += stiff * (behind - x[p, 0])
        for i in range(3):
            v[p, i] = (v[p, i] + dt * total[p, i] / mass[p]) * calm
            x[p, i] += dt * v[p, i]
    return push, high


def squash(name, speed=5.0, h=1.0, deepest=DEEPEST, tri=None, held=HELD, shapes=()):
    """Push a wall into the bumper at this speed (m/s = mm/ms).

    Returns depth (mm), force (N), height at which the force acts (mm), and the shape at the depths asked for.
    """
    m = MATERIALS[name]
    filled, lo = cubes(triangles() if tri is None else tri, h)
    at = np.argwhere(filled)
    dims = np.array(filled.shape) + 1
    ids = (at[:, None] + CORNERS[None]) @ [dims[1] * dims[2], dims[2], 1]
    used, cells = np.unique(ids, return_inverse=True)
    cells = cells.reshape(-1, 8)
    x = np.stack(np.unravel_index(used, dims), 1) * h + lo
    x = np.ascontiguousarray(x, float)
    mass = np.bincount(cells.ravel(), minlength=len(x)) * m["rho"] * h ** 3 / 8
    fixed = x[:, 0] <= held + 1e-6
    v, total = np.zeros_like(x), np.zeros_like(x)
    n = len(cells)
    f, stress, strain, damage, alive = np.zeros((n, 8, 3)), np.zeros((n, 3, 3)), np.zeros(n), np.zeros(n), np.ones(n, bool)
    lam2 = m["e"] * (1 - m["nu"]) / ((1 + m["nu"]) * (1 - 2 * m["nu"]))
    dt = 0.35 * h / np.sqrt(lam2 / m["rho"])
    front = x[:, 0].max()
    steps, keep = int(deepest / speed / dt), []
    x0, pairs, found = x.copy(), np.zeros((40 * len(x), 2), np.int64), 0
    look, stiff = max(int(0.15 * h / (2 * speed) / dt), 1), m["e"] * h * (1 if m["yields"] else 2)
    out, low = np.zeros((steps, 3)), list(shapes)
    for k in range(steps):
        deep = speed * k * dt
        stresses(x, v, cells, stress, strain, damage, alive, f, h, dt, m["e"], m["nu"], m["yields"], m["yields"] == 0)
        gather(f, cells, total)
        if k % look == 0:
            found = close_pairs(x, x0, np.unique(cells[alive]), h, pairs)
        touch(x, v, total, pairs, found, h, stiff, 0.2 * np.sqrt(stiff * m["rho"] * h ** 3))
        out[k, 0] = deep
        out[k, 1:] = move(x, v, total, mass, fixed, front - deep, held, speed, 2 * m["e"] * h if m["yields"] else 6 * m["e"] * h, dt, 1 - 0.3 * dt)
        if low and deep >= low[0]:
            low.pop(0)
            keep.append((deep, x.copy(), cells[alive]))
    return out[:, 0], out[:, 1], out[:, 2] / np.maximum(out[:, 1], 1e-9), keep, n, mass.sum()


def smooth_curve(depth, force, every=0.5):
    """Average force around every half millimetre."""
    at = np.arange(0, depth[-1] + 1e-9, every)
    return at, np.array([0.0 if a == 0 else force[np.abs(depth - a) <= every].mean() for a in at])


def curve(name, speed):
    """The saved curve: depth (m), force (N)."""
    with open(CURVES, encoding="utf-8") as f:
        rows = list(csv.DictReader(line for line in f if not line.startswith("#")))
    return np.array([float(r["depth_mm"]) for r in rows]) / 1000, np.array([float(r[f"{name}_{speed:.0f}"]) for r in rows])


def kilograms(name):
    return volume(triangles()) * MATERIALS[name]["rho"] / 1000


def main():
    out = {}
    for name in MATERIALS:
        for speed in SPEEDS:
            depth, force, height, _, n, g = squash(name, speed)
            at, out[f"{name}_{speed}"] = smooth_curve(depth, force)
            y, loaded = out[f"{name}_{speed}"], force > 50
            hard = int(np.argmax(y > 4000))                            # from here on the front of the car gives way
            print(f"{name} at {speed} m/s: {n} cubes, {g:.1f} g, front beam {y[2:25].mean():.0f} N, reaches 4000 N at {at[hard]:.1f} mm "
                  f"after {1e-3 * np.trapezoid(y[:hard + 1], at[:hard + 1]):.1f} J, pushes {np.average(height[loaded], weights=force[loaded]):.0f} mm above its lower edge", flush=True)
    with open(CURVES, "w", newline="", encoding="utf-8") as f:
        f.write("# Force (N) of bumper v2 against a flat wall, printed solid, for each crash speed in m/s (python -m sim.bumper)\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["depth_mm", *out])
        for k, x in enumerate(at):
            w.writerow([f"{x:.1f}", *(f"{y[k]:.0f}" for y in out.values())])


if __name__ == "__main__":
    main()
