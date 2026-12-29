# Storage (microSD)
Status: decided, drawn and connected to the MCU 2026-12-29; 10 µF capacitor open

## Memory setup (Vit, 2026-12-29)
| Memory | Size | Job |
|---|---|---|
| Internal flash of the RP2354B | 2 MB | firmware, settings |
| W25Q128 U3 (CS1, GPIO0) | 16 MB | backup log, reduced data (~30 kB/s, ~9 min) |
| microSD | card | main log, all raw data (~215 kB/s, see imu.md) |

At the full 215 kB/s U3 would be full in about 78 s, so it only gets reduced data. No separate SPI log flash.

## Agreed spec
| Requirement | Source | Value |
|---|---|---|
| Card holding | overview §5.2 | push-pull, no spring eject |
| Card detect | Vit, 2026-12-29 | yes |
| Bus | mcu.md | SPI on its own bus (PIO), 5 pins with card detect |
| Mounting | context.md | surface mount, soldered shell |
| Stock | part picker | ≥ 1,000 |

## Candidates
Live from JLCPCB 2026-12-29, price @10.

| Part | LCSC | Basic/Ext | Stock | Price | Result |
|---|---|---|---|---|---|
| Hirose DM3D-SF | C719027 | Ext | 4,808 | $0.95 | **chosen** |
| Molex 1040310811 | C585350 | Ext | 33,955 | $0.54 | alternative: cheaper; vibration and holding-force data not found |
| Hirose DM3CS-SF (hinged lid) | C202111 | Ext | 4,363 | $0.94 | rejected: 14.1 × 13.8 mm, no KiCad footprint |

The shop listings say "no card detection" for these; the datasheets show a switch.

## Decision
DM3D-SF · C719027 · `Connector_Card:microSD_HC_Hirose_DM3D-SF` · J301
Why: push-pull with card detect; the datasheet states vibration (10–55 Hz, 0.75 mm, no break ≥ 100 ns) and that the card does not fall out.
Detect switch: open without a card, closed with one. DET_B is on GND, DET_A is SD_CD: low = card inserted.
Datasheet: ../Datasheets/storage/DM3D-SF.pdf (p. 2 ratings, p. 9 drawing)

## Schematic (box SD, 2026-12-29)
| Ref | Part | Note |
|---|---|---|
| J301 | DM3D-SF | socket |
| R301-R303 | 10 kΩ, C25744 | pull-ups on SD_CS, SD_MOSI, SD_MISO |
| R304, R305 | 10 kΩ, C25744 | pull-ups on DAT1, DAT2 (unused in SPI) |
| C301 | 100 nF, C307331 | at VDD (pin 4) |

GPIOs: 17 SD_CS, 18 SD_SCK, 19 SD_MOSI, 20 SD_MISO, 21 SD_CD. 17-20 are also a hardware SPI0 group (CSn, SCK, TX, RX), so the
card can run from PIO, or from SPI0 when no Raspberry Pi is used. SD_CD uses the MCU's internal pull-up.

## Open questions
- Extra 10 µF at the socket for the card's write bursts: **not on the schematic** (2026-12-29).
  - +3V3 already has about 25 µF: C110 10 µF (LDO), C19 10 µF and C6 4.7 µF (RP2354). The SD box has only C301 (100 nF).
  - The LDL1117 stability charts (Figures 20, 21) stop at 22 µF nominal. More is not shown to be unstable, only not covered.
  - Test on the first board: is +3V3 stable, and does it dip while the card writes?
  - If it dips: C302, 10 µF 0603, C96446 (same as C19), between +3V3 and GND right beside pin 4 of J301. Could be reserved
    as an empty, not fitted spot before the PCB is ordered.
- No shock rating in the datasheet: add a stop for the card on the 3D-printed mount, or tape.
- Layout: no traces in the two hatched areas under the socket (datasheet p. 9).
