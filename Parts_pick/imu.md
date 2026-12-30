# IMU
Status: decided, drawn and connected to the MCU 2026-12-29

## Decision (Vit, 2026-12-29)
| Role | Part | LCSC | Datasheet |
|---|---|---|---|
| IMU 1: precise, ±32 g, ±4000 °/s | TDK ICM-45686 | C22459454 | ../Datasheets/sensors/ICM-45686.pdf |
| IMU 2: high-g, ±320 g (plus its own ±16 g low-g), ±4000 °/s | ST LSM6DSK320X | C53025794 | ../Datasheets/sensors/LSM6DSK320X.pdf |

Sampling: ICM at 6.4 kHz, ST at 7.68 kHz, raw data logged (~215 kB/s with both ST accelerometers; mcu.md still says ~30 kB/s).
Stock 2026-12-29: ICM 4,610; ST only 116 (172 two days earlier), so buy the ST chips early.

## Schematic (box IMU, 2026-12-29)
Symbols are our own, drawn from the datasheet pin tables, in KiCad/RODIA/libs/RODIA.kicad_sym.
Footprint for both: `Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y` (checked against both package drawings).

| Ref | Part | Note |
|---|---|---|
| U201 | ICM-45686 | Figure 10 (p. 34). RESV pins 2, 3, 7, 10, 11 left open (allowed, pp. 27-30) |
| U202 | LSM6DSK320X | Figure 27 (p. 47), mode 1. SDx, SCx to GND; OCS_aux, SDO_aux open |
| C201-C204 | 100 nF, C307331 | one at VDD and one at VDDIO of each IMU |
| R201, R202 | 10 kΩ, C25744 | pull-up on each chip select: the RP2354B pulls its pins low at reset, which would select every sensor |

Two SPI buses (Vit, 2026-12-30; before that one shared bus): U201 + barometer on SPI1, U202 alone on a PIO SPI. If one
sensor blocks its bus, one IMU still works. Both still share the 3.3 V supply. GPIOs in mcu.md. INT2 of both IMUs is not connected.
U202 bus clock at most 10 MHz (limit of the ST chip).

## Main idea: the two IMUs complement each other (Vit, 2026-12-27)
The two IMUs are not copies of each other. They share the job:

| Sensor | Job |
|---|---|
| IMU 1: precise, about ±32 g | fine vibrations, normal motion, trajectory |
| IMU 2: with a high-g accelerometer, ≥ ±100 g | shocks that clip IMU 1: crashes, parachute opening, hard boost |

Where their ranges overlap, they check each other: if both show an event, it was probably real motion and not a
sensor fault. Different manufacturers, so they do not share the same failure modes (overview §4).

## Agreed spec
| Requirement | Source | Value |
|---|---|---|
| Number | overview §4 | 2, different types, ideally different manufacturers |
| Accelerometer range | overview §4 + discussion | both > ±16 g; IMU 1 about ±32 g; IMU 2 ≥ ±100 g |
| Gyroscope range | overview §4 | both ≥ ±4000 °/s |
| Accelerometer noise (low-g) | discussion | ≤ 110 µg/√Hz (raised from 100 on 2026-12-29: the ICM has 110 at ±32 g) |
| Bus | overview §4 (updated 2026-12-30) | separate SPI bus for each IMU |
| Supply | power.md | 3.3 V rail |

Proposed by Claude, not yet confirmed by Vit:
| Requirement | Value |
|---|---|
| Gyroscope noise | ≤ 5 mdps/√Hz |
| Usable bandwidth | ≥ 1.5 kHz |
| Timestamps | ≤ 10 µs error, one data-ready line per IMU |

## Candidates
Stock and prices from JLCPCB 2026-12-27.

| Part | LCSC | Basic/Ext | Stock | Price @10 | Result |
|---|---|---|---|---|---|
| TDK ICM-45686 (±32 g, ±4000 °/s) | C22459454 | Ext | 4,717 | $6.90 | **chosen**, IMU 1 |
| ST LSM6DSK320X (±16 g and ±320 g, ±4000 °/s) | C53025794 | Ext | 172 | $5.25 | **chosen**, IMU 2, low stock |
| ST LSM6DSV320X (±16 g and ±320 g, ±4000 °/s) | C26633007 | Ext | 3 | $12.79 | overview example, not enough stock |
| Bosch BMI088 (±24 g, ±2000 °/s) | C194919 | Ext | 7,275 | $5.14 | rejected: gyro range too low |
| ST LSM6DSV16X (±16 g, ±4000 °/s) | C5267406 | Ext | 2,710 | $2.48 | rejected: accelerometer not above ±16 g |

## Discussion
- Vit wants RODIA to be a precise measuring device: reconstruct the whole trajectory and study effects such as vibration.
- Range (largest value before clipping) and sensitivity (smallest visible value, set by noise) are separate limits.
  Vibration needs both: a = (2πf)²·x, so 0.1 mm at 500 Hz is already about 100 g.
- Trajectory accuracy depends mainly on calibration (bias, tilt, gyro scale), not on noise.
- Advantage over a drone FC: range, two different IMUs, raw data with exact timestamps, calibration; not lower noise.
- Simulation report, 16 normal situations: ±16 g covers 10, ±32 g covers 14, ±320 g covers all 16. Normal launch peaks at 23.5 g.

## Open questions
- Confirm the three proposed values above.
- Check ST's pad recommendation (TN0018) before the layout.
- LSM6DSK320X: the datasheet gives the digital filter cutoff (LPF1: ODR/2), but no overall sensor bandwidth was found.
- ICM-45686: low-pass filter can be bypassed or set to ODR/4 (1.6 kHz at 6.4 kHz) and lower. With the anti-alias filter on,
  the real bandwidth is in the user guide AN-000365 (not checked yet).
