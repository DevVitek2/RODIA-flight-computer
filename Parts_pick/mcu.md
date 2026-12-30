# MCU, flash, crystal
Status: in discussion (MCU decided 2026-12-17; log flash, crystal, core regulator inductor open)

## Agreed spec
| Requirement | Source | Value |
|---|---|---|
| Family | overview §2 | RP2350 / RP2354 |
| FPU | overview §2 | Cortex-M33 single-precision FPU |
| UARTs | overview §2, §5.1 | 4 (2 hardware + 2 PIO) |
| GPIO | GPIO budget below | ≥ 36 + spare edge pads → B variant (48 GPIO) |
| ADC inputs | overview §2, §3 | ≥ 3 (VBAT, pyro continuity, rail sense) |
| Firmware flash | discussion | in package (RP2354), firmware only, no logging to it |
| Logging | discussion | microSD (main, raw data ~215 kB/s) + U3 W25Q128 as backup log (reduced, ~30 kB/s), see sd.md |
| Package | context.md | QFN, no BGA |

GPIO budget: UART ×4 = 8, I²C = 2, SPI slave (Pi) = 4, sensor SPI + CS + INT = 7–8, microSD (SPI/SDIO + CD) = 5–7,
servo PWM = 2–4, pyro fire + continuity = 2, VBAT/rail ADC = 1–2, LED = 3 → 34–40 pins, plus the log flash CS.

## GPIO assignment
Sensor buses. SPI A = hardware SPI1: ICM-45686 + barometer. SPI B = PIO: LSM6DSK320X alone, on 1 SENS2_SCK, 2 SENS2_MOSI,
3 SENS2_MISO (split by Vit 2026-12-30, so one faulty sensor cannot block both IMUs). CS and INT pins did not change:

| GPIO | Net | GPIO | Net | GPIO | Net |
|---|---|---|---|---|---|
| 8 | SENS_MISO | 11 | SENS_MOSI | 14 | IMU1_INT |
| 9 | IMU1_CS | 12 | IMU2_CS | 15 | IMU2_INT |
| 10 | SENS_SCK | 13 | BARO_CS | 16 | BARO_INT |

microSD, connected 2026-12-29: 17 SD_CS, 18 SD_SCK, 19 SD_MOSI, 20 SD_MISO, 21 SD_CD (see sd.md).

Remaining pins, agreed 2026-12-29 (see connectors.md): 4 PI_MOSI, 5 PI_CS, 6 PI_SCK, 7 PI_MISO, 22 I2C_SDA, 23 I2C_SCL,
24/25 ELRS TX/RX, 26/27 GPS TX/RX, 28/29 FC TX/RX, 30/31 SPARE TX/RX, 32-35 SERVO1-4, 36/37 LED1/2, 47 LED3,
38/39 I2C2_SDA/SCL (pitot + spare I2C, PIO; 22/23 is only the GPS compass), 0 FLASH_CS1 (U3, was labelled GPIO0), 40 VBAT_SENSE,
41-43 PYRO1-3_SENSE, 44-46 PYRO1-3_FIRE. **No free GPIO** since 2026-12-30, so no spare
solder pads are needed.

Pin count from Docum/RODIA_connections_EN.pdf (2026-12-29): UART ×4 8, pyro 6, Pi SPI slave 4, servo 4, LED 3, I²C 2 (compass), VBAT 1, QSPI flash CS1 1 = 29; + sensors 9 + microSD over SPI with card detect 5 = 43; + second I²C (pitot, spare) 2 + second
sensor SPI 3 = **48 of 48** (2026-12-30).
Agreed: microSD on its own SPI bus (PIO), not shared with the sensors. SPI0 is kept for the Raspberry Pi (slave).

## Candidates
| Part | LCSC | Basic/Ext | Stock | Price @10 | Result |
|---|---|---|---|---|---|
| RP2354B | C39843328 | Extended | 5,738 | $1.47 | **chosen** |
| RP2350B | C42415655 | Extended | 5,628 | $1.20 | fallback: same pinout/footprint, needs external QSPI flash |
| RP2354A | C41378174 | Extended | 13,600 | $1.25 | rejected: 30 GPIO, 4 ADC |
| RP2350A | — | — | — | — | rejected: 30 GPIO, 4 ADC |

