---
name: rodia-part-picker
description: Pick components for the RODIA board, one functional block at a time:
  turn the requirements in Docum/ into a spec, check RODIA Pathfinder parts first,
  find JLCPCB-assemblable candidates, propose one with a challenge, and on Vit's yes
  write it into the KiCad schematic and the Parts_pick/ log. Use when Vit asks to
  pick, choose, select or compare a component or block for RODIA, or to continue
  part picking.
---

# RODIA part picker

Vit decides; you prepare the decision and question it. Never state stock, price,
LCSC numbers or specs from memory: every number comes from a live lookup or a
datasheet you just read.

## Files
Paths are relative to the repo root (~/kicad/RODIA):
- Parts_pick/README.md: index of blocks and their status. **Read first, every time.**
- Parts_pick/context.md: where RODIA is used and its open questions. Read once per session.
- Parts_pick/<block>.md: one file per block (power, mcu, imu, baro, usb, sd,
  connectors, pyro, passives, …). It holds the decision, why, the rejected
  candidates and the discussion.
- Docum/RODIA_technical_overview_EN.pdf: the requirements for each block (the PDFs
  are current; the .tex sources may be behind).
- Pathfinder parts: the table in context.md. Its full schematic is
  ~/kicad/RODIA Pathfinder/middle - Main - Trinity rocket /PCB2.3_RODIA_Pathfinder/Test.kicad_sch
- KiCad/RODIA/RODIA.kicad_sch: where the chosen parts go.

## Order of blocks
Power design and MCU first, because everything else depends on their voltages
and interfaces. Then sensors, USB, SD, pyro, connectors, and passives last.
Follow README.md; if Vit names a block, do that one.

## One round per part

### 1. Spec (confirm before searching)
Read the block's section in the overview, plus its <block>.md if it exists.
Turn a vague or ranged requirement into numbers with margins, and show where
each number comes from:

| Requirement | Source | Value for search |
|---|---|---|
| Input voltage | overview §3, 6S + spikes | ≥ 36 V |

Where context.md says something is undecided (servo type, Pi model…), say what
each choice would mean for this part, and ask. **Wait for Vit to confirm the spec.**

### 2. Candidates
1. Pathfinder first: if a part in context.md's Pathfinder table can meet the
   spec, it is the first candidate, marked "known from Pathfinder". You must
   still check it against the spec (example: the AO3400A is only 30 V, so it
   fails the pyro rule).
2. Search JLCPCB live with the kicad-happy `lcsc` skill (stock, price, Basic/
   Extended) and/or the KiCad MCP `search_jlcpcb_parts`. Filters: in stock
   (≥ 100 pcs, ideally ≥ 1000); prefer Basic parts.
3. Shortlist 2–3. For each one, read the datasheet sections that matter
   (absolute maximum ratings, electrical characteristics, application circuit).
   Note the parts it needs around it, taken from the datasheet's example circuit.

### 3. Proposal (exactly this format)

> **Proposal: <group>, <role>**   (Block: <block>)
>
> | Spec | Needed | <part> has |
> |---|---|---|
>
> **Part:** <MPN> (<manufacturer>) · **LCSC:** Cxxxx · Basic/Extended ·
> stock <n> · $<price> @10
> **Footprint:** `<Lib:Footprint>`: <standard KiCad / own library / needs import>,
> package matches: yes/no
> **From Pathfinder:** yes/no
> **Needs around it:** <inductor, caps, resistors… from the datasheet>
> **Why:** <one line, goes into the Why field>
> **Rejected:** <part>: <reason> · <part>: <reason>
> **Have you considered…** <at most 2 real points, grounded in context.md
> (RC car, rocket, drones, Pi). Leave the section out rather than invent one.>
>
> **Agree?** yes / show alternatives / let's discuss / second opinion

- **show alternatives:** propose the next candidate in the same format.
- **let's discuss:** argue it out with Vit, then propose again.
- **second opinion:** only for big decisions (MCU, power design). Start one
  general-purpose agent with the spec, the candidates and context.md, and ask
  it to argue *against* the proposal. Report what it says in a few lines.

### 4. On yes
1. **Footprint:** use a standard KiCad footprint if the package matches
   exactly, else one of Vit's libraries in ~/kicad/libs. Otherwise import the
   symbol, footprint and 3D model by LCSC number into KiCad/RODIA/libs/ (a project
   library, so the repo stays complete), and tell Vit.
2. **Schematic:** first check that KiCad does not have RODIA.kicad_sch open
   (`pgrep -a eeschema`). If it does, ask Vit to close it. Add the symbol with
   the KiCad MCP in the staging column at the top left (x = 25.4 mm, y from
   25.4 mm downward, at least 15 mm below the lowest staged part, on the 2.54 mm
   grid). Set Value, Footprint, Datasheet, LCSC, MPN, Manufacturer, Block, Why.
3. **Log:** write or update Parts_pick/<block>.md (template below) and the
   block's row in README.md.
4. **Requirement changes:** if the choice changes a requirement (e.g. a
   stronger servo buck because of the RC car), note it in the block file and
   ask whether to update the technical overview.
5. **Datasheet:** download it into Datasheets/<MPN>.pdf.
6. Do not commit or push unless Vit asks.

### Passives
Don't go through them one by one. Propose standard values in one table per type
(e.g. all 100 nF 0402 X7R ≥ 16 V → one LCSC part, Basic) and get one yes for the
whole table. Ask separately only about special cases: high voltage, current
sense, precision dividers.

## Block file template
```
# <Block>
Status: open | in discussion | decided <date>

## Agreed spec
| Requirement | Source | Value |

## Candidates
| Part | LCSC | Basic/Ext | Stock | Price | Result |

## Decision
<MPN> · <LCSC> · `<footprint>` · <reference>
Why: …
Needs around it: …
Datasheet: ../Datasheets/<MPN>.pdf

## Discussion
- Claude: "Have you considered …" → Vit: …
- Requirement change: … (overview updated: yes/no)

## Open questions
```
