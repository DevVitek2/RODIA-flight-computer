# RODIA: context for part picking

Read this before picking any component. It says where RODIA will be used and what that means for parts, so a
proposal can be judged against real use, not only the written requirements.

Lines marked **TBD** are still open: ask Vit when a decision depends on them, then fill them in here.

## Where the context comes from

**Most of it comes from the `Docum/` folder of this repo.** Read the relevant section there before every block:

- `../Docum/RODIA_project_brief_EN.pdf`: motivation and the board-level requirements.
- `../Docum/RODIA_technical_overview_EN.pdf`: the requirements and example components for each functional block
  (microcontroller, power circuit, sensors, connections). This is the main input for part picking.

The PDFs are the current version; the `.tex` sources in `../Docum/source/` may be behind.

**The project's repos are on Vit's GitHub (`DevVitek2`):**

| Repo | What it holds | Local copy |
|---|---|---|
| [RODIA-flight-computer](https://github.com/DevVitek2/RODIA-flight-computer) | this board: `Docum/`, `KiCad/`, `Parts_pick/` | `~/kicad/RODIA` |
| [RODIA-Pathfinder-flight-computer](https://github.com/DevVitek2/RODIA-Pathfinder-flight-computer) | the previous iteration (PCB2.3): schematic, PCB, datasheets, test videos | `/sklad/vit/RODIA-Pathfinder` |
| [Manhattan-Rockets-Trinity](https://github.com/DevVitek2/Manhattan-Rockets-Trinity) | the Trinity rocket that RODIA flies in | — |
| Highly-modified-rc-car (private) | the RC car test platform | `~/RC_car` |

## What RODIA is

A development board for RC and drone avionics. It carries its own IMU and barometer, which keep working beyond the
limits of a drone flight controller (about ±24 g and ±2000 °/s). It connects to a drone flight controller and to
standard drone peripherals through their usual connectors. The drone hardware does what it is good at; RODIA does
what the drone system was never designed for: high-g and fast-spin sensing, logging, pyro and servo deployment.

## Where it will be used

| Platform | What RODIA does there | What it means for parts |
|---|---|---|
| **Trinity rocket** (Manhattan Rockets) | High-g IMU + baro next to the flight controller (MicoAir H743 V2, ArduPilot, BMI088 ±24 g), SD logging, pyro channel, servo for parachute deployment. Trinity can take off as a drone and air-start its motor. | Shock and vibration during boost; acceleration above ±24 g; fast spin; brownout during pyro firing must not reset the MCU; the SD card must not fall out. |
| **RC car test platform** (WLtoys 144001, heavily modified) | Test vehicle for the avionics: mounted on a 3D-printed bay above the car, drives, logs, and the log is analysed afterwards. Pathfinder was tested this way. | Small **2S** battery; constant vibration; hard knocks; servos with larger loads are relevant here (steering, other actuators). |
| **Drones** | Add-on board next to a drone FC: shares GPS, ELRS and FC UART, runs custom code. | Standard 30.5 × 30.5 mm stack mount; JST-SH connectors; 2S–6S packs; low weight. |
| **Companion computer** | A Raspberry Pi (or another SPI device) on the SPI port, RODIA as SPI slave. | Decided: it connects over **SPI**. Not decided: which model, and whether RODIA powers it (Zero 2 W ≈ 0.5–1 A peak vs. Pi 4/5 ≈ 3 A+). Treat the 5 V rail size as an open choice and raise it when picking the 5 V buck. |

## Electrical environment

- **Battery:** 2S to 6S LiPo (6.0–25.2 V), XT30 connector. Spikes above 25.2 V must be survived (TVS, regulators
  rated for ≥ 36 V input).
- **Typical packs:** RC car **2S or 3S**; Trinity rocket and drones **6S**. So the design point is 6S (25.2 V max),
  but everything must still work on 2S (6.0 V empty): check buck dropout and servo/5 V rails at the low end too.
- **Servos:** on their own buck rail, sized for their **stall** current.
  - Rocket: **two servos** on Trinity (Vit, 2026-12-21): one deploys the arms, one deploys the parachute. Small
    servos that only release something: micro class, about 1 A stall (arms servo load to confirm).
  - RC car: possibly **steering**; that servo is not chosen yet. A steering servo can be standard 6 V or HV 7.4 V
    with 2–5 A stall, so whether RODIA should drive it is the main open question for the servo buck.
  - Number of outputs: **4** (Vit, 2026-12-22).
  - When picking the servo buck, show what each option allows (rocket-only vs. also RC car steering).
- **Pyro:** **3 channels** (Vit, 2026-12-22): drop the motor tube, open the arms by cutting a string, third =
  parachute backup (or air-start ignition, open). **e-match**, as on Pathfinder. Fed straight from the battery, so up to 25.2 V instead of Pathfinder's
  lower voltage: this needs a different circuit (MOSFET ≥ 40 V, gate driver, gate pull-down). An e-match of about
  1–2 Ω across 25 V draws a large current spike, so check MOSFET pulse current, trace width and whether a series
  resistor or current limit is wanted.
- **Peripherals on 5 V:** GPS (often with a compass on I²C), ELRS receiver, optionally a Raspberry Pi.
- **USB-only power** must be enough to program and test the avionics (peripherals < about 3 W); servo rail and pyro
  stay dead without a battery.

## Physical constraints

- Board outline 30.5 × 30.5 mm mounting pattern; may grow to 36 × 36 mm if it does not fit.
- Mounting holes H1–H4 (Vit, 2026-12-30): 4 mm, `MountingHole:MountingHole_4mm`, for M3 screws with rubber grommets, at
  ±15.25 mm from the board centre. Same as the MicoAir H743 V2, whose board is 36 × 36 mm.
- Every gram counts on the rocket and drones; prefer small packages when the price and availability are equal.
- Shock: no spring-eject SD socket, no heavy parts held only by their solder joints, no tall unsupported electrolytic
  capacitors if a polymer or ceramic alternative exists.

## Manufacturing

- Assembled by **JLCPCB**. Every part needs an LCSC number and must be **in stock**.
- **Basic** parts are preferred: each different Extended part adds a loading fee to the order.
- Pathfinder was hand-soldered (two boards, both working). Parts that can still be reworked by hand (no tiny BGA)
  are a plus, not a requirement.

## Parts known from RODIA Pathfinder (PCB2.3)

Checked first for every block: if one of these still meets the spec, it is the first candidate.
Source: `~/kicad/RODIA Pathfinder/middle - Main - Trinity rocket /PCB2.3_RODIA_Pathfinder/Test.kicad_sch`
(no LCSC numbers stored there yet).

| Part | Role on Pathfinder | Footprint |
|---|---|---|
| RP2040 | MCU (RODIA moves to RP2350/RP2354) | QFN-56 7×7 |
| W25Q128JVS | 16 MB QSPI flash | SOIC-8 5.3 mm |
| Abracon ABM8-272-T3, 12 MHz + 2 × 15 pF (from Raspberry Pi's RP2040 minimal design) | MCU clock | 3225 4-pin |
| NCP1117-3.3 | 3.3 V LDO | SOT-223 |
| BMP388 | barometer | Bosch 2 × 2 mm LGA (own library `BMP388`) |
| AO3400A | N-MOSFET, pyro switch (30 V: **too low** for RODIA's ≥ 40 V rule) | SOT-23 |
| Schottky diodes (D2, D3) | power OR-ing: D2 USB VBUS → rail, D3 battery → rail (D3 also blocks a reversed battery for the logic) | SMA |
| Diodes D1, D4: generic "D" in the schematic; **TVS** per PCB2_documentation.txt (exact type unknown) | D1 across USB VBUS, D4 across the battery input (cathode to +, anode to GND) | SMB |
| USB-C 16-pin (HCTL HC-TYPE-C-16P-01A) + 5.1 k CC resistors | USB 2.0 | — |
| XT30UPB-M | battery and pyro connector | own library `XT30UPB-M` |
| KMR2 push buttons | BOOT, RESET | `SW_Push_1P1T-SH_NO_CK_KMR2xxG` |
| Ferrite bead, 0805 LED | filtering, power LED | 0805 |
| Passives | 100 nF / 10 µF / 1 µF caps 0402; resistors 0402 and 0603 | — |

Own symbol/footprint libraries live in `~/kicad/libs` (also ESP32-S3-WROOM-1, MPU-6050, SN74LVC1T45, KMR211).

## Lessons from Pathfinder and Trinity

- Pathfinder's sensors clipped at ±8 g and its barometer filter lagged about 0.12 s; the rocket needs more range and
  less lag. This is the main reason RODIA exists.
- Pathfinder's header silkscreen labels were off by two GPIOs: check connector pin labels against the netlist.
- Shocks and vibration are normal on every platform, not an edge case.

## Ideas worth raising during part picking

Points where a slightly bigger or different part could open a new use. Bring them up when the matching block is
being decided:

- A servo buck with more current headroom → stronger servos on the RC car, or several deployment servos.
- A stronger 5 V logic rail → a Raspberry Pi 4/5 instead of a Zero.
- Pyro MOSFET and trace sized for nichrome, not only e-matches.
- Spare UART / solder pads → future peripherals (telemetry radio, camera control).
