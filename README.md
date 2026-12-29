# RODIA

**Rocket Onboard Drone Interface Avionics**: a development board for RC and drone avionics that connects to drone flight controllers and standard drone peripherals. It builds on [RODIA Pathfinder](https://github.com/DevVitek2/RODIA-Pathfinder).

## Board concept

How RODIA is planned to look: a 36 × 36 mm two-sided board on the standard 30.5 × 30.5 mm drone flight-controller mounting pattern, built around the RP2354B microcontroller. This is a 3D concept sketch, not the PCB layout: sizes are realistic, positions are a first guess.

| Top side | Bottom side |
|---|---|
| ![RODIA concept, top side](Docum/images/RODIA_sketch_top.png) | ![RODIA concept, bottom side](Docum/images/RODIA_sketch_bottom.png) |

- **Top side:** drone FC and GPS connectors (JST-SH), USB-C, SWD debug, 3 pyro screw terminals, 3 × 4 servo pin header, battery solder pads (VBAT / GND, wired from the ESC like on an ESC), MCU, flash, barometer and three status LEDs (green, red, blue).
- **Bottom side:** Raspberry Pi SPI, spare SPI, ELRS, spare UART, I²C (pitot airspeed sensor), microSD, two IMUs of different types, power regulators and pyro MOSFETs.

The interactive version is [`Docum/RODIA_board_sketch_3D.html`](Docum/RODIA_board_sketch_3D.html): download it and open it in a browser to rotate the board and hover over parts for details (it loads three.js from the internet).

## Documents

| Document | Content |
|---|---|
| [Project brief](Docum/RODIA_project_brief_EN.pdf) | Motivation and requirements |
| [Technical overview](Docum/RODIA_technical_overview_EN.pdf) | Requirements and component choices per functional block |
| [Connections and interfaces](Docum/RODIA_connections_EN.pdf) | Diagram of every block connected to the RP2354B and the protocol it uses |

All three are standalone LaTeX files next to the PDFs (pdfLaTeX, no external figures).

Research results and arguments behind design choices (for example RP2354B vs STM32, two cores, overclocking) are collected in [`Parts_pick/findings.md`](Parts_pick/findings.md).

## Hardware

The KiCad project lives in [`KiCad/`](KiCad/).
