# Power
Status: in discussion (requirements being defined; no parts picked yet)

## Agreed spec
| Requirement | Source | Value |
|---|---|---|
| Reverse-polarity protection | Vit, 2026-12-21 | **not a requirement** (removed from overview §3); schematic note "Reverse polarity: open" |
| Pyro channels | Vit, 2026-12-22 | **3 channels**, each fed directly from the battery: motor-tube separation, arms release (line cutter), third = parachute backup (or air-start ignition, open) |
| Drone / Trinity wiring | Vit, 2026-12-22 | ESC → FC harness left untouched; a VBAT + GND wire pair from the ESC's battery-input pads to RODIA's battery pads; UART to the FC with a normal JST-SH cable. No pass-through of motor signals, RODIA never powers the FC. |
| FC 5 V input | Vit, 2026-12-22 | **yes**: RODIA can run from the FC's 5 V alone (logic only: no servos, pyro or Pi). FC_5V → D106 → 5V_SYS (JP101 removed 2026-12-27: D106 already blocks backflow; to not use it, leave the wire out) |
| Servo outputs | Vit, 2026-12-22 | **4** (J103–J106: signal, VSERVO, GND) |
| JP103 (servo rail from an outside BEC) | Vit, 2026-12-27 | **removed**: servos are always fed by the RODIA servo buck. Never connect the red wire of an outside BEC to a servo header |
| Pyro arming switch | Vit, 2026-12-22 | not drawn for now; open question in the schematic notes box |
| Battery input | Vit, 2026-12-21 | **solder pads** VBAT + GND (no XT30/XT60 on the board); a lead with the platform's connector is soldered on when needed; polymer bulk cap + ceramics at the pads (damps hot-plug ringing of the lead) |

### Block 1, battery input (confirmed by Vit, 2026-12-27)
| Part | Requirement |
|---|---|
| Everything on VBAT | **60 V class** (bucks, pyro MOSFETs): a 26 V TVS lets a full pulse reach 42.1 V, so 40 V parts are not fully safe |
| J101 battery pads | two flat pads 5 × 5 mm, 1 mm gap, for AWG 18 wire (Vit, 2026-12-30; before: plated holes), ≥ 7 A continuous (estimate), short pyro pulses above that |
| D101 TVS | standoff 26–28 V (prefer 26), clamp ≤ ~45 V, 600 W SMB, unidirectional |
| C101 bulk | 47–100 µF, ≥ 35 V (50 V preferred), ESR ~0.1–0.3 Ω (estimate), low SMD electrolytic first |
| C102 | 10 µF 50 V X7R/X5R, 1206 or 1210 |
| C103, C104 | 100 nF 50 V X7R 0402 = C307331, see passives.md |
| R101 / R102 | 100 kΩ / 10 kΩ, 1 %, both 0402 (R101 sees ~38 V in a clamped spike, 0402 is rated 50 V); R102 = C25744, see passives.md |

