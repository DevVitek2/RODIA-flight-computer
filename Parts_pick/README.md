# Parts pick

Component decisions for RODIA, one file per functional block. Each file records the agreed spec, the candidates
(chosen and rejected), the decision and the discussion behind it. Written by the `rodia-part-picker` skill
(`.claude/skills/rodia-part-picker/`); `context.md` describes where RODIA is used.

| # | Block | File | Status | Chosen part(s) |
|---|---|---|---|---|
| 1 | Power: input, protection, battery sense | power.md | open | |
| 2 | Power: 5 V logic buck | power.md | open | |
| 3 | Power: servo buck | power.md | open | |
| 4 | Power: 3.3 V regulator, USB power path | power.md | open | |
| 5 | MCU, flash, crystal | mcu.md | open | |
| 6 | IMU | imu.md | open | |
| 7 | Barometer | baro.md | open | |
| 8 | USB-C, ESD, fuse | usb.md | open | |
| 9 | microSD socket | sd.md | open | |
| 10 | Pyro channel | pyro.md | open | |
| 11 | Connectors (JST-SH, servo, SWD, SPI) | connectors.md | open | |
| 12 | Buttons (BOOT, RESET), LEDs | misc.md | open | |
| 13 | Passives | passives.md | open | |
