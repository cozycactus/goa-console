# External PSU — Specification, v0.3 (January 2027)

The console's power supply sits outside the chassis (architecture 3.3). Sections 1–3 are the study
(requirements, four options). **Ruslan chose option B on 2026-10-22**; sections 5–7 are its design,
simulation and schematic.

**Changes.** v0.3 (2027-01-01, LP1-LP3): MOSFET regulators with one shared reference ramp replace the two LM1084-ADJ; LRS #1 at 24.0 V;
both crowbars fire together. Outline and heatsink unchanged; terminals turned, the LRS stack 16 mm further back in the case. v0.2: option B.

## 1. Requirements

| Item | Value | Source |
|------|-------|--------|
| Rails | ±17 V | strip and master design rails |
| Current | +V 3.27 A typical, ≈ 4.50 A in the worst corner (master v0.17; 4.54 A accepted) (every op-amp at maximum IQ, every LED lit; accepted 2026-10-26); −V 2.80 A typical; **design 4 A per rail** (2026-10-26 with MET1 / RET1; 3.09 / 4.33 A accepted 2026-10-25; 2.65 / 3.8 A with strip v4.0) | master spec §27 |
| Abs max at the console | OPA1612 ±20 V; DRV134 ±18 V recommended | datasheets |
| Ripple and noise at the output | ≤ 1 mV pk-pk, 20 Hz–20 kHz; nothing large above 20 kHz either | the strips' 10 Ω + 220 µF filter only starts at 72 Hz |
| Link | 7-pin XLR (console: Neutrik NC7MD-LX). Pin 1 earth; 2–3 +V; 4–5 0 V; 6–7 −V. Cable 7 × 1.0 mm², ≤ 2 m (≈ 70 mV drop at 4 A) | master spec §24 |
| Grounding | 0 V floats inside the PSU; it meets mains earth only at the console's star point. Pin 1 carries mains earth to the console chassis | architecture 3.4 |
| Start-up and shut-down | Both rails rise and fall together: the console mutes only the phones (master §8, v0.16), so a rail on its own is a step on the line outputs | — |
| Faults | Short-circuit proof per rail; **overvoltage crowbar per rail**, because a shorted pass element would put 21.6–29 V on a rail rated ±20 V | — |

The console's load capacitance is about 6.5 mF per rail in the strips plus about 5 mF in the master.
At a 5 A current limit the rails charge in ≈ 40 ms; a soft start of ≈ 100 ms keeps the supply out of
current limit.

## 2. Options

| | A. Linear | B. SMPS + LC + LDO (recommended) | C. SMPS + LC only | D. Used Soundcraft CPS275 |
|---|---|---|---|---|
| How | Toroid 2 × 20 V (separate secondaries), bridge and 2 × 10 000 µF per rail, each rail its own floating positive regulator (output to 0 V for −V) | Two isolated Mean Well LRS-150-24 (24 V 6.5 A, set to 21.6 V), 10 µH + 2200 µF, LT1084-class LDO (5 A, 1.5 V dropout), floating like A | Two Mean Well LRS-150-15 (15 V 10 A, set to 17.0 V), π filter 2200 µF + 10 µH + 2200 µF, common-mode choke | Soundcraft's PSU for large Delta-era consoles: ±17.5 V at 5.25 A, +5 V 1 A, +48 V 0.3 A |
| Regulator heat per rail | 23 W typical, 33 W at 4 A, 44 W at 4 A and +10 % mains | 12 W typical, 18 W at 4 A | none | (inside the unit) |
| Heatsinking | about 1 °C/W per rail; pass transistors (two TO-247 per rail), since an LM338 in TO-220 (4 °C/W junction-case) cannot shed 23 W | 3.6 °C/W per rail | — | — |
| Size / weight | 300 VA toroid, 2 big heatsinks, about 5 kg | 2 × 150 W SMPS modules, small sinks, about 1.5 kg | smallest | 2U rack unit |
| Ripple at the output | 1.3–2 V pk-pk at the regulator input; 60–75 dB rejection → about 0.5–1 mV | SMPS 150 mV pk-pk at ≈ 65 kHz; LC: −71 dB → about 40 µV; then LDO | about 0.1–0.5 mV of switching residue plus spikes; the strips' RC filters take another 59 dB at 65 kHz | Soundcraft spec (manual not obtained) |
| Low mains | valley 21.5 V at −10 % and 4 A (needs ≥ 20 V) | SMPS regulates; no effect | none | — |
| Risks | heat; mains transformer build | SMPS EMI and earth-leakage current (Y caps) | switching residue reaching audio, regulation only ±1 % | age (recap), unknown connector pinout (needs an adapter cable to the NC7), availability |
| Cost (parts) | high (toroid, sinks, case) | medium | lowest | used-market price |

