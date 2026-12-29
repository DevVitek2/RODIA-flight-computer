# Passives
Status: in discussion (MCU-area values decided 2026-12-18)

Standard values, one LCSC part per value, Basic where possible. Stock: live from LCSC, 2026-12-18.
Footprints: standard KiCad, 0402 as on Pathfinder unless noted.

## Decided
| Value | Footprint | LCSC | MPN | Type | Stock | Used in |
|---|---|---|---|---|---|---|
| 100 nF X7R 50 V ±10 % | `Capacitor_SMD:C_0402_1005Metric` | C307331 | Samsung CL05B104KB54PNC | Basic | 359,700 | MCU decoupling C8, C10–C18, C20, C21 |
| 4.7 µF X5R 10 V ±20 % | `Capacitor_SMD:C_0402_1005Metric` | C23733 | Samsung CL05A475MP5NRNC | Basic | 6,500 | C6, C7, C9 |
| 10 µF X5R 25 V ±20 % | `Capacitor_SMD:C_0603_1608Metric` | C96446 | Samsung CL10A106MA8NRNC | Basic | 394,480 | C19 |
| 33 Ω 1 % | `Resistor_SMD:R_0402_1005Metric` | C25105 | UNI-ROYAL 0402WGF330JTCE | Basic | 866,800 | R3 |
| 27 Ω 1 % | `Resistor_SMD:R_0402_1005Metric` | C25100 | UNI-ROYAL 0402WGF270JTCE | **Extended** | 181,500 | R7, R8 (USB) |
| 33 pF C0G 50 V ±5 % | `Capacitor_SMD:C_0402_1005Metric` | C1562 | FH 0402CG330J500NT | Basic | 487,600 | crystal load caps C3, C4 |
| 1 kΩ 1 % | `Resistor_SMD:R_0402_1005Metric` | C11702 | UNI-ROYAL 0402WGF1001TCE | Basic | 9,592,200 | R2 (XOUT), R4 (RUN), R6 (BOOTSEL) |
| 10 kΩ 1 % | `Resistor_SMD:R_0402_1005Metric` | C25744 | UNI-ROYAL 0402WGF1002TCE | Basic | 8,546,000 | R1 flash CS pull-up |
| 0 Ω | `Resistor_SMD:R_0402_1005Metric` | C17168 | UNI-ROYAL 0402WGF0000TCE | Basic | 5,905,900 | R9 flash jumper (fitted), R10 (DNP) |
| 100 nF (as above) | | C307331 | | | | C2 flash decoupling |

## Discussion
- 15 pF → 33 pF crystal load caps (2026-12-18): the JLCPCB crystal has CL 20 pF instead of the ABM8's 10 pF; 2 × (20 − ~2.5 pF stray) ≈ 35 → 33 pF.
- 100 nF: the usual Basic C1525 (16 V) had 0 stock on 2026-12-18 → C307331 (50 V, Basic).
- 27 Ω: no Basic 27 Ω 0402 → Extended (one $3 feeder fee per order); kept 27 Ω as on Pathfinder and the RPi design.
- 10 µF: Pathfinder used 0402 6.3 V (C15525). Chose 0603 25 V for less DC-bias capacitance loss at 3.3 V (RPi uses 0805 16 V).
- The RPi minimal-design symbols' vendor fields (manufacturer, manufacturer_pn, part_uid, packaging…) were removed
  from these parts and replaced by LCSC / MPN / Manufacturer / Block / Why. L1 untouched (core supply open).
