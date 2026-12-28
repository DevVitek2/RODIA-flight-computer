"""Checks of the vehicle models against textbook formulas, OpenRocket and the laws of motion."""
import numpy as np
import pytest
from scipy.signal import welch

from sim import bumper, car, cases, crash, drone, road, rocket, signals
from sim.body import matrix

G = signals.G


def box(lx, ly, lz):
    c = np.array([[i, j, k] for i in (0, 1) for j in (0, 1) for k in (0, 1)], float) * [lx, ly, lz]
    q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return np.array([[c[a[0]], c[a[1]], c[a[2]]] for a in q] + [[c[a[0]], c[a[2]], c[a[3]]] for a in q])


def rms(m):
    return float(np.sqrt((signals.shaking(m) ** 2).sum(1).mean()))


def test_the_filter_is_like_the_one_in_an_imu():
    t = np.arange(0, 0.5, 1 / 50000)
    for hz, left in ((200, 1.0), (1000, 0.97), (1920, 0.707)):
        x = signals.felt({"dt": 1 / 50000, "acc": np.sin(2 * np.pi * hz * t)[:, None] * [1, 0, 0] * G})
        assert np.abs(x[5000:-5000, 0]).max() == pytest.approx(left, abs=0.01)
    m = {"dt": 1 / 50000, "acc": np.sin(2 * np.pi * 200 * t)[:, None] * [1, 0, 0] * G}
    assert signals.strength(signals.shaking(m), 50000)[12500] == pytest.approx(np.sqrt(0.5), rel=0.01)


# ------------------------------------------------------------------ rocket
def test_rocket_flies_like_openrocket():
    m = rocket.climb()
    assert m["rail_speed"] == pytest.approx(15.2, rel=0.03)
    assert np.linalg.norm(m["vel"], axis=1).max() == pytest.approx(92, rel=0.02)
    assert m["highest"] == pytest.approx(408, rel=0.03)
    assert m["end"] == pytest.approx(9.5, rel=0.03)


def test_weight_beside_the_axis():
    y, inertia = rocket.weights((0.0, 0.0))
    assert y == 0 and np.allclose(inertia, np.diag([rocket.I_ROLL, rocket.I_PITCH, rocket.I_PITCH]))
    y, inertia = rocket.weights(rocket.SIDE)
    assert y == pytest.approx(0.3 * 0.03 / rocket.MASS_START) and np.linalg.eigvalsh(inertia).min() > 0
    tilt = lambda m: np.degrees(np.arccos(matrix(m["quat"][-1])[2, 0]))
    assert tilt(rocket.climb(side=rocket.SIDE, until=2.0)) > 2 * tilt(rocket.climb(until=2.0))


def test_parachute_slows_the_rocket_down_to_its_descent_speed():
    m = rocket.parachute(15.0)
    assert m["vel"][-4000:, 2].mean() == pytest.approx(-5.5, rel=0.08)
    assert np.linalg.norm(signals.felt(m), axis=1).max() > np.linalg.norm(signals.felt(rocket.parachute(5.0)), axis=1).max()


# ------------------------------------------------------------------ drone
def test_drone_turns_with_two_g():
    m = drone.fly(turning=True, seconds=2.5)
    late = slice(int(1.5 / m["dt"]), None)
    assert np.linalg.norm(signals.felt(m)[late], axis=1).mean() == pytest.approx(1 / np.cos(np.radians(drone.BANK)), rel=0.03)
    assert np.linalg.norm(signals.turning(m)[late], axis=1).mean() == pytest.approx(G * np.tan(np.radians(drone.BANK)) / drone.SPEED / 2 / np.pi, rel=0.03)
    assert np.abs(m["pos"][:, 2] - 10).max() < 0.3


def test_vibration_of_the_drone_is_at_the_speed_of_its_propellers():
    m = drone.fly(damaged=True, seconds=1.0)
    f, p = welch(signals.shaking(m), 1 / m["dt"], nperseg=10000, axis=0)
    turns = drone.TOP_TURNS * np.sqrt(m["frames"][:, 0].mean())
    assert f[p.sum(1).argmax()] == pytest.approx(turns, abs=4)
    # an unbalanced mass on a springy mount: m r w2 / M, made stronger by the mount near its own frequency
    x = turns / drone.MOUNT[1]
    stronger = np.sqrt((1 + (0.3 * x) ** 2) / ((1 - x * x) ** 2 + (0.3 * x) ** 2))
    pull = (drone.BALANCE + drone.DAMAGE) * (2 * np.pi * turns) ** 2 / drone.MASS / G * stronger
    assert 0.5 * pull < rms(m) < 2.5 * pull                            # the drone also rocks, which adds to it


