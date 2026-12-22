# Findings and arguments

Research results and ready-made arguments about RODIA: answers to questions that people (reviewers, the drone
company, competition judges) are likely to ask. One section per topic, newest at the bottom. Each one gives the
short answer first, then the details and sources, so it can be reused in documents and talks.

---

## Why an RP2354B and not an STM32?
*2026-12-18*

**Short answer:** RODIA is not a flight controller; it is a programmable companion that sits next to the drone FC
and does what the FC cannot. For that role the RP2354B is the better choice: flexible I/O through PIO, very easy
programming (even MicroPython), deterministic logging on two cores, and a low price. Drone firmware support for the
chip is growing too.

**Ready-to-use answer:**
> "RODIA isn't a flight controller; it's a programmable companion next to your FC. That's why it uses the
> RP2354B: flexible I/O through PIO, easy programming even in MicroPython, deterministic logging on two cores,
> and a low price. Its drone firmware support is growing too (Betaflight since 2025.12, ArduPilot port in
> progress)."

### Benefits for the user

| Benefit | Why it matters for RODIA |
|---|---|
| **PIO** (12 state machines) | Any pin can become a UART, SPI, SDIO or an unusual protocol (inverted SBUS, DShot, custom sensors). RODIA's 4 UARTs, spare SPI and SDIO card come from it, and users can turn the spare solder pads into whatever interface they need. An STM32 is much less flexible here. |
| **Easy programming** | The boot ROM shows the board as a USB drive: drag a firmware file onto it. It cannot be bricked; no programmer or drivers are needed. Runs Arduino, MicroPython and the C SDK, so a rocket team can write deployment logic in MicroPython. |
| **Two cores** | One core reads sensors, fuses and logs at a fixed rate; the other handles the FC, GPS and Pi. Logging timing stays stable when communication is busy. |
| **Price** | About $1.20 with 2 MB flash inside the package. An STM32H7 costs several times more. |
| **Documentation** | Open reference designs and a large community from the Pico boards. Vit has already built and tested RODIA Pathfinder on the RP2040. |

### Slower chip, but two cores: is that a problem? (2026-12-20)

**Short answer:** yes, the RP2354B is slower than an STM32H7, roughly half the total compute. RODIA does not need
H7-level compute, because the flight controller runs the heavy firmware. What the second core gives RODIA is
**structure and safety, not speed**, and that is a benefit of RODIA itself worth mentioning in the final work.

**Ready-to-use answer:**
> "RODIA doesn't compete with an H7 flight controller, it complements it. Its two cores keep the safety-critical
> loop separate from logging and communication, and one core can supervise the other."

| | RP2354B | STM32H743 |
|---|---|---|
| Cores | 2× Cortex-M33 @ 150 MHz | 1× Cortex-M7 @ 480 MHz |
| Work per MHz | ~4 CoreMark/MHz | ~5 CoreMark/MHz (dual-issue core) |
| Total, rough | ~2 × 150 × 4 ≈ 1200 | ~480 × 5 ≈ 2400 |
| FPU | single precision (double precision only accelerated, slower) | single and double precision |
| RAM | 520 kB | ~1 MB |

The CoreMark/MHz values are rough typical figures for the cores, not measured on these chips; use them only to show
the order of magnitude. Two cores do not add up into one faster core: a single calculation runs on one core only.

**Why the speed is enough:** the H7 needs its power because it runs all of ArduPilot (large double-precision EKF,
navigation, mission logic, many drivers). RODIA's own job is two IMUs and a barometer at about 1 kHz, a small fusion
filter, logging and pyro logic, which uses only a fraction of one M33 core.

**What the two cores give RODIA:**
1. **Critical work separated from slow work.** Core 0 runs sensors, fusion and pyro decisions with hard timing.
   Core 1 runs SD logging and the links to the FC, Raspberry Pi, ELRS and GPS, which have unpredictable delays
   (an SD card can pause for hundreds of ms). They cannot block each other. A single-core chip needs an RTOS and
   careful priorities to get the same separation.
2. **One core supervises the other.** Core 1 can check that core 0 is alive and that its decisions make sense
   before a pyro channel fires: cheap built-in redundancy that fits the dual-IMU design.
3. **PIO on top of the cores.** The 12 PIO state machines handle extra UARTs, SDIO, DShot or LED protocols without
   using CPU time; they are not counted in the MHz numbers.
4. **Simple programming.** Starting the second core is one call in the Pico SDK (`multicore_launch_core1()`); no
   RTOS is needed.

**Where the H7 still wins:** raw compute, hardware double precision, more RAM. If RODIA had to run full ArduPilot
itself, the H7 would be the right chip; that is not RODIA's role.

### Overclocking: extra speed in reserve (2026-12-20)

**Short answer:** the RP2350 can be overclocked to about 300 MHz, roughly **2× faster**, which puts it in the same
ballpark as the STM32H743 (~2400 in the rough comparison above). RODIA flies at the guaranteed 150 MHz anyway; the
overclock is a reserve for experiments and future versions, not something the flight relies on.

