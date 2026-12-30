# RODIA

**Rocket Onboard Drone Interface Avionics**: a development board for rocketry, drone electronics and RC. It connects to drone flight controllers and standard drone peripherals. It builds on [RODIA Pathfinder](https://github.com/DevVitek2/RODIA-Pathfinder).

## How the board could look

| Top side | Bottom side |
|---|---|
| ![RODIA concept, top side](Docum/source/images/RODIA_sketch_top.png) | ![RODIA concept, bottom side](Docum/source/images/RODIA_sketch_bottom.png) |

A concept sketch, not the PCB layout. [Open it in 3D](https://claude.ai/artifact/PNBpUpJQxTAoTTsZuetzKQ).

## Where to find everything

### [`Docum/`](Docum/): documents

| File | What it is |
|---|---|
| [Project brief](Docum/RODIA_project_brief_EN.pdf) | why RODIA exists and what it must do |
| [Technical overview](Docum/RODIA_technical_overview_EN.pdf) | requirements for each part of the board |
| [Connections](Docum/RODIA_connections_EN.pdf) | diagram of what connects to the microcontroller and how |
| [Simulation report](Docum/RODIA_simulation_report_EN.pdf) | what RODIA should be able to measure on a rocket, drone and RC car |
| [`source/`](Docum/source/) | LaTeX sources, images and the 3D sketch |

### [`KiCad/`](KiCad/): schematics and PCB

| Folder | What it is |
|---|---|
| [`RODIA/`](KiCad/RODIA/) | **the current board**; open `RODIA.kicad_pro` |
| [`RODIA_Pathfinder/`](KiCad/RODIA_Pathfinder/) | the previous board (PCB2.3), for comparison; open `Test.kicad_pro` |

### [`Parts_pick/`](Parts_pick/): why each part was chosen

Notes from a [Claude skill](.claude/skills/rodia-part-picker/SKILL.md) that helps pick the components: one file per block with the requirements, candidates, decision and open questions. Start with its [index](Parts_pick/README.md).

### [`Simulations/`](Simulations/): simulations of the rocket, drone and RC car

| Folder | What it is |
|---|---|
| [`sim/`](Simulations/sim/) | the Python code |
| [`inputs/`](Simulations/inputs/) | input data: car parts, motor thrust, bumper |
| [`results/`](Simulations/results/) | highest values of every situation |
| [`tests/`](Simulations/tests/) | checks of the models |
| [`videos/`](Simulations/videos/) | videos of the simulations |
