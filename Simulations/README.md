# Simulations

What RODIA should be able to measure on a rocket, an FPV drone and an RC car: 25 situations, each simulated once, 4 seconds each. The results with pictures and graphs are in the [simulation report](../Docum/RODIA_simulation_report_EN.pdf), the four videos in [`videos/`](../videos).

| Vehicle | Situations |
|---|---|
| Rocket (6) | launch: calm, windy, off-centre weight; climb without motor; parachute on time and 1.5 s late |
| Drone (4) | straight flight and turn, each with healthy and damaged propellers |
| RC car, driving (9) | soft, normal and stiff springs on concrete, gravel and soil, 5 m/s |
| RC car, collision (6) | bumper v2 in PLA and TPU into a wall at 5, 10 and 20 m/s |

Nothing has been measured on a real vehicle yet. The vibration of the rocket motor is an assumption, the strength of the printed parts, tyres and springs is estimated.

## Run it

```bash
pip install -r requirements.txt
python -m sim.cases      # all 25 situations, about 1 minute, writes results/results.csv
python -m pytest tests   # checks the models against known values
```

## Files

| File | Content |
|---|---|
| `sim/cases.py` | list of the 25 situations |
| `sim/rocket.py`, `sim/drone.py` | flight of the rocket and the drone |
| `sim/car.py`, `sim/road.py`, `sim/crash.py` | RC car, drive over a rough surface, collision with the wall |
| `sim/bumper.py`, `sim/materials.py` | the bumper `bumper_v2.stl` squashed by a wall, calculated from its STL file; `python -m sim.bumper` repeats it (about 5 minutes) |
| `sim/signals.py` | acceleration, rotation speed and vibration at the place of the board |
| `inputs/` | parts of the car, thrust of the motor, bumper STL and its calculated force |
| `results/results.csv` | highest values of every situation |