**Ready-to-use answer:**
> "If more speed is ever needed, the RP2350 runs at about twice its rated clock in community tests. We fly at the
> guaranteed 150 MHz, because a board that fires pyro charges must run where the manufacturer guarantees it."

| Clock | Voltage | Source / status |
|---|---|---|
| 150 MHz | standard | Official rating; what RODIA flies at |
| ~300 MHz | ~1.25 V | Community guidance: conservative recommended maximum |
| 312 / 420 MHz | 1.1 / 1.3 V | Pimoroni: highest clocks found, not long-run stability tests |
| 800+ MHz | high, heavy cooling | Pimoroni record attempt; 840 MHz was not stable for long (heat) |

**Limits:**
- Code running from RAM speeds up almost in proportion to the clock. Code running from flash gains less, because
  the flash chip has its own speed limit.
- PIO timing, the flash clock divider and some peripherals depend on the clock and must be recalculated (the SDK
  handles most of it, but check).
- Not guaranteed: every chip differs, and a chip that is stable on the desk may not be in a hot electronics bay, at
  −20 °C at altitude or after boost vibration. Higher voltage means more heat and power and possibly shorter life.

**Decision:** fly at 150 MHz. Overclock only on the bench or for experiments. If a future version needs more speed,
use a moderate value (e.g. 200 MHz) and test it over the full temperature range first. Precedent: Raspberry Pi later
officially qualified the older RP2040 for 200 MHz (up from 133 MHz); a similar official step for the RP2350 would be
the safe route (none seen as of 2026-12-20).

**Sources:**
- [Pimoroni: Overclocking Raspberry Pi Pico 2](https://learn-new.pimoroni.com/article/overclocking-the-pico-2)
- [DigiKey Maker.io: Overclocking Raspberry Pi Pico 2](https://www.digikey.com/en/maker/projects/overclocking-raspberry-pi-pico-2/d0e83fd7200f4d269464695370a60924)
- [Liliputing: RP2350 overclocked to more than 5× its original frequency](https://liliputing.com/raspberry-pi-rp2350-microcontroller-overclocked-to-run-at-more-than-5x-original-frequency/)
- [PicoADK firmware: OVERCLOCKING.md (≤ 300 MHz at 1.25 V)](https://raw.githubusercontent.com/DatanoiseTV/PicoADK-Firmware-Template/main/docs/OVERCLOCKING.md)
- [Tom's Hardware: RP2040 certified for 200 MHz](https://www.tomshardware.com/raspberry-pi/the-raspberry-pi-picos-rp2040-has-been-certified-for-200-mhz-clock-speeds-up-from-133-mhz)

### Drone firmware on the RP2350
- **Betaflight** officially supports the RP2350 since release 2025.12; the 2026.6 cycle continues the work.
- **ArduPilot** has a port in progress (first non-STM32 target in its ChibiOS HAL). Dev call 2026-10-07: a real
  flight controller (RPI_UAVFC) flies on it. Not in an official release as of 2026-12-18.
- RODIA itself cannot run them on purpose: it has no motor outputs or OSD, and its sensors and pins match no
  firmware target. Its job is to work next to the FC.

### Where an STM32 is better (say it honestly if asked)
- **Performance and memory:** STM32H743 at 480 MHz with 1 MB RAM vs. RP2350 at 150 MHz with 520 kB.
- **ADC:** the STM32 has a precise 16-bit ADC; the RP2350's 12-bit ADC is fine for battery voltage, not for
  precise measurement.
- **CAN bus:** the RP2350 has **no CAN**; the STM32H7/G4 have FDCAN built in. Professional drones increasingly use
  **DroneCAN** (GPS, ESC telemetry, power monitors).
- **Mature drone firmware:** ArduPilot's mature support is on STM32.

### Open idea: add CAN
A small external CAN-FD controller on SPI (e.g. MCP2518FD + transceiver) costs only 2 GPIO (chip-select +
interrupt) and can share the spare SPI bus. It would let RODIA speak DroneCAN with professional drone hardware and
removes the strongest argument for an STM32. **Not decided:** ask the drone company whether they use DroneCAN.

### Sources
- [Betaflight: RP2350 Lands in Betaflight](https://betaflight.com/blog/2025/10/10/RP2350%20Lands%20in%20Betaflight)
- [Betaflight 2026.6.0 RC1 (IntoFPV)](https://intofpv.com/t-betaflight-2026-6-0-release-candidate-1-now-available)
- [Betaflight 2025.12.1 release (IntoFPV)](https://intofpv.com/t-betaflight-2025-12-1-final-release-now-available)
- [ArduPilot EU Dev Call 2026-10-07](https://discuss.ardupilot.org/t/ardupilot-eu-dev-call-2026-10-07/145746)
- [ArduPilot EU Dev Call 2026-09-30](https://discuss.ardupilot.org/t/ardupilot-eu-dev-call-2026-09-30/145660)
- [ArduPilot EU Dev Call 2026-05-06](https://discuss.ardupilot.org/t/ardupilot-eu-dev-call-2026-05-06/143678)
- RP2350 datasheet, `../Datasheets/mcu/rp2350-datasheet.pdf` (peripheral list, Table 1)