# ------------------------------------------------------------------ car on the road
@pytest.mark.parametrize("surface", road.SURFACES)
def test_the_road_is_as_rough_as_the_standard_says(surface):
    z = road.profile(surface, 400, seed=3)[0][2000:]
    waves, power = welch(z, 1 / road.STEP, nperseg=20000)
    on = (waves > 0.15) & (waves < 1.0)                                # long waves: the grains do not matter there
    wanted = road.SURFACES[surface]["rough"] * (waves[on] / 0.1) ** -2
    assert np.exp(np.log(power[on] / wanted).mean()) == pytest.approx(1, rel=0.3)


def test_a_flat_road_does_not_shake_the_car(monkeypatch):
    monkeypatch.setattr(road, "profile", lambda surface, length, seed=1: np.zeros((2, int(length / road.STEP))))
    for springs in car.SPRINGS:
        m = road.drive("concrete", springs, seconds=0.6)
        assert rms(m) < 0.03
        assert m["acc"][:, 2].mean() / G == pytest.approx(1, abs=0.01)
        assert m["frames"][:, 4:].mean() == pytest.approx(0, abs=5e-4)  # the same height with all springs


# ------------------------------------------------------------------ bumper and wall
def test_squashed_block_is_as_stiff_as_the_textbook_says():
    for name in bumper.MATERIALS:
        depth, force, *_ = bumper.squash(name, 2.0, deepest=1.0 if name == "TPU" else 0.12, tri=box(20, 10, 10), held=5)
        on = depth > depth[-1] * 0.3
        assert np.polyfit(depth[on], force[on], 1)[0] == pytest.approx(bumper.MATERIALS[name]["e"] * 100 / 15, rel=0.12)


def test_two_parts_of_the_bumper_cannot_pass_through_each_other():
    behind, front = box(8, 10, 10), box(10, 10, 10)
    front[:, :, 0] += 10                                               # a gap of 2 mm between the two
    depth, force, *_ = bumper.squash("TPU", 2.0, deepest=3.5, tri=np.concatenate([behind, front]), held=3)
    assert force[(depth > 1) & (depth < 1.7)].mean() < 20
    on = depth > 2.8
    assert np.polyfit(depth[on], force[on], 1)[0] == pytest.approx(bumper.MATERIALS["TPU"]["e"] * 100 / 15, rel=0.35)


def test_the_bumper_weighs_as_much_as_its_file_says():
    filled, _ = bumper.cubes(bumper.triangles())
    assert filled.sum() == pytest.approx(bumper.volume(bumper.triangles()), rel=0.03)
    assert bumper.kilograms("PLA") == pytest.approx(0.0344, rel=0.02)


@pytest.mark.parametrize("speed, material", [(5, "TPU"), (20, "PLA")])
def test_the_wall_takes_the_momentum_of_the_car(speed, material):
    m = crash.simulate(speed, material, seconds=0.56)
    a, b = 495, 530                                                    # ms: before and just after the hit
    pushed = m["push"][int(a * 1e-3 / m["dt"]):int(b * 1e-3 / m["dt"])].sum() * m["dt"]
    assert m["momentum"][a] - m["momentum"][b] == pytest.approx(pushed, rel=0.05)
    # it bounces back, but with no more energy than the materials give back (car.BACK)
    assert m["momentum"][b] < 0 and (m["momentum"][b] / m["momentum"][a]) ** 2 < car.BACK["tpu" if material == "TPU" else "metal"]


def test_a_smaller_time_step_gives_the_same_hit():
    peak = [np.linalg.norm(signals.felt(crash.simulate(10, "PLA", seconds=0.56, dt=dt)), axis=1).max() for dt in (2e-5, 1e-5)]
    assert peak[0] == pytest.approx(peak[1], rel=0.05)


def test_there_are_25_cases():
    assert len(cases.ALL) == 25 and len(cases.BY_KEY) == 25
    assert [sum(c.vehicle == v for c in cases.ALL) for v in ("rocket", "drone", "car")] == [6, 4, 15]
