# Status LEDs
Status: decided and connected to the MCU 2026-12-29

## Decision (Vit, 2026-12-29)
Three status LEDs, **no buzzer**. Single-colour SMD LEDs, one GPIO each, as on drone flight controllers.
Footprint `LED_SMD:LED_0603_1608Metric`. Stock and price from jlcsearch 2026-12-29.

| Ref | Net | GPIO | Colour | MPN | LCSC | Basic/Ext | Stock | Price |
|---|---|---|---|---|---|---|---|---|
| D501 | LED1 | 36 | green | KT-0603G | C12624 | Ext | 280,325 | $0.012 |
| D502 | LED2 | 37 | red | KT-0603R | C2286 | Basic | 8,825,631 | $0.008 |
| D503 | LED3 | 47 | blue | KT-0603B | C2288 | Ext | 252,069 | $0.010 |

R501-R503: 1 kΩ, 0402WGF1001TCE, C11702 (Basic), about 0.5-1.5 mA. GPIO high = LED on. The green power LED D107 is separate.

## Meaning (suggested, set in firmware)
| LED | Off | Blinking | Solid |
|---|---|---|---|
| Green: system | not running | starting, calibrating | ready |
| Red: error | no error | warning, e.g. low battery | serious error |
| Blue: logging | not logging | writing to SD | SD card ready |

## Discussion
- Three instead of four: the MicoAir H743 V2 also has three (red, green, blue). GPIO39 was free again (now I2C2_SCL).
- Buzzer rejected by Vit: the 5 V candidate HYG-8503A-5027 (C18623826) is 8.5 × 8.5 × 3 mm. At 85 dB at 10 cm (about 45 dB
  at 10 m, calculated) it would not help to find the rocket. GPIO1 was free again (now SENS2_SCK). A loud beeper can go on the flight controller.
- Requirement change: "buzzer" removed from the project brief and the connections document (local .tex and Overleaf).

## Open questions
- Brightness in sunlight: test on the first board; a smaller resistor makes them brighter.
- Layout: keep the green D501 away from the green power LED D107 and label the LEDs.

Datasheets: ../Datasheets/signalling/