Common to A–C: IEC inlet with fuse and switch, an earth-bonded metal case, a 2-pole mains switch. Per
rail: an SCR crowbar triggered at ≈ 19.5 V (zener + gate resistor), which shuts the SMPS down
(hiccup) or blows the fuse; reverse diodes and a 100 nF / 10 µF output stack at the XLR; soft start
(A: on the regulator's ADJ pin; B: the LDO's ADJ; C: the SMPS's own).

## 3. Recommendation

**B: SMPS with an LC filter and a linear post-regulator.** It is as quiet as A at the output (the LC
filter removes the switching ripple before the LDO, and the LDO removes what's left). It runs a third
as hot and weighs a third as much. The isolated SMPS outputs make the floating-rail trick free (two
identical positive regulators). Keep the PSU external and in a steel or aluminium case, as decided, so
SMPS fields stay away from the console.

A is the purist's choice if heat and weight don't matter. C is fine for the test jig and is cheap to
try first; its residue can be measured on the jig (test 6). D is attractive if a CPS275 turns up: get
its pinout from the Soundcraft manual and make an adapter cable to the NC7.

## 4. Decision

Option B (2026-10-22): two isolated Mean Well LRS-150-24, LC filter, linear post-regulators as two identical floating
positive regulators, crowbar per rail. **Since v0.3 (2027-01-01, LP1-LP3, `docs/proposals/psu_linear_proposal.md` option H)**
the two independent LM1084-ADJ are replaced by MOSFET followers that share one reference ramp: both rails start together,
stop together and go down together in a fault. Sections 5-7 are that design.

## 5. Design

```
LRS-150-24 (+) ── J (2-way) ── L 10 µH ── X_LC ─┬─ 2200 µF 35 V + 100 n ── RTN
                                                └─ Q IXTP80N075L2 (D)  (S) ── 0R05 ── OUT ── 7-way terminal
           gate ── 470 Ω ── error amplifier;  47K + 12 V zener to OUT;  MMBT3904 across 0R05 (peak limit)
OUT ── 220 µF + 100 n;  SS54 (reverse);  green LED + 4K7
crowbar: 66K5 / 10K (1 %) ∥ 2n2 → TL431 ref; TL431 cathode ── 1K ── PNP base (4K7 to OUT);
         PNP (MMBT3906) collector ── 100 Ω ── SCR gate (1K to RTN);  SCR 2N6505G anode OUT, cathode RTN

shared:  TL431 2.5 V ── 75K ──┬── 75K ── RAMP (1 µF) ── +V error amplifier (+V = 6.83 × RAMP)
                              └── BSS138 to 0V, gate = STOP
         −V error amplifier holds (+V) + (−V) = 0
```

- **Stacking.** +V rail: OUT = +V, RTN = 0 V. −V rail: OUT = 0 V, RTN = −V. The two SMPS outputs
  are isolated, so both rails use the same positive regulator and the same crowbar.
- **SMPS settings: LRS #1 at 24.0 V (the factory setting), LRS #2 at 21.6 V.** The +V MOSFET's gate is driven from its own raw supply and needs
  up to 22.9 V at the worst threshold (4.5 V), minimum gfs (24 S) and 4.5 A; the op-amp's swing, the ripple and the 1 % setting add about 0.5 V. The −V gate is driven from VB12 (12 V above 0 V, from POS_LC), so LRS #2
  needs no extra headroom. Turning LRS #1 up was preferred to a boost converter: no switching node on the board, for about 8 W of heat.
- **Output.** 2.495 V × (1 + 10K5 / 1K8) = 17.05 V. −V mirrors +V within the 1 % of R29 / R30 (±0.17 V).
- **Start.** STOP goes low 0.4 s after both raw supplies are up (POS_LC over 22.2 V; NEG_LC over 20.0 V, sensed by a TL431 and an
  LTV-817S optocoupler), then RAMP rises with τ 150 ms. −V lagging by more than 0.2 V pulls the ramp down until it has caught up.
- **Stop.** POS_LC under 21.0 V or NEG_LC under 20.0 V: STOP high within 2 ms, RAMP falls with τ 75 ms and both rails follow it.
- **Current limit.** 0R05 and an MMBT3904 cap the peak a shorted output draws from the 2200 µF at about 13-15 A. The lasting limit is the
  LRS's own (110-140 %, hiccup): the raw supply collapses, the supervisor stops both rails and retries after 0.4 s.
- **Crowbar threshold.** 2.495 V × (1 + 66K5/10K) = 19.1 V nominal (≈ 19.2 V typical with the TL431's
  reference current; 18.6–19.9 V worst case, still safe): 2.1 V above the output, 0.9 V below the OPA1612's 20 V
  absolute maximum. A TL431 rather than a zener, because a 25 A SCR's gate
  current (up to 30 mA) would move a zener's trip point by more than a volt. The PNP gives the gate a
  hard pulse.
- **Crowbars fire together.** Rails more than 2.5 V apart: an NPN / PNP pair fires the crowbar of the rail that is still up.
- **After a crowbar.** With a shorted MOSFET the SCR holds its rail near 1 V, the LRS hiccups and the other rail stays down: switch off and
  repair. After a passing fault the rails come back by themselves.
- **Parts.** Littelfuse IXTP80N075L2 (75 V, 80 A, a linear-rated MOSFET; its tab is the drain, so the tabs sit at the raw supplies; drop-in fallback IXTP64N10L2, `docs/build/sourcing.md`);
  OPA1656 × 2 and LM393 (already in the console's BOM); Bourns CRA2512-FZ-R050ELF sense resistors (50 mΩ 1 %, 3 W at 70 °C; 1 W at the 4.5 A corner);
  Bourns 2100LL-100-H-RC (10 µH, 11.4 A, 5 mΩ); 2200 µF 35 V low-ESR (Rubycon 35ZLH2200MEFC16X25, 16 × 25);
  onsemi 2N6505G SCR (25 A, ITSM 250 A, TO-220); TL431 (SOT-23).
- **Mains side (chassis wiring, not on the PCB).** IEC inlet with fuse (T2.5A at 230 V, T5A at 115 V)
  and a 2-pole switch → both LRS-150 AC inputs (set their 115/230 V switch). FG terminals, the case
  and the NC7 pin 1 all go to the earth stud. 0 V stays isolated from earth in the PSU; it meets earth
  only at the console's star point.
- **Output connector.** Neutrik NC7FD-LX (female) on the PSU panel, wired from the PCB's 7-way terminal:
  1 earth, 2–3 +V, 4–5 0 V, 6–7 −V. Cable NC7MX ↔ NC7FX, 7 × 1.0 mm², ≤ 2 m.

## 6. Simulation (`sim/review/psu_linear/psu_board.py`, both rails)

The deck is built part by part from the board's netlist and drives the console load of the output-mute study (2 m cable, 24 strips, four
groups, master) with unmuted DRV135 outputs. Op-amps, TL431, comparators and SCRs are behavioural; heating and the LRS's hiccup are not
modelled. Every figure is an estimate until the bench. Output: `psu_board.out`.

| Check | Result |
|-------|--------|
| Switch-on, both together or either unit 300 ms late | main outputs ≤ 8 mV differential, ≤ 104 mV common mode; group subs ≤ 13 / 263 mV; rails within 0.4 V of each other. Same with the MOSFET threshold at 2.5 or 4.5 V |
| Switch-off, units up to 16 ms apart | main ≤ 47 / 168 mV; at 4.5 A on +V ≤ 61 / 95 mV, subs ≤ 138 / 213 mV |
| v0.2 for comparison (output-mute study) | 0.4-1.0 V differential, 1.3-4.5 V common mode |
| One LRS dies while playing | main ≤ 40 / 147 mV, both rails ramp down |
| Either rail shorted at the PSU, 0.05 Ω | both rails down together; main ≤ 86 / 136 mV, subs ≤ 138 / 213 mV. Peak 15-16 A, under 20 J in the MOSFET |
| Either MOSFET shorts | both crowbars fire; that rail peaks at 21.6 V for microseconds at the PSU terminals; main ≤ 53 / 150 mV |
| +1 A load step at the console | −67 mV, back within 2 mV after 8 ms |
| Loop gain, 0.2-4.5 A, 0-2 mF extra load capacitance | crossover 0.4-5.1 kHz, phase margin ≥ 50° at the working load, ≥ 29° at the worst corner (0.2 A, +2 mF, minimum gfs), gain margin ≥ 55 dB |
| MOSFET heat | 22.7 + 12.6 W typical, 31 + 13 W at 4.5 / 2.8 A; 78 + 64 W peak while the console charges |

`sim/psu.cir` is the v0.2 deck (LM1084, one rail). Its crowbar and ripple results still hold, since those parts are unchanged: the SCR fires
17 µs after a shorted pass element, and the LC filter takes the SMPS's 150 mV pk-pk at 65 kHz to 0.7 mV at the regulator input (−47 dB,
limited by the 2200 µF's 18 mΩ ESR).

## 7. Schematic and board

`psu.kicad_sch`, generated by `tools/gen_psu.py` (both rails, the shared control circuits, the output terminal, status LEDs). The
SMPS modules, the mains wiring and the NC7 socket are chassis parts wired to the PCB's terminals.

`psu.kicad_pcb` (`tools/place_psu.py`, placement only), 120 × 60 mm, the same outline, holes and TO-220 positions as v0.2:
- **Top edge:** Q1, Q4, Q5, Q8 (TO-220) in a row, their tab backs 1.68 mm proud of the edge (2026-10-26): with the
  edge 0.3 mm inside the case's 1.63 mm front panel, they reach the heatsink through a window and a 0.25 mm pad.
  Bodies 6 mm above the board, leads pre-bent about 1 mm towards the heatsink; bolt the tabs first, solder last (2027-01-01).
  Build board, front panel and heatsink as one unit outside the base (the solder side is out of reach inside it, and the LRS stack blocks a
  screwdriver); it comes out the same way for service.
- **Rails:** +V on the left, −V on the right: gate parts and sense resistor beside each MOSFET, crowbar parts beside each SCR. The shared
  control circuits sit between the two chokes.
- **Bottom edge:** SMPS #1 in (left), earth, the 7-way console output (centre), SMPS #2 in (right). The
  wire openings face out. Silk labels show the wiring; pin 1 is on the left (since 2027-01-01; turned 180° before, the openings faced into the board).
- **Checks:** 0 schematic-parity issues, 0 DRC errors. 20 silkscreen warnings: the four TO-220 outlines overhang the
  edge by design. Copper routing is Ruslan's; 4 A paths
  (inputs → chokes → MOSFETs → sense resistors → output) want ≥ 3 mm tracks or pours on both layers.

## 8. Heatsink and case

- **Heatsink.** All four TO-220s go on one aluminium heatsink. Only the MOSFETs dissipate; the SCRs
  conduct only after a fault. Each tab needs a heat-conducting insulating pad (Parker CHO-THERM T500, 0.25 mm) and a shoulder washer, because the MOSFET tabs sit at the raw
  supplies (POS_LC, NEG_LC) and the SCR tabs at +V and 0 V.

  | Load | MOSFET power |
  |------|--------------|
  | Typical (3.3 / 2.8 A) | 22.7 + 12.6 = 35.3 W |
  | Worst corner (4.5 / 2.8 A) | 31 + 13 = 44 W |

  Chosen (`docs/proposals/psu_case_proposal.md` PC1-PC3, signed off 2026-10-26): **Fischer SK 47 75 SA** (200 × 40 × 75,
  ~0.85 °C/W) on the case's **front** end panel, fins vertical. The TO-220s pass through a 96 × 18 mm window onto
  the heatsink base; each has a pad and a shoulder washer. The +V MOSFET in a 35 °C room, limit 150 °C
  (estimates: 0.35 °C/W junction to case; distributors give the heatsink three values):

  | Heatsink | Sink, typical / worst | Junction, CHO-THERM T500 (1.07 °C/W), chosen | Junction, Kerafol 86/82 (0.5 °C/W), more margin | Junction, ordinary Sil-Pad K-10 (1.87 °C/W at 100 psi) |
  |---|---|---|---|---|
  | 0.85 °C/W (Farnell) | 65 / 72 °C | 97 / 116 °C | 84 / 99 °C | 115 / 141 °C |
  | 1.05 °C/W (RS) | 72 / 81 °C | 104 / 125 °C | 91 / 108 °C | 122 / 150 °C |
  | 1.1 °C/W (TME) | 74 / 83 °C | 106 / 127 °C | 93 / 110 °C | 124 / 152 °C |

  So an ordinary silicone pad is not good enough here. The pad figures are calculated over the tab's ~1.45 cm². T500: Parker's
  0.19 °C·in²/W at 300 psi plus about 0.05 for the adhesive; at a lower pressure it is worse, so tighten the M3 screws evenly.
  Kerafol: 0.25 mm of 6.5 W/m·K is 0.27, the rest is allowed for contact. Measure it on the bench; if the T500 runs hotter than the
  table, change to Kerafol, same thickness. The front was chosen over the side: the 1402K's side
  walls are split by an extrusion. A thermal switch (normally closed, 85 °C) in series with the mains switch is
  optional protection.
- **Case.** **Hammond 1402KV**: aluminium, vented, 254 × 244 × 99 mm.
  - Inside: the regulator board across the front; the two LRS-150-24 stacked behind it (the upper on a 2 mm shelf on
    four 45 mm posts), each on two M3 × 5 screws from below, terminals to the left seen from the front. Set LRS #2's voltage before mounting.
  - Rear: **Schurter DD11** (IEC C14 inlet, 2-pole switch, fuse drawer: T2.5 A at 230 V), the NC7FD-LX output and the
    M4 earth stud. Front: the heatsink and the power LED.
  - The mains switch moved from the front into the rear inlet, so no mains wiring crosses the case.
  - Drilling: `psu_case/` (`python3 tools/psu_case_fab.py`).
