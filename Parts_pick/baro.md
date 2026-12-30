# Barometer
Status: decided, drawn and connected to the MCU 2026-12-29

## Decision (Vit, 2026-12-29)
Bosch BMP581 · C5362283
Why: same range as the BMP388 from Pathfinder, about 8x less noise at the fastest setting (0.78 vs 6.6 Pa), so it needs
less filtering and has less delay; more stock and cheaper.
Datasheet: ../Datasheets/sensors/BMP581.pdf (SPI 4-wire connection: Figure 25, p. 47; pin table p. 46; land pattern p. 69)

## Schematic (box BARO, 2026-12-29)
| Ref | Part | Note |
|---|---|---|
| U203 | BMP581 | 4-wire SPI as in Figure 25; own symbol in KiCad/RODIA/libs/RODIA.kicad_sym |
| C205, C206 | 100 nF, C307331 | at VDD (pin 10) and VDDIO (pin 1) |
| R203 | 10 kΩ, C25744 | pull-up on the chip select, see imu.md |

Footprint: `RODIA:Bosch_LGA-10_2x2mm_P0.5mm_BMP581`, own, from Bosch's land pattern (p. 69), 0.2 mm between pads. No 3D model yet.
The Pathfinder BMP388 footprint was not reused: only about 0.12 mm between pads.
Shares the SPI bus with U201 (ICM-45686) only, since 2026-12-30; GPIOs in mcu.md.

## Agreed spec
| Requirement | Source | Value |
|---|---|---|
| Number | overview | 1, similar to the BMP388 used on Pathfinder |

## Candidates
Values from the Bosch datasheets; stock and price @10 from JLCPCB 2026-12-29.

| Part | LCSC | Stock | Price @10 | Noise ×1 / best, no filter | Result |
|---|---|---|---|---|---|
| Bosch BMP581 | C5362283 | 25,122 | $1.94 | 0.78 / 0.08 Pa | **chosen** |
| Bosch BMP388 | C779278 | 4,286 | $5.66 | 6.6 / 1.2 Pa | good enough, but noisier and more expensive |
| Bosch BMP390 | | 0 | | 3.7 / 0.9 Pa | rejected: no stock |

## Open questions
- Layout: no tracks, vias or solder mask under the sensor (p. 69).
