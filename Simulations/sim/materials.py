"""How parts of the car push back when they are squashed or bent."""
import math

import numpy as np

from . import bumper
from .body import rows_cross


def springback(speed, share):
    """Materials push back with less force than it took to squash them.

    speed > 0 means the part is springing back; share is the part of the force that remains.
    """
    return 1 - (1 - share) * min(max(speed / 0.3, 0.0), 1.0)


class Crush:
    """A part that deforms for good: force along a loading curve, steep unloading."""

    def __init__(self, k, fy, kh, back):
        self.k, self.fy, self.kh, self.back, self.deepest = k, fy, kh, back, 0.0

    def curve(self, x):
        return min(self.k * x, self.fy + self.kh * x)

    def force(self, x, speed_out):
        if x >= self.deepest:
            self.deepest = x
            f = self.curve(x)
        else:
            f = max(self.curve(self.deepest) - self.k * (self.deepest - x), 0.0)
        return f * springback(speed_out, self.back)


class Hinge:
    """A spring that yields (arm bending back)."""

    def __init__(self, k, fy, back):
        self.k, self.fy, self.back, self.set = k, fy, back, 0.0

    def force(self, x, v):
        f = -self.k * (x - self.set)
        if abs(f) > self.fy:
            f = math.copysign(self.fy, f)
            self.set = x + f / self.k
        return f * springback(math.copysign(v, f * v), self.back)


class Bumper:
    """Half of the bumper in front of half of the car's nose: both feel the same force, the weaker one gives way.

    PLA stays squashed, TPU comes back with a part of the force. The screwed-on block between the two is a small mass.
    """
    SOLID = 5e6                                # N/m, once there is nothing left to squash

    def __init__(self, name, speed, nose, back):
        self.at, force = bumper.curve(name, speed)
        self.f = force / 2
        self.nose, self.soft, self.back = nose, name == "TPU", back
        self.mass = bumper.kilograms(name) / 2
        self.deepest = self.squashed = self.pushed = self.speed = 0.0

    def curve(self, x):
        end = self.at[-1]
        return float(np.interp(x, self.at, self.f)) + self.SOLID * max(x - end, 0.0)

    def force(self, x, speed_out, dt):
        """x: how far the wall has come from the bumper's front edge."""
        x = max(x, 0.0)
        self.squashed = max(x - self.pushed, 0.0)
        out = speed_out + self.speed
        if self.soft:
            f = self.curve(self.squashed) * springback(out, self.back)
        else:
            self.deepest = max(self.deepest, self.squashed)
            f = max(self.curve(self.deepest) - self.SOLID * (self.deepest - self.squashed), 0.0)
        behind = self.nose.force(self.pushed, -self.speed)
        self.speed += (f - behind - 2 * 0.3 * math.sqrt(self.nose.k * self.mass) * self.speed) / self.mass * dt
        self.pushed = max(self.pushed + self.speed * dt, 0.0)
        return f


class OnGround:
    """Points of the body against rough ground.

    points (n, 3); k: stiffness, fy: force at which a point gives way, kh: rise after that (all per point); mu: friction
    depth(position) gives how deep each point is in the ground and the direction out of it.
    fresh: the ground gives way, not the body, and the body moves on so fast that it always meets new ground.
    """

    def __init__(self, points, k, fy, kh, depth, back, mu, fresh):
        self.points = np.asarray(points, float)
        self.k, self.fy, self.kh, self.depth, self.back, self.mu, self.fresh = k, fy, kh, depth, back, mu, fresh
        self.deepest = np.zeros(len(points))

    def force(self, pos, vel, r, w):
        """Force and torque about the origin of the body, in world axes; None without contact."""
        arm = self.points @ r.T
        x, out = self.depth(pos + arm)
        if x.max() <= 0:
            return None
        x = np.maximum(x, 0)
        curve = lambda d: np.minimum(self.k * d, self.fy + self.kh * d)
        self.deepest = x if self.fresh else np.maximum(self.deepest, x)
        f = np.maximum(curve(self.deepest) - self.k * (self.deepest - x), 0) * (x > 0)
        v = vel + rows_cross(np.broadcast_to(r @ w, arm.shape), arm)
        vn = (v * out).sum(1)
        f = f * (1 - (1 - self.back) * np.clip(vn / 0.3, 0, 1))
        slip = v - vn[:, None] * out
        size = np.maximum(np.sqrt((slip * slip).sum(1)), 0.05)
        each = f[:, None] * (out - self.mu * slip / size[:, None])
        return each.sum(0), rows_cross(arm, each).sum(0)
