# Parts pick

Component decisions for RODIA, one file per functional block. Each file records the agreed spec, the candidates
(chosen and rejected), the decision and the discussion behind it. Written by the `rodia-part-picker` skill
(`.claude/skills/rodia-part-picker/`); `context.md` describes where RODIA is used; `findings.md` collects research results and arguments for questions people are likely to ask.

| # | Block | File | Status | Chosen part(s) |
|---|---|---|---|---|
| 1 | Power: input, protection, battery sense | power.md | decided 2026-12-27 | SMBJ26A D101, EEEFTH101XAP C101, CL31A106KBHNNNE C102, 100n C103/C104, 100k/10k divider R101/R102, solder pads J101 |
| 2 | Power: 5 V logic buck | power.md | decided 2026-12-27 | LMR51635YDDCR U101, IHLP2020CZER3R3M01 L101, CL31A226KAHNNNE C107/C108, 53.6k/10k |
| 3 | Power: servo buck | power.md | decided 2026-12-27 | LMR51635YDDCR U103, IHLP2020CZER3R3M01 L102, APXG160ARA221MF80G C112, 47k R110 (6 V jumper), pin headers J103–J106 |
| 4 | Power: 3.3 V regulator, USB power path | power.md | decided 2026-12-27 | SS34 D104–D106, LDL1117S33R U102, BLM21PG221SN1D FB101, 10u C109/C110, KT-0805G D107 |
| 5 | MCU, flash, crystal | mcu.md | in discussion | RP2354B U1, crystal X1 E3SB12E00004KE, KMR231GLFS buttons, W25Q128JVSIQ U3 fitted (CS1, removable); L1 AOTA-B201610S3R3-101-T (order early); SWD open |
| 6 | IMU | imu.md | decided and connected 2026-12-29, separate SPI buses 2026-12-30 | ICM-45686 U201 (precise, ±32 g) + LSM6DSK320X U202 (high-g, ±320 g), 100n C201–C204, 10k R201/R202 |
| 7 | Barometer | baro.md | decided and connected 2026-12-29 | BMP581 U203, 100n C205/C206, 10k R203 |
| 8 | USB-C, ESD, fuse | power.md | decided 2026-12-27 | HC-TYPE-C-16P-01A J102, USBLC6-2SC6 D108, SMD1206B110TFT F101, SMF5.0A D103 |
| 9 | microSD socket | sd.md | decided and connected 2026-12-29; 10 µF capacitor open | DM3D-SF J301, 10k R301–R305, 100n C301 |
| 10 | Pyro channel | power.md | **NOT RESOLVED: draft in the schematic, parts not approved by Vit; must be checked in the review before ordering** | NTMFS5C628NLT1G Q101–Q103, SN74LV1T34DBVR U104–U106, DB128V-5.08-2P J107–J109 (chosen by Vit) |
| 11 | Connectors (JST-SH, servo, SWD, SPI) | connectors.md | decided and connected 2026-12-29 | JST SM03B/04B/06B/07B-SRSS-TB J401–J408, 4.7k R401–R404 |
| 12 | Status LEDs (buttons: see mcu.md) | leds.md | decided and connected 2026-12-29 | KT-0603G/R/B D501–D503, 1k R501–R503; no buzzer |
| 13 | Passives | passives.md | in discussion | MCU-area values (100n, 4.7u, 10u, 33R, 27R, 15p, 1k, 10k, 0R) |