Stock and prices: live from jlcsearch / LCSC, 2026-12-17.

## Decision
RP2354B · C39843328 · `Package_DFN_QFN:QFN-80-1EP_10x10mm_P0.4mm_EP3.4x3.4mm` · U1
(footprint checked against datasheet Fig. 150: 0.40 mm pitch, 3.40 × 3.40 mm EP)

Why: RP2350-family MCU with FPU, 48 GPIO, 8 ADC; in-package 2 MB flash keeps firmware off the logging path.

Needs around it (RP2350 datasheet):
- Core regulator: 3.3 µH polarity-marked inductor (RPi recommends Abracon AOTA-B201610S3R3-101-T, JLCPCB/LCSC C42411119, stock 0 on 2026-12-30),
  2 × 4.7 µF, 33 Ω + 4.7 µF on VREG_AVDD (Fig. 22). Alternative in Fig. 22: external 1.1 V on DVDD.
- 12 MHz crystal: RPi recommends Abracon ABM8-272-T3 (CL 10 pF, ESR ≤ 50 Ω, Table 629), **not on JLCPCB**; load caps
  and damping resistor per Pico 2 schematic.
- USB_DP/DM 27 Ω series resistors.
- IOVDD / DVDD decoupling; QSPI_IOVDD must be 3.3 V on RP2354 (§14.9).
- BOOTSEL button on QSPI_SS, RESET button on RUN.

Datasheet: ../Datasheets/mcu/rp2350-datasheet.pdf (the RP2350 datasheet, covers RP2354)
Reference designs in ../Datasheets/mcu/: hardware-design-with-rp2350.pdf, RP2350B-minimal/ (Raspberry Pi's KiCad
minimal design, R4), RP2040-minimal-pathfinder/ (the RP2040 minimal design used for Pathfinder)

Datasheet facts that shaped the decision:
- RP2354 = RP2350 die + stacked W25Q16JVWI (2 MB), same pinout as RP2350 (§14.3).
- During flash program/erase the QMI is in direct mode and XIP accesses return a bus error (§5.4.8): logging to the
  firmware flash (internal or on the QSPI bus) stalls code. Hence a log flash on a normal SPI bus.
- Erratum RP2350-E9 (GPIO leakage/pull-down) affects only stepping A2, fixed in A3 (Appendix C/D).
- Ambient −40 to +85 °C (§14.9); LCSC listing says −20 °C, which is wrong.
- USB is Full Speed 12 Mb/s: SD log download over USB mass storage ~0.5–1 MB/s (estimate).

## What to take from the RP2350B minimal design (R4-S1)
The RP2354B is the same die and pinout. The minimal design itself covers it: "If using RP2354 (internal flash),
remove R10. R9 can be fit to use U3 as secondary memory."

| Minimal design | What | RODIA |
|---|---|---|
| C2, C12–C18, C20, C21 (100 nF) + C5, C19 (10 µF) | 3.3 V decoupling (IOVDD, QSPI_IOVDD, ADC, USB) | copy |
| C8, C10, C11 (100 nF) | DVDD (1.1 V) decoupling | copy |
| R3 33 Ω + C9 4.7 µF | VREG_AVDD filter | copy |
| L1 3.3 µH (AOTA-B201610S3R3-101-T), C6 4.7 µF (VIN), C7 4.7 µF (COUT) | internal core buck | AOTA approved by Vit 2026-12-30 |
| X1 ABM8-272-T3 + C3, C4 15 pF + R2 1 kΩ (XOUT) | 12 MHz crystal | copy topology; crystal not on JLCPCB |
| R7, R8 27 Ω | USB D+/D− series | copy |
| SW1 + R6 1 kΩ to QSPI_SS | BOOTSEL | copy (KMR2 switch as on Pathfinder) |
| SW2 + R4 1 kΩ on RUN | RESET | copy |
| J4 JST-SH 3-pin (SM03B-SRSS-TB) | SWD (Raspberry Pi debug connector) | candidate for the SWD header |
| U3 W25Q128 + R10 0 Ω (QSPI_SS) / R9 0 Ω (GPIO0 = CS1), R1 DNP | boot flash | not needed on RP2354; keep footprint + R9/R10 as the RP2350B fallback? |
| U4, R11, R13, C22 (all DNP) | 2nd flash/PSRAM on CS1 | no |
| U2 NCP1117, C1, J1 micro-USB | power, USB | no: own power and USB-C blocks |
| J2, J3, MH1–4 | headers, holes | no |