### Block 2, 5 V logic buck (confirmed by Vit, 2026-12-27)
| Part | Requirement |
|---|---|
| Output | **5.1 V** nominal (was ≈ 5.2 V: a Raspberry Pi's upper limit, 5.25 V from memory, to verify), rail ≥ 2 A |
| Load | Pi Zero 2 W is the largest Pi powered by RODIA; Pi 4/5 need their own supply |
| U101 | input ~4.5–60 V, ≥ 3 A, synchronous, makes ~5 V from 6.0 V (empty 2S, ~90 % duty), ~400 kHz–1.1 MHz |
| U101 package | small; visible pins preferred, **hidden pads (QFN) are allowed too** |
| L101 | ~4.7 µH at 1.1 MHz or ~10 µH at 500 kHz, shielded, ≥ 3 A, saturation ≥ 5 A |
| C106 | 10 µF 50 V = C13585 (same as C102) |
| C107, C108 | 22 µF, 16–25 V, X5R/X7R |
| R103, R104 | 1 %, 0402; R104 ~10–22 kΩ, R103 from the chip's reference |
| To add with the chip | 100 nF at the input pin, bootstrap cap |

### Block 5, servo buck (confirmed by Vit, 2026-12-27)
| Part | Requirement |
|---|---|
| U103 | **same chip as U101** (LMR51635YDDCR): 3.5 A, overload limit ≥ 3.7 A. Sized for the rocket's micro servos (~1 A stall each, estimate); a strong RC car steering servo gets its power from the car's BEC, only signal + GND to RODIA |
| Output | 5.09 V (R108/R109 = 53.6k/10k), 6.00 V with JP102 soldered (R110 = 47k) |
| L102 | 3.3–4.7 µH, ≥ 4.5 A, saturation ≥ 6 A, rated ≥ 50 V |
| C111 + 100 nF, C113/C114, bootstrap | as in block 2 |
| C112 | 220–470 µF, ≥ 10 V, low ESR |
| J103–J106 | **normal pin headers** (Vit), 1×3, 2.54 mm, signal / VSERVO / GND |

### Block 3, USB-C and 5V_SYS (confirmed by Vit, 2026-12-27)
| Part | Requirement |
|---|---|
| Load on 5V_SYS | ~0.63 A worst case (estimate): 3.3 V rail, GPS, ELRS |
| J102 | USB-C 16-pin, USB 2.0, through-hole shell legs; **the Pathfinder socket preferred** (Vit) |
| R105, R106 | 5.1 kΩ 1 %, one per CC pin |
| F101 | **kept**: resettable, hold ~1–1.1 A, trip ~2 A, ≥ 6 V, ≤ 0.2 Ω |
| D103 | VBUS TVS, 5 V standoff, unidirectional, clamp < ~10 V |
| ESD array (new) | D+/D−, ≤ 5 pF |
| D104–D106 | three identical Schottkys (no ideal-diode chips): ≥ 2 A, ≥ 20 V, ≤ 0.45 V at 1 A, low leakage |

Consequence for block 4: with a weak USB port (~4.4 V) the LDO gets ~3.9 V, so its dropout must be < ~0.6 V.

### Block 4, 3.3 V regulator (confirmed by Vit, 2026-12-27)
| Part | Requirement |
|---|---|
| Input | ~4.7 V on battery, ~3.85 V on a weak USB port → only ~0.5 V to spare |
| U102 | 3.3 V fixed LDO, **1 A** (Vit: higher current), dropout ≤ 0.4 V at 0.5 A, input ≥ 6 V (prefer ≥ 10 V), ±2 %, SOT-223 or similar with cooling tab (~0.5 W), stable with ceramic caps. NCP1117 (Pathfinder) rejected: 1.01 V typ. / 1.15 V max dropout at 0.5 A (datasheet) |
| FB101 | ferrite bead 5V_SYS → C109/U102 as on Pathfinder (Vit asked for it), ≥ 1 A, ≤ 0.1 Ω, 100–600 Ω at 100 MHz, 0805 |
| C109 / C110 | 10 µF ≥ 10 V / 10–22 µF ≥ 6.3 V, ceramic, U102's datasheet decides |
| R107 + D107 | 1 kΩ + green power LED |

### Block 6, pyro × 3 (confirmed by Vit, 2026-12-27)
**Assumption: e-match of 1–2 Ω. Vit's igniter type/resistance is still unknown; recheck when known.**
| Part | Requirement |
|---|---|
| Current per channel | up to ~25 A (full 6S, 1 Ω), at least ~3 A (empty 2S, 2 Ω) |
| Q101–Q103 | N-MOSFET, **60 V**, 25 A for ≥ 0.2 s, ≥ 100 A short peak, ≤ 10 mΩ at the gate voltage used, cooling pad |
| Gate | through a driver (overview §3), pull-down keeps it off |
| Connector, traces | survive 25 A pulses |
| Continuity current | ≤ 1 mA |
| Firmware | limit each pulse (e.g. 0.2 s, to test), one channel at a time |
| Open | short circuit after firing (> 100 A possible): fuse or series resistor per channel? Arming switch? |

Draft values still to confirm (proposed 2026-12-21): input 6.0–25.2 V (LiHV 26.1 V?), TVS standoff ≥ 26/28 V,
regulators ≥ 40 V (60 V class preferred: a 26–28 V TVS clamps ~42–45 V at full pulse, to verify), 5 V buck 3 A,
servo buck 3 A at 5 V (6 V by jumper), 3.3 V LDO ≥ 500 mA with dropout ≤ ~0.5 V, USB fuse ~0.75–1 A hold,
battery divider ~11:1, FC 5 V on a solder jumper (open by default), RP2350 1.1 V core supply.

## Power budget (draft 2026-12-21, from Docum/source/RODIA_connections_EN.tex)
Measured/datasheet figures where found; "allowance" = what the rail is sized for (worst case + margin).

3.3 V rail (LDO from 5 V):
| Load | Found | Source | Allowance |
|---|---|---|---|
| RP2354B incl. 1.1 V core | 14.7 mA / 52 mW (hello_serial), 6.5 mA USB boot | RP2350 DS Table 1693 | 50 mA |
| W25Q128 U3 + log flash | 25 mA max each (program/erase) | W25Q128JV DS, ICC5–7 | 50 mA |
| microSD | 100 mA typ. write; 200 mA (high speed) to 400 mA on some cards | card datasheets | 200 mA |
| IMU ×2, barometer | small | sensor block | 5 mA |
| LED ×3 | — | — | 20 mA |
| 3.3 V edge pads / external | — | — | 50 mA |
| **Total** | | | **~375 mA** → LDO ≥ 500 mA |

5 V rail (buck):
| Load | Found | Source | Allowance |
|---|---|---|---|
| 3.3 V rail (LDO input = output current) | | above | 375 mA |
| GPS + compass | 13 mA (Matek M10Q-5883) | Matek spec | 100 mA (any GPS) |
| ELRS receiver | no published figure found | — | 150 mA (100 mW telemetry PA; measure) |
| Spare UART device | — | — | 200 mA (1 W telemetry radios need own supply) |
| Pitot sensor (I²C) | — | — | 10 mA |
| FC | 0 (own supply; FC 5 V pin not used) | Q5 | 0 |
| **Subtotal without Pi** | | | **~835 mA** |
| Raspberry Pi Zero 2 W | idle 90–130 mA, 4-core stress 370–580 mA, ~3 W peak | Geerling, CNX, Hackster | 600 mA |
| **Total with Pi Zero 2 W** | | | **~1.44 A** (7.2 W) → **2 A** = ~40 % reserve |

Pi 4/5 (≈ 3 A+) out of scope: own supply (also: JST-SH contact ~1 A, to verify).

## Candidates
Block 1, live from JLCPCB/LCSC 2026-12-27. Price = JLCPCB assembly unit price.

| Ref | Part | LCSC | Basic/Ext | Stock | Price | Result |
|---|---|---|---|---|---|---|
| D101 | Littelfuse SMBJ26A (26 V, clamp 42.1 V at 14.3 A, 600 W, SMB) | C315992 | Ext | 13,395 | $0.12 | **chosen** (Vit, 2026-12-27) |
| D101 | MDD SMBJ26A (same ratings in the listing, datasheet not read) | C123820 | Ext | 42,038 | $0.06 | alternative, cheaper |
| D101 | Littelfuse/others SMBJ28A (28 V, clamp 45.4 V) | e.g. C113997 | Ext | 64,369 | $0.06 | rejected: clamps 3 V higher, no benefit at 25.2 V |
| C101 | Panasonic EEEFTH101XAP (100 µF 50 V, 0.34 Ω, 6.3 × 7.7 mm) | C165974 | Ext | 30,253 | $0.49 | **chosen** (Vit, 2026-12-27) |
| C101 | Panasonic EEEFT1V101AP (100 µF 35 V, 0.26 Ω, 6.3 × 5.8 mm) | C128464 | Ext | 89,682 | $0.26 | alternative, 2 mm lower; 35 V is below the 42 V clamp |
| C101 | CapXon PM101M035E077PTR (polymer, 100 µF 35 V, 50 mΩ) | C5199087 | Ext | 35,974 | $0.23 | rejected: ESR too low to damp without a series resistor, 35 V |
| C102 | Samsung CL31A106KBHNNNE (10 µF 50 V X5R 1206) | C13585 | **Basic** | 3,682,730 | $0.29 | **chosen** (Vit, 2026-12-27) |
| C102 | Samsung CL32B106KBJNNNE (10 µF 50 V X7R 1210) | C138687 | Ext | 145,073 | $0.33 | alternative: bigger, usually loses less capacitance at 25 V |
| R101 | UNI-ROYAL 0402WGF1003TCE (100 kΩ 1 %, 50 V) | C25741 | **Basic** | 14,647,637 | $0.0015 | **chosen** (Vit, 2026-12-27) |

Block 2, live 2026-12-27:

| Ref | Part | LCSC | Basic/Ext | Stock | Price | Result |
|---|---|---|---|---|---|---|
| U101 | TI LMR51635YDDCR (4.3–60 V, abs. max 63 V, 3.5 A sync, 1.1 MHz, 96 % duty, SOT-23-6) | C45262770 | Ext | 4,930 | $1.89 | **chosen** (Vit, 2026-12-27) |
| U101 | TI LMR51625XDDCR (same, 2.5 A, 400 kHz) | C44750835 | Ext | 5,289 | $1.68 | alternative: ~2 % more efficient, but 2.5 A and a 15 µH inductor |
| U101 | Legend-Si LGS5160C (4.5–65 V, 3 A sync, up to 100 % duty, ESOP-8) | C5369107 | Ext | 19,989 | $0.79 | alternative: cheaper; higher on-resistance (130/95 mΩ vs 85/45), valley limit only 3.3 A typ. |
| U101 | TI TPS54360B (4.5–60 V, 3.5 A) | C524806 | Ext | 48,811 | $0.76 | rejected: not synchronous, needs an extra diode |
| L101 | Vishay IHLP2020CZER4R7M01 (4.7 µH, 3.5 A, Isat 8.2 A, rated 50 V, 5.2 × 5.5 mm) | C845006 | Ext | 5,497 | $0.57 | first choice, replaced the same day by the 3.3 µH version (C553993, see block 5) |
| L101 | Vishay IHLP2525CZER4R7M01 (4.7 µH, 5.5 A, rated 75 V, 6.9 × 6.5 mm) | C553961 | Ext | 4,693 | $1.04 | alternative: cooler, bigger |
| L101 | cjiang FXL0630-4R7-M, APV APH0630T4R7M, Chilisin MHCI06030-4R7M | C167220 … | Ext | 163,261 | $0.10 | rejected: only 30 V rated, a clamped spike puts ~37 V across L101 |
| C107, C108 | Samsung CL31A226KAHNNNE (22 µF 25 V X5R 1206) | C12891 | **Basic** | 1,752,251 | $0.12 | **chosen** (Vit, 2026-12-27) |
| R103 | UNI-ROYAL 0402WGF5362TCE (53.6 kΩ 1 %) | C53398 | Ext | 668,445 | $0.0016 | **chosen** (Vit, 2026-12-27), with R104 = 10 kΩ C25744 → 5.09 V |

Block 5, live 2026-12-27 (U103, C111, C113, C114, R108, R109 and the two 100 nF = same parts as block 2):

| Ref | Part | LCSC | Basic/Ext | Stock | Price | Result |
|---|---|---|---|---|---|---|
| L102 | Vishay IHLP2020CZER3R3M01 (3.3 µH, 5.0 A, Isat 8.5 A, 50 V, 5.2 × 5.5 mm) | C553993 | Ext | 8,369 | $0.57 | **chosen** (Vit, 2026-12-27), also for L101 (3.3 µH is TI's table value for LMR51635 at 5 V / 1.1 MHz) |
| L102 | Vishay IHLP2525CZER3R3M01 (3.3 µH, 6 A, Isat 13.5 A, 6.9 × 6.5 mm) | C506574 | Ext | 10,207 | $0.75 | alternative: cooler, bigger |
| C112 | Nippon Chemi-Con APXG160ARA221MF80G (polymer 220 µF 16 V, 22 mΩ, 6.3 × 7.7 mm) | C709481 | Ext | 3,010 | $0.46 | **chosen** (Vit, 2026-12-27) |
| C112 | Lelon OVZ221M1CTR-0608 (polymer 220 µF 16 V, 6.3 × 7.7 mm) | C881921 | Ext | 89,647 | $0.23 | rejected: linked datasheet covers another series, ESR not confirmed |
| C112 | AISHI SVZ1AM221E06E00RAXXX (polymer 220 µF 10 V, 30 mΩ, 6.3 × 6 mm) | C2939793 | Ext | 7,358 | $0.18 | alternative: cheaper, lower; only 10 V |
| C112 | Honor Elec HV1A477M0607PZ (polymer 470 µF 10 V, 6.3 × 7.7 mm) | C5246516 | Ext | 7,779 | $0.18 | alternative: more reserve, 10 V |
| C112 | AVX TAJD227K010RNJ (tantalum 220 µF 10 V) | C8024 | Ext | 11,066 | $0.66 | rejected: 0.5 Ω ESR, too high for servo bursts |
| R110 | UNI-ROYAL 0402WGF4702TCE (47 kΩ 1 %) | C25792 | **Basic** | 3,643,329 | $0.0026 | **chosen** (Vit, 2026-12-27) |
| J103–J106 | XFCN PZ254V-11-03P (1×3, 2.54 mm, straight, 3 A per pin) | C2937625 | Ext | 960,387 | $0.02 | **chosen** (Vit, 2026-12-27) |
| J103–J106 | XFCN PZ254R-11-03P (same, right angle) | C492411 | Ext | 58,740 | $0.02 | alternative |

Block 3, live 2026-12-27:

| Ref | Part | LCSC | Basic/Ext | Stock | Price | Result |
|---|---|---|---|---|---|---|
| J102 | HCTL HC-TYPE-C-16P-01A (USB-C 16P, 3 A, 10,000 cycles, 4 shell legs 0.9 mm) | C2894897 | Ext | 22,965 | $0.10 | **chosen** (Vit, 2026-12-27), known from Pathfinder |
| J102 | Korean Hroparts TYPE-C-31-M-12 | C165948 | Ext | 193,486 | $0.19 | alternative: more stock |
| R105, R106 | UNI-ROYAL 0402WGF5101TCE (5.1 kΩ 1 %) | C25905 | **Basic** | 8,412,137 | $0.0024 | **chosen** (Vit, 2026-12-27) |
| F101 | Brightking SMD1206B110TFT (hold 1.1 A, 0.80 A at 60 °C, trip 2.2 A, 8 V, 40–210 mΩ, 1206) | C269119 | Ext | 96,237 | $0.045 | **chosen** (Vit, 2026-12-27) |
| F101 | BHFUSE BSMD1206-100-24V (hold 1.0 A, 0.69 A at 60 °C, 24 V, 50–300 mΩ) | C910830 | Ext | 99,437 | $0.06 | alternative: less margin when warm, more resistance |
| D103 | MDD SMF5.0A (5 V, clamps 9.2 V at 21.7 A, 200 W, SOD-123FL) | C193402 | Ext | 342,068 | $0.03 | **chosen** (Vit, 2026-12-27) |
| ESD array | ST USBLC6-2SC6 (2 lines, ≤ 3.5 pF, SOT-23-6) | C7519 | Ext | 28,440 | $0.18 | **chosen** (Vit, 2026-12-27) |
| ESD array | USBLC6-2SC6 copies from other makers | C2827654 … | Ext | 198,775 | $0.045 | alternative: cheaper, datasheets not read |
| D104–D106 | MDD SS34 (3 A 40 V, ~0.42 V at 1 A and ~2 µA at 25 °C from the typical curves, SMA) | C8678 | **Basic** | 3,460,116 | $0.035 | **chosen** (Vit, 2026-12-27) |
| D104–D106 | B5819W (1 A 40 V, SOD-123) | C8598 | **Basic** | 1,396,064 | $0.028 | rejected: only 1 A, 0.6 V at 1 A |

Block 4, live 2026-12-27:

| Ref | Part | LCSC | Basic/Ext | Stock | Price | Result |
|---|---|---|---|---|---|---|
| U102 | ST LDL1117S33R (1.2 A, 2.6–18 V in, abs. max 20 V, dropout ~0.22 V at 0.6 A 25 °C, max 0.6 V at 1.2 A, ±2 %, SOT-223) | C435835 | Ext | 15,656 | $0.50 | **chosen** (Vit, 2026-12-27) |
| U102 | Diodes AP2114H-3.3TRG1 (1 A, 0.45 V at 1 A, 6 V in) | C150716 | Ext | 10,273 | $0.23 | alternative: cheaper, but only 6 V input |
| U102 | TI TLV1117LV33DCYR (1 A, 0.455 V at 1 A, 5.5 V in) | C15578 | Ext | 5,150 | $0.39 | rejected: only 5.5 V input |
| U102 | onsemi NCP1117ST33T3G (Pathfinder) | C26537 | Ext | 121,469 | $0.23 | rejected: 1.01–1.15 V dropout at 0.5 A |
| FB101 | Murata BLM21PG221SN1D (220 Ω at 100 MHz, 2 A, 45 mΩ, 0805) | C85840 | Ext | 635,654 | $0.035 | **chosen** (Vit, 2026-12-27) |
| FB101 | GZ2012D101TF (100 Ω, 800 mA, 150 mΩ) | C1015 | **Basic** | 2,226,642 | $0.027 | rejected: too weak, too much resistance |
| C109, C110 | Samsung CL21A106KAYNNNE (10 µF 25 V X5R 0805) | C15850 | **Basic** | 9,411,726 | $0.069 | **chosen** (Vit, 2026-12-27) |
| R107 | UNI-ROYAL 0402WGF1001TCE (1 kΩ 1 %) | C11702 | **Basic** | 19,215,142 | $0.0036 | **chosen** (Vit, 2026-12-27) |
| D107 | KENTO KT-0805G (green, 2.6–3.1 V at 5 mA, 0805) | C2297 | **Basic** | 3,127,512 | $0.016 | **chosen** (Vit, 2026-12-27) |

Block 6, live 2026-12-27:

| Ref | Part | LCSC | Basic/Ext | Stock | Price | Result |
|---|---|---|---|---|---|---|
| Q101–Q103 | onsemi NTMFS5C628NLT1G (60 V, 3.3 mΩ max at 4.5 V, 900 A for 10 ms, avalanche 565 mJ, SO-8FL) | C145537 | Ext | 6,135 | $0.78 | **chosen** (in the schematic 2026-12-27) |
| Q101–Q103 | HUAYI HYG025N06LS1C2 (60 V, 3.8 mΩ at 4.5 V) | C2827231 | Ext | 11,583 | $0.61 | alternative: cheaper |
| Q101–Q103 | AO3400A (Pathfinder) | – | – | – | – | rejected: 30 V |
| U104–U106 | TI SN74LV1T34DBVR (buffer 3.3 V → 5 V, works from 1.6 V supply, ±25 mA max) | C100024 | Ext | 83,176 | $0.36 | **chosen** (in the schematic 2026-12-27) |
| J107–J109 | Amass XT30UPB-M (15 A, 30 A for 1 min) | C428721 | Ext | 47,930 | $0.26 | replaced 2026-12-29 by the DB128V screw terminal, same as Pathfinder; Vit to confirm |
| J107–J109 | screw terminal KF128-5.08-2P (24 A) | C474952 | Ext | 61,554 | $0.19 | alternative: bare igniter wires, but screws can loosen |
| R123–R125 | UNI-ROYAL 0402WGF2200TCE (220 Ω) | C25091 | **Basic** | 1,162,171 | $0.0035 | **chosen** (in the schematic 2026-12-27) |

### Pyro connector J107–J109: screw terminal instead of XT30 (DB128V chosen by Vit and drawn 2026-12-29)
Vit's idea, from a photo of the Phoenix Contact 1729128. That part was not found in the JLCPCB search; these are the same style.
**Other options may still be considered** (XT30UPB-M, pluggable terminals, other sizes); confirm in the PYRO review.

| Part | LCSC | Stock | Price | Pitch / hole | Body W × D × H | Current UL / IEC | Result |
|---|---|---|---|---|---|---|---|
| DB128V-5.08-2P-GN-S (Dorabo) | C2915639 | 29,846 | $0.20 | 5.08 / 1.6 mm | 10.2 × 10.2 × 14.0 mm | 16 A / 24 A | **chosen by Vit 2026-12-29** |
| WJ128V-5.0-02P-14-00A (Kangnex) | C8269 | 79,803 | $0.15 | 5.00 / 1.5 mm | 10.0 × 10.3 × 14.1 mm | 10 A / 20 A | alternative: cheapest |
| KF128-5.08-2P-AA (Kefa) | C474952 | 88,649 | $0.19 | 5.08 / 1.4 mm | 10.2 × 10.7 × 14.1 mm | 10 A / 24 A | alternative |

All: 22–12 AWG, M2.5 screw, 0.4 N·m, strip 6–7 mm, Extended. Values from the datasheet drawings, stock and price from jlcsearch.
Use ferrules, do not tin the wire, secure the cable against vibration. Footprint: `TerminalBlock_CUI:TerminalBlock_CUI_TB007-508-02_1x02_P5.08mm_Horizontal` (same 5.08 mm pitch and 1.6 mm holes; its drawn outline is ~0.6 mm wider than the DB128V; check the wire-entry side in layout).

## Decision
### Block 1, battery input: decided 2026-12-27, in the schematic
| Ref | MPN | LCSC | Footprint | Why |
|---|---|---|---|---|
| J101 | (solder pads) | — | `RODIA:BatteryPads_1x02_5x5mm_P6mm` | flat pads as in the 3D sketch, pad 1 = GND, pad 2 = VBAT; no wire ends below, where the microSD sits. Layout: wide copper on both pads, cable tied down |
| D101 | SMBJ26A (Littelfuse) | C315992 | `Diode_SMD:D_SMB` | clamps battery spikes to 42 V, safe for 60 V parts; unidirectional, cathode on VBAT |
| C101 | EEEFTH101XAP (Panasonic) | C165974 | `Capacitor_SMD:CP_Elec_6.3x7.7` | 100 µF 50 V; its 0.34 Ω ESR damps plug-in ringing. Glue it: vibration-proof versions exist only from 8 mm |
| C102 | CL31A106KBHNNNE (Samsung) | C13585 | `Capacitor_SMD:C_1206_3216Metric` | 10 µF 50 V ceramic at the pads |
| C103, C104 | CL05B104KB54PNC (Samsung) | C307331 | `Capacitor_SMD:C_0402_1005Metric` | 100 nF, same part as at the MCU |
| R101 / R102 | 0402WGF1003TCE / 0402WGF1002TCE (UNI-ROYAL) | C25741 / C25744 | `Resistor_SMD:R_0402_1005Metric` | divider 11:1, 25.2 V → 2.29 V |

### Block 2, 5 V logic buck: decided 2026-12-27, in the schematic
| Ref | MPN | LCSC | Footprint | Why |
|---|---|---|---|---|
| U101 | LMR51635YDDCR (TI) | C45262770 | `Package_TO_SOT_SMD:TSOT-23-6` | 5 V from 2S to 6S, 60 V input, 3.5 A, few parts. Symbol made by Claude in KiCad/RODIA/libs/RODIA.kicad_sym from the datasheet pinout |
| L101 | IHLP2020CZER3R3M01 (Vishay, 3.3 µH) | C553993 | `Inductor_SMD:L_Vishay_IHLP-2020` | same as L102, TI's table value, lower losses than 4.7 µH; 50 V rated; common 30 V inductors do not survive a clamped 42 V spike (~37 V across L101) |
| C106 | CL31A106KBHNNNE | C13585 | `Capacitor_SMD:C_1206_3216Metric` | input cap, same as C102 |
| C107, C108 | CL31A226KAHNNNE (Samsung) | C12891 | `Capacitor_SMD:C_1206_3216Metric` | 22 µF 25 V; leave room for a third (DC-bias loss not in the datasheet) |
| C115, C116 | CL05B104KB54PNC | C307331 | `Capacitor_SMD:C_0402_1005Metric` | 100 nF at VIN; bootstrap CB–SW (TI design guide §8.2.2.6–7) |
| R103 / R104 | 0402WGF5362TCE / 0402WGF1002TCE | C53398 / C25744 | `Resistor_SMD:R_0402_1005Metric` | 0.8 V × (1 + 53.6/10) = 5.09 V |

EN is tied to VBAT. Heat: ~90 % efficiency at 24 V / 2 A (datasheet Fig. 6-4) → ~1.1 W; RθJA 48.5 °C/W on TI's 4-layer
board, so give U101 a good ground area.

### Block 5, servo buck: decided 2026-12-27, in the schematic
| Ref | MPN | LCSC | Footprint | Why |
|---|---|---|---|---|
| U103 | LMR51635YDDCR | C45262770 | `Package_TO_SOT_SMD:TSOT-23-6` | same chip and circuit as U101 |
| L102 | IHLP2020CZER3R3M01 (Vishay) | C553993 | `Inductor_SMD:L_Vishay_IHLP-2020` | 5 A, Isat 8.5 A, 50 V rated |
| C111 / C117, C118 | CL31A106KBHNNNE / CL05B104KB54PNC | C13585 / C307331 | 1206 / 0402 | input caps at VIN; bootstrap |
| C113, C114 | CL31A226KAHNNNE | C12891 | `Capacitor_SMD:C_1206_3216Metric` | same as C107/C108 |
| C112 | APXG160ARA221MF80G (Nippon Chemi-Con) | C709481 | `Capacitor_SMD:CP_Elec_6.3x7.7` | 220 µF 16 V, 22 mΩ, servo bursts |
| R108 / R109 / R110 | 0402WGF5362TCE / 0402WGF1002TCE / 0402WGF4702TCE | C53398 / C25744 / C25792 | `Resistor_SMD:R_0402_1005Metric` | 5.09 V; 6.00 V with JP102 soldered |
| JP102 | bare solder jumper, no part | – | `Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm` | kept (Vit agreed 2026-12-27), 5 V / 6 V |
| J103–J106 | PZ254V-11-03P (XFCN) | C2937625 | `Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical` | normal pin headers |

To check: stability of U103 with the extra 220 µF (TI's examples have ceramics only): WEBENCH or first board.
C112's pads: compare the KiCad footprint with the datasheet's land pattern before layout.

### Block 3, USB-C and 5V_SYS: decided 2026-12-27, in the schematic
| Ref | MPN | LCSC | Footprint | Why |
|---|---|---|---|---|
| J102 | HC-TYPE-C-16P-01A (HCTL) | C2894897 | `Connector_USB:USB_C_Receptacle_HCTL_HC-TYPE-C-16P-01A` | same as Pathfinder |
| R105, R106 | 0402WGF5101TCE | C25905 | `Resistor_SMD:R_0402_1005Metric` | CC pull-downs |
| F101 | SMD1206B110TFT (Brightking) | C269119 | `Fuse:Fuse_1206_3216Metric` | kept; holds 0.8 A at 60 °C |
| D103 | SMF5.0A (MDD) | C193402 | `Diode_SMD:D_SOD-123F` | VBUS TVS, behind F101; symbol now unidirectional |
| D108 | USBLC6-2SC6 (ST) | C7519 | `Package_TO_SOT_SMD:SOT-23-6` | ESD on D+/D−, right behind J102; VBUS pin on the fused side |
| D104–D106 | SS34 (MDD) | C8678 | `Diode_SMD:D_SMA` | one per source: USB, battery, FC |

New net name VBUS = USB 5 V after F101. For layout: D108's two lines may be swapped (D+ ↔ D−) if it routes better.
Compare D103's SOD-123FL pads with the KiCad footprint before layout.

### Block 4, 3.3 V regulator: decided 2026-12-27, in the schematic
| Ref | MPN | LCSC | Footprint | Why |
|---|---|---|---|---|
| U102 | LDL1117S33R (ST) | C435835 | `Package_TO_SOT_SMD:SOT-223-3_TabPin2` | low dropout, 18 V input; same pinout as Pathfinder's NCP1117. Symbol in KiCad/RODIA/libs, copied from KiCad's AP1117 (1 GND, 2 VO, 3 VI, checked with the datasheet) |
| FB101 | BLM21PG221SN1D (Murata) | C85840 | `Inductor_SMD:L_0805_2012Metric` | between 5V_SYS and C109, as FB1 on Pathfinder |
| C109, C110 | CL21A106KAYNNNE | C15850 | `Capacitor_SMD:C_0805_2012Metric` | 10 µF; the datasheet shows stability up to 22 µF, and C19 + C6 also hang on +3V3, so not more here |
| R107 | 0402WGF1001TCE | C11702 | `Resistor_SMD:R_0402_1005Metric` | LED current under 1 mA |
| D107 | KT-0805G | C2297 | `LED_SMD:LED_0805_2012Metric` | green power LED |

Layout: U102's cooling tab is **+3V3**, not GND. Give it a large +3V3 copper area (θJA 120 °C/W in the datasheet; ~0.5 W worst case → ~60 °C rise).

### Block 6, pyro × 3: NOT RESOLVED, draft only

> **Must be checked in the review (noted 2026-12-27).** The parts below were drawn by Claude without Vit's approval.
> Treat them as a draft, not a decision. Have the whole PYRO block reviewed by the SOČ supervisor or an experienced
> member of the rocket team before the PCBs are ordered.

| Ref | MPN | LCSC | Footprint | Why |
|---|---|---|---|---|
| Q101–Q103 | NTMFS5C628NLT1G | C145537 | `Package_SO:ONSemi_SO-8FL_488AA` | 25 A → ~2 W, only ~10 °C warmer after 0.2 s (Fig. 13). Symbol in KiCad/RODIA/libs from KiCad's generic one (1–3 S, 4 G, 5 D) |
| U104–U106 | SN74LV1T34DBVR | C100024 | `Package_TO_SOT_SMD:SOT-23-5` | MCU 3.3 V → 5 V gate. Fed from 5V_BUCK: without a battery the drivers have no power. A real gate-driver chip often switches off below ~4 V, this one keeps working when 2S sags |
| R120–R122 | 10 kΩ | C25744 | 0402 | new: driver input stays low while the MCU starts |
| R123–R125 | 220 Ω | C25091 | 0402 | new: keeps the driver below its 25 mA limit |
| R111, R114, R117 | 100 kΩ | C25741 | 0402 | gate pull-down, as Pathfinder |
| R112/R113, R115/R116, R118/R119 | 100 kΩ / 10 kΩ | C25741 / C25744 | 0402 | continuity 11:1, test current ~0.23 mA at 25 V |
| C119–C121 | 100 nF CL05B104KB54PNC | C307331 | 0402 | driver supply caps |
| J107–J109 | DB128V-5.08-2P-GN-S | C2915639 | `TerminalBlock_CUI:TerminalBlock_CUI_TB007-508-02_1x02_P5.08mm_Horizontal` | screw terminal, chosen by Vit 2026-12-29: pin 1 (−) = MOSFET, pin 2 (+) = VBAT |

Datasheets: ../Datasheets/power/

## Discussion
- Reverse polarity, 2026-12-21. Research: most drone FCs have none (H7-Digital states it; Matek H743-SLIM-V4 lists
  only a TVS; MicoAir 743 V1 manual warns wrong wiring burns the board); the drone world relies on keyed connectors.
  Pathfinder (PCB2.3): only the logic was protected, by Schottky D3 (battery → rail, also used for OR-ing); the pyro
  connector J5 takes battery + before D3; D4 is a TVS across the input.
  Risks without protection (reversed bench clips or a wrongly soldered XT30 pigtail): a connected e-match fires
  through the pyro MOSFET body diode; a unidirectional input TVS conducts forward and shorts the battery; buck ICs
  die through their FET body diodes. Not preventable on the board in any case: a reversed RODIA lead while connected
  to the FC shorts through the shared JST-SH ground.
  Proposed fix was a high-side P-MOSFET (≥ 40 V), pyro and servo buck behind it, logic buck through its own Schottky +
  hold-up cap (like Pathfinder D3), TVS behind the MOSFET or bidirectional.
  → Vit: remove it from the requirements; keep it as an open note on the schematic.
- Requirement change: reverse-polarity protection removed from overview §3 (overview updated: asked; the live source is
  in Overleaf, the local .tex is outdated).

- 5 V rail, 2026-12-21: budget gives ~1.47 A worst case with a Pi Zero 2 W → Vit keeps "≥ 2 A" in overview §3, with a
  note that the value is Claude's estimate, not measured.
- USB power, 2026-12-21: Vit drops "< about 3 W". On USB alone: MCU, sensors, SD, flash, LEDs, GPS, ELRS run;
  Raspberry Pi, servo rail and pyro stay unpowered. USB + battery together: board runs from the battery, USB still
  programs and transfers data.
  Check: USB-only worst-case allowance ≈ 375 (3.3 V rail) + 100 (GPS) + 150 (ELRS) ≈ 625 mA; realistic
  ≈ 250–300 mA + ELRS. Typical use fits a 500 mA port; the full worst case needs a USB-C source that advertises
  1.5/3 A on CC (read through the 5.1 k Rd). RODIA is a USB 2.0 device, so a USB 3 port officially owes it only
  500 mA (900 mA is for SuperSpeed devices); USB-A → C cables give default power. USB fuse sized for ~0.75–1 A.
  Design consequence (proposed): the Pi connector's 5 V comes from the buck output before the OR-ing, so the Pi is
  unpowered on USB automatically.

- Pyro channels, 2026-12-22: consultations recommended at least two. Known events: drop the motor tube, open the arms
  by cutting a string. Claude: two cover today's events, but leave the servo-deployed parachute without a backup; the
  third channel is best used as the parachute backup (or air-start ignition if RODIA lights the motor). Cost per extra
  channel: 1 fire GPIO, 1 continuity ADC (8 ADC: VBAT 1 + pyro 3 + rail sense 1–2 fits), a ≥ 40 V MOSFET, a connector.
  → Vit: **3 channels**. Requirement change: overview §3 (requirement + component list) and §5 (connectors), project
  brief and connections diagram (3 pyro boxes) updated by Claude in Overleaf on 2026-12-22 (overview updated: yes);
  local Docum/source/RODIA_connections_EN.tex kept identical to Overleaf.
  Power consequence: tube separation and arms cutter may fire within ~1 s, so the logic buck must ride through
  back-to-back pulses (diode + hold-up cap proposed as a requirement).

- Drone power, 2026-12-22: the FC's 5 V (JST-SH, 1 A contact rating at AWG 28; MicoAir 5 V BEC 3 A shared) is
  enough for RODIA's logic (~0.3–0.7 A) but not for servos, pyro or the Pi. Considered: RODIA as a pass-through
  between ESC and FC (VBAT tapped from the harness). Rejected: the harness VBAT pin (~1 A contacts, thicker wire
  does not fit) cannot carry servo current on 2S or pyro pulses, and the pulses would sag the FC's own VBAT; also two
  8-pin connectors and extra contacts in the motor path. → Vit: solder a VBAT + GND pair from the ESC pads to RODIA's
  pads, keep ESC → FC as is, UART normally. GND wire is mandatory so pyro/servo return current does not flow through
  the JST-SH ground and the FC.

- Schematic skeleton, 2026-12-22: Vit chose to have Claude draw the power circuit into KiCad/RODIA/RODIA.kicad_sch (same
  sheet as the MCU, top-left), to question it from a drawn schematic. Six blocks (battery input, 5 V logic buck,
  USB-C + 5V_SYS, 3.3 V LDO, servo buck + rail, pyro × 3), refs in the 100 range, standard KiCad symbols, values
  "TBD", ICs (U101 5 V buck, U102 LDO, U103 servo buck, gate drivers) as dashed placeholder boxes. Checked with
  kicad-cli: ERC adds only the expected single labels (BUCK5_SW, SBUCK_SW, FC_5V, SERVO1–4); netlist matches the
  intended connections; USB_D+/D− now reach the MCU side (R7/R8). Generator kept outside the repo (scratchpad).
  Decisions of Claude's in the drawing, to question: JP101 closed by default; J101 pad 2 = VBAT (as Pathfinder XT30);
  USB-C shield straight to GND; LDO input from 5V_SYS.

- Schematic changes, 2026-12-27 (Vit agreed, drawn by Claude; ERC no new findings, netlist checked):
  1. Servo buck: ceramic output caps C113/C114 added after L102 (they were missing); C112 stays as the rail bulk cap.
  2. Logic buck: D102 + C105 removed, VBAT goes directly to C106 and U101. Why: 100 µF holds 0.5 A of 5 V load only
     ~0.2 ms on 2S. Consequence: U101 must work down to a low input voltage; test a pyro firing on 2S on the real board.
  3. JP101 removed. 4. JP103 removed.

- C101 type, 2026-12-27: TI LMZ10501 datasheet §8.3.3.2 (C_elec ≥ 4 × C_ceramic, ESR ≈ √(L_cable / C_ceramic), their
  example 0.35 Ω) → aluminium electrolytic chosen over polymer (ESR too low).
- Requirement change: 60 V class on VBAT instead of overview §3's ≥ 36 V regulators and ≥ 40 V pyro MOSFETs
  (overview updated: no, ask Vit).

- One buck for servo and logic? 2026-12-27: Vit asked, keeps **two**. A stalled servo would push a shared buck into
  current limit (LMR51635: ≥ 3.7 A, typ. 4.5 A, datasheet eq. 6): the shared 5 V sags and can reset the MCU. Only below 40 % of the
  set voltage does the chip switch off for ~85 ms (hiccup). Corrected 2026-12-27: Claude first said any overload does that. Also 6 V for servos would not be possible.

## Open questions
- Pyro connector: DB128V-5.08-2P screw terminal is drawn; keep it or use another option? See Candidates.
- **PYRO block not resolved:** check the whole block in the review before ordering (see Decision, Block 6).
- Pyro: a shared hardware arming switch (high-side MOSFET or jumper in the pyro feed) for all 3 channels?
- Pyro: who lights the motor at air-start, RODIA or the FC? If RODIA: that channel needs nichrome/igniter rating.
- Pyro: nichrome rating on all three channels or only one?
- If a fix is reconsidered later: a pyro arming jumper/switch would at least stop a reversed battery from firing the e-match.
- RP2350 core supply: internal switching regulator (needs a polarity-marked 3.3 µH inductor, not on JLCPCB) or
  external 1.1 V LDO on DVDD (datasheet §6.3.7, Fig. 24).

## Notes removed from the schematic (2026-12-27)
Vit wants the sheet styled like Pathfinder (red dashed boxes, one-word titles, no explanations). The texts are kept here;
the pyro text is older than the parts above.

> J107–J109: e-match connectors, fed straight from VBAT (no arming switch for now, see the notes).
> Q101–Q103: N-MOSFET ≥ 40 V (not picked). R111/R114/R117: gate pull-downs.
> Gate drivers (not picked): PYROn_FIRE from the MCU → driver → PYROn_GATE.
> Continuity: R112/R113 (R115/R116, R118/R119) divide the e-match − side down to PYROn_SENSE (ADC pin).

> U102: LDL1117S33R, 1.2 A, drops only ~0.2 V at 0.6 A. Its cooling tab is +3V3, not GND.
> FB101: ferrite bead, keeps fast noise from the bucks out. C109/C110: right at the pins of U102.
> +3V3 is the same net as on the MCU part. R107 + D107: green power LED.

> U101: LMR51635, 4.3–60 V in, 3.5 A, 1.1 MHz. EN on VBAT: runs whenever the battery is in.
> C106/C115: input caps, right at the VIN pin. C116: bootstrap cap for the upper switch.
> L101 must be rated ≥ 50 V. R103/R104 set 5.09 V: 0.8 V × (1 + 53.6k/10k).
> 5V_BUCK also feeds the Raspberry Pi connector (battery only).

> J102: USB-C, same socket as Pathfinder. R105/R106: CC pull-downs. SBU unused.
> F101: resettable fuse, holds 1.1 A, trips at 2.2 A. D103: VBUS TVS.
> D108: ESD protection for D+/D−, right behind J102. Pins 1–6 and 3–4 are joined inside.
> D104–D106: one Schottky per source (USB, battery, FC). The highest voltage feeds 5V_SYS.

> If using RP2354 (internal flash), remove R10.
> R9 can be fit to use U3 as secondary memory.

> U103: LMR51635, same chip and circuit as U101. C111/C117: input caps, C118: bootstrap cap.
> C113/C114: ceramic output caps, right after L102. C112: servo-rail bulk cap, at the connectors.
> JP102 open = 5.09 V, soldered = 6.00 V (adds R110 to the feedback divider R108/R109).
> J103–J106: servo outputs, pin 1 = signal (SERVO1–4 from the MCU), 2 = VSERVO, 3 = GND.

> J101: battery solder pads (pad 2 = VBAT, pad 1 = GND).
> D101: TVS 26 V, unidirectional, clamps spikes at 42 V: parts on VBAT are 60 V class.
> C101: electrolytic, damps plug-in ringing. C102/C103: MLCC, at the pads.
> R101/R102 ≈ 11:1 → VBAT_SENSE (ADC pin), C104: filter.
