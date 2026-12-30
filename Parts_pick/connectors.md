# Connectors
Status: decided, drawn and connected to the MCU 2026-12-29; second I2C connector added 2026-12-30

## Decision (Vit, 2026-12-29)
JST-SH, 1.0 mm, side entry, original JST, the same family as on drone flight controllers. All Extended.
Footprints: `Connector_JST:JST_SH_SMxxB-SRSS-TB_1xxx-1MP_P1.00mm_Horizontal`. Stock and price from jlcsearch 2026-12-29.

| Ref | Connector | Part | LCSC | Stock | Price |
|---|---|---|---|---|---|
| J401 | Flight controller | SM04B-SRSS-TB | C160404 | 65,119 | $0.22 |
| J402 | GPS + compass | SM06B-SRSS-TB | C160405 | 76,574 | $0.90 |
| J403 | ELRS | SM04B-SRSS-TB | C160404 | | |
| J404 | Spare UART | SM04B-SRSS-TB | C160404 | | |
| J405 | Pitot | SM04B-SRSS-TB | C160404 | | |
| J406 | Raspberry Pi (SPI, RODIA is the slave) | SM07B-SRSS-TB | C160406 | 19,991 | $0.32 |
| J407 | SWD | SM03B-SRSS-TB | C160403 | 55,518 | $0.19 |
| R401, R402 | I2C pull-ups 4.7k to 3.3 V | 0402WGF4701TCE | C25900 (Basic) | 12,858,929 | $0.002 |
| J408 | Spare I2C (shares I2C2 with the pitot) | SM04B-SRSS-TB | C160404 | | |
| R403, R404 | Pull-ups of the second I2C bus, 4.7k to 3.3 V | 0402WGF4701TCE | C25900 (Basic) | | |

## Pin order
| Pin | J401 FC | J402 GPS | J403 ELRS, J404 spare | J405 Pitot | J406 Raspberry Pi | J407 SWD |
|---|---|---|---|---|---|---|
| 1 | GND | GND | GND | GND | GND | SWCLK |
| 2 | FC_5V (input) | 5V_SYS | 5V_SYS | 5V_SYS | 5V_BUCK | GND |
| 3 | FC_RX | TX | TX | I2C2_SCL | PI_MOSI | SWD |
| 4 | FC_TX | RX | RX | I2C2_SDA | PI_MISO | |
| 5 | | I2C_SCL | | | PI_SCK | |
| 6 | | I2C_SDA | | | PI_CS | |
| 7 | | | | | GND | |

J408 (second I2C) has the order of J405: GND, 5V_SYS, I2C2_SCL, I2C2_SDA. Pin 2 is 5 V, so no bare 3.3 V sensors.

The mounting tabs (MP) are on GND. TX and RX are named from RODIA's side.

## Why
- MicoAir H743 V2 order (GND first), not the Betaflight standard (5 V first): cables made for our FC also fit RODIA.
  Mixing the two orders reverses the power, so check every bought cable with a multimeter.
- J401 has RX and TX swapped, so a straight 1:1 cable to the FC works.
- J406 has 7 pins so that no GPS (6) or ESC (8, battery voltage) plug matches.
- J407 has the order of the RP2350B minimal design.
- Two I2C buses (Vit, 2026-12-30): the GPS compass has I2C alone; the pitot (J405) and the spare connector (J408) share I2C2,
  so a faulty external sensor cannot block the compass.

## GPIOs
See mcu.md. FC = UART0, ELRS = UART1, GPS and spare UART = PIO, Raspberry Pi = SPI0 slave (max 12.5 Mbit/s), I2C = I2C1,
second I2C = PIO (GPIO38/39 belong to I2C1, which is already used).

## Use
- Raspberry Pi with its own USB power: leave the 5 V wire out, otherwise it feeds 5V_BUCK.
- Matek ASPD-4525: JST-GH plug, order 5V, SCL, SDA, GND, so it needs an adapter cable.

## Open questions
- A device on J408 must not use address 0x28 (the pitot MS4525DO has it).
- Do the pitot and GPS modules have their own I2C pull-ups, and to which voltage?
- Labels on the silkscreen for every connector and pin 1.

Datasheets: ../Datasheets/connectors/ (JST-SH.pdf, betaflight_connector_standard.pdf). MicoAir pinout: https://ardupilot.org/copter/docs/common-MicoAir743v2.html