## In the schematic
**2026-12-18, afternoon:** Vit rebuilt the MCU circuit from the minimal design (RPi symbols, minimal-design
reference numbers). All parts except L1 now carry LCSC / MPN / Manufacturer / Block / Why and standard KiCad
footprints; RPi vendor fields removed.

| Ref | Part | LCSC | Footprint | Fit |
|---|---|---|---|---|
| U1 | RP2354B | C39843328 (Ext) | `Package_DFN_QFN:QFN-80-1EP_10x10mm_P0.4mm_EP3.4x3.4mm` | yes |
| X1 | Hosonic E3SB12E00004KE 12 MHz, CL 20 pF, ESR ≤ 50 Ω, −30…+85 °C | C2757519 (Ext) | `Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm` | yes |
| C3, C4 | 33 pF C0G | C1562 | 0402 | yes |
| R2 | 1 kΩ (XOUT damping) | C11702 | 0402 | yes |
| SW1 (BOOTSEL) + R6, SW2 (RUN) + R4 | C&K KMR231GLFS (3 N) + 1 kΩ | C99271 (Ext) + C11702 | `RODIA:SW_Push_1P1T-SH_NO_CK_KMR2xxG_4pads` | yes |
| U3 | Winbond W25Q128JVSIQ | C97521 (Basic) | `Package_SO:SOIC-8_5.3x5.3mm_P1.27mm` | **yes** (extra 16 MB on CS1) |
| C2, R1, R9 | 100n, 10k, 0 Ω | C307331, C25744, C17168 | 0402 | **yes** |
| R10 | 0 Ω | C17168 | 0402 | **DNP** (RP2350B fallback only) |
| decoupling, VREG filter, USB 27 Ω | see passives.md | | | yes |
| L1 | AOTA-B201610S3R3-101-T | C42411119 | `Inductor_SMD:L_Abracon_AOTA-B201610S` | decided 2026-12-30 |

KMR2 footprint: the minimal-design switch symbol has 4 pins (1/2 and 3/4 shorted pairs), KiCad's KMR2xxG footprint
has pads 1, 1, 2, 2, SH. The project library `KiCad/RODIA/libs/RODIA.pretty` (new `fp-lib-table`) holds a copy with pads
renumbered 1, 2, 3, 4, SH; geometry identical to Pathfinder's. SH (ground terminal) unconnected, as on Pathfinder.

Crystal: Pathfinder's ABM8-272-T3 is not on JLCPCB. Candidates (live 2026-12-18): Hosonic E3SB12E00004KE C2757519
(chosen; Ext, 2,245 pcs, ESR 50 Ω max, CL 20 pF, ±10/±10 ppm, −30…+85 °C); YXC X322512MSB4SI C9002 (Basic,
258,345 pcs, rejected: ESR 80 Ω max > 50 Ω RP2350 limit); 3Y012000VP oscillator C19725353 (Ext, kept as plan B,
−40 °C, no load caps). Load caps 2 × (20 − ~2.5 pF stray) ≈ 35 → 33 pF. RPi: a different crystal must be checked
over temperature → cold test on the first prototypes.

Buttons: Vit chose KMR231GLFS (3 N, 150k cycles, 3,456 pcs) over Pathfinder's KMR211GLFS (1.2 N, 257 pcs) so
vibration on the rocket / RC car does not press RESET or BOOTSEL.

Flash, Vit 2026-12-18: fit it (U3 + C2 + R1 + R9 = extra 16 MB on XIP CS1 / GPIO0), remove it only if board space
runs out; R10 stays DNP. Noted on the sheet under "MCU".

**Earlier (2026-12-17) reference list:**
**2026-12-18:** Vit copied the minimal design 1:1 to check it (connectivity identical to RPi's, 164 pins compared),
then cleared the sheet to rebuild the MCU circuit part by part. The schematic now holds only U1 (RODIA:RP2354B,
C39843328). The table below is the 2026-12-17 version, kept as the reference list of what the MCU needs.

Copied from the RP2350B minimal design, keeping its reference numbers so each part can be traced back
(renumber at final annotation). Symbols: U1 and U3 use Raspberry Pi's symbols from the minimal design, in the
project library `KiCad/RODIA/libs/RODIA.kicad_sym` (pin map checked against KiCad's RP2350B: identical); footprints are
standard KiCad. Connections by net labels.

| Ref | Value | Net | Status |
|---|---|---|---|
| U1 | RP2354B | — | decided, C39843328 |
| C12–C18, C20, C21 | 100n 0402 | +3V3 | LCSC in passives round |
| C5, C19 | 10u 0805 | +3V3 | LCSC in passives round |
| C6 | 4.7u 0402 | +3V3 (VREG_VIN) | LCSC in passives round |
| C8, C10, C11 | 100n 0402 | +1V1 | LCSC in passives round |
| C7 | 4.7u 0402 | +1V1 | LCSC in passives round |
| R3 + C9 | 33 Ω + 4.7u | VREG_AVDD filter | LCSC in passives round |
| X1, C3, C4, R2 | 12 MHz, 15p, 15p, 1k | XIN / XOUT / XTAL_R | X1 = ABM8-272-T3 placeholder, substitute open |
| R7, R8 | 27 Ω | USB_DP_MCU→USB_D+, USB_DM_MCU→USB_D− | USB_D± go to the USB block |
| SW1 + R6 | KMR2 + 1k | BOOTSEL on QSPI_SS | KMR2 LCSC open |
| SW2 + R4 | KMR2 + 1k | RESET on RUN | KMR2 LCSC open |
| J4 | JST-SH 3-pin | SWD (SWCLK, GND, SWDIO) | Block = Connectors, confirm there |
| U3 | W25Q128JVSIQ | QSPI, FLASH_SS | **DNP**, C97521 (Basic), optional |
| C2, R1, R9, R10 | 100n, 10k, 0, 0 | U3 support | **DNP** |
| L1 | — | VREG_LX | placed, AOTA-B201610S3R3-101-T; VREG_LX → L1 → +1V1 |

Optional flash rules (also as a note on the schematic): RP2350B fallback = U3 + C2 + R10; RP2354B + extra memory
= U3 + C2 + R9 (+R1); never R10 with RP2354B + U3; never R9 and R10 together. U3/C2/R1/R9/R10 can be dropped
from the layout if space is short.

ERC: only expected errors (unassigned GPIOs, power pins not driven until the power block exists, VREG_LX/FB open).

## Discussion
- Vit: can everything go to flash instead of SD? → Claude: 16 MB holds ~9 min at ~30 kB/s; RP2354's 2 MB only
  ~30–60 s. W25Q128JV page program 0.4 ms typ / 3 ms max per 256 B → ≥ 85 kB/s worst case; erase is slow
  (4 kB sector 45–400 ms), so erase on the pad before launch. Both media are fast enough; they differ in robustness:
  SD contacts can bounce under shock and FAT can corrupt on power loss; soldered flash cannot fall out.
  → Decision: SD as main log + separate SPI log flash as shock-proof backup. Both readable over USB (mass storage).
- Vit: RP2350B or RP2354B → RP2354B.
- Claude: "Have you considered" JLCPCB lists the RP2354B under Global Sourcing Parts (may need pre-ordering); RP2350B is
  pin-identical → proposed an unpopulated SOIC-8 QSPI flash footprint as fallback. → Vit: yes, include it (same
  W25Q128JVSIQ as Pathfinder), note that it can be dropped if space is short. The minimal design's R9/R10 jumpers
  make one footprint serve both chips.
- Vit: use the same symbols as the minimal design → done (project library RODIA).
- Requirement change: logging gets a separate SPI log flash in addition to microSD; overview §5.2 mentions only the SD
  (overview updated: no, asked).

## Open questions
- Crystal: cold test of X1 (−30 °C rating) on the first prototype.
- SWD connector (J4, JST-SH 3-pin): LCSC in the connectors round.
- L1 stock: 0 at LCSC on 2026-12-30 → order early (DigiKey, ~10 pcs in January). Fallback: consigned part or
  external 1.1 V DVDD.
- Check the JLCPCB order flow for the Global Sourcing RP2354B.
