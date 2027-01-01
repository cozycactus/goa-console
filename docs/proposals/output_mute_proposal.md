# Output mute without a contact in the signal path (proposal, 2026-11-13)

**Superseded for the line outputs, 2026-12-31:** signed off 2026-11-13, applied as master v0.15, then taken off main, mono and C/R the same
day by Ruslan (master v0.16); the phones part (option D, QG) stays. See Sign-off at the end. The text below is the study as written.

Reviewed by Codex (GPT-6.1 Sol, maximum effort) on 2026-11-13: section 16. Recommendation: section 17
(option 4-c2 for the line outputs, option D for the phones, the control fix QG, a longer timer).

**Simulation:** `sim/review/output_mute/`, ngspice 46. TI's PSpice models stay out of the repo (licence): the decks read
them from `sim/review/master/models/` (git-ignored) or `$TI_MODELS`. `tipatch.py` builds a patched copy of
`DRV134.LIB` at run time (see 2.2).

| Deck | What it covers | Output |
|---|---|---|
| `om_drv.py` | one DRV135 output: power-up skew, mains-off, crowbar, dip; contact maps series / shunt / none | `om_drv.out` |
| `om_shunt.py` | option 1: programme while muted, thermal, make / break, depth, phantom, shorts, TS, failures | `om_shunt.out` |
| `om_track.py` | both PSU rails (LM1084 fold-back), console load, option 2a | `om_track.out` |
| `om_entry.py` | option 2b: a switch between the PSU's regulators and its output | `om_entry.out` |
| `om_phones.py`, `om_phones_stab.py` | phones options A-F; stability with the feedback tap moved | `om_phones.out` |
| `tipatch.py` | the patched TI macro for runs below ±2.8 V | - |
| `om_rails.py` | the full PSU + console with the patched macro: round 1 re-run, the "neither" baseline, 2c at component level, the groups | `om_rails.out` |
| `om_upstream.py` | the op-amps ahead of the drivers: bias currents and offsets of 24 strips, the groups and the master | `om_upstream.out` |
| `om_inmute.py` | the J112 input mute: ladder, gate drive, with option 1, alone, failures, stability | `om_inmute.out` |
| `om_phones2.py` | phones option D: the part, the DC detector, the ±VP window, K6's release time, B2, the switch-free variant | `om_phones2.out` |
| `om_ssr.py` | option 4: the part, the LED drive, c1 / c2 / c3, side by side with as built and option 1 | `om_ssr.out` |
| `om_ctrl.py` | the common control and relay timing: the control at component level, the G6K, PhotoMOS elements, the bus events, the dip and timing tables | `om_ctrl.out` |
| `om_phones3.py` | phones option D at component corners: the LED shunt, the detector, the ±VP window, the part | `om_phones3.out` |
| `om_linpsu.py` | a single linear PSU (psu_spec option A) with four regulator variants, in the full console deck | `om_linpsu.out` |
| `om_phase.py` | the bracketed worst-phase search used to refine the decisive rows (self-test inside) | - |
| `om_opt4dyn.py` | option 4 on the common control: crowbars on the real bus, the control and bbm fixes, short dips, c2's events, un-mute | `om_opt4dyn.out` |
| `om_opt4hw.py` | option 4's drive (QG, the strings, the bbm with Q_r), RV9b, placement with the real land patterns, cost | `om_opt4hw.out` |
| `om_opt1im.py` | option 1 + input mute: the v3 gate drive, dips and sags, C/R and mono at driver level, slow release, placement | `om_opt1im.out` |
| `om_upstream_skew.py` | the upstream op-amps with one supply late or lost, the timer value, a random-sign population | `om_upstream_skew.out` |

## 1. Why

Ruslan, 2026-11-12: **"I do not want relays in the signal path."**

Today the master mutes six outputs with Omron (now Aratas) G6K-2F-Y DC12 relays (master parts S1, 2026-10-23;
`master_section_spec.md` §8, §20, §21):

| Relay | Output | COM | NO | NC |
|---|---|---|---|---|
| K1-K3 | main L / R / mono | connector | the DRV135's Sense node | GNDA |
| K4 / K5 | C/Room L / R | connector | the DRV135's Sense node | GNDA |
| K6 | phones L / R | jack | the amplifier output after its 4K7 feedback tap | PHONESGND |

So in normal operation every one of these signals passes a closed NO contact. The relays close 2.80 s after both rails
are up (+V > 13.6 V and −V < −14.3 V, LM393B window RAIL_OK, 2M2 / 2.2 µF timer) and release within about 8.5 ms of
either rail crossing its threshold (spec worst case with a 3 H coil; Omron does not give the coil inductance).

**What they are for (spec §8):**
- A DRV135 with its Sense loop is quiet when both rails rise together (≤ 5 mV). With skew between the two
  independently starting LRS-150-24 supplies, its amps run against the dead rail and step the output by volts.
- At mains-off the two rails fall at different rates (the +V unit carries more load) and the same thing happens.
- K6 also keeps DC off the headphones after a supply fault.
- **Not written down until this study (section 8):** the relays also hide the power-up steps of every op-amp ahead
  of the drivers (bias current through the 100K bias resistors, passed by the AC couplers, summed over 24 strips).

**What a change would reverse or touch:** decision S1 (six G6K relays, contact map), "relay mute on the mains"
(architecture), "mute relay after" (the DRV135 line), RV9b (Q1's base-emitter resistor, so a closed relay releases
with −V lost). Under the project's rule this needs the proposal, Ruslan's sign-off, then one record.

**What the request allows** (Ruslan, 2026-11-13):
- A relay contact that only shorts the line to ground while muted and is open in normal play (option 1): **"Yes,
  shunt is OK."**
- A solid-state relay (PhotoMOS) in series with the phones (phones option D, section 5): **"PhotoMOS is OK."**
- A PhotoMOS in the relays' own series places on the main and C/Room outputs as well (option 4, section 4): **"Yes,
  all outputs."**

So the request excludes a mechanical contact in series with the signal, and nothing else.

## 2. How the numbers were made

### 2.1 Labels
Every figure carries its source:
- **beh**: `om_drv.py`'s SBOS094B block-diagram DRV135 with clamped amps and an 85 mA limit. **vmin 0** (beh0): the
  amps drive at any supply (pessimistic); **vmin 3** (beh3): the output stages are off below 3 V of total supply
  (optimistic). Its swing clamps are 2.5 V from each rail; SBOS094B gives (V+) − 2.5 V typ / − 3 V min and (V−) + 1.5 V
  typ / + 2 V min. **bds** / **bdm** (`om_rails.py`): the same block model with SBOS094B's typical / minimum swing.
- **ti**: TI's DRV134.LIB (08JUL2011) as shipped. Its differential gain is 6.78 dB unloaded (each amp 2.175 × VIN)
  against the datasheet's 6 dB ±2 %, so ti currents and dissipations below the current limit run about 8-9 % high.
- **tip**: the same macro with its output-clamp sources patched (2.2).
- **LME macro**: the fitted LME49600 model in `sim/review/master/masterdeck.py`; **LMEB**: the behavioural LME49600 in
  `om_phones.py`.
- **hand**, **est.** (estimate), **ds** (datasheet, with document and page).

Every simulated figure is a model estimate. Each was re-checked by a second agent that re-ran the deck or did the hand
calculation, and the figures here are the checked ones; where the checker disagreed, the text says so. A run counts
only if ngspice did not abort and its time vector reaches the end without padding (two decks had accepted aborted runs
before this rule; their rows were re-run).

### 2.2 TI's DRV134 macro below ±2.8 V
In the vendor macro each output stage clamps with two fixed 2.8 V sources. Below 5.6 V of total supply they cross,
and the macro drives current out of its V+ pin into its V− pin (`python3 tipatch.py`, inputs grounded, outputs as the
master):

| ±V | 0 | 0.5 | 1.0 | 1.5 | 2.0 | 2.5 | 4.5 | 17 |
|---|---|---|---|---|---|---|---|---|
| vendor: current out of V+ (A) | +5.84 | +4.37 | +2.90 | +1.45 | +0.13 | −0.0049 | −0.0049 | −0.0052 |
| patched | −0.0048 | −0.0048 | −0.0048 | −0.0048 | −0.0048 | −0.0049 | −0.0049 | −0.0052 |

So every **ti** figure taken with less than about ±2.8 V on a DRV135 is an artefact of the macro, not of the part:
late-rail standby, the tail of a power-down, a crowbarred rail. Those rows are given as **tip**. Neither tip nor beh
says what a real DRV135 does below its ±4.5 V minimum; that is a bench item.

### 2.3 PSU and console model (`om_track.py`, `om_entry.py`)
- LRS-150-24 (Mean Well LRS-150-SPEC 2025-04-07 p.2): set-up 500 ms, rise 30 ms, hold-up 40 ms at full load
  (≈ 87 / 103 ms at our +V / −V loads by 1/P scaling: a lower bound); overload 110-140 % of rated power, hiccup; no
  remote on/off or power-good. Modelled as a 21.6 V source with an 8 A limit (the real unit hiccups instead).
- LM1084: the fold-back current limit read from SNVS037H fig. 5-2 (25 °C): about 8 A up to 8 V of differential,
  4.3 A at 15 V, 2.5 A at 17 V, 1.0 A at 18 V, 0.71 A at 20 V. `sim/psu.cir` has a flat 6 A and `psu_spec.md` a flat
  5 A; both miss this.
- Console: 9.13 mF per rail from the netlists (strips 6.45, groups 1.08, master 1.59 mF; `psu_spec.md`'s 11.5 mF is
  stale); 2.60 A of op-amp current from +V to −V once the console runs (an estimate below ±6 V: tanh around 2.6 V of
  total supply), plus 0.19 A per rail to ground and 0.52 A of +V LEDs: 3.31 / 2.79 A at ±17 V (spec §27).

### 2.4 The common control and relay timing (`om_ctrl.py`)
Rounds 1-2 used three different relay timings and a behavioural timer that re-armed in 0.2 ms, so round 3 put every
option on one control model. The round-3 checkers confirmed the re-drive, the base current, the sags and the first
move; the re-arm thresholds and partial re-arm times are analytic, checked against one simulated re-arm.
- **The control** at component level, values from `master.net`, device models from `sim/mute.cir`: the RAIL_OK window
  U10 (no hysteresis), the 2M2 / 2.2 µF timer with its real discharge path (D8 + R56 into RAIL_OK), U11A, Q1 with R58 /
  R59 / R240 and D10 / R60. It matches `sim/mute.cir` within 4.4 ms on the 2.8 s close and within 0.04 ms on every
  release. Q1's base current is 1.54 mA (forced beta 35).
- **The bus:** `om_rails.py`'s full PSU, 2 m cable and console for 36 events, replayed as waveforms. The main L Sense
  node first moves (> 10 mV) 1.98 ms after a −V crowbar (beh0; 3.45 ms bds0, 2.51 ms bdm0), 1.66-1.98 ms after a +V
  crowbar and 55-67 ms after the SMPS output starts falling at mains-off.
- **The G6K** (est.; Omron publishes no coil inductance): pick-up ~6.0 mA and drop-out ~2.0 mA from the catalogue's
  temperature figure (p.4), mechanics 1.3 typ / 3.0 max ms after the threshold, L 0.4 / 1 / 3 H. L = 3 H contradicts the
  datasheet's 3 ms maximum operate time, so 0.4-1 H is the working range. In the circuit (560R, 1N4148 across the coil)
  the NO opens 1.3-2.2 ms (typ) / 3.0-3.9 ms (max) after RAIL_OK falls, at 0.4-1 H and 0-70 °C; the NC closes 0.3 ms
  later.
- **PhotoMOS elements** reach each datasheet test circuit's own 10 % / 90 % point at the datasheet time (round 2's
  form-B model was 43 % early).

Two findings change earlier figures and touch the as-built control as well:
1. **A short dip can drop the relays without re-arming the timer.** 60 s after un-mute (the timer capacitor near +VL),
   a RAIL_OK low of 0.5-3.9 ms (+V dip) or 0.5-4.9 ms (−V dip) drops the 0.4-1 H coils (the NC closes 1.7-5.6 ms after
   the dip starts) while MUTE_GO stays high, so the drive returns at once, without the 2.8 s mute. Longer lows re-arm
   only partly (0.1-2.5 s); the full 2.76 s needs about 7-10 ms. In the first 0.1 s after un-mute any low of 0.2 ms or
   more re-arms (partly). What this does to each option is in 4.4 and 7.
2. **After a −V crowbar the as-built control turns Q1 back on.** −VL collapses with −VBUS (R8 10R + C8 47 µF), and
   RAIL_OK's low level, set by U10's output sitting on −VL, rises with it. Once it is above about −7.9 V, D10 / R60 can
   no longer hold Q1's base low against R59 from MUTE_GO, which stays high until C57 has discharged (8.9 ms). So Q1
   conducts again from about 0.6 to 8.9 ms after the crowbar:
   - G6Ks of 1 H or more release only at 10.9-14.9 ms; the 0.4 H ones release, re-close and release again;
   - every PhotoMOS on RLY_DRV is lit again from about 0.9-2.2 ms to 9 ms, which covers the Sense node's first move;
   - slow −V losses (one LRS stopping, a supply conductor opening) and the first 0.1 s after un-mute are not affected.

   Spec §8's "the relays release within about 8.5 ms" does not hold after a −V crowbar. Any option that keeps Q1 must
   fix this; for the phones string one BAS16 from the detector's fault line to RAIL_OK holds it off (section 5). The
   line outputs' fix is in 4.3.

Spec §8's other figures, against this model: the "3.3 mA" base current is 1.54 mA; "outputs move within 1.5 ms" of a
crowbar is 1.66-3.45 ms on the real bus; "first move 28-45 ms after a threshold" at mains-off is 42-55 ms; the +V
threshold is 13.53 V, not 13.6 V (VREF6 sags with +VBUS through R49).

## 3. As built (the reference)

`om_drv.py`, one DRV135 output, 10K + 100 pF per leg, contacts 100 / 50 mΩ, the NC closing 9.5 ms after a threshold.
Peak at the connector, mV.

| Event | No relay, beh | No relay, ti; tip | Relay (series), beh | Relay (series), ti; tip |
|---|---|---|---|---|
| power-up, both rails together | 5.0 diff / 1.3 CM | 3.3 / 4.0; 4.0 / 31 | 0 while muted; un-mute step 0.03 | 0; step 3.4 diff / 4.0 CM (both) |
| power-up, −V 10 / 30 / 100 / 300 ms late | 163 / 479 / 606 / 606 diff; 1134 / 1900 / 2889 / 3013 CM | 154 / 503 / 583 / 583; 998 / 1759 / 2702 / 2847; tip 606-697 / 229-2855 | 0; step 0.02-2.3 diff | 0; step 1.3-3.5 diff, ≤ 4.0 CM (both) |
| power-up, +V 100 / 300 ms late | 608 diff; 2885 / 3017 CM | 583; 2696 / 2838; tip 697 / 2662-2847 | 0; step 0.66 / 2.4 | 0; step 3.7-5.6 (both) |
| mains-off, one rail 30 ms first (0.25 V/ms) | 1553 diff, 2880 CM | 1428-1462, 2574-2603 (both) | 0.04 | 1.9 / 2.2 (both: the macro's offset) |
| mains-off, both together at the load rates (+V 0.288, −V 0.243 V/ms) | 721 diff, 1130 CM | 749, 1143; tip 561, 843 | 0.04 | 1.9 / 2.2 (both) |
| one rail crowbarred in 1 ms | 1801 diff, 3198 CM, first move at 1.5 ms | 1620-1648, 2844-2883 (both) | **the same**: the relay is too slow | the same (both) |
| one rail lost in 68 ms | 1555 diff, 2880 CM | 1429, 2603 (both) | 0.04 | 1.9 / 2.2 (both) |
| 20 ms dip to ±12 V | 0.04 | 1.9 (both) | 0.04; the relays re-arm 2.8 s after the dip | 1.9 (both) |

tip is the patched macro of 2.2 (`om_rails.py` (a)). Where the DRV135 runs on one full rail and the other near 0 V (a
late rail, a lost rail, a crowbar) tip equals ti within ~10 %, so those ti figures stand. Where both rails are low
together (the start of every ramp, the 10 ms skew) the two differ by up to 4× and both are artefacts. 1.9 / 2.2 mV is
the macro's own static offset, not an event. The full PSU + console baseline without relays is in 9.6.

On the real bus with the common relay timing (2.4, 4.3) the as-built −V crowbar leaks 1.55-1.83 V diff / 2.6-3.2 V CM
(beh0) or 0.85-1.25 V (bds0) at every G6K inductance, because of the re-drive; the +V crowbar 0-1.41 V by the
inductance. The table's 'the relay is too slow' holds.

With programme present the relay leaves only the change of the receiver's load at un-mute: ≤ 0.36 V at 50 Hz +10 dBu,
≤ 27 mV with pink noise at 0 dBu, 3.3 mV at 1 kHz 0 dBu (`om_shunt.py`, ti).

## 4. Option 4: a PhotoMOS in each relay's series place

`om_ssr.py` (round 2), `om_opt4dyn.py` (round 3: the crowbar on the real bus, the control fix, short dips, c2's events)
and `om_opt4hw.py` (round 3: the drive, placement with the real land patterns, BOM), each with its checker.

### 4.1 The change
- Each line relay's series contact (K1-K5: the NO between the Sense node k_P / k_N and the line k_XP / k_XN) gets a
  Panasonic **AQW212S** in its place: GU SOP 2 Form A (ASCTB141E), 60 V, 0.4 A, Ron 0.83 typ / 2.5 max Ω, Coff ~85 pF
  at 0 V (~30 pF at 10 V), on 0.65 / 2 ms and off 0.08 / 0.2 ms (typ / max at 5 mA). Channel 1 switches the hot leg,
  channel 2 the cold leg.
- The relays stay in the netlist on their as-built wiring but are not fitted (DNP), with their 560R and 1N4148: no
  reference moves, and fitting a relay later gives as built back (as built + a PhotoMOS in parallel = as built).
- The LEDs run in series strings from +VBUS through resistors into RLY_DRV, so Q1 and the whole as-built control
  stay: the switches close 2.8 s after both rails are up and open when RAIL_OK falls. Round 3 adds a gate on Q1
  (4.3) and sizes the strings for ≥ 7.3 mA at the 13.6 V threshold (4.7). An open LED, resistor or Q1 leaves its
  outputs muted.
- No new audio net: the k_P / k_XP split, the jack board and the BAV199 clamps stay as they are.

### 4.2 What holds the line while muted: c1, c2, c3

| | c1: nothing | c2: the G6K kept as a shunt | c3: a form-B PhotoMOS per leg |
|---|---|---|---|
| Circuit | the AQW212S only | COM on the line, NC to GNDA, NO unused (option 1's map), plus the AQW212S | a TLP4176A (or AQY412S) from each leg to GNDA, closed when dark, plus a break-before-make network (Q2 BSS138, 100K, 1 µF) that keeps the AQW212S off for 10-30 ms after the form-B part is told to open |
| The line, off or muted | not held: the AQW212S's 85 pF to the Sense node | NC ≤ 0.1 Ω | form-B part 1-2.5 Ω |
| Mute depth, 1 / 10 kHz, into 10K + 100 pF per leg (as built ~−184 dB, est.) | −45 / −25 dB; −32 / −13 dB into 47K | −145 / −125 dB | −117 / −97 dB |
| Phantom on an unpowered console | the line floats to 1.9-17 V by the rail's load (~1-2 V in a full console) and back-feeds +VA through the BAV199s | as built (7.05 mA in the NC) | the form-B part carries 7.04 mA, line 0.02 V |
| A TS receiver while muted, 1 kHz +4 dBu | hears −52 dB | as built | −124 dB |
| Parts on the master (round 3 drive) | 11 | 18; the relays stay fitted | 31 |

c2's dynamics were run in round 3 (4.4-4.5).

### 4.3 The control fix: the −V crowbar re-drive (round 3)
On the common control model (2.4, finding 2) the as-built control turns Q1 back on from ~0.7 to 8.9 ms after a −V
crowbar. Every option-4 map then re-closes its switch onto the collapsing driver (`om_opt4dyn.py` (e), main L):
- **Without a fix:** c1, c2, c3 and c3w all leak about 1.51 V diff (beh0) / 0.78 V (bds0); as built leaks 1.55-1.83 V
  diff / 2.6-3.2 V CM (beh0), 0.85-1.25 V (bds0), whatever the G6K's inductance. This holds for opt4dyn's drives.
  With opt4hw's c2 drive (4.7), Q_r restarts the bbm delay and hides Q1's re-pulse: A stays open and the NC closes at
  11.2 ms (2.3 ms with QG). The phones string still re-closes from 1.6 to 9.0 ms without QG (review, 16).
- **Fix QG** (`om_opt4hw.py`): a BSS138 in Q1's emitter, its gate on RAIL_OK through 1M / 470K (3 parts). RLY_DRV is
  cut whenever RAIL_OK is low, whatever MUTE_GO does. A stays open from 0.09 (typ) / 0.21 (max) ms to the end of the
  window; the TLP4176A is closed from 0.31 / 1.01 ms. The critic re-ran it at the LM393B's 6 mA minimum sink, where
  RAIL_OK only reaches −1.9 to −4.9 V and D10 / R60 can no longer hold Q1: with QG the drive is off at 0.02 ms;
  without it A conducts until ~10 ms.
- **Fix (ii)** (`om_opt4dyn.py`): an MMBT3906 + 1N4148 + 10K + 47R that empties C57 on any RAIL_OK low (5 parts with
  an R_BE). It also removes the re-drive, but it turns every RAIL_OK low of 0.07-0.25 ms or more into a full re-arm:
  a 1.2-2.7 s mute of all outputs, ~7 s with the longer timer of section 8. Its MMBT3906 peaks at 326 mA through the
  47R (200 mA continuous rating).
- **With a fix**, −V and +V crowbars at main L: c3 0.00 mV diff / 0.12-0.14 mV CM at every PhotoMOS corner, beh0 and
  bds0; c1 and c2 1.0 / 1.6 / 2.1 mV diff / CM / leg (beh0), 0.4 / 0.5 / 0.7 mV (bds0). As built + fix (ii) still
  leaks 0-1.39 V by the G6K's inductance: a relay is too slow even when it is told in time.
- **Preferred: QG.** It keeps the as-built behaviour on short dips (no re-arm below ~3.9 / 4.9 ms at the 60 s state)
  and does not interact with the timer value. Fix (ii) was run at jack level, QG only at control level (switch states
  identical); a jack-level run of the chosen drive is part of the implementation.
- The fix belongs in the control, so it repairs as built too (as built + QG: the relays still transfer late, 4.4).

### 4.4 Power events
- **One-rail crowbar:** see 4.3. On the real bus the Sense node moves 1.66-3.45 ms after the crowbar; A is open
  within 0.28 ms.
- **Mains-off, one LRS stopping:** RAIL_OK falls 12.5-13.2 ms after the SMPS output starts falling, the switches open
  at 12.6-18.8 ms, the Sense node first moves at 55.5-67.7 ms. Jack ≤ 0.01 mV for as built, c2 and c3 (beh0, bds0);
  c1 leaks ≤ 0.6 mV through its open switch's capacitance.
- **Power-up with one rail 10-300 ms late:** while muted c1 passes ≤ 6 mV per leg of the driver's ~4.5 V common-mode
  step (beh3, tip); c2 0.000 mV; c3 ≤ 0.003 mV. The un-mute step is the as-built one, and so is the upstream step of
  section 8: 6.8-9.3 mV at main L and 13.6-18.7 mV at mono at 2.8 s with one LRS 100-300 ms late (up to 17 / 35 mV
  with the OPA1612 input diodes modelled), sub-mV only with ~7 s.

### 4.5 Short dips and un-mute with programme
- **As drawn in round 2 the break-before-make fails:** after a short RAIL_OK dip its 1 µF is still charged, A re-closes
  while c3's form-B part (1.35-1.37 ms) or c2's NC (2.14-2.22 ms) still shorts the line, the DRV135 runs into it at
  84.7-84.9 mA, and the jack then deviates by 2.2-2.4 V (1 kHz +20 dBu) to 10.4-13.3 V (50 Hz +20 dBu) (beh0).
- **The bbm reset** (fix (i): 47 nF / 2.2M with a diode from Q2's gate to the string; or opt4hw's Q_r emptying the
  delay whenever RLY_DRV is high) removes every overlap at the datasheet typ / max corners, for dips of 0.1-20 ms at
  the 0.1 s and 60 s states. Stacked hot / fast corners still leave 0.25-0.59 ms re-close overlaps for dips in a
  0.12-0.2 ms window (checker): a RAIL_OK glitch filter (~0.3-0.5 ms) and comparator hysteresis would close it (the
  crowbar margin allows them; not designed).
- **What a dip costs in play:** c1 gaps the programme for the dip + 0.16-0.46 ms; c2 / c3 for 18-35 ms (the
  break-before-make); as built for the coils' drop-out only. With fix (ii) every glitch becomes a 1.2-2.7 s mute.
- **Un-mute with programme:** like as built. Worst of 6 phases at 50 Hz +20 dBu after a 0.1 s gap: as built 298 / 290
  mV pk / LF, c3 325 / 317, c2 333 / 324; at 50 Hz +10 dBu as built 94 / 92 mV; at 1 kHz +20 dBu 25-26 / 15-16 mV
  (beh0). After a real 2.8 s mute the single-phase figure is ~16 mV at 50 Hz +10 dBu (round 2). The residue is the
  DRV135's own Sense-loop recovery, not an overlap.
- **Muting while playing (c3):** A must open before B closes. A's slow corner opens at 0.27 ms; the TLP4176A closes at
  0.30 / 0.20 / 0.165 ms at 25 / 60 / 85 °C, so the margin is 0.10 ms at 25 °C and ~0-0.05 ms at 85 °C; a faster B
  shorts the playing driver for ~0.06 ms at ~85 mA. No minimum close time is published. c2's NC is mechanically late
  (≥ 1.37 ms).

### 4.6 Phantom, ESD, shorts, level and distortion
- Muted with phantom on: 17.6 V across the open switch (rated 60 V); playing with phantom = as built.
- ESD 2 kV on a muted line (behavioural, ideal 1 ns edge, so upper bounds): c1 lets the line rise to the BAV199 clamp
  (~22 V, hand); c3 holds it at 14 V but couples a nanosecond spike of 85-128 mA into the Sense pin through the open
  switch's 85 pF. As built nothing reaches the driver.
- Both legs shorted while playing = as built (1.07-1.14 W in the DRV135 at +4 dBu; 5-6 mW in each switch).
- Level −0.072 dB into 600 Ω differential at the maximum Ron, ≤ −0.002 dB into 10K. Distortion from Ron's
  non-linearity: H3 −137.6 dB at +20 dBu into 600 Ω (−125.5 dB with half the assumed gate overdrive; a square-law
  estimate, since Panasonic does not publish the overdrive). c3's form-B part adds its non-linear capacitance on the
  line through A's Ron, outside the Sense loop: about −94 dB H3 for a 20 kHz fundamental, −104 dB in band (critic's
  hand estimate). Bench items.

### 4.7 Drive and failures
- **The drive** (`om_opt4hw.py`, its checker): QG as in 4.3; the A strings of c2 / c3 on their own BSS138 Q2 whose
  gate RC (2M2 / 47n from VREF6) gives the break-before-make and is emptied by Q_r whenever RLY_DRV is high; 4-LED
  strings with 1K0 and 2-LED strings with 1K3 (ERJ-P06 0805; the RT0805 lines are rated 103 mW at 85 °C). LED
  currents ≥ 7.3-8.0 mA at the 13.6 V RAIL_OK threshold, ≤ 15.8 mA / 250 mW at 19.7 V, because the AQW212S's operate
  current is 3.2 mA typ at 85 °C (~8-11 mA estimated maximum). Q1 stays saturated with the as-built base network
  for c1 and c3 (IC 29-56 mA); c2 (coils plus LEDs, 38-69 mA) desaturates with a minimum-hFE Q1 at 0 °C from ~18 V
  and needs more base drive (not simulated). +VBUS at 17 V: c1 42.7 mA, c2 91.1, c3 81.8 against today's 53.8.
- **RV9b** (−V lost, Q1's base at 0.18-0.5 V): with QG every string carries ≤ 2.4 µA. Without QG, about 0.25 mA of hot
  Q1 leakage crosses no LED threshold; about 0.75 mA would.
- **Failures:**
  - an open LED, string resistor, Q1 or QG leaves its outputs muted (as a failed coil today). Q1 shorted: no
    power-up delay, but QG still mutes on every RAIL_OK low. QG shorted: the as-built control, re-drive included.
    Both shorted: no mute (as Q1 shorted today). A shorted switch: no mute on that leg (as a welded NO);
  - **c3 can fail unsafe:** with separate B strings, one open B-string part leaves four B's closed (two outputs) under
    a closed A in play, and the DRV135 drives both legs into the short at ~85 mA (1.11 / 1.91 / 2.48 W at +4 / +10 /
    +20 dBu, no thermal shutdown). The as-built transfer contact and c1 cannot do this. A series B-then-A string per
    output and a resistor of tens to hundreds of ohms in series with each B would bound it (critic; not simulated).
    One shorted B grounds one leg only, which the DRV135 takes as a TS load: 0.19 / 0.21 W at +4 / +10 dBu, but
    0.83 W at its 85 mA limit at +20 dBu, where the single-ended swing clips (review, 16);
  - c2 keeps the relays: a relay that fails to pull in (an open coil, a stuck armature, a relay left unfitted) leaves
    both NCs on a driven line: the two-leg stress above, which a shorted cable gives any output today, as built
    included.
- **Not yet done** (critic): one drive chosen, sized and verified end to end, with an FMEA; the hot PhotoMOS timing
  rows re-run with the datasheet curves (the model held IFon at its 25 °C value); a glitch filter and hysteresis on
  RAIL_OK; jack-level C/R and mono runs (main L only so far).

### 4.8 Parts and cost
- **Parts** (opt4hw's drive): c1 11 parts / 53 pins, c2 18 / 69, c3 31 / 115 on the master, plus phones D (section 5);
  the master goes from 632 + 7 to 683-711 + 7 parts.
- **Switching elements per console with spares and phones D** (Digi-Key 2026-11-13, one price break): as built
  $40.40, c1 $46.05, c2 $81.73, c3 $65.29 with the TLP4176A (none in stock) or $100.27 with the AQY412S (in stock).
  Lead times: AQW212S 34 weeks (720 in stock), TLP4176A 14, AQY412S 28, G6K 43 (22,070 in stock).
- **Placement:** with K1-K6 and their coil parts taken off the board (a change in `tools/`), each AQW212S fits in its
  relay's place, 0.5-3.0 mm from the relay centre; kept on the board as DNP, the relays push A2-A4 11-25 mm away.
  One SOP4 land serves both form-B candidates. Details in 11.

## 5. Phones

Circuit (spec §21): PHONES dual 10K → 2.2 µF + 100K → OPA1612 driving an LME49600 inside its loop; 4K7 feedback from
PHO (the jack side of the 2R2 output resistor R130 / R134); 2K2 + 33 µF NP to GNDA (DC gain 1, AC +9.9 dB); ±VP =
2R2 + 1000 µF from ±VBUS; K6 NO = PHO, COM = jack, NC = PHONESGND.

Round 1 options (`om_phones.py`; beh = behavioural OPA1612 + LMEB; ti = TI's OPA161x + LMEB; 32 Ω cans):

| Option | Normal operation | Power-up | Mains-off / faults | Verdict |
|---|---|---|---|---|
| A as built (series K6) | 0.08 Ω out | 0 | 0, except a crowbar: 70-171 mV for ≤ 0.8 ms (beh) or 4.2 V for 2.1 ms (ti), only if K6's NO opens later than ~6.4 ms (ti) / 7.7 ms (beh) after RAIL_OK | reference |
| B shunt K6, tap at PHO | as N | the loop opens while muted: 80 mA-0.33 A into the shunt for 2.8 s | | rejected |
| B2 shunt K6, tap moved to the LME output, R_out 2R2-47R | −0.58 dB (2R2) to −7.85 dB (47R) into 32 Ω | ≤ 14 mV | crowbar 0.13-0.30 V for 0.4-1.4 ms (beh); LME 0.27 A / 4.2 W in a rail loss with 2R2 | level or LME stress: see R2 |
| C output capacitors (1000 µF NP) | −1.06 dB at 20 Hz into 16 Ω | 0.29-2.0 V | every transient passes and lasts longer (crowbar 4.1 V for 76 ms, ti) | rejected |
| D PhotoMOS in series (AQV252G class) | −0.02 dB, 0.09-0.13 Ω out | ≤ 0.1 mV | nothing in any case run, including the crowbar (it opens 0.25-0.5 ms after RAIL_OK) | best; still a solid-state relay in the path; AQV252GA is last-time-buy |
| E no relay, rails tracked (2b) | as N | 27-196 mV | a supply conductor open at the master: 1.6 V (beh) / 2.6 V at 0.5 s (ti) standing | partial |
| F1 / F1s switch the phones amp's rails | as N | 72-107 mV click at every switch-on; 0.4-5 V if one switch lags 0.1-5 ms | | skew-sensitive |
| N no relay | as N | 0.36-1.76 V for up to 0.56 s | crowbar 0.5 V standing (beh) / 4.3 V peak (ti); rail lost 1.6 V standing | no |

Rounds 2-3 developed D and dropped the rest (`om_phones2.py`, `om_phones3.py`, each with its checker).

**Option D: a PhotoMOS in K6's series place** (PHO → jack), with K6, R137 and D22 not fitted.
- **The part:** Toshiba **TLP3555A** (DIP4 SMD; 60 V, 3 A; 45 / 100 mΩ; 250 pF, nearly flat with voltage; toff 0.2 /
  1 ms; Digi-Key active, 1,519 in stock, $3.58 (1) / $3.19 (10), 24 weeks; 4.0 mm tall). Into 32 Ω it loses 0.012 / 0.027 dB (typ / max Ron); muted it
  passes −86 dB at 1 kHz into 32 Ω and −36 dB into an open jack held only by a 10K bleed. Fallbacks:
  - AQY212G3HS (SOP4, the smallest; ~230 pF; $9.29);
  - AQV252G3S (SOP6; 0.033 Ω; 510 pF; $9.63). Its sister AQV252GA is a last-time buy, and round 1's AQV252G figures
    (240 pF) belonged to the older part.
- **Crowbar and supply faults:** the switch opens 0.26-0.27 ms after a crowbar and 12.8-13.5 ms after a mains-off or
  one LRS stopping; the jack loses only its 6 mV offset (≤ 3 mV of change). The phones output first moves 6.5-9 ms
  after a crowbar, so the margin is wide. The −V crowbar re-drive of 2.4 re-closed the switch from 0.9 to 9 ms (254 mV
  in silence, programme back at 3.4 V peaks) until one BAS16 from the fault line to RAIL_OK held the string off
  (1.8 mV). The diode needs a 100K in series, or it clamps RAIL_OK at about −1.5 V and delays every release by
  ~9 ms (checker). With the control fix of 4.3 (QG) it is not needed at all.
- **What K6 never covered, now covered:**
  - **An amplifier output stuck at a rail** (U27 or U26A at ±VP): a DC detector on PHO (LM2901B; per side 590K / 147K
    and 1 µF / 4.7 µF X7R, trips at +1.94 / −2.11 V, τ 0.67 s) opens the switch 104-188 ms after the fault (0.5-1.4 J
    into 32 / 16 Ω). No full-level content at 10 Hz or above trips it at any component corner (10 % margin at the fast
    corner).
    - It has no hysteresis or latch (critic): near its threshold it could toggle the switch at the programme rate,
      and after a real fault it reconnects as soon as the filtered DC dips back. Hysteresis from DRV_H (as the
      ±VP window has) or a latch released by MUTE_GO is the fix; not yet simulated.
    - A faster setting (37-122 ms) gives up immunity below 15 Hz.
    - A first-order detector cannot both ignore a full-level 10 Hz half-cycle (50 ms long) and trip a stuck output in
      ~50 ms; phones2's 39-46 ms design false-tripped on a 15 Hz full-level square at a corner.
  - **An open R3 / R4** (the 2R2 feed resistors): a ±VP window (LM393B; trips at +9.32 / −9.26 V per the checker; 20 ms filter;
    hysteresis) opens the switch 41-376 ms after the feed opens, before the output moves. Full-level programme into
    16 Ω at the lowest bus voltage leaves it 2.3 V of margin, so it cannot chatter.
- **Drive:** a string +VBUS → 1K69 (1210) → PH_LED → LED L → LED R → BAW56 → RLY_DRV, 5.4-9.4 mA (≥ 5 mA at 13.6 V and
  0 °C).
  - The BAW56 gives the series diode and an anti-parallel diode across the LEDs. Without the anti-parallel diode, a
    tripped detector with Q1 off puts 9.6-11.9 V of reverse voltage on the LEDs (rated 5-6 V).
  - On any fault a transistor shunt (MMBT3904 + MMBT3906) pulls PH_LED to 0.07-0.09 V, leaving ≤ 0.27 µA in the LEDs
    with a minimum-spec comparator. The comparator alone guarantees only 6 mA at 1.5 V, against the 6.7-9.8 mA the
    string forces.
- **Parts:** 40 placed:
  - 2 TLP3555A, the 1K69 and the BAW56;
  - the shunt (2 transistors + 4 R) and the BAS16;
  - the detector (LM2901B, 4 R, 4 C, a 3-R ladder);
  - the window (LM393B, 10 R, 2 C);
  - 2 × 10K bleeds.

  The TLP3555A lands 9 mm from K6's PHO_L pin and 12-18 mm from the R side (the AQY212G3HS would fit under K6).
- **K6 as built,** on the common timing (2.4): its NO opens 1.4-3.7 ms after a +V crowbar, before the phones move; after
  a −V crowbar the re-drive delays it to 10.9-14.9 ms, later than the 6.5 ms first move. So the as-built phones probably
  pass the −V crowbar step (round 1: up to 4.2 V for 2.1 ms, ti). An estimate; a bench item.
- **The others,** for the record:
  - **B2** (K6 as a shunt with the feedback tap moved): +3.9 / +6.4 dB into 300 Ω and −3.0 / −4.2 dB into 16 Ω once
    the gain is restored, a 4 W output resistor, and the LME49600 heating on every power-up with programme. Dropped.
  - **Switch-free** (input mute + switched ±VP + detector): a 20 mV click at power-up but 0.06-1.6 V thumps 0.4-0.7 s
    after every mains-off and bus fault. Worse than D.

## 6. Option 1: shunt-only contacts

### 6.1 The change
The same six relays and the same control. On each leg the connector is wired straight to the Sense node:
- MAIN_L_P {C43.2, U7.7} and MAIN_L_XP {CN5.10, D83.3, K1.3} merge into one net; K1.4 (NO) is left unconnected; K1.2
  (NC) stays on GNDA. The same for the cold leg and for K2-K5.
- Released (muted): COM-NC shorts the line, which is now the Sense node, to GNDA. Energised (playing): no contact
  carries signal; COM is a stub on the line.
- Phones: the same rewiring of K6 needs the feedback tap moved (section 5, B2).

### 6.2 Power events (no programme)
`om_drv.py` / `om_shunt.py`. The shunt holds the Sense nodes, so the DRV135's common-mode loop is open and its
couplers settle in about 0.7 ms.

| Event | Shunt, beh | Shunt, ti; tip |
|---|---|---|
| power-up, a rail 10-300 ms late: while muted | ≤ 0.12 diff / 0.09 CM mV, pin current ≤ 1 mA | ≤ 0.09 mV; ≤ 0.2 mV, pin ≤ 1.74 mA |
| step at un-mute | 0.01-0.9 mV diff | 0.85-2.3 mV diff / 2.2 CM; 1.0-2.1 / 2.2 |
| mains-off, one rail 30 ms first | 0.13 diff / 0.24 CM mV, pin 2.5 mA | 1.8 / 2.2 mV (the macro's offset), pin 2.7 mA (both) |
| one rail crowbarred | 1.8 V diff / 3.2 V CM at 1.5 ms, **as no relay**; then the NC makes at 21-34 mA | 1.62-1.65 V / 2.84-2.88 V, pin 21-34 mA (both) |

On the real bus with the common control (2.4, round 3) a −V crowbar re-drives Q1 for ~8 ms: over the whole window
option 1 leaks 0.93-1.83 V diff (beh0) / 0.85-1.25 V (bds0); with a 6 mA LM393 every relay leaks 1.52 V before its NC
closes at 11.5-15.8 ms. The control fix of 4.3 cuts the wait to the relays' own transfer.

The crowbar make current moves with the contact-edge model (34 mA with a switch element, 30 mA with a 1 µs edge, 21 mA
with 10 µs): read it as "about 20-35 mA".

### 6.3 Programme while muted: the new stress
With both Sense pins at 0 V the cross-coupled loop drives each internal amp to ±2 × VIN into 50 Ω on chip + 22R +
10 µF. This happens for the 2.8 s of every power-up with a synth already playing, at every re-arm after a supply dip,
and for good if the coil drive fails. As built the driver sits behind the open NO and idles.

Sines at VIN (`om_shunt.py`, ±17 V; P die = power into all of the DRV's pins):

| VIN | f | Pin current peak, mA (ti / beh) | P die, W (ti / beh) | Mute depth, dB (ti) |
|---|---|---|---|---|
| −10 dBu | 1 kHz | 10.1 / 9.3 | 0.39 / 0.37 | −50.7 |
| 0 dBu | 50 Hz | 7.4 / 6.8 | 0.33 / 0.32 | −63.5 |
| 0 dBu | 1 kHz | 32.0 / 29.5 | 0.84 / 0.79 | −50.7 |
| +4 dBu | 1 kHz | 50.8 / 46.7 | 1.21 / 1.13 | −50.7 |
| +10 dBu | 1 kHz | 86.3 / 84.9 (limit) | 2.01 / 1.94 | −51.4 |
| +20 dBu | 1 kHz | 87.7 / 84.9 (limit) | 2.57 / 2.50 | −59.5 |
| +20 dBu | 50 Hz | 72.9 / 67.4 | 1.11 / 1.10 | −65.5 |

Multitones with a crest factor of 4 (pink: 28 third-octave tones 31.5 Hz-16 kHz):

| Signal | Pin peak mA (ti / beh) | P die W (ti / beh) |
|---|---|---|
| pink −10 dBu | 22.0 / 20.3 | 0.34 / 0.32 |
| pink 0 dBu | 69.5 / 64.2 | 0.67 / 0.63 |
| pink +4 dBu | 87.6 / 84.9 | 0.95 / 0.89 |
| pink +10 dBu | 87.8 / 85.0 | 1.54 / 1.47 |
| pink +6 dB below 160 Hz, +4 dBu | 86.0 / 84.8 | 0.80 / 0.75 |

Idle (muted, no programme): 0.18 W. The current limit starts at about +9 dBu at 1 kHz (hand: 85-87.7 mA × 74 Ω / 2).

**Junction temperature** (est.; Ta 40 °C):
- Steady state: θJA 150 °C/W (SBOS094B, SO-8, board not stated); Tj ≤ 150 °C (its absolute maximum) needs P ≤ 0.73 W.
  SBOS094B mentions no thermal shutdown.
- 2.8 s pulse: Zth(2.8 s) = 54-57 °C/W from four published SOIC-8 Foster networks (onsemi NCV8184/D Rev. 28 p.10,
  NCV7356/D Rev. 14 p.18; another die in another SOIC-8; ±20 % when scaled to 150 °C/W).
- SBOS094B fig. 16: the short-circuit current falls from ~87-90 mA at 25 °C to ~48-55 mA at 125 °C, so the
  current-limited cases cool themselves somewhat.

| Case (ti power) | P die | Tj after 2.8 s from cold | after 2.8 s from idle (re-arm) | steady state (failed coil drive) | time to 150 °C |
|---|---|---|---|---|---|
| pink 0 dBu | 0.67 W | 79 °C | 96 °C | 143 °C | never |
| pink +4 dBu | 0.95 W | 95 | 112 | 185 | 14-23 s |
| pink +10 dBu | 1.54 W | 128 | 145 (up to ~159 at +20 % Zth) | 275 | 2.4 s |
| 1 kHz +10 dBu | 2.01 W | 151 at constant P; 127-130 with I_SC(Tj) | 168 | 343 | 1.1-2.7 s |
| 1 kHz +20 dBu | 2.57 W | 181 at constant P; 133-137 with I_SC(Tj) | 198 | 425 | 0.6-1.5 s |

Reading: a power-up or re-arm mute with ordinary programme stays inside the ratings; a mute with loud programme
(≥ about +7 dBu pink at VIN) can pass 150 °C at re-arm, and a failed coil drive with programme above about +1 dBu pink
destroys the driver over seconds to a minute. Not included: five drivers heating together on one board, the 22R pairs
(up to 0.15 W each at +20 dBu) and the ±VA 1R (0.54 A at +20 dBu against its 0.25-0.3 A design case).

**"Output short-circuit (to ground): Continuous"** (SBOS094B, no footnote) fits one output to ground: that leg's
Sense pin is at the short, so its amp holds ~0 V (a TS plug while playing: 0.19-0.20 W, idle). Both Sense pins
grounded with programme present is not that case.

### 6.4 Un-mute with programme present
While muted the couplers carry the shunt current, so each holds the programme's AC voltage (about 0.43 × VIN at
1 kHz, about 2 × VIN at 50 Hz). When the NC opens, the loop cannot remove it at once; about half of the pair's
difference appears on the line and decays with τ ≈ 94 ms (hand 93 ms: 2 × (10K ‖ 10K ‖ 60K internal) × 10.1 µF).
After a 20 ms dip (`om_shunt.py`; step = the run minus a no-relay reference, peak over 300 ms):

| Programme | Shunt: step diff, V (ti / beh) | As built (series), mV (ti) |
|---|---|---|
| none | 0.0019 / 0.00004 | 1.2 |
| 1 kHz 0 dBu | 0.47 / 0.43 | 3.3 |
| 1 kHz +10 dBu | 1.39 / 1.33 | 9.6 |
| 1 kHz +20 dBu | 1.8 | - |
| 50 Hz +10 dBu, worst phase | 6.84 / 6.27 | 123-362 |
| 50 Hz +20 dBu | 22 (both legs at the BAV199 clamp, 17.6 V) | - |
| pink 0 dBu | 0.48 / 0.44 | 27 |
| pink +6 dB below 160 Hz, +4 dBu | 1.89 / 1.74 | 15 |

This is option 1's second cost: a thump of up to the rails at every re-arm with programme present, where the relays
today leave millivolts. The 2.8 s power-up mute has the same mechanism whenever a source already plays.

### 6.5 The contact itself
- **Make** (every mute while the driver still runs): ≤ 14.2 V on the line before the make, ≤ 88 mA (the DRV135's limit;
  ~110 mA cold, fig. 16) (ti). As built the NC makes onto a floating, discharged line at 0 V.
- **Break** at un-mute with programme: ≤ 88 mA; the line reaches 13.3 V within 2 ms (1 kHz +20 dBu) and the 17.6 V
  clamp later (50 Hz +20 dBu).
- G6K-2F-Y (Omron K106-E1): rated 1 A 30 VDC / 0.3 A 125 VAC, switching 1 A max. Minimum arc values (TE / P&B app. note
  13C3236 Table 1): fine silver 12 V / 0.4 A, gold 15 V / 0.38 A; an arc needs both. The current stays 3.5-4.5 × below,
  so no arc; contact bounce (~1 ms) at the same currents and a long cable's charge (µJ) are not modelled.
- **Mute depth** with programme = 20 log(2·Rc·k / |Rout + 22 + 2·Rc + Zc|) (Rc per contact; k = 1 beh, 1.09 ti; the
  shared GNDA cancels): −51 dB at 0.1 Ω (G6K initial maximum), −31 dB at 1 Ω (filmed), −13 dB at 10 Ω (1 kHz). As
  built the depth is set by the open NO's capacitance and board crosstalk (not modelled).
- **Film:** as built a filmed NO is in the signal path (linear film: −0.14 dB into 600 Ω at 10 Ω; a non-linear film
  crackles, which no model here shows). In option 1 a filmed NC only weakens the mute; the power-up steps stay held
  (≤ 16 mV at 10 Ω).

### 6.6 Phantom, shorted cables, TS
- Phantom (48 V / 6K81 per leg; BAV199 at the link): identical in both maps off, muted and playing (7.05 mA per leg in
  the NC while off or muted; line at 17.47 V while playing). Drive lost with phantom on: the NC makes at 91 mA (ti) /
  65 mA (beh) in option 1, 48 mA as built.
- Both legs of a cable shorted while playing: the same stress in both maps (1.20 W at +4 dBu 1 kHz). In option 1 the
  same stress also occurs every time the output is muted with programme present.
- TS plug while muted, option 1: the mute stress, and 43 % of the cold leg's shunt current (15.6 of 35.9 mA rms, 1 kHz
  +4 dBu, ti) returns through the link and the plug sleeve; a TS receiver sees −55.6 dB.
- GNDA: each relay's NC pins carry nearly equal and opposite currents; the net current into GNDA is 0.5-1.6 mA rms for
  five relays (est.; layout not drawn); via the rails, about 0.2 A at 2 kHz flows in ±VA through the 1R / 470 µF
  (20-30 mV of ripple, est.; its effect on the un-muted aux 5 / 6 is not simulated).

### 6.7 Failures
| Failure | As built | Option 1 |
|---|---|---|
| Q1 open, RAIL_OK or the timer stuck low | all six outputs muted for good; drivers idle | all five drivers under the 6.3 stress for good |
| one coil or its 560R open, one NC welded | that output muted for good; idle | that driver under the stress |
| Q1 shorted (coils on from +V ≈ 13.7 V) | −V 100 ms late: 294-312 mV diff, 3.2-3.3 V CM | 9-12 mV diff (the NC held the couplers until pull-in) |
| NO welded (as built) / NC fails to make (option 1) | no mute | no mute |

## 7. Option 1 + an input mute

`om_inmute.py` (round 2), `om_opt1im.py` (round 3), each with its checker.

- **Circuit** ("pre"): between each pot wiper (MW_L / R, CRW_L / R, PHW_L / R) and its existing 2.2 µF film coupler, a
  ladder wiper - Ra - M1 - Rb - M2 - coupler, with an MMBFJ112 from M1 and from M2 to GNDA; all twelve gates on one net.
  At "post" (at the op-amp's + input) every engage would step POST by IB × 100K × 3.14 (17-73 mV); at "pre" the edges
  add about 1 mV.
- **Ladder B, 1K + 1K:**
  - level −0.17 dB (main and phones can take it back in their ×3.14 gain: R34 / R39 / R132 / R136 2K2 → 2K15);
  - noise +0.5 dB at the main XLR at "0", +1.1 dB with the fader closed;
  - depth with the real muted gate (−0.175 V): −55.6 to −63.2 dB at "0", −46.2 to −48.4 dB at the fader top when hot;
    about −102 dB together with the contacts (estimate);
  - distortion second order from the off JFETs' gate-drain capacitance: −96 dB at 1 kHz +20 dBu at the C/R node; H2
    −70 dB at 20 kHz +20 dBu (at 40 kHz); the audible 1 kHz CCIF difference tone −103 dB;
  - loop stability −0.9 to +3.3° (the ladder sits outside every loop).
- **Gate drive, v3b** (round 3): one PNP from MUTE_GO and RAIL_OK, no new comparator; the delay capacitor returned to
  GNDD (the round-2 drive engaged on +VBUS sags that never trip RAIL_OK and muted all six outputs for 2-6 ms in play),
  and a reset of the release delay on any RAIL_OK low (MMBT3906 + 1N4148 + 22K + 100K). The gates sit at 0 V (muted)
  whenever nothing drives them, with no supply too. Engage 0.03-0.07 ms after RAIL_OK falls (≤ 0.17 ms with a 6 mA
  LM393); release 27.1 ms after MUTE_GO, 21.5 ms after the latest NO settles (3 ms bounce included). No engage on any
  13.7-14.5 V sag; in 96 dips and every bus event the input is muted before any NC closes and never plays into a
  closed NC (round 2's drive gave 12.9-16.5 V after a 0.5-4 ms dip). 42 parts / 98 pins; the delay capacitor must be
  a stable part (film, or an 1812 X7R checked for its DC-bias loss at −14 V: a derated 1 µF leaves 4.9 ms of margin).
- **What it removes from option 1:**
  - muted with programme, every driver (main, C/R, mono) stays at its idle 0.177-0.185 W up to +20 dBu, against
    0.62-2.56 W for option 1 alone; the XLR carries ≤ 0.036 mV rms;
  - at un-mute the NC opens while the driver's input is still muted: a 1-47 mV step instead of 0.39-14.6 V;
  - at a mains-off the NC makes dry (≤ 0.13 V, ≤ 3.5 mA instead of 12.2 V / 85 mA).
- **What it leaves:**
  - **The input release.** 21.5 ms after the NC opens the programme switches on in front of the high-passes. At the
    XLR, measured against the output's own steady state, the worst phase at 50 Hz +20 dBu gives 0.93 / 1.06 V LF / peak
    on main and mono and 0.82 / 0.93 V on C/R; at 1 kHz +20 dBu a 1.9-4.8 V one-period onset (C/R worst) and a
    51-105 mV tail. Round 2's "about 1 V against ~16 mV for a relay" compared different levels and metrics and is
    withdrawn: in a 2-10 Hz band (what a speaker's excursion follows) the release, 0.43-1.10 V, equals an ideal
    output-side switch, 0.48-1.16 V; only C/R at 1 kHz is up to twice it (checker). A slow, linearised release (half-
    drain 470K pairs, a 100-200 ms gate ramp) lowers the band figure 2-5× below an ideal output switch, but costs C/R
    headroom unless |VGS(off)| ≤ ~2.3 V (+17 dBu with a −5 V part); not designed.
  - **A crowbar:** the relays still decide. After a −V crowbar the re-drive (2.4) holds the 1-3 H NCs open until 11-15
    ms: 0.93-1.83 V diff (beh0) over the window; with a 6 mA LM393 every relay leaks 1.52 V. The control fix of 4.3
    shortens the wait to the relays' own transfer (0.06-1.4 V by inductance).
  - **The upstream skew step** is the worst of all arrangements: with one LRS 100-300 ms late the ladder releases the
    slow tails held at the wiper, 6-49 mV at main L and 13-97 mV at mono at 2.8 s (77 / 153 mV with the group feeds);
    no timer value was established for it (8).
- **Failures:** a drain-source short mutes its own output; a gate short mutes all six (one gate net; 470K per gate
  would confine it); one open JFET leaves −38 / −42 dB, unnoticed; a drive stuck at −VL silently gives up the input
  mute (needs a production check); a welded or stuck NC, or a fault in the relay path (Q1, a coil), brings option 1's
  driver stress back on that output.
- **Placement:** all 24 ladder parts fit on the bottom 0.5-9.5 mm from the couplers; the drive's 17 SMD parts within
  19 mm of U10 / U11; a THT film delay capacitor has no spot within 60 mm.

## 8. The upstream steps

`om_upstream.py` (round 2, re-run in round 3 with working abort detection: 542 runs, 22 rows changed, every one of them
from a run that had aborted) and `om_upstream_skew.py` (round 3), each with its checker.

- **Mechanism:** every OPA1612 input with 100K to ground sits at −IB × 100K (−6 mV typ, −25 mV max; IB 60 / 250 nA,
  SBOS450C), and a ×3.14 post-amp makes −18 mV of it. The AC couplers pass the build-up as the rails come up, and 24
  strips sum on the mix bus. One strip adds about −2 mV at main L (strip and master faders at "0").
- **Behind no output mute** (2b, 2c, a linear PSU, "neither"), rails together (beh3): −55 mV at main L if the 24 strips
  add at typical IB, −265 mV at maximum IB, −169 / −816 mV with everything turned up; mono about twice. A 0.1 s mains
  interruption: +160 mV at main L, +319 mV at mono (typical IB; round 2's −3.7 mV came from an aborted run).
- **Behind an output-side mute, rails together:** sub-millivolt. A random-sign population (2000 draws of IB, IOS and VOS
  over 24 strips, 4 subs, 8 returns and the master), median / 95th percentile at the release: series switch (as built,
  option 4) main L 0.15-0.40 / 0.43-0.68 mV, mono 0.35-0.81 / 1.0-1.5 mV; option 1 main L 0.06-0.15 / 0.18-0.26 mV. C/R
  and phones keep a standing DC term (C/R 1.5-1.8 / 4.2-4.4 mV, phones 4.9-6.2 / 14.8-15.9 mV) that waiting does not
  remove: their 100K-biased OPA1612s are DC-coupled to the DRV135 and to the jack.
- **With one LRS 100-300 ms late** the op-amps run outside their input range with one rail missing, and couplers with
  time constants of 1.55 s (master insert return), ~3 s (C111 / C34) and 4.7 s (the strips' PRE coupler) charge by
  volts. At the 2.8 s release:
  - series switch: 6.8-9.3 mV at main L, 13.6-18.7 mV at mono (three op-amp models), up to 17 / 35 mV with the OPA1612
    input diodes modelled; no model is a bound;
  - option 1: 0.35-6.9 / 0.7-13.9 mV (6.6 / 13.3 mV with the diodes);
  - option 1 + input mute: 6-49 / 13-97 mV, 77 / 153 mV with the group feeds;
  - the phones need their own output-side mute: unmuted, a skewed start puts 3.4-8.7 V on the jack.
- **The timer:** for < 1 mV at main L and mono with one LRS up to 300 ms late, a series switch needs about 7 s (at 6.0 s
  mono still steps 0.7-1.5 mV) and option 1 about 6 s; 2.8 s suffices only below ~10-30 ms of skew. These are
  extrapolations from closures at 6.0 s; the LRS-150-24's set-up time is up to 500 ms each, and the real skew is a
  bench item. A single linear PSU (9.5) brings the rails up together, and then 2.8 s suffices. A longer delay
  interacts with the control fix: with fix (ii) every RAIL_OK glitch would mute all outputs for ~7 s; with QG it does
  not (4.3). The delay is best lengthened through R55, not C57 (a larger C57 doubles the re-arm thresholds).
- **Input mute "pre" against "post":** at "pre" (7) the release adds about 1 mV at POST, independent of IB; at "post"
  every engage would step POST by 17-73 mV.

## 9. Fixing it at the source

The Soundcraft way (9.6): no output mute, and both rails from one supply. These options keep the outputs unmuted and act on the supply instead; they are kept for the record, and 9.5 answers Ruslan's question of 2026-11-13.

### 9.1 2a: a tracking clamp on the LM1084 ADJ nodes: rejected
A cross-coupled clamp holds the leading rail's ADJ low until the other supply starts. With the LM1084's fold-back
(fig. 5-2) the parked regulator has ~20 V across it and can deliver only ~0.7 A, against ~2.6 A once the console's
op-amps run, so it never recovers (SNVS037H §6.3.3: the output "will stabilize at a lower level"; only a power cycle
clears it). `om_track.py`, behavioural PSU (independent of the DRV model): the as-built PSU starts with one supply
5-300 ms late; with the clamp it stalls from about 10 ms of supply skew (+0.7 / −1.9 V on the master's VA rails).

### 9.2 2b: a ramped switch in the PSU's output
A back-to-back MOSFET pair per rail between the LM1084 outputs and J3, ramped once both regulators are in regulation
and both SMPS inputs are above 20 V (+100 ms), opened within µs when either input falls below 20 V, a rail leaves
16.2 V or a crowbar fires. −V's servo slaved to the actual +V. `om_entry.py`; re-run with the patched macro in
`om_rails.py` (section (a) of `om_rails.out`).
- **Start:** starts in every case run (supply skew 0-300 ms, LM1084 limits × 0.69, 10 ms SMPS rise), because the
  regulators start unloaded. A hard switch or a power relay in the same place stalls the LM1084 (the console's 9 mF
  pulls the PSU's 220 µF to ~0.4 V: ~21 V across the regulator, ~0.65 A).
- **Residual during the ramp:** 5-42 mV diff, 12-125 mV CM across beh0, beh3, ti and tip, all of it while the rails
  are below ±2.8 V, where each figure shows how the model is built, not the part. With both rails beyond ±4.5 V:
  0.6-4.1 mV diff, 0-2.2 mV CM in every model (the post-amp's offset settling).
- **Power-down:** once disconnected, the two rails fall at their own load rates (+V faster). Leaving it at that, every
  mains-off gives 0.33 V diff / 0.52 V CM at the DRV135 (beh, ti). A 1R dump per rail: 32-40 / 55-63 mV. An active
  balancer (|+V| = |−V| while they decay): 4.6 / 2.0 mV (beh), 2.0-2.1 / 2.2 mV (tip). Round 1's 47-57 mV (vendor ti)
  for the balancer, for 2b alone and for the SCR cross-trigger were the macro artefact of 2.2. With the switch open
  within µs, a crowbar never reaches the console (the strips' fusible 10Rs see 0.1 W instead of 7.3 W).
- **Groups:** 2b protects aux 1-4 and sub 1-4 from PSU-side events too: 12-28 mV diff / 31-302 mV CM at a skewed
  start, 1.7-4.8 / 2.2-3.9 mV at mains-off and faults (beh0, beh3, tip), against 0.38-1.0 V / 1.4-4.2 V as built.
- **Restart: not designed.** The decks' power-down latch never resets, so after a 20 ms SMPS sag or any mains
  interruption the modelled 2b keeps the whole console dark (`om_rails.py` (c)). Round 1's clean 2b rows for those
  events are a dark console, not a result. A buildable 2b needs a latch reset and a re-ramp.
- **Stress:** 46 W peak / 4.4 J per MOSFET per start at 100 V/s; ramps faster than ~70-100 V/s break the LM1084's
  guaranteed 5.5 A. An unheatsunk TO-220 absorbs one start with a 30-60 K rise (est.).
- **Not simulated at component level:** the servo and slave (ideal parts), the latch reset, mains returning during the
  decay, a shorted MOSFET, a shorted LM1084 pass element (the crowbar's design case).
- **Size:** about 75 parts with the balancer (est.), including two TO-220 and two D2PAK MOSFETs; whether they fit the
  120 × 60 mm PSU board is disputed between the round-1 items (track: probably not; impact: room for 20-25 parts).
- **What 2b cannot see:** a supply conductor or connector opening between the PSU and the master (1.47-1.60 V diff /
  2.89-3.20 V CM at main L and at a group output, every model), a wing PTC opening (1.48-1.62 / 2.91-3.25 V at a group
  output).
- **Start-up stall** (15): the as-built PSU stalls in 6 of 6 low-margin corners in the model; 2b starts in all six,
  because the regulators start unloaded. Low confidence (guessed console I(V) below ~4 V, a constant-current SMPS
  model); a bench item, not a finding.

### 9.3 2c: a switched supply on the master
`om_rails.py` (c), component level. Two dual MOSFETs back to back between ±VBUS (after J1 and D1 / D2) and the rail
ends of R1 / R3 (+V) and R2 / R4 (−V), so they switch ±VA and ±VP; ±VL, VREF6, the RAIL_OK dividers and the wing PTCs
stay on ±VBUS:
- power path: Vishay SQJ963EP (dual P, −60 V, 85 mΩ, PowerPAK SO-8L dual, doc 67581 Rev. A) on +V; Rohm SP8K33 (dual
  N, 60 V, SOP8) or a 60 V dual N in the P part's package on −V; per pair 100K and a 12 V zener gate-source, 22 nF + 1K
  Miller capacitor, and a self-powered turn-off follower;
- enable from RAIL_OK above ~9 V (BZX84C8V2 + 47K into a BC847B; RAIL_OK reaches that only with both rails present),
  ramp 220K / 1 µF, op-amp A servoing +V to the ramp, op-amp B slaving −V to the actual +V (SWP + SWN = 0);
- a balancer on the switched rails (BC817-40 / BC807-40, 47R, enabled whenever the ramp is below ~8.8 V), and
  impact2's two BAT54 clamps at U20 (the DG413's logic supply would otherwise drag the open VA domain from ±VL).
- **Size:** about 79 parts (about 65 placements with dual diodes and transistors), about $5-7 (est.). It switches
  176 mA typical (VA 154, VP 22), 98.6 % of it rail to rail, with ~1.5 mF per rail.

Results at master main L, diff / CM mV; "beh" = beh0 and beh3, "bds / bdm" = the block model with SBOS094B's typical /
minimum swing (from the checker's re-runs):

| Event | As built (neither) | 2c | With both rails beyond ±4.5 V, 2c |
|---|---|---|---|
| power-up, rails together or one SMPS 10-300 ms late, either order | 460-952 / 1433-4494 (beh) | 4.9-6.1 / 34-76 (beh, bds, bdm) | 4.0-4.6 / 0 (the post-amp's offset) |
| mains-off either order, one SMPS stops, either crowbar, either supply conductor opening at the master | 111-1604 / 178-3197 (beh) | 4.1-5.1 / 9.2-10.5 (beh); 9.7-9.9 / 16.9-17.2 (bds, bdm) | ≤ 0.1 / 0 |
| 20 ms SMPS sag to 13.3 V | rides through, 0.1 / 0 | opens and re-ramps: 0.1 / 0 | 0.1 / 0 |
| mains interruption 0.1-0.3 s, skewed returns | 1391-1533 / 2214-4282 (beh, tip) | 4.0-4.1 / 10-17 (beh3); 0.19-0.37 V CM (beh0) | 0.3-6.0 / 0 |
| +VBUS sag to ~12 V for 60 / 100 ms (checker) | rides through, 0.1 / 0 | domain falls to ±1.56 / ±0.90 V: 4.2 / 21.6 and 4.2 / 105 (beh0), 4.1 / 21.5 and 4.1 / 23.5 (beh3) | - |
| brown-out 0.6 s at 13.3-13.8 V (checker) | rides through at VA ≥ 11.8 V | the domain power-cycles: 6.7-7.1 / 343-359 (beh0) | - |

- Every 2c residual peaks with the rails at ±2.5-3.0 V, below the DRV135's ±4.5 V minimum, so it is model construction
  (beh's clamp release, the swing limits), not a property of the part; tip is unusable here (its patched macro still
  draws ~4.8 mA at 0 V supply and drives the isolated domain 0.3-0.5 V inverted).
- Gates off 17-35 µs after RAIL_OK falls. In a crowbar the pair carries 6.5-6.7 A for < 1-33 µs (< 1 mJ).
- **2c turns benign events into power cycles:** as built rides through sags and brown-outs that trip RAIL_OK; with 2c
  each one switches the master's analogue rails off and back on, through the region no model covers.
- **Stress per start:** 3.9-4.9 W peak, 0.41-0.48 J per load-side device; SQJ963EP ΔTj 26-31 K on its 1" pad (est.;
  bound 71-81 K, checker); the SOP8 N pair has no thermal check (probably about twice that).
- **Needed by simulation:** the slave (a common reference leaves up to 5× the CM), a Miller capacitor above ~10 nF
  (6.8 nF oscillates at ~39 kHz; 22 nF chosen; no loop-gain analysis yet), the balancer (without it 0.50 V diff /
  0.79 V CM at a mains-off, 0.81 / 1.30 V with a crowbar and −20 % capacitors), the U20 clamps (0.78 V CM at an A-late
  start without them, beh0 only; beh3 49 mV).
- **Covers** the master's seven DRV135s (main L / R / mono, C/R L / R, aux 5 / 6), including a supply conductor opening
  at the master, which 2b cannot see. **Does not cover** the groups (aux 1-4, sub 1-4 keep the as-built steps), the
  start-up stall (6 of 6 corners still stall), a wing PTC opening, or the upstream steps: delaying the master's supply
  turns the strips' slow offsets into a step when the master's summer comes up, and while the master is held off a
  playing strip forward-biases the MIX summer's input diodes (9.4 mA at +10 dBu × 24 strips, 37 mA at +20 dBu, against
  the OPA1612's 10 mA absolute maximum; generic-diode estimate), so the MIX buses would need clamps (section 8).
- **Not done:** the servo's loop gain, 2c's own faults (a shorted or open MOSFET, a balancer stuck on), RAIL_OK chatter
  (U10 has no hysteresis, and 2c loads RAIL_OK: one ramp variant rang across the enable threshold 37 times in 0.15 ms),
  phantom pre-biasing the open domain, the 0 V conductor opening.
- **Placement:** between D1 / D2 and R1-R4 (x ~25-45 mm, y ~195-225 mm); impact2 found PowerPAK spots 5.8-18.3 mm from
  R1-R4 but probed only ~41 parts. Spec sections 8, 24, 25, 27 and 28 change.

### 9.4 Option 3: shunt contacts plus 2b
`om_rails.py` (a), `om_entry.py`: all four PSU-side events (mains-off, one SMPS stops, either crowbar) 0.0 / 0.0 mV
(beh; DRV pin 0.05-0.28 mA) and 1.5-1.6 / 2.2 mV (ti, tip: the macro's static offset). 2b keeps the crowbar off the
console, which option 1 alone cannot (1.49 V diff / 2.44 V CM, 78 mA in the pin, beh). It keeps option 1's two costs
(the programme-while-muted stress and the un-mute thump, 6.3-6.4) and 2b's open points (the restart, the size, a
conductor opening at the master).

### 9.5 A single linear PSU, as Soundcraft
Ruslan's question of 2026-11-13. `om_linpsu.py` (psu_spec option A in `om_rails.py`'s console deck, both DUTs) and its
checker, plus a reading of Soundcraft's own supply manuals and schematics (CPS150 ED2770, CPS250/275 ED3803A, CPS800 /
CPS2000 manuals, DCP200 ED3657, 200B ED2116).

**What Soundcraft does:**
- Every supply is linear, with one transformer and each ±17 V rail on its own secondary, bridge and reservoir. The −17 V
  regulator is a second positive regulator floating on its winding, as in psu_spec option B. None has a crowbar.
- CPS150 (Delta up to 24 inputs, 1.25 A per rail) and DCP200 (Series Two): an instant cross clamp, two transistors on
  the two regulators' ADJ pins (2SC2240 / 2SA970, driven from 1K3 - 1N4001 - 1K3 across the outputs). The rails can
  differ by about +0.45 V (+V leading) or 2.9 V (−V leading); a lost rail pulls the other to 1.3-3 V. Soft start 47 µF
  on ADJ (τ 72 ms).
- CPS250 / 275 (5.25 A, our class), CPS800, CPS2000: LM723 + discrete pass transistors, matched RC soft starts, and an
  opto-coupled mutual shutdown that latches both rails off about 1 s after a rail collapses.
- The manuals justify the coupling by console damage (with one rail missing, op-amps draw excess current and open the
  modules' fusible resistors), not by thumps. Soundcraft's only text on thumps is operational: power amps on last.
- The CPS2000 manual describes the start-up stall of a fold-back-limited supply into a console ("essentially a
  constant-current load", near-full current from 2-3 V); its Issue 7 replaced fold-back by a constant-current limit
  with a timed shutdown. This is the risk of 15's first item.

**Simulated** (ranges over beh0 / beh3 / bds0 / bdm0; the checker's corrections applied). R2 = independent floating
regulators (Delta / CPS275 style); R5 = symmetric tracking plus a crowbar cross-trigger:

| Event at master main L | Two LRS-150-24 ("neither", 9.6) | Linear, R2 | Linear, R5 |
|---|---|---|---|
| power-up | 0.38-1.0 / 1.3-4.5 V (one SMPS 10-300 ms late) | 4.8-5.5 / 11-44 mV; 5-20 / 81-198 mV with reservoirs ±20 % | 5.0 / 18-51 mV |
| soft-start capacitors ±20 % | 170 / 461 mV (option B, beh) | 38-298 / 89-754 mV (beh; tip 25 / 2.4 mV) | held by the tracking |
| mains-off | 0.09-1.63 / 0.003-2.67 V | 0.53-0.73 / 0.86-1.20 V; 1.26-1.44 / 2.35-2.73 V with reservoirs ±20 % | 4.9-5.0 / 2.2-3.7 mV with +V first; 24-93 / 45-142 mV with −V first, set by the tracking margin |
| one rail lost | 0.80-1.85 / 1.94-3.51 V | 0.71-1.33 / 1.40-2.58 V | as mains-off |
| crowbar | 0.76-1.88 / 1.73-3.36 V | 0.70-1.79 / 1.15-2.94 V | 5.5-14.8 / 7-26 mV |
| mains interruption 0.2-1 s | 1.39-1.53 / 2.2-4.3 V | 0.53-0.73 / 1.6-2.9 V (rides through ≤ ~100-150 ms) | 4.9-5.0 / 9-66 mV |
| supply conductor opening at the master; wing PTC | 1.47-1.60 / 2.89-3.20 V | 0.82-1.97 / 2.03-3.79 V | the same: no PSU sees them |

Every PSU option keeps the upstream steps of section 8 (rails together: −55 / −265 mV at main L for typical / maximum
IB, mono about twice).

- **The as-built LM1084 cannot run from a linear raw supply.** At nominal and +10 % mains it stalls at power-up: the
  rails park at +1.3 / −1.2 V, because fold-back allows ~0.55 A against the console's ~2.8 A (SNVS037H §6.3.3). It
  stalls again after every 0.3-1 s interruption once the inrush resistor is bypassed, and at +10 % mains it sees
  29.3-30.6 V against its 29 V absolute maximum. A constant-current-limited regulator always restarts: an LM317 /
  LM338 controller with TO-247 pass transistors (psu_spec option A), or Soundcraft's 723 + MJ15024.
- **R5's tracking margin is delicate.** With −V falling first the residual follows the margin (0.3 V: 71-93 / 138-142
  mV; 0.05 V: 11-15 / 21-23 mV). At 0.05 V a slave offset above ~20 mV deadlocks the start-up at ±2.2-2.5 V (checker).
  It is not designed beyond the behavioural deck.
- **Cost:**
  - regulator heat 51 W typical, 63 W at 4 A, 86 W at 4 A and +10 % mains (option B: 28 / 37 W), plus ~25-40 W in the
    bridges and the toroid;
  - a 400 VA toroid (300 VA is at its limit at 4 A) and +3.5-4.5 kg;
  - a ~0.5-0.6 K/W heatsink or a fan (the Fischer SK 47 is too small), and an inrush limiter (16-25 A in the primary
    without one);
  - regulation hold-up 12-44 ms against the LRS's ~90-100 ms, so short mains dips reach RAIL_OK more often;
  - the −10 % / 4 A valley margin is −0.9 to +1.3 V;
  - parts about $130-240 against $95-110 (est.).

  The console boards do not change.
- **Reading:**
  - **A linear PSU alone is not enough** ("neither", the Delta way): the upstream steps (0.05-0.8 V at main L, up to
    1.6 V at mono) and the console-side faults remain.
  - **R5 + the input mute (7) is a second switch-free design.** Main L: power-up 6-26 mV, power-down ≤ ~8 mV, ≥ 0.3 s
    outages 21-82 mV; with OPA1656 at U5 / U23 / U26 ≤ ~5-8 mV. It is the only design that also covers the ten
    never-muted aux / sub outputs for PSU events, but it does not see a conductor opening at the master or a wing PTC.
  - **With relays or PhotoMOS on the outputs, a linear PSU adds nothing** at main, C/R or phones.


### 9.6 "Neither": no output mute, PSU as built
The Soundcraft Delta's choice (ED2780 sheet 2; `docs/console_survey/delta.md` T17): no output relays and no power-on
delay; AC-coupled outputs (a cross-coupled 5532 pair with 75R + 47 µF per leg on the mix outputs, its cross-coupling
taken after the caps as the DRV135's Sense loop is; 220 µF on C/R and phones); the C/R outputs are cut only by the
headphone jack and by talkback to ALL. Its rails come from one external supply (CPS150 / CPS450; no schematic in
`ref/`); the Series Five's CPS2000 shuts both rails down when one fails (`series_five.md` T19). No console in the
repo's survey has an output relay or a power-on delay; the Yamaha MC mutes with transistor shunts at the master fader
wiper, held on at power-up and power-down by an RC-timed line (`yamaha_mc.md`). `om_rails.py` (b): the full PSU +
console deck, the late or lost rail held at about ±0.5 V by
the console through D1 / D2 and the MBR140s, the DRV135 with SBOS094B's output swing. It replaces round 1's three
baselines (`om_drv.py`'s single output, `om_track.py`'s symmetric clamps). Peak at master main L, range over beh0,
beh3, the minimum-swing model and tip:

| Event | Diff, V | CM, V | One leg (TS), V |
|---|---|---|---|
| power-up, one SMPS 10-300 ms late | 0.38-1.0 | 1.3-4.5 | up to 4.6 |
| mains-off, +V first by 7-16 ms | 0.77-1.63 | 1.15-2.67 | up to 3.5 |
| mains-off, −V first by 7-16 ms | 0.09-0.57 | 0.003-1.12 | up to 1.2 |
| mains-off, both together | 0.28-0.57 | 0.15-0.88 | up to 1.2 |
| one SMPS stops | 0.80-1.85 | 1.94-3.51 | up to 4.3 |
| either crowbar | 0.76-1.88 | 1.73-3.36 | up to 4.1 |
| mains interruption 0.1-0.3 s | 1.39-1.53, at the drop and again at the skewed return | 2.2-4.3 | - |
| power-up, rails together | 0.005 | 0.02-0.03 | 0.03 |

- The power-up diff step peaks with the late rail near 0.5 V (outside every model's range); the CM step comes when the
  late rail arrives, inside the ±4.5 V window for skews of 30-300 ms, mostly below it at 10 ms (checker). Every
  power-down step comes after one rail has fallen below ±2.8 V.
- The group outputs (aux 1-4, sub 1-4) see the same magnitudes, and so would every master output.
- The upstream op-amps add their own steps on top (section 8).

### 9.7 No switch at all: an input mute + 2c
The only design with no switch of any kind in a signal path (round 2, for the record):
- The input mute removes only what comes through the drivers' inputs: with both rails together 0.49-0.54 V becomes
  6-9 mV at main L (beh, tip). The DRV135's own skew and fault steps (0.5-1.6 V diff / 0.9-3.2 V CM) are untouched, so
  it needs 2c (9.3) as well.
- The phones: the input mute at U26, the switched ±VP and the DC detector give a 20 mV click at power-up but 0.06-1.6 V
  thumps 0.4-0.7 s after every mains-off and bus fault (`om_phones2.py`): worse than option D.
- About 120-140 parts on the master; 2c's open points apply: sags and brown-outs become power cycles of the analogue
  rails, and the groups are not covered.

## 10. Summary

The main candidates side by side, main L unless stated; option 4 with the control fix QG and the bbm reset (4.3-4.5);
models as in the sections named. Phones: option D in every column except as built and "neither".

| | As built | 4-c1 | 4-c3 | 4-c2 | 1 | 1 + input mute | Linear PSU (R5) + input mute | 2b / neither |
|---|---|---|---|---|---|---|---|---|
| Moving contact in series | yes | no | no | no (G6K as shunt) | no | no | no switch at all | none |
| One-rail crowbar | −V 1.55-1.83 V (beh0) / 0.85-1.25 V (bds0); +V 0-1.41 V by the G6K | 1.0 / 1.6 mV | 0.00 / 0.13 mV | 1.0 / 1.6 mV | 0.93-1.83 V | as 1 (relay-limited) | 5.5-14.8 / 7-26 mV | 2b 1.4-4.6 mV; neither 0.76-1.88 V |
| Mains-off, one LRS stops | ≤ 0.01 mV | ≤ 0.6 mV | ≤ 0.01 mV | ≤ 0.01 mV | ~0.1 mV; with programme the NC makes onto ≤ 12 V / 85 mA | dry make (≤ 0.13 V) | ≤ ~8 mV | 2b 2-5 mV; neither 0.09-1.85 V |
| Release at 2.8 s, one LRS 100-300 ms late (8) | 7-35 mV at main / mono | as built | as built | as built | 0.35-13.9 mV | 6-97 mV (153 mV with groups) | rails start together: 6-26 mV | upstream unhidden: −55 to −816 mV; neither + 0.38-1.0 V |
| Short dip in play | gap for the coil drop-out | gap = dip + 0.16-0.46 ms | gap 18-35 ms | gap 18-35 ms | NC closes onto the playing driver: volts at the un-mute | gap 13-25 ms + release tail | rides through ≤ ~100-150 ms | 2b: console dark (restart not designed); neither: rides through |
| Programme while muted | driver idle | leaks −45 dB (10K) / −32 dB (47K) at 1 kHz | −117 dB | −145 dB | DRV135 0.84-2.6 W; un-mute 0.47-6.8 V, 22 V at 50 Hz +20 dBu | driver idle; ≤ 0.036 mV rms | ladder −46 to −63 dB | - |
| Un-mute with programme, 50 Hz +20 dBu, worst phase | 298 mV (0.1 s gap); ~16 mV after 2.8 s at +10 dBu | as built | 325 mV | 333 mV | volts | ~1 V at the XLR; 2-10 Hz band = an ideal switch | as 1 + input mute | - |
| Line when the console is off (phantom) | NC grounds it | floats, back-feeds +VA (1-2 V in a full console) | B grounds it | NC grounds it | NC | NC | into the DRV135 Sense-pin diodes, 6.7-6.9 mA | as R5 |
| Never-muted groups / aux 5-6 | no | no | no | no | no | no | covered for PSU events | 2b: PSU events |
| Supply conductor open at the master, wing PTC | master outputs muted; groups not | as built | as built | as built | as built | as built | 0.82-1.97 V: not seen | 1.47-1.60 V: not seen |
| Added parts on the master (+ phones D 40-42) | 0 | 11 | 31 | 18 | 0 (rewiring) | 42 | 42 + a new PSU | 2b: PSU +75-80 |
| Switching elements per console with spares | $40 | $46 | $65 (TLP4176A, none in stock) / $100 (AQY412S) | $82 | $46 | ~$46 + ladders | PSU parts ~$130-240 against ~$95-110 | ~$25-30 / 0 |
| Open design points | the re-drive, the min-sink corner, the timer (15) | floating muted line | fail-unsafe B strings unless in series with A; muting margin at 85 °C | Q1 base drive; an open coil leaves both NCs on a driven line (as a shorted cable); relays kept (43 weeks, 22k in stock) | driver stress and volts thumps | release thump; crowbar relay-limited; worst skew step | PSU redesign; tracking deadlock margin; console-side faults | 2b restart; neither leaves volts |

Reading the table (no recommendation here; that comes after the review, 17):
- Only option 4 with a control fix beats the one-rail crowbar; it does so because the PhotoMOS opens in ≤ 0.28 ms while
  the driver first moves after 1.66-3.45 ms. The fix itself (QG) is a 3-part change to the control that the as-built
  relays need as well.
- Options 1 and 1 + input mute keep the relays' speed in a crowbar, and option 1 adds the driver stress and the volts
  thumps that the input mute removes.
- The linear PSU with tracking is the only column that also protects the ten never-muted outputs, and the only one with
  no switch at all; it is a PSU redesign and still blind to faults on the console side.
- Every output-side option keeps the upstream skew step of section 8 unless the delay grows to ~7 s or the rails start
  together.


### 10.1 Coverage: outputs × events × options

Consolidated from the verified results of rounds 1-3 (a separate agent; the item and checker files are named in each cell). The option-4 columns assume the round-3 control fix (4.3).

**Model labels:**
- beh0 / beh3 / bds0 / bdm0: block-diagram DRV135;
- tip / ti: TI macro;
- cm1 / cm2 / opu / opu+BB: upstream3 op-amp brackets;
- ctrl: om_ctrl's component-level control;
- hand: hand calculation; est: estimate.

**Source tags:**
- round 3: [ctrl] om_ctrl.out, [o4d] om_opt4dyn.out, [o4h] om_opt4hw.out, [o1i] om_opt1im.out, [up3] om_upstream_skew.out, [ph3] om_phones3.out;
- round 2: [ssr] om_ssr.out, [ph2] om_phones2.out, [rails] om_rails.out, [inm] om_inmute.out, [up] om_upstream.out (re-run with abort detection);
- [imp2] impact2; [r1] round 1;
- **ck** = the checker's re-run or corrected value.

**Status codes:** n/c = not covered by the option; n/r = not run; R = refuted; S = superseded.

**Units and loads:** main L at the XLR, diff / CM, into 10K + 100 pF per leg. Mono = main for the DRV terms and ≈ 2 × main L for the upstream terms (coherent L = R). Columns c1 / c2 / c3f = option 4 with the round-3 fix.

#### A. Main L / R and mono (C/R follows unless listed in D)
| event | AB | 1 | 1+IM | c1 | c2 | c3f | 2b | nei | RF |
|---|---|---|---|---|---|---|---|---|---|
| power-up, one LRS 10-300 ms late (muted window) | ≈ 0: NC grounds the line, DRV step behind the open NO [r1 shunt] | ≤ 0.17 mV; DRV drives the short at 5-10 mA [r1] | as 1; driver idle with programme, 0.18 W [inm] | ≤ 0.29 mV diff / ≤ 6.0 mV CM per leg [ssr, beh0 / beh3 / tip] | 0.000 mV; Sense behind A 0.53-1.85 V / 2.0-6.3 V CM [o4d, beh0] | ≤ 0.003 mV [ssr] | starts in every skew; ramp 5-41 mV / 12-144 mV CM, set by model construction [r1 ck] | 0.38-1.0 V diff / 1.3-4.5 V CM, 4.6 V on one leg [rails ck, bds0 / bds3 / bdm0 / tip] | 2c: 4.9-6.1 mV / 34-76 mV CM [rails ck] |
| release step at the 2.8 s un-mute, no programme (upstream) | rails together, 95th pct: main L ≤ 0.68, mono ≤ 1.51 mV [up3 pop, beh3]. 100-300 ms skew: 6.8-9.3 / 13.6-18.7 mV (cm1 / cm2 / opu); up to 17.4 / 34.9 mV with input diodes [up3 + ck]. DRV-only 0.03-2.4 mV (beh0), 1.7-5.0 mV (tip) [ssr] | together, 95th: ≤ 0.26 / ≤ 0.61 mV. Skew: 0.35-6.9 / 0.7-13.9 mV; 6.6 / 13.3 mV with diodes [up3 + ck] | together −1.25 mV (opu) / 22.5 mV (cm1). Skew: 6-49 / 13-97 mV; 77 / 153 mV with group feeds [up3; diodes n/r] | = AB (series) | = AB | = AB | unhidden: main L −55 mV (typ, 24 coherent strips, '0') to −816 mV (max IB, all up) [up, beh3] | as 2b, plus the DRV steps | 'pre' release −1.0 / −4.7 mV typ / max (−2.9 / −13 mV with groups) [up]; skew n/c |
| timer for < 1 mV, one LRS ≤ 300 ms late | ~7 s; at 6.0 s mono 0.73-1.46 mV [up3 ck] (item's 6 s R) | ~6 s, ≤ 0.46 mV [up3 + ck] | not established | ~7 s | ~7 s | ~7 s | — | — | n/c |
| mains-off (+V first / −V first / together) | RAIL_OK 12.5-13.2 ms; NO open 13.9-18.5 ms; Sense moves 55.5-67.7 ms. Jack ≤ 0.01 mV [ctrl; o4d, beh0 / bds0] | NC closes 14.2-18.8 ms, before the move [o1i]; with programme it makes onto ≤ 12.2 V / 85 mA [inm]; min-sink U10 +4.8 ms [o1i ck] | input muted 1.57-1.63 ms before the first NC; dry make ≤ 0.13 V / 3.5 mA [o1i] | A open 12.6-13.5 ms [ctrl]; jack n/r | ≤ 0.01 mV; A 12.6-13.4, NC 14.8-18.8 ms [o4d] | ≤ 0.01 mV; A 12.7-13.4, B 13.5-14.2 ms [o4d] | 1.4-4.6 mV / 2.0-2.2 mV [rails] | +V first 0.77-1.63 V / 1.15-2.67 V; −V first 0.09-0.57 / ≤ 1.12 V; together 0.28-0.57 / 0.15-0.88 V [rails] | 4.1-5.1 / 9.2-10.5 mV (beh); 9.7-9.9 / 16.9-17.2 mV (bds0 / bdm0) [rails ck] |
| one LRS stops | ≤ 0.01 mV [o4d] | NC first, as mains-off [o1i] | overlap 0 [o1i] | A open 12.59 / 13.28 ms [ctrl]; jack n/r | ≤ 0.01 mV [o4d] | ≤ 0.01 mV [o4d] | as mains-off [r1] | 0.80-1.85 V / 1.94-3.51 V [rails] | 4.1-5.1 / 9.2-10.5 mV [rails] |
| −V crowbar, real bus, 60 s after un-mute | 1.55-1.83 V / 2.6-3.2 V CM (beh0); 0.85-1.25 V (bds0). Q1 re-driven 0.7-8.9 ms; NO opens 10.3-14.9 ms [o4d ck; ctrl]. With fix (ii): 0 / 0.82 / 0.07 / 1.03 / 1.10 / 1.39 V by L [o4d] | whole window 0.93-1.83 V (beh0) / 0.85-1.25 V (bds0) [o4d]. Before the first NC: 0.06-1.52 V / ≤ 2.82 V CM [o1i]; min-sink U10: 1.52 V on every relay [o1i ck]. With fix (ii): 0.01-1.42 V | = 1 (input engaged in 0.04-0.08 ms; the DRV's own step remains) [o1i] | no fix 1.51 V / 0.78 V. With fix: 1.01 / 1.56 / 2.07 mV (beh0); 0.36-0.71 mV (bds0) [o4d] | no fix 0.93-1.51 V. Fixed: 1.01-2.07 mV (beh0), ≤ 0.71 mV (bds0) [o4d ck] | no fix 1.51 V. Fix (i) alone 1.0-2.05 mV. Fix (ii) or (i)+(ii): 0.00 mV / 0.12-0.14 mV CM, every corner, beh0 and bds0 [o4d ck]. QG: same switch states [o4h ck]; jack n/r | 1.4-4.6 / 2.0-2.2 mV [rails] | 0.76-1.88 V / 1.73-3.36 V [rails] | 4.1-5.1 / 10.0-10.5 mV (beh) [rails] |
| +V crowbar | 0.00 / 0.82 / 0.06 / 1.04 / 1.12 / 1.41 V diff for K1 0.4 typ / 0.4 max / 1 typ / 1 max / 3 typ / 3 max; beh0 = bds0 [o4d; not re-run by ck] | 0.01 / 0.94 / 0.33 / 1.12 / 1.19 / 1.43 V [o4d] | = 1 | 1.04 / 1.60 / 2.12 mV [o4d] | 1.04 / 1.60 / 2.12 mV [o4d] | 0.00 / 0.12-0.14 mV [o4d] | as −V | as −V | as −V |
| short RAIL_OK lows 0.1-5 ms with programme (60 s state) | lows of 0.5-3.9 ms (+V) / 0.5-4.9 ms (−V) transfer the 0.4-1 H relays with no re-arm [ctrl]. Gap 1.2-3.3 ms. After: 18-27 mV (1 kHz +20 dBu), 94-299 mV (50 Hz +20 dBu) [o4d, beh0, 1 phase] | NC closes onto programme: DRV at 85 mA, volts after (v2-drive rows 7-16 V) [o1i]. Option 1 alone n/r | v3: 0 overlap in 96 dips. Programme gated 12.7-24.5 ms, then a 0.95-1.24 V tail at 50 Hz +20 dBu (XLR) and 0.05-0.06 V at 1 kHz [o1i, beh0]; −V 4 ms 0.40-0.42 V [ck] | gap = dip + 0.16-0.46 ms. After 4.5-34 mV / 1.5-257 mV [o4d; o4h]. With fix (ii): 1.2-2.7 s mute | ssr bbm: overlap 2.14-2.22 ms → 1.5-1.8 V / 13-18.5 V (R round 2) [o4d ck]. Fix (i): no overlap, gap 24-35 ms, after ≤ 39 mV / 0.21-0.59 V. opt4hw drive: gap 18-23 ms [o4h] | ssr bbm: overlap 1.35-1.37 ms → 2.2-2.4 V / 9-13.3 V [o4d ck]. Fix (i): gap 4.9-18.7 ms, after ≤ 39 mV / 0.10-0.51 V. (i)+(ii): 1.2-2.7 s mute (0.07 s at 0.1 ms), reconnection 0.42 V pk [ck, 1 phase]; hot / fast stacked corners 0.25-0.59 ms re-close overlap [ck]. opt4hw drive: gap 18-23 ms, no overlap at 25 / 85 C [o4h ck] | n/c (deck latch never resets) | — | n/c (n/r on the om_ctrl basis) |
| sag 13.7-14.5 V, 20-100 ms (no RAIL_OK trip) | nothing moves; model trip at +13.53 V [ctrl] | nothing moves | v3 never engages (v2 muted all six inputs for 2.0-6.3 ms) [o1i ck] | nothing moves | nothing moves | nothing moves | n/c | — | stays on. But 60 / 100 ms sags that trip RAIL_OK take the domain to ±1.56 / ±0.90 V, and a 0.6 s brown-out at 13.3-13.8 V power-cycles it, where AB rides through [rails ck] |
| mains interruption / brown-out 0.1-1 s | full re-arm. Release after −V lost 0.3 s: +6.4 mV (opu) / −12.5 mV (diodes); after a 1.0 s crowbar: +17.5 / −4.0 mV [up3 ck] | 2.8 s of shunt with programme (DRV stress), then the un-mute volts. Upstream ≤ 0.17 mV [up] | driver ≤ 0.196 W; re-release tail 191-284 mV at 50 Hz +10 dBu [inm, round-2 drive] | as AB | as AB | as AB | restart n/c (latch) [rails] | 0.1 s outage +160 mV main L / +319 mono; 0.3 s +244 (beh3) / −147 (beh0) mV; 1.0 s +147 mV; max IB +1.0 V [up3 ck]. DRV steps 1.39-1.53 V [rails] | 2c re-ramps: 4.0-4.1 / 10-17 mV CM (beh3); 0.19-0.37 V CM (beh0) [rails] |
| supply conductor open at J1 | 2-5 ms: nothing. 10 ms: RAIL_OK low 3.2-4.2 ms, MUTE_GO stays high, every G6K transfers and re-closes (NC 8.9-11.8 ms). ≥ 20 ms: re-arm. Sense moves 41-45 ms into a 50 ms open [ctrl] | 10 ms: NCs close 8.0-13.1 ms onto programme (hot overlap; v2 0.2-1.9 ms) [o1i] | 10 ms: input engaged 6.4-36.7 ms, overlap 0 [o1i] | 10 ms: A off 7.4-10.8 ms [o4h] | 10 ms: A off 7.4-40.4 ms, no overlap [o4h] | as c2 [o4h] | NOT covered: 1.47-1.60 V / 2.89-3.20 V sustained [rails] | 1.47-1.60 / 2.89-3.20 V [rails] | 4.1-4.5 / 9.8-10.5 mV [rails] |
| amplifier or branch failure (DRV135, upstream op-amp, R1 / R2 open) | n/c in every option: RAIL_OK reads ±VBUS; a failed stage is a decaying transient through the loop 10 µF / C34 (τ 4.7 s) [imp2] | n/c | n/c | n/c | n/c | n/c | n/c | n/c | n/c |
| phantom 48 V / 6K81, console unpowered | NC holds: 7.05 mA per leg, DRV idle [r1] | same | same | line undefined 1.9-17.3 V; +VA back-fed 1.1-16.5 V; 2.8-6.6 mA per leg via the BAV199 [ssr] | NC holds, 7.05 mA | B holds: line 0.02 V, 7.04 mA per leg [ssr] | 6.7-6.9 mA per leg, mostly into the DRV135 Sense-pin diode (0.70-0.81 V above V+) [imp2, beh] | same | 2c open: line 3.27-3.89 V; +VA back-fed 2.56-3.18 V [imp2] |
| TS receiver | n/c (harmless while playing [r1]) | muted: 43 % of the cold-leg shunt current through the sleeve, −55.6 dB (ti) [r1 ck]. Un-mute 5.8-6.3 V at 50 Hz +10 dBu [inm] | tail ~0.43 V (+10 dBu) / ~1.0 V (+20 dBu), worst phase, round-2 drive [inm ck]; v3 n/r | muted −51.6 / −37.7 dB [ssr] | n/r | muted −123.5 / −109.6 dB [ssr] | n/c | one leg up to 4.65 V at a skewed power-up [r1] | n/c |
| programme while muted | driver behind the open NO; depth ~−184 dB (1 pF est.) [ssr] | DRV135 0.84 W (1 kHz 0 dBu) to 2.57 W (+20 dBu) [ti]; a stuck mute passes 150 C from ~+1 dBu pink; coupler at 1.83 × rating; depth −51 dB at 0.1 Ω [r1 ck; inm] | driver idle 0.18 W; XLR ≤ 0.036 mV rms; ladder B alone ≥ 46.2 dB (F card, 70 C, fader top); ~−102 dB with the NC (est.) [o1i ck] | −45.4 / −25.5 dB at 1 / 10 kHz; −32 / −13 dB into 47K [ssr] | −145.4 / −125.4 dB [ssr] | −117.5 / −97.5 dB [ssr] | — | — | ladder A −68.6 to −73.6 dB (gate at 0 V) [inm]; hot −62.5 dB (hand) |
| un-mute with programme (power-up, any re-arm); XLR-referred / 2-10 Hz band | 1 kHz +10 dBu 4.6 / 5.0 mV (beh0 / tip) [ssr]. 1 kHz +20 dBu 25 / 16 mV. 50 Hz +20 dBu 298 / 290 mV pk / LF. 50 Hz +10 dBu 94 / 92 mV (6 phases; item's 4.9 mV R) [o4d ck]. Band for an ideal output switch: 0.48-1.16 V (+20), 0.09-0.37 V (+10) [o1i ck] | 0.47 V (1 kHz 0 dBu) to 6.84 V (50 Hz +10 dBu, worst phase) [ti]; 22 V clamped at +20 dBu [r1 ck]. 1 kHz +10 dBu 1.33 / 1.39 V [ssr] | XLR, 50 Hz +20 dBu: main 0.93 / 1.06 V, C/R 0.82 / 0.93, mono 0.93 / 1.06. 1 kHz: tail 51-105 mV, onset ≤ 4.8 V [o1i ck]. Band: 0.43-1.10 V (+20), 0.07-0.35 V (+10) ≈ output switch [o1i ck] | 1 kHz +10 dBu 3.8 / 4.2 mV [ssr] | fix (i): 26 / 15 mV (1 kHz +20); 333 / 324 mV (50 Hz +20); 105 / 102 mV (50 Hz +10, 6 phases) [o4d ck] | fix (i): 26 / 16; 325 / 317; 103 / 100 mV [o4d] | — | — | as 1+IM (ladder A; n/r) |
| muting with programme present (switch order) | NO opens before the NC closes (0.3 ms transit, est.) [ctrl] | NC makes onto programme ≤ 14.2 V / 88 mA (ti), below the arc thresholds [r1 ck] | input engaged 0.03-0.17 ms after RAIL_OK; dry NC [o1i ck] | A opens 0.09-0.28 ms; nothing closes | A ≤ 0.27 ms, NC ≥ 1.64 ms: margin ≥ 1.37 ms [o4d] | A ≤ 0.27 ms vs B 0.43 ms at 0 C. Typical margin 0.10 ms at 25 C, ~0-0.05 ms at 85 C. A faster B overlaps 0.06 ms at 85 mA [o4d ck] | — | — | — |

#### B. Phones (PHJ into 32 Ω unless stated)

In 1, 1+IM and option 4 the phones are D. R-free is D plus the ladder plus 2c on ±VP.

| event | AB (K6 series) | D (round 3, TLP3555A) | no phones mute (neither) | 2b |
|---|---|---|---|---|
| power-up skew | muted. Release −5.7 mV typ [up]; −2.8 to −7.3 mV with skew [up3 ck] | ≤ 0.9 mV muted; release 6.0 mV, the offset [ph2 ck]; −2.8 to −7.3 mV with skew | 0.36-1.76 V (beh) [r1 ck] | n/c (±VP ramps with the console) |
| mains-off | K6 opens 13.9-18.5 ms, before PHO moves [ctrl]; jack n/r | opens 12.8-13.5 ms; ≤ 0.8 mV [ph3] | 0.93-1.24 V [r1] | n/c |
| −V crowbar | a K6 of ≥ 1 H is re-driven: NO opens 10.9-14.9 ms, but PHO first moves at 6.5-9.0 ms. A leak is expected, not simulated: round-1 level 0-171 mV (beh) / ≤ 4.2 V (ti) [ctrl; r1 ck] | no control fix: re-closes 0.91-8.96 ms; 254 mV in silence; 0 dBu programme back at 3.4 V pk [ph3]. With QG / fix (ii): off from 0.16 / 0.51 ms to the end [o4h ck]. With D_ro + 100K: 0.04 mV silent / 0.88 mV at 0 dBu [ph3 ck]. D_ro alone R | +0.54 / −0.46 V standing (beh); 4.3 V pk (ti) [r1 ck] | n/c (fet2: the crowbar stays on the PSU side) |
| +V crowbar | K6 (0.4-3 H) opens 1.4-5.7 ms, before PHO moves: no leak [ctrl; o4d] | opens 0.27 ms; ≤ 1.1 mV [ph3] | as −V | — |
| one LRS stops / rail lost at the master | RAIL_OK → K6 opens | ≤ 3.0 mV [ph3] | +1.66 / −1.58 V standing (beh); 8.6 V pk, 2.61 V at 0.5 s (ti) [r1 ck] | conductor open not covered (as neither) |
| short RAIL_OK lows | K6 transfers like K1 (a gap) [ctrl] | gap = dip + 0.9-2.5 ms [o4h] | — | — |
| sag | nothing | VP window cannot chatter: margin ≥ +2.16 V worst (trip ±9.3 V nominal) [ph3 ck] | — | — |
| stuck amplifier (U26A / U27 at a rail) | no detector: 12-15 V on the cans, standing [ph2] | opens after 104-115 ms nominal, 138-188 ms slow corner (162 ms with VREF6 +6.45 %). 0.52-0.90 J into 32 Ω; 1.05-1.37 J into 16 Ω [ph3 ck]. D15 variant: 37-122 ms | as AB | as AB |
| R3 / R4 (±VP feed) open | not detected: PHO reaches 7.4-7.8 V on the jack from ~0.7 s and stays (inference from ph3 c2) | window opens 364-376 ms silent, 103-107 ms at 0 dBu, 41-51 ms at 2× overdrive; jack keeps only the 6 mV offset. The hold until the detector takes over is not guaranteed: S_P goes below −0.3 V from 0.52-0.85 s and needs a clamp [ph3 ck] | as AB | as AB |
| programme while muted | K6 open, NC to PHONESGND | −86 dB at 1 kHz, −60 dB at 20 kHz into 32 Ω; −36 dB into the 10K bleed alone [ph3] | — | — |
| un-mute with programme | series, ≈ D | ≤ 6.8 mV left after the release [ph2] | — | — |
| mono (TS) plug in play | LME49600 48-200 mA in silence, 6.1 W at 0 dBu; unchanged by any option [r1 ck] | same | same | same |

#### C. Aux 5/6 (master VA) and the groups' 8 outputs (wing 10R + 220 µF)

Unmuted in AB, 1, 1+IM, all option 4 maps and neither.

| event | AB, 1, 1+IM, c1-c3, neither | 2b | R-free (2c) |
|---|---|---|---|
| power-up skew | aux 5/6 as 'neither' at main (0.38-1.0 V / 1.3-4.5 V). Groups 0.38-1.0 V / 1.4-4.3 V [rails] | groups 12-28 / 31-302 mV [rails] | aux 5/6 on the 2c rows (4.9-6.1 / 34-76 mV); groups as AB |
| mains-off / one LRS stops / crowbar | groups 0.76-1.71 V / 1.1-3.3 V (mains-off), 1.42-1.54 / 2.77-3.07 V (one LRS), 1.55-1.71 / 2.95-3.28 V (crowbar) [rails] | 1.7-4.8 / 2.2-3.9 mV [rails] | aux 5/6 covered by 2c; groups as AB |
| supply conductor open | 1.47-1.60 / 2.89-3.21 V [rails] | not covered | aux 5/6 covered; groups not |
| wing PTC trip | groups 1.48-1.62 / 2.91-3.25 V in every option; the master outputs do not move [rails] | same | same |
| upstream | aux 5 power-down +19 / +93 mV (typ / max IB) [up]; 0.1 s outage +19.6 mV [up3] | unhidden | — |
| phantom, console unpowered | 6.5-7 mA per leg into the DRV135 Sense-pin diode (today) [imp2] | same | same |

#### D. C/R differences from section A
- C/R's DRV135 is DC-coupled from U23A (no C34), so 2/7 of CRO_L's DC steps at the un-mute:
  - series: median 1.46-1.76 mV, 95th 4.17-4.35 mV [up3 pop];
  - option 1: 0.79-1.0 / 2.25-2.40 mV;
  - with skew: series 0.70-7.92 mV [up3 ck], option 1 0.65-1.5 mV.
- No output mute: C/R power-down +20 / +97 mV [up].
- 1+IM at C/R:
  - tail 0.82 / 0.93 V at 50 Hz +20 dBu;
  - the 1 kHz onset (~3 ms of half-wave JFET conduction) reaches 4.8 V one-period average;
  - in the band, 0.056-0.109 V against 0.048 V for an output switch (≈ 2×) [o1i ck];
  - a linearised release costs C/R headroom unless |VGS(off)| ≤ ~2.3 V.
- Round 3's jack-level crowbar / dip / un-mute runs used main L only. C/R is assumed equal because the DRV network is identical (inference).

#### E. Refuted or superseded (do not quote)
**ssr (round 2):**
- c1 4.4 / 6.7 / 8.9 mV and c3 0.04-0.2 mV crowbar (linear bus collapse, A assumed open): S by o4d;
- c3w 'too slow': R on the real bus;
- 'NO opens 8.66 ms': S by ctrl;
- costs −14 / +3 USD: S;
- the bbm 'like as built': R, dips overlap.

**phones2 (round 2):**
- 'NO opens 2.0-4.9 ms after a crowbar': holds for +V only;
- the comparator-only LED off, the −VP divider, and TLP3555A as 'EOL': R.

**inmute (round 2):**
- the v2 drive: second threshold and dip overlaps (S by v3);
- −49.3 dB depth: S, now 46.2 dB;
- 'Cd ≥ 50 V': v2 only;
- R135 as the level trim: R, it is R136;
- the critic's 25 ms-step upstream (492 / 539 mV): S.

**upstream (round 2):**
- UP4 0.1 s '−3.7 mV': R, +160 mV;
- UP7 option 1 + (c) '≤ 0.33 mV': R, +1.22 mV;
- UP9 '+64 mV on C/R': R, +0.21 mV;
- UP14 '2.8 s is enough': rails together only.

**upstream3:**
- '~6 s for series': R, ~7 s;
- 'up to 9.3 / 18.7 mV in every model' is not a bound;
- 'the strip PRE tail is the largest': irrelevant at the outputs; C111's 3.17 s mode sets the residual.

**opt1im:**
- OI8 'linearised release worse': R;
- OI13 '~1 V vs ~16 mV': R, mismatched level and metric.

**opt4dyn:**
- D9 as built 4.9 mV at 50 Hz +10 dBu: R, 94 mV over 6 phases;
- D10 0.16 ms margin: corrected, 0.10 ms at 25 C, ~0 at 85 C;
- the stage-B fixboth 'after 0.0': R, a window artefact; 418 mV pk.

**opt4hw:**
- H2 thresholds exceeded at 251 µA: R;
- H3 c2 saturates: R at min hFE cold;
- H9 mixed price breaks: corrected.

**phones3:**
- VP trip 9.55 / −9.40 V: corrected to 9.32 / −9.26;
- D_ro as drawn: R;
- '~3,000 in stock': 1,519;
- VREF6 +0.14 mA: corrected to 0.32 mA.

**spec §8 and round 1:**
- spec §8's 3.3 mA, 8.5 ms, 'faults > 8 ms re-arm', 1.5 ms, 28-45 ms and 26-week lead: S;
- round 1's neither 0.75-0.95 / 3.1-4.6 V and 1.34 / 2.2 V: S by rails;
- round 1's 2b vendor-ti 47-57 mV: a macro artefact.

**impact2:** the R-free part totals: S.

## 11. Parts, netlist, placement, BOM

Master today: 632 + 7 parts, 1820 pins (master.net). Master jack board: 16 parts / 92 pins.

Pin counts are hand counts (consolidate/counts.py):
- SOP8 8 pins, SOP4 / DIP4 4, SOT-23 3, two-terminal 2, SOIC-14 14;
- BAS16 counted as SOT-23.

Costs are switching elements only, per console with spares (consolidate/cost.py):
- Digi-Key pages read 2026-11-13 by opt4hw, its checker and the phones3 checker.
- A line bought in fewer than 10 pieces pays the 1-piece price.
- Spares: 2 G6K as on bom/order_bom.csv; 1 per PhotoMOS type.
- Passives and ICs on existing lines are not priced; Mouser was not read.

| option | added on the master (parts / pins) → master total | removed / DNP | new nets | +VBUS at 17 V (today 53.8 mA) | switch elements with spares, USD (Δ vs as built) | placement status |
|---|---|---|---|---|---|---|
| as built | 0 → 632 + 7 / 1820 | — | — | 53.8 mA, six coils [om_ctrl / om_opt4hw SPICE; spec 'about 55 mA'] | 8 × G6K = 40.40 | done |
| 1 + phones D | K1-K5: 0 parts; 48 of 1820 intended pin entries change net; jack board 24 of 92. + D 40-42 / 105-110 → 672-674 + 7 / 1925-1930 | K6, R137, D22 DNP. K1-K5 NO pins 4 / 5 no-connect, COM on the merged line, NC on GNDA | none new; 12 merge (Sense + link), 10 with D | ≈ 52 mA: 5 coils 44.6 + phones string 5.4-9.4; +VL ~1.5 mA | 7 × G6K + 3 × TLP3555A = 46.09 (+5.69) | no part moves (placediff 0; round-1 I3 confirmed); D probed |
| 1 + IM (v3b) + phones D | +42 / 98 (six ladders 24 / 60 + drive 18 / 38) + D 40-42 / 105-110 → 714-716 + 7 / 2023-2028. Optional −8 / −20 if D makes the two phones ladders unnecessary | as 1 | MGATE, QE_B, QE_C, DF_K, MUTE_GD, MUTE_GZ, QR_B, DR_K + 12 LADx | as 1; drive ~0.5 mA from −VL muted; RAIL_OK sink +0.7 mA | as 1 + 12 MMBFJ112 (existing line) + passives | ladders on B at 0.5-9.5 mm; 17 SMD drive parts within 19 mm of (52, 184). THT film Cd: no spot within 60 mm; 1812 spot at (67.32, 171.14) B [opt1im (g), verified] |
| 4-c1 + phones D | +11 / 53 (opt4hw: 5 AQW212S, 3 string R, QG, RG1, RG2) or +16 / 63 (ssr strings + fix (ii) + R_BE). + D 40 / 105 → 683-688 + 7 / 1978-1988 | K1-K6, R46-R48, R127, R128, R137, D4-D6, D20-D22: DNP (ssr) or off the board (opt4hw; needs tool support) | 3 string nets + QG_G, Q1_E | 42.7 mA (−11.1), phones string included [om_opt4hw (a2)] | 6 × AQW212S + 3 × TLP3555A + BSS138 = 46.05 (+5.65) | relays off the board: A1-A5 0.5-3.0 mm from the relay centres. Relays DNP: no A2 spot within 26 mm; A3 / A4 at 11-12 mm |
| 4-c2 + phones D | +18 / 69 (opt4hw) or ~21 (opt4dyn: + R_x, D_g, fix (ii)); both need a Q1 base-drive change (not simulated). + D 40 / 105 → 690-693 + 7 / ~1994 | K6, R137, D22 DNP; K1-K5 fitted as shunts (NO no-connect) | Y, G2, QRB, QG_G, Q1_E + string nets | 91.1 mA (+37.3) [opt4hw]; Q1 68-99 mA with the opt4dyn drive | 7 × G6K + 6 × AQW212S + 3 × TLP3555A + 2 × BSS138 = 81.73 (+41.33) | A 4-15 mm from the fitted relays, pads up to 23 mm from their nets; phones SOP6 at 16.5 / 26 mm |
| 4-c3 (fixed) + phones D | +31 / 115 (opt4hw) or +39 / 130 (opt4dyn: ssr c3 33 + D_g + fix (ii) 4 + R_BE). + D 40 / 105 → 703-711 + 7 / 2040-2055 | as c1 | as c2 + 3 B-string nets | 81.8 mA (+28.0) [opt4hw]; ≈ 54 mA with the ssr / opt4dyn series strings | TLP4176A: 65.29 (+24.89). AQY412S: 100.27 (+59.87) | as c1; B at 5-21 mm from the relays, line stubs 3-14 mm (DRC-clean, opt4hw checker) |
| phones D alone | 40 / 105 with a control fix (no D_ro, + S_P clamp); 42 / 110 without one (D_ro + 100K + S_P clamp) | K6, R137, D22 DNP | PH_LED, PH_N1, PH_K, DRV_H, FLT_N, DET_L / R, VH_D, VL_D, S_P, S_N, REF_P, REF_N | string 5.4-9.4 mA replaces K6's 9.0 mA; +VL ~1.5 mA (+2 mA in a fault); VREF6 +0.32 mA (checker, not 0.14) | 3 × TLP3555A 10.74 (AQY212G3HS 27.87; AQV252G3SX 32.43) | TLP3555A L (24.2, 167.5) B, 9 mm from K6.4; R (57.81, 162.81) B, 18.5 mm, under U28's TO-263 (thermal check). AQY212G3HS 2.5 / 9 mm. Detector and window not probed |
| 2b | master: 0 (relays DNP on option-1 wiring). PSU: ~75-80 parts on a new ~80 × 60 mm switch board, + 2 TO-220 on the heatsink (round-1 estimate) | K1-K6 + 12 coil parts DNP | PSU: switch midpoints, gates, ramp, balancer, OK logic. Master: jack nets renamed | master −55 mA (coils DNP); 2b control runs on the PSU side | ~25-30 (estimate, not looked up); −40.40 for the G6Ks | PSU board is full: separate board, second heatsink window |
| 2c | +~81 / ~203: rails' 79 (incl. 2 U20 BAT54 clamps) + 2 MIX clamps (UP13, my estimate) | — (coils DNP under R-free) | SWP, SWN, midpoints, gates, drive, ramp, servo / slave / balancer, enables (~20) | ~+3 mA per rail controller; 1.7 mA per rail balancer divider; U20 clamps 1.6-1.8 mA on −VL | ~5-7 (estimate) | impact2 probed ~41 parts (PowerPAK 5.8-18.3 mm from R1-R4); the full list not probed |
| R-free | +~165 / ~411 (IM 42 / 98 with ladder A + 2c ~81 / 203 + D 42 / 110) → ~797 + 7 / ~2231 (estimate) | K1-K6 + 12 coil parts DNP | all of IM, 2c, D | ≈ −40 mA on +V, +5 mA on −V (estimate) | 2c ~5-7 + D 10.74 + ladders; −40.40 | partly probed |
| neither | 0 | K1-K6 + 12 coil parts DNP on option-1 wiring; K6: PHO / PHJ merged, tap stays at PHO | jack nets renamed | −55 mA | −40.40 | none |

**Effect on spec §27** (3.31 A typical, 4.54 A worst on +V): every option moves it by ≤ ±0.04 A (c2 +37 mA is the largest).

**Like-for-like against K1-K5, one price break, no spares, no phones** (opt4hw checker): c1 +4.42, c2 +30.30, c3 +22.39 (TLP4176A) / +54.19 (AQY412S). This supersedes:
- ssr's c1 −14 / c3 +3;
- opt4hw's mixed-break +1.25 / +27.08 / +19.17 / +50.97.

**Stock and lead time** (Digi-Key 2026-11-13):

| part | stock | 1 / 10 pcs, USD | lead |
|---|---|---|---|
| G6K-2F-Y DC12 (Z129-ND) | 22,070 + 15,000 factory | 5.05 / 4.502 | 43 wk (the spec's 26 wk is stale) |
| AQW212S (255-4191-5-ND) | 720 | 5.83 / 5.196 | 34 wk |
| TLP4176A(TP,F | 0, backorder ('2,500 due 2027-02-01', attribution unsure) | 1.93 / 1.719 | 14 wk |
| AQY412S (255-2697-ND) | 6,809 | 5.50 / 4.899 | 28 wk |
| TLP3555A(TP1,F | 1,519 | 3.58 / 3.19 (cut tape) | 24 wk |
| AQY212G3HS | 258 | 9.29 / 8.277 | 23 wk |
| AQV252G3S / AQV252G3SX | 145 / 2,221 | 11.46 / 10.205; SX 10.81 (1) | 23 wk |
| BSS138 onsemi / BSS138LT1G | 694,436 / 680,902 | 0.33 / 0.35 | 58 / 57 wk |

- **Existing lines** (bom/order_bom.csv): MMBFJ112 (48 → 60), MMBT3904, MMBT3906, LM393B, LM2901B, BAV199, BZT52C6V2, 2.2 µF film (KEMET MMK5225K63J06L4BULK), 2M2, 1M, 470K, 100K, 47K.
- **New lines:**
  - BSS138;
  - BZT52C3V3;
  - an SMD switching diode (1N4148W / BAS16 / BAW56): the master's 1N4148 is DO-35 THT;
  - a low-leakage reset diode (BAS416 or half a BAV199);
  - 47 nF X7R 50 V;
  - ERJ-P06 1K0 / 1K3 / 1K69-1K8 string resistors (RT0805 is only 103 mW at 85 C);
  - 1210 for R_ph;
  - AQW212S, TLP4176A or AQY412S, TLP3555A.
- **G6K order:** 8 → 7 (options 1, 1+IM, c2: 5 + 2 spares) or 0 (c1, c3, 2b, neither, R-free).

#### Generator, placement and records work

**All options:**
- New parts are created last in tools/gen_master.py, after rbe / R240 and before parts_sidecar(). Place them with place_master.py's moves_only at re-probed spots; placediff must list only the new refs.
- Full loop: regenerate, netlists, verify, check_fp, ERC, PDFs, BOM export, netrules, `check_all --full` (stays 72 checks), the three order_bom runs.
- One dated docs/decisions.md entry.

**Common to every option that keeps the mute control (AB, 1, 1+IM, 4, phones D, R-free):**
- Spec §8 corrections:
  - base current 1.54 mA (not 3.3 mA);
  - the −V crowbar re-drive, and 10.9-14.9 ms release for L ≥ 1 H, replace the 8.5 ms claim;
  - re-arm thresholds ~3.9 / 4.9 ms at 60 s, with partial re-arms;
  - Sense first move 1.66-3.45 ms after a crowbar, not 1.5;
  - 42-55 ms from RAIL_OK to the first move at mains-off, not 28-45;
  - model thresholds +13.53 / −14.27 V;
  - G6K lead 43 wk.
- Optional control fix (fixes the re-drive in as built too):
  - QG BSS138 + RG1 1M + RG2 470K: 3 parts / 7 pins; Q1's emitter moves to the new net Q1_E. Probed at (12.47, 237.25) / (7.02, 237.77) / (8.54, 234.40) B.
  - Or fix (ii): Q3 MMBT3906 + 1N4148W + 10K + 47R (pulse-rated) + R_BE, 5 parts / 11 pins.
- Timer value: R55 2.2M → 4M7: 7.35 s on om_ctrl's control (4M3 6.46 s, 5M6 9.68 s; R57's 22M makes it non-proportional; review, 16). C57 → 4.7 µF film is the other way (check the W7.2 footprint), but it doubles the re-arm thresholds (8). Re-simulate sim/mute.cir. Spec §8 '2.80 s' and §28.

**Option 1:**
- tools/master_lib.relay() contact map; gen_master.py: three relay calls, jack() net sets, titles.
- Master jack board: 12 nets merged / renamed (10 with D).
- Re-place for the pad nets.
- netrules re-run: 12 nets Default → Entry.
- sim_console: probe renames (108 checks), plus a PhotoMOS element for K6 (D).
- Records:
  - spec §1 l.173, §7 (phantom: the NC still grounds the line), §8, §20, §21, §23, §28;
  - decisions_summary l.32-33 / 35;
  - routing_guide l.216-220 / l.229;
  - build_records l.47;
  - INDEX row; CLAUDE.md bench line.

**1 + IM**, in addition:
- the 42 new parts;
- Cd: a film part needs a home; the 1812 X7R needs a C(V) check at −14 V;
- netrules: LADx HighZ by name, QE_C Switching, MGATE Default and off switching nets;
- sim_console: J112 gate model with the gates held at −VL in play, otherwise the outputs mute and most of the 108 checks fail;
- spec §5 / §20 / §21 coupler paths;
- CLAUDE.md state table and footprint-link total.

**Option 4:**
- relay() DNP (dnp=True to P() / R(); D() **k), or exclusion (on_board=False plus skip lists in place_master / verify / check_fp / fab_out).
- New symbols: 2 Form A 8-pin, Form B 4-pin, DIP4 photorelay.
- footprints.py:
  - AQW212S SOP8 0.8 × 1.2 on 6.0 (confirmed from ASCTB67E p.84);
  - one SOP4 land 0.8 × 1.85 on 6.25 for TLP4176A / AQY412S;
  - a TLP3555A TP1 project footprint.
- master_parts.json MPN keys.
- netrules Switching for the string nodes, QG_G, Q1_E, Y, G2, QRB, PH_LED.
- sim_console PhotoMOS element: Ron 0.83-2.5 Ω closed, B open.
- Spec §8 (control and drive), §20, §21, §23, §27 (+V), §28.
- routing_guide relay area. Note: pad-to-net distances were measured to the removed relays' pads; the real link BAV199s are 45-126 mm away.
- CLAUDE.md state table and bench line.

**Phones D:**
- its 40-42 parts;
- netrules HighZ by name: DET_L / R, VH_D, VL_D, S_P, S_N, REF_P / N, FLT_N;
- spec §21, §8, §23, §27.

**2b:**
- gen_psu: the PSU sheet is hand-drawn (SR1), so the new parts mean drawing work;
- place_psu or a new board; psu_case_fab window; netrules PSU_HIGH;
- psu_spec §1, §5-§8;
- master: the 'neither' netlist.

**2c:**
- netrules POWER regex for SWP / SWN and the midpoints;
- sim_console closed-switch element (otherwise the DG413 model fails and every C/R / phones / PFL check fails);
- spec §8, §24, §25, §27, §28;
- full re-probe.

**R-free:** all of the above, plus console_architecture l.333.

#### impact2 figures superseded here
| item | impact2 | now |
|---|---|---|
| R-free total | 715-733 + 7 parts / 2037-2085 pins | ~797 + 7 / ~2231 (estimate) |
| input mute | 40 / 99 with an LM393B | 42 / 98, no comparator (v3b) |
| phones D | 3 | 40-42 |
| detector | 13 | included in D |
| 2c | 25-43 | ~81 |

The option-1 records and the jack-board renames stand.

## 12. Bench and jig

Codes: **K** kept as is · **C** changed (how in the cell) · **D** dropped · **N** new · **—** not applicable · **(ph-D)** covered in the phones-D column. Option columns:
- **AB**: as built.
- **1**: option 1, K1-K5 as shunts; phones = D.
- **1+IM**: option 1 + input mute, v3b drive; phones = D.
- **c1 / c2 / c3f**: option 4 maps with the round-3 fix. The control fix is QG [om_opt4hw] or fix (ii) [om_opt4dyn]; c2 / c3 also need the bbm reset, fix (i) or Q_r.
- **ph-D**: phones option D, round-3 design (om_phones3).
- **2b**: MOSFET ramp switch in the PSU, relays DNP.
- **nei**: neither.
- **RF**: R-free = input mute + 2c + phones D.

Expected values are model outputs; models are named in coverage_md and figures_to_use.

| # | item (source) | what to measure / expected | AB | 1 | 1+IM | c1 | c2 | c3f | ph-D | 2b | nei | RF |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E1 | RV9b: open the −V wire with the switches closed; all must release (spec §8 v0.14; CLAUDE.md) | −VL ≈ +0.5 V, Q1 base 0.18-0.5 V. Without QG, a hot Q1 leak of ~0.25 mA crosses no LED threshold; ~0.75 mA would. With QG ≤ 2.4 µA [opt4hw checker] | K; add 60-85 C | C: every NC must close | C: NC closes, MGATE engages | C: strings ≤ 0.1 mA (≤ 1 µA with QG), A open, hot too | C: strings dark, A open, NC closed | C: strings dark, A open, every B closed | C: phones switch open | D | D | C: 2c open, MGATE engaged, ph-D open |
| E2 | Relay release with the 1N4148, ≤ 8.5 ms (parts review 3; spec §29; CLAUDE.md 'relay release') | In circuit at 0 / 25 / 70 C: NO open / NC closed after RAIL_OK (model 1.3-6.5 ms for L 0.4-3 H; 10.9-14.9 ms after a −V crowbar with no control fix). NC open / NO closed after RLY_DRV (1.25-2.77 ms). Also bounce and coil L [om_ctrl] | C: in-circuit transfer replaces '≤ 8.5 ms' | C: NC make after RAIL_OK; NC open + bounce at power-up | C: as 1; sets the ≥ 18 ms release margin | D | C: NC vs A order (≥ 1.37 ms at muting) | D | D (K6 DNP) | D | D | D |
| E3 | Pull-in at 16.5 V with a hot coil (parts review 3) | A shunt relay that does not pull in leaves its NC on the line in play. At a 13.6 V bus the coil sees 9.97 V against ~11.9 V hot must-operate [opt4hw checker] | K | C: 13.6-16.5 V at 85 C | C: as 1 | D | C: as 1 (A on: DRV drives the short) | D | D | D | D | D |
| E4 | Rail skew: one LRS-150 delayed 0.1-1 s, 10K and 32 Ω (parts review 3) | Each polarity first, 0.1 / 0.3 / 0.5 s. Main L and mono differential at the release. Model at 2.8 s: series 7-17 / 14-35 mV; shunt 0.35-13.3 mV; 1+IM 6-97 mV (77 / 153 with groups) [om_upstream_skew + checker] | C: + release step main L / mono | C: + DRV135 current with programme during the 2.8 s | C: + input-release step | C: muted jack ≤ 0.3 mV diff / 6 mV CM | C: muted jack 0.000 mV | C: muted jack ≤ 0.003 mV | C: ≤ 0.9 mV muted; release −3 to −7 mV | C: becomes 2b's start test (all outputs; inrush, SOA) | C: quantify 0.38-1.0 V diff / 1.3-4.5 V CM | C: 2c ramp + IM release; aux 5/6, one group |
| E5 | Mains-off with the real PSU and full load, RLY_DRV against the outputs; fall rate (mandatory; spec §8; parts review 3; CLAUDE.md) | Model: RAIL_OK 12.5-13.2 ms; switches 12.6-18.8 ms; outputs move 55.5-67.7 ms after the SMPS output starts falling. Margin ≥ 37 ms [om_ctrl (6); om_opt4dyn slow] | C: + RAIL_OK and NO / NC times | C: NC make vs first move; hot make with programme | C: MGATE ≥ 1.5 ms before the first NC; dry make | C: A open vs the Sense node | C: A open, then NC | C: A open, then B | C: switch 12.8-13.5 ms, 32 Ω | C: 2b OK logic, balancer, latch | C: fall rates + unmuted steps (0.8-1.6 V, +V first) | C: RAIL_OK, MGATE, 2c gates (off ≤ 35 µs) |
| E6 | One rail crowbarred 10 s with 32 Ω phones, 'expect 0 mA with K6' (parts review 3) | As built: after a −V crowbar, a K6 of ≥ 1 H opens at 10.9-14.9 ms (re-drive), but PHO moves at 6.5-9 ms. A leak is expected (not simulated). D opens in 0.26-0.27 ms | C: scope K6 NO vs PHO, −V crowbar | (ph-D) | (ph-D) | (ph-D) | (ph-D) | (ph-D) | C: open < 1 ms, ≤ 1.8 mV, no reclose | C: crowbar stays on the PSU side (fet2) | C: expect DC on the cans (0.5 V beh / 4.3 V pk ti) | C: as ph-D |
| E7 | Contact resistance after weeks energised (parts review 3) | Shunt maps: the NC is the mute (option 1: −51 dB at 0.1 Ω) | K | C: as mute depth after weeks | C: optional (the ladder dominates) | D | C: NC depth after weeks | D | D | D | D | D |
| E8 | Mute depth CS8: the strip's J112 soft mute, jig test 9 (CLAUDE.md) | ≥ 70 dB at POST. The method carries over to the master ladders (N20) | K | K | K (+ N20) | K | K | K | — | K | K | K (+ N20) |
| E9 | Jig stub DRV134, tests 11 / 13 (CS11; CLAUDE.md tests 13-17) | The stub is the 'none' map (limits below) | K | K; a temporary leg-to-ground short emulates the shunt (harsher: no 22R) | K | K | K | K | — | K | K: the stub is 'neither' in hardware | K |
| E10 | test_jig_spec §6: power-on mute tested on the real master later | — | K | K | K | K | K | K | K | C: the jig on the console PSU (§1) becomes the 2b bed | D | K |
| N1 | Crowbar while playing, each rail (TL431 test pulse or a FET short at J1), 0.1 s / 10 s / 60 s after un-mute (om_ctrl, opt4dyn, opt4hw, phones3) | Scope −VL, RAIL_OK, MUTE_T, MUTE_GO, RLY_B, RLY_DRV, the switch states, main L and PHJ. With no control fix Q1 is re-driven 0.7-8.9 ms after a −V crowbar. Jack: AB 1.55-1.83 V (beh0) / 0.85-1.25 V (bds0); c3 + fix 0.00 mV / ≤ 0.14 mV CM | N: pre-existing re-drive | N: NCs at 11-15 ms (1-3 H) | N: as 1 | N: A off ≤ 0.28 ms to end (fix) | N: as c1; NC 2.3-6 ms | N: A off ≤ 0.28 ms, B on ≤ 1.5 ms | N: no reclose, ≤ 1.8 mV | (N30) | N: quantify 0.8-1.9 V | N: 2c off ≤ 35 µs |
| N2 | Short RAIL_OK lows with programme: FET pulse on SENSE_P / SENSE_N, 20 µs-6 ms, at 0.1 s / 10 s / 60 s; 1 kHz and 50 Hz at +10 / +20 dBu (om_ctrl, opt4dyn, opt4hw, opt1im) | Record transfers, gaps and re-arms. DRV135 pin current from the 22R drop: < 5 mA means no overlap. Check the jack and listen to the LF residue (beh0: 0.1-0.6 V at 50 Hz +20 dBu) | N: 0.5-3.9 / 4.9 ms lows transfer 0.4-1 H relays; gap 1.2-3.3 ms | N: hot overlaps expected | N: no overlap; 13-25 ms gate; ~1 V tail | N: gap = dip + 0.16-0.46 ms (1.2-2.7 s with fix ii) | N: no overlap; gap 18-35 ms (or 1.2-2.7 s) | N: as c2; 0.12-0.2 ms lows hot | N: gap = dip + 0.9-2.5 ms | — | — | N: 2c re-ramp + IM |
| N3 | J1 conductor opens 2 / 5 / 10 / 20 / 50 ms under full load, each conductor (om_ctrl) | Bus minimum and RAIL_OK. Model: 2-5 ms trip nothing; 10 ms gives a 3.2-4.2 ms RAIL_OK low with no re-arm; ≥ 20 ms re-arms | N | N | N | N | N | N | N | N: 2b cannot see it (1.5 V / 2.9-3.2 V CM, sustained) | N: same | N: 2c covers it (4 mV) |
| N4 | Comparators and thresholds (om_ctrl; opt1im and phones3 checkers) | LM393B V_OL against −VL and RAIL_OK sink in a −V collapse, at the 6 mA min-sink corner. Trip levels with the real BZT52C6V2 (model +13.53 / −14.27 V). No trip on 13.7-14.5 V sags of 20-100 ms | N | N | N: + MUTE_GO / RAIL_OK with the drive's 0.7 mA | N | N | N | N: VREF6 +0.32 mA | — | — | N |
| N5 | Q1 drive (om_ctrl; opt4dyn; opt4hw + checker) | Base current (1.54 mA, not 3.3) and VCE(sat) at the real load, cold, on a min-hFE part | N: 54 mA, forced β 35 | N | N: Rd loads MUTE_GO (base ~0.6 mA at release) | N: 30-52 mA | N: critical, 38-99 mA; desaturates at min hFE, 0 C, 18-19 V | N: 41-64 mA | N: +5.4-9.4 mA | — | — | N: phones string only |
| N6 | Mute timer (om_ctrl; upstream3 + checker) | The 2.80 s delay and its spread (C57 film, temperature). Partial re-arm after short lows (0.1-2.76 s). The new delay if it is lengthened to ~6-7 s | N | N | N | N | N | N | N | — | — | N |
| N7 | Control-fix check (opt4hw QG or opt4dyn fix (ii)) | QG: Q1 off whenever RAIL_OK is low; 2.8 s close +0.6-1 %. Fix (ii): shortest low that dumps C57 (0.07-0.11 ms typ-gain, 0.22-0.25 ms min-gain Q3); re-arm 1.2-2.7 s; Q3 peak within rating, with R_BE | N (if fitted) | N (if fitted) | N (if fitted) | N | N | N | N (or D_ro + 100K) | — | — | N |
| N8 | PhotoMOS strings and timing (opt4hw, opt4dyn, phones3, ssr) | IF at +VBUS 13.6 / 17 / 19.7 V, cold and warm: line ≥ 7.3-8.0 mA, phones ≥ 5.2 mA, ≤ 16 mA. String-resistor temperature (R_ph 1210 at 0.23 W shunted). ton / toff at the real IF, several parts, 0 / 25 / 85 C. AQW212S operate at 70-85 C with 8 mA | — | — | — | N | N | N | N | — | — | N (phones) |
| N9 | Break-before-make (opt4dyn, opt4hw) | A's LED current after Q1 turns on, at 13.6 / 17 / 19 V: 11-35 ms (opt4dyn drive), 19.5-30 ms (opt4hw drive). The delay restarts after every 0.1-5 ms RAIL_OK pulse. Reset-diode leakage at 60-85 C | — | — | — | — | N | N | — | — | — | — |
| N10 | Muting order with programme (opt4dyn + checker) | RAIL_OK to A open and to B closed at the real IF, cold and hot, on several TLP4176A / AQY412S. DRV135 pin blip. Model typical margin 0.10 ms at 25 C, ~0 at 85 C | — | — | — | — | N: check only (NC ≥ 1.37 ms later) | N | — | — | — | — |
| N11 | Series-switch linearity (ssr, phones2, phones3) | Level loss and THD+N at +20 dBu into 600 Ω and 10K, 1 kHz and 20 Hz, against a link (model H3 ≤ −125 dB). Phones into 16 / 32 Ω (−0.012 to −0.054 dB) | — | — | — | N | N | N | N | — | — | N (phones) |
| N12 | Muted depth / feedthrough with programme (ssr, round 1, phones3) | Option 1 −51 dB at 0.1 Ω. c1 ~−45 / −25 dB at 1 / 10 kHz into 10K (−32 dB into 47K). c2 −145 dB. c3 −117.5 dB. Phones −86 / −60 dB into 32 Ω | — | N | (N20) | N | N | N | N | — | — | (N20) |
| N13 | Phantom 48 V / 6K81 on a muted and on an unpowered output; power up with phantom on (ssr; impact2 N13) | Leg current, clamp split, +VA back-feed, DRV supply current (latch-up) | N: aux 5/6 and groups unpowered-exposed today | N | N | N: back-feeds +VA 1.1-16.5 V | N | N: 7 mA in B | — | N: 6.7-6.9 mA into the Sense pin | N: same | N: 2c domain pre-bias |
| N14 | ESD on a muted output: IEC 61000-4-2, 2 then 8 kV contact (ssr) | A, B and the DRV135 Sense pins survive | — | — | — | N | N | N | — | — | — | — |
| N15 | Land patterns / samples on 1:1 prints (ssr, opt4hw, phones3) | AQW212S SOP8 (0.8 × 1.2 on 6.0, P2.54). One SOP4 land for TLP4176A / AQY412S. TLP3555A TP1: 4.0 mm tall, no Toshiba land pattern, KiCad SMDIP-4_W9.53mm as stand-in. AQV252G3S SOP6 / AQY212G3HS SO-4 | — | — | — | N | N | N | N | — | — | N (phones) |
| N16 | Phones D shunt and DC detector (phones2; phones3 + checker) | Pull FLT_N low at 13.6 / 17 / 19.7 V: PH_LED ≤ 0.1 V, both switches open; with Q1 off, LED pair ≤ 0.3 V reverse. Trip level by DC into PHO: +1.94 / −2.11 V nominal, 1.6-2.6 V corners. Trip time with a forced stuck output: 0.10-0.19 s. No false trip on the loudest 10-40 Hz at full PHONES into 16 / 32 / 300 Ω. C_g / C_r at bias | — | — | — | — | — | — | N | — | — | N |
| N17 | Phones D ±VP window (phones2; phones3 + checker) | Open R3, then R4, silent and playing. The switch opens (~0.37 s / ~0.1 s) before the jack moves, and stays open until the detector takes over (S_P clamp). At +VBUS 13.7 V with full bass into 16 Ω: no chatter (trip ±9.3 V nominal) | — | — | — | — | — | — | N | — | — | N |
| N18 | R3 / R4 (2R2 2512) after repeated crowbars, ~7 A / 0.13 J each (phones2) | Resistance drift. An open one is caught only by ph-D's window | N | N | N | N | N | N | N | — | N | N |
| N19 | Input-mute production checks, every console (opt1im + checker) | Release ≥ 20 ms after RLY_DRV goes low (23.8 / 27.1 ms). RAIL_OK low 0.5 / 2 / 4 ms with 50 Hz +20 dBu: MGATE above −1 V for ≥ 20 ms after RAIL_OK returns; only the tail at the XLR. +VBUS 13.8 V for 50 ms: MGATE still. Catches Cd open / derated, Qe / Reng / Rbias open, Dz / Dd / Rd short, Qr / Dr / Rr open, Rbe short | — | — | N | — | — | — | — | — | — | N |
| N20 | Input-mute performance (inmute, opt1im, upstream) | Depth at the six outputs with the bought J112 lot, fader top, hot: ladder B ≥ 46 dB alone, ~−102 dB with the NC. VGS(off) / IDSS spread. Level −0.17 dB, noise +0.5 dB. C/R THD+N at +20 dBu 20 kHz and CCIF. Gate-charge term at τ 0.2 / 1 / 3 ms. Forced mute at +20 dBu: DRV135 supply at idle (~5.2 mA per rail) | — | — | N | — | — | — | — | — | — | N |
| N21 | Un-mute with programme (round 1; inmute; opt1im + checker; opt4dyn + checker) | Power-up with programme, and a re-arm. Main, C/R, mono, phones; 50 Hz and 1 kHz at +10 / +20 dBu, ≥ 6 phases. Balanced 10K / 600 Ω and TS. XLR-referred and through a 2-10 Hz band; listen | N: reference (0.30 V XLR, 50 Hz +20 dBu) | N: 0.5-7 V (ti), 22 V clamped | N: ~1 V XLR, ≈ output switch in the band | N | N | N | N: 6 mV | — | — | N |
| N22 | Option 1 driver stress (round 1 shunt; impact2 N1) | DRV135 case temperature with programme into the shunted Sense nodes. Q1 base held off; +4 / +10 / +20 dBu, 1 kHz and pink; 10 s / 60 s | — | N: mandatory | N: stuck-NC failure only (est. Tj 140-210 C) | — | N: relay that fails to pull in | — | — | — | — | — |
| N23 | NC make onto live programme, several hundred makes at +20 dBu (round 1 shunt) | Contact resistance before / after. No arc expected at ≤ 14 V / ≤ 0.11 A | — | N | — (dry make) | — | — (dry) | — | — | — | — | — |
| N24 | LRS-150-24 pair and console load (round 1 track / facts; impact2 N4; rails; upstream3) | Start skew over 20+ starts (cold, warm, quick off-on), each unit first. Hold-up order and fall rates at full load. Console current vs rail voltage at ±1-6 V | N | N | N | N | N | N | N | N | N | N |
| N25 | A real DRV135 below ±4.5 V, on a switched-rail rig or the jig stub's DRV (impact2 N5; rails) | Symmetric ramps at 50-150 V/s. One rail at ±0.5 V while the other rises. A domain left at ±0.5 V, then re-ramped. Into 10K / 600 Ω / TS. This sets every crowbar leak (beh0 and bds0 differ ×2) | N | N | N | N | N | N | — | N | N | N |
| N26 | Upstream terms (upstream; upstream3) | Power up and down with the output switches bypassed: SUM_L, POST_L, main L, mono, C/R, phones. OPA1612 IB population: FPIN DC on every strip, plus the U5A / U23A / U26A + inputs. A 0.3 s interruption | N | N | N | N | N | N | N | N: unhidden | N: unhidden | N |
| N27 | One rail absent at an OPA1612 (upstream3 + checker) | Follower and ×3.14 stage on +17 V with −V open (and the reverse), + input to 0 V via 100K. Measure output and + input DC: TI macro +2.45 / +7.8 V with the + input at +1.98 V; no-phase-reversal reading ~1 V. Absent-rail level with one LRS running (model ±0.45 V) | N | N | N | N | N | N | N | — | N | N |
| N28 | As-built PSU start-up into the full console at the corners (round 1 track; rails) | Cold LM1084s, fast SMPS rise: stall or not. Pre-existing; 2c does not change it | N | N | N | N | N | N | N | C: part of N30 | N | N |
| N29 | Wing PTC opened on one rail with programme (impact2 N16; rails) | Group outputs: model 1.48-1.62 V diff / 2.91-3.25 V CM. Master outputs: not simulated (the master's deck has a 100K source at its input, no mix path from the wing); the strips' and groups' steps may reach main / C/R / phones through the mix buses (review, 16). No option mutes it | N | N | N | N | N | N | N | N | N | N |
| N30 | 2b prototype (round 1 track; impact2 N6; rails) | Inrush, SOA, Tj. LM1084 start into 9.1 mF. V+ + V− during the ramp (≤ 50 mV). Balancer. Brown-outs of 50 / 100 / 300 ms and the restart (latch reset). Crowbar with cross-trigger. Conductor open at the console end | — | — | — | — | — | — | — | N | — | — |
| N31 | 2c prototype (impact2 N9-N11; rails; upstream) | Ramp symmetry; gate oscillation (Miller ≥ 10 nF); turn-off ≤ 100 µs; decay with the balancer; MOSFET and balancer temperature. Restart after 50 / 100 / 300 ms gaps and from a ±0.5 V leftover. U20 pre-bias with and without clamps. MIX current into U1B with programme while the master is held off. 0.6 s brown-out at 13.3-13.8 V | — | — | — | — | — | — | — | — | — | N |

**Jig stub limits** (test_jig_spec v0.11 §2; tools/gen_jig.py l.79 `drv134(b, 'MIX_L', 'BAL_P', 'BAL_N', rx=False)`). The stub's DRV135 runs from MIX L straight to its XLR, with:
- no 22R in the Sense loop (CS4c);
- no BAV199 link clamps (CS4b);
- couplers not pair-sorted (CS11b);
- no relay, no RAIL_OK, no timer, no Q1;
- bench-supply power entry (MF-RX160/72 PTC + SS54, local VA / VL branches) instead of the master's R1 / R2 1R + 470 µF.

So it is the 'none' map. Usable early (stage B) for:
- N25: a real DRV135 below ±4.5 V, one rail late or removed, on a dual bench supply;
- a crude option-1 emulation: a temporary short from each leg to ground (harsher than the master: no 22R).

Not usable for anything that needs the mute control: dips, re-drive, timer, switch drive, the input ladder (no fader / C29 path) or the phones composite. test_jig_spec §6 ("power-on mute tested on the real master later") stays true in every option.

## 13. What only the bench can tell
- **A real DRV135 below ±4.5 V.** Every crowbar, power-down and fault magnitude for as built, option 1 and "neither"
  comes from models that differ about 2× (beh0 against bds0) and none of which is backed below the datasheet minimum.
  Option 4 with the control fix is ~0 in both, so the ranking holds; the magnitudes do not.
- **The LRS-150-24 start skew and fall rates.** They set the timer value (8): 2.8 s is enough below ~10-30 ms of skew,
  ~7 s at 300 ms.
- **The G6K's coil inductance and transfer time with its 1N4148.** As built, option 1 and c2 leak 0 to 1.4 V on a +V
  crowbar depending on it; the 3 H behind spec §8's 8.5 ms contradicts the datasheet's operate time.
- **The LM393B's sink at RAIL_OK during a −V collapse.** At the 6 mA minimum the as-built fast release does not work
  (15); with QG it does not matter.
- **PhotoMOS timing at temperature and at the real LED current, and their minima.** No minimum A turn-on or B close time
  is published; c3's muting order has ~0-0.05 ms of margin at 85 °C; the AQW212S's operate current at 85 °C is only
  estimated. THD through A and B's non-linear capacitance on the line.
- **How often RAIL_OK dips or glitches in use** (the 2 m supply cable, the LRS transients, ESD). Each one is a gap in
  the programme: 18-35 ms with c2 / c3, the dip itself with c1, 1.2-2.7 s (or ~7 s) with fix (ii).
- **The phones detector with real programme:** the loudest 10-40 Hz material at full PHONES into 16, 32 and 300 Ω.
- **The OPA1612 bias-current sign across the strips** (FPIN on every strip): it decides whether 24 strips add.
- **The as-built PSU's start-up stall** (15): Soundcraft documented the same failure of fold-back regulators into a
  console (9.5).
- **Audibility** of the un-mute residue (2-10 Hz band) and of the input release with real monitors.

## 14. What each option changes in the records

Under the project's rule one dated entry goes into `docs/decisions.md`, and elsewhere only what the change makes
untrue. The texts that are untrue today:

| Record | Today | Every relay-free option | Option 4 adds | Option 1 + input mute adds |
|---|---|---|---|---|
| `docs/decisions_summary.md` | "relay mute on the mains" (architecture, l.16); "mute relay after" (balanced outputs, l.32); master parts S1, "six G6K-2F-Y mute relays (COM = connector, NO = driver, NC = ground)" (l.33); RV9b "so a closed relay releases with −V lost" (l.35) | each line restated | PhotoMOS type and the muted-line variant | the shunt-only map and the J112 ladder |
| `master_section_spec.md` | §8 (mute), §20 (C/Room), §21 (phones), §27 (the coils' 55 mA), §28 (power-on sequencing), the bench list; new revision v0.15 in the Changes block | §8, §20, §21, §28 rewritten | §27 with the LED strings; §8 with the −V crowbar fix | §7 / §20 / §21 with the ladders and trims; §9-style depth figures |
| `console_architecture.md` | "Power-on/off mute relay ... a released relay grounds the line" (l.240), the comparison table (l.333) | restated | | |
| `routing_guide.md` | the relay area (l.216), RLY_DRV (l.229) | the main-output and RLY_DRV notes | the strings' nets | the ladder nets |
| Generators and tools | `master_lib.relay()`, `gen_master.py`, `place_master.py`, `netrules.py`, `sim_console.py`, `sim/mute.cir` | new parts created last, `moves_only` placement, a placement diff listing only them | `relay()` with a DNP flag; a PhotoMOS element in `sim_console.py`; new symbols, footprints and MPN keys | the ladder in `sim_console.py` (its ±0.2 dB level windows) |
| Bench | `test_jig_spec.md` (the master's mute is "tested on the real master later"), CLAUDE.md's bench list ("relay release ... with the real PSU", RV9b) | section 12 | | |
| BOM and orders | `bom/order_*.csv` (8 × G6K-2F-Y: 6 + 2 spares) | regenerated | | |

The phones (option D) change §21 and add the detector, the window and the string; K6, R137 and D22 become DNP. A PSU
option (9) changes `psu_spec.md`, the PSU case drawings and decision "PSU option B" (2026-10-22) instead.

## 15. Found in passing
- The LM1084's fold-back current limit is in neither `sim/psu.cir` (flat 6 A) nor `psu_spec.md` (flat 5 A). With it,
  the as-built PSU may stall at start-up if an LRS rises in less than ~22.5-30 ms or a regulator's limit is low
  (behavioural PSU, a guessed console I(V) below ±6 V, an 8 A constant-current SMPS model): low confidence, but it
  affects every option. A separate study.
- `psu_spec.md` gives ~11.5 mF of console capacitance per rail; the netlists give 9.13 mF.
- **The as-built control turns Q1 back on after a −V crowbar** (2.4, finding 2): the relays release 10.9-14.9 ms after
  the crowbar, not within spec §8's 8.5 ms, and K6 probably lets the phones' −V crowbar step through. Any option that
  keeps Q1 needs the fix, and so does as built if it stays.
- Spec §8, against `om_ctrl.py`: the RV9b paragraph's "3.3 mA" base current is 1.54 mA (its "forced beta 34" is
  right); the +V threshold is 13.53 V; "faults longer than about 8 ms re-arm the full delay" is only rough (lows of
  0.2-7 ms re-arm partly), and 60 s after un-mute a 0.5-4.9 ms low drops the relays without any 2.8 s mute (harmless as
  built: the series contacts only interrupt the programme).
- `psu_spec.md` §1 requires "both rails rise together"; two independent LRS-150-24 (set-up time up to 500 ms each) do
  not guarantee it, and the 2.8 s relay mute is what hides the difference today.
- **The group outputs (aux 1-4, sub 1-4) and the master's aux 5 / 6 are never muted:** every skewed power-up, mains-off
  and supply fault steps them by 0.4-1.9 V diff / 1.1-4.3 V CM (9.6). A wing PTC trip, accepted in spec §27, steps the
  eight group outputs by ~1.5 V diff / ~3 V CM when it trips and again when it recovers. No output option changes this;
  only the PSU options of 9 do, for PSU-side events.
- **The as-built fast release depends on the LM393B's sink current.** With U10 at its 6 mA minimum, RAIL_OK only
  reaches −1.9 to −4.9 V during a −V collapse, D10 / R60 cannot hold Q1's base, and the relays release only when
  MUTE_GO falls (~10 ms; the NCs at 11.5-15.8 ms). Spec §8 claims its 8.5 ms "with the comparator at its minimum sink".
- **The 2.8 s delay assumes the rails start together.** With one LRS 100-300 ms late (each has up to 500 ms of set-up
  time), the series relays close onto 7-35 mV at main L / mono; ~7 s gives < 1 mV (8).
- **The G6K-2F-Y's lead time is 43 weeks** (Digi-Key 2026-11-13; 22,070 in stock), not the spec's 26.
- Deck defects found and fixed during the study: `om_track.py`'s group load (61 mA per group; `group.net` gives 106 mA,
  totals unchanged); the 2b power-down latch in `om_track.py` / `om_entry.py` never resets (a dark console read as a
  clean result); `tipatch.py`'s macro still draws ~4.8 mA at 0 V of supply, so no tip figure for an isolated, unpowered
  DRV135 is valid; two decks accepted aborted ngspice runs (zero-padded vectors) until round 3.

## 16. Review

**Who and how.** Codex with GPT-6.1 Sol at maximum reasoning effort, alone (Ruslan, 2026-11-12: "run gpt 6.1 sol only
on max effort"), 2026-11-13, 34 minutes. It worked on a copy of the relevant files: the specs, the decisions, the
master's netlist and generator, `sim/`, and this proposal without sections 16-17. It also had 24 datasheets and the
three Soundcraft PSU manuals as text. The brief gave the options and Ruslan's three answers, not my preference. Sol
read the decks and datasheets and ran ngspice 46 on the decks through a 112-line audit script of its own (behavioural
models only: TI's models were not in the copy). Its answer, in Russian, stays outside the repository:
`~/.claude/polls/20261113-120941-output-mute/codex/answer.md`.

**Independence.** The copy held no recommendation, and the hand-over note had been kept to facts. But Codex can read
the whole disk, including this session's transcripts, which name my leaning towards option 4. That it did not read
them cannot be shown.

**Its choice:**

| Outputs | Sol | Its reason; what would change it |
|---|---|---|
| Main L / R, mono | 4-c2 with QG | the deep mute and a line held at ground when off; the NC is open before the driver is connected; avoids option 1's heating and coupler charge. c3 only once both switching directions and its LED-string failures are solved |
| C/R L / R | 4-c2 | silence into live monitors matters most; c1's leakage through Coff may be audible at high monitor gain. c1 only after a measurement with the actual monitors, the console switched off included |
| Phones | D (the TLP3555A after the feedback tap), the DC detector and the ±VP window | QG, the S_P clamp and a latched DC detector are required; that 0.5-1.4 J before the switch opens is safe for the headphones is not shown |
| Aux 1-6, sub 1-4 | a local series PhotoMOS mute: c1 with ~10K bleeds on the connector side to start with, c2 where an output drives amplifiers directly | the same power disturbances reach them; the enable must see the module's own supply after its local protection. Not simulated by Sol |
| PSU (2a / 2b / 2c / linear) | not as the means to this end | touches more, leaves the local faults, does not replace the phones' switch; the LM1084 start-up stall needs its own decision anyway |
| Timer | R55 4M7 with C57 as is, provisional | 7.35 s on om_ctrl's control; the final value from the full console's tails, tolerances and dip recovery |

**Its findings, checked.** Its audit runs were repeated from its script in its copy and gave the same figures; "code"
means read in the deck.
1. **The SPICE PhotoMOS and the state tracker use different thresholds** (confirmed, code and run).
   `om_ctrl.photomos()` keeps the typical operate / turn-off currents at every corner. `pm_track()` and
   `om_opt4hw.pm_state()` use 3 mA / the minimum turn-off current at "max". At 1.5 mA, AQW212S "max": the SPICE element
   closes, the tracker stays open. Neither moves the thresholds with temperature (the AQW212S's typical operate current
   is ~3.2 mA at 85 °C). Where Q1 / QG cut the string within ~0.02 ms, the thresholds shift the switching by
   microseconds. They matter where the LED current decays slowly (dips, sags, the re-drive): the jack-level rows of
   opt4dyn at "max" had typical thresholds. So the hot, dip and overlap tables are not worst cases.
2. **Part data** (confirmed, code; Sol's datasheet readings not re-read here):
   - the TLP4176A's off-time temperature factor is 1.0 in the model (0.30 ms at 85 °C); 4.5 already used the
     datasheet curve's ~0.165 ms;
   - opt4hw's phones rows track an AQV252G3S, not section 5's TLP3555A (section 5's own figures are phones3's, on the
     TLP3555A, whose maximum off time is 1 ms against the 6.5 ms before the phones move);
   - `om_ctrl.PM` keeps the AQV252G3S at 210 pF (phones2 / 3: 510 pF; no figure quoted here uses the 210);
   - the AQY212G3HS row is a placeholder, as its comment says (the catalogue gives 0.08 / 0.15 Ω, 2.2 / 7.5 ms);
   - the poll's "AQY412S" PDF was Panasonic's GU SOP4 1 Form A catalogue, so the AQY412S figures stay second-hand
     (ASCTB140E via om_ssr).
3. **An open R3 takes S_P to −2.4 V** from 0.87 s (confirmed, run). Already in N17 and 10.1 B as "needs a clamp"; the
   clamp is part of D (17).
4. **N29's "master outputs should not move" did not follow from the deck** (confirmed, code). `om_rails.py`'s master
   has a 100K source at its input, no mix path from the strips and groups. Corrected in N29.
5. **The "real-bus crowbar" is not a pass-element short** (confirmed, code). In `om_track.py` the regulators keep
   regulating and the crowbar is forced. `sim/psu.cir` has the short: the SCR fires 17 µs after it, and the PSU output
   peaks at 20.7 V, the console's at 19.7 V. RAIL_OK detects undervoltage only (spec §8: +13.6 V, −14.3 V). The 1.66-3.45 ms before
   the Sense node moves holds for the modelled collapse, not for every PSU fault.
6. **The PSU return is an ideal node in every deck** (confirmed, code): no common return impedance, no
   console-to-receiver ground offset, no open return conductor.
7. **Two FMEA errors in 4.7** (confirmed, run). One shorted B grounds one leg, which the DRV135 takes as a TS load:
   0.19 / 0.21 / 0.83 W at +4 / +10 / +20 dBu. Only both legs shorted give 1.11 / 1.91 / 2.48 W. And "Q1 or QG shorted:
   no mute" was wrong: QG shorted leaves the as-built control, Q1 shorted leaves QG muting on RAIL_OK. Corrected in 4.7.
8. **The old reference decks** (confirmed, code). `sim/mute.cir`'s "closes / opens" are coil-current crossings, not
   contacts. `sim/review/relays/drv134_pwr.cir` has 12 / 10 µF couplers, the old post-amp feed and the old phones DC
   gain. This proposal's figures come from the om_* decks; `sim/mute.cir` served only to cross-check om_ctrl's control
   (2.4).
9. **The flat 6 A limit and 2b's latch**: already in 15.
10. **c2 without QG** (confirmed, run). With opt4hw's c2 drive, A stays open after the −V crowbar and the NC closes at
    11.2 ms (2.3 ms with QG). The phones string still re-closes from 1.6 to 9.0 ms without QG. 4.3's "every option-4
    map re-closes" held for opt4dyn's drives; qualified there. QG stays required.
11. **The timer** (confirmed, run): R55 2.2M 2.75 s, 4M3 6.46 s, 4M7 7.35 s, 5M6 9.68 s. 11's "4M7-5M6 gives ~6-7 s"
    corrected.

Sol does not take these as physical guarantees, and neither do I: the patched TI macro below ±4.5 V; the Foster-network
heating; the THD from an assumed gate overdrive; the ESD runs (no breakdown, some unconverged); the idealised 0.00 mV
and −145 dB.

**Risks it adds** (none simulated; each goes to the end-to-end run of 17 or to the bench):
- **c2:** an open coil, a stuck armature or an unfitted relay leaves both NCs on a driven line (now in 4.7). The NC
  carries no wetting current, so its initial 0.1 Ω is not guaranteed after years; a filmed NC only weakens the mute, a
  welded one holds the armature.
- **PhotoMOS:** a shorted one leaves c2's NC still holding the line while muted, but a shorted TLP3555A leaves its phones
  side without D's protection (as a welded K6 NO today). An open one or a dark LED loses a leg. One series LED current
  does not give equal switching times.
- **Phantom:** with the console on and A closed, the BAV199s steer it into the rails (as built). With c1 and the console
  off, it bypasses the open A through the BAV199s.
- **Phones:** a TS plug on the phones grounds the feedback point. The amplifier may then sit in current limit with ~0 V
  at PHO, which the DC detector does not see.
- **Faults on ±VA / ±VP / ±VL after their branch points:** RAIL_OK on VBUS does not see them; D's window covers ±VP
  only.
- **The DC detector without a latch:** an LME49600 cycling in thermal shutdown, or an intermittent fault, can reconnect
  repeatedly (the critic's point too).
- **Ground and EMC:** the coil, LED and phantom currents flow in the real return impedance; LED-to-audio coupling
  through the isolation capacitance is not modelled.
- **Ageing:** LED output, threshold spread and the NP capacitors' ESR and leakage drift independently.
- **Load:** mutes on aux / sub would add to the PSU and PTC budget.
- **LME49600 heat:** TI's 20 °C/W is on 16 in² of 1 oz copper, not this board.

**Where I differ** (the reason is the part to disagree with):
- **Aux / sub mutes** are a real gap (15: they step by 0.4-1.9 V diff), but outside this change. As built does not mute
  them. A mute on the group boards needs its own control on each wing's supply after the PTC, new parts on placed
  boards and a PSU / PTC budget check. A separate proposal if Ruslan wants one.
- **The wing state in the common mute:** first measure what a wing fault does at main, C/R and phones (N29); as built
  has the same exposure.
- Otherwise I agree with the choice and with every correction above.

**Usage** (`poll.py usage`):

| model | input | cached input | output | reasoning | cost |
|---|---:|---:|---:|---:|---|
| Codex (GPT-6.1 Sol, max) | 332,703 | 10,170,368 | 59,935 | 41,035 | ChatGPT plan (7-day window at 36 % in total) |

## 17. Recommendation

1. **Main L / R, mono, C/R L / R (K1-K5): option 4-c2.**
   - **The circuit:** an AQW212S in each relay's series place, with the drive of 4.7 (A strings on Q2, the bbm RC
     emptied by Q_r). K1-K5 stay fitted, as shunts only: COM on the line, NC to GNDA, the NO-to-Sense link removed.
   - **Why:**
     - no moving contact in series, Ruslan's requirement;
     - the line stays held at ground whenever the console is off or muted. Phantom, ESD, TS receivers and live
       monitors with the console off are as built. c1 leaves the line floating and mutes only −45 dB at 1 kHz;
     - with the console silent, every power event is as built or better: crowbar 1.0 mV diff with the control fix
       (as built 0.85-1.83 V), mains-off ≤ 0.01 mV, power-up 0.000 mV while muted;
     - the NC closes mechanically late, ≥ 1.37 ms after A opens, so it cannot short a playing driver at mute. c3's
       TLP4176A can, at 85 °C (margin ~0-0.05 ms, no minimum close time published);
     - its one new failure, an open coil grounding both legs under a closed A, is the stress a shorted cable gives
       any output today. c3's separate B strings add a failure of that kind on every open string part.
   - **Against it:**
     - $82 of switching parts per console (c1 $46, c3 $65 / $100) and 18 parts on the master;
     - the relays stay (43 weeks, 22k in stock);
     - Q1 carries 38-69 mA, so its base drive must be re-sized;
     - a dip gaps the programme for 18-35 ms (the bbm) instead of the coil drop-out;
     - the un-mute with programme stays the DRV135's own step (333 against 298 mV worst phase at 50 Hz +20 dBu after
       a 0.1 s gap).
2. **Phones: option D** with the TLP3555A (K6, R137 and D22 not fitted), the DC detector and the ±VP window of
   section 5.
   - **Additions:** the S_P clamp, and a latch on the DC detector released by MUTE_GO (Sol: reconnect only after a
     defined reset). No D_ro / BAS16 once QG is in.
   - **Why:** it is the only option that opens before the phones move in every event run, and it also covers a stuck
     amplifier and an open feed resistor, which K6 never did.
   - **Open:** whether 0.5-1.4 J before it opens is safe for the headphones is a bench question.
3. **The control: QG** (a BSS138 in Q1's emitter, its gate on RAIL_OK through 1M / 470K). Q1's base drive is re-sized
   for c2's coils and LEDs at minimum hFE and 0 °C.
   - **Why:** it removes the −V crowbar re-drive and the LM393B minimum-sink corner without re-arming the timer on
     glitches. Fix (ii) would mute every output for ~7 s on each RAIL_OK glitch. QG repairs as built too.
4. **The timer: R55 2.2M → 4M7 (7.35 s on om_ctrl's control), provisional.**
   - **Why:** with one LRS 100-300 ms late, 2.8 s leaves 6.8-9.3 mV at main L and 13.6-18.7 mV at mono (up to 17 /
     35 mV); ~7 s gives < 1 mV (8).
   - **Final value:** after the bench measures the two LRS-150-24s' skew (N6). It can be signed off separately.
5. **Not in this change:**
   - a PSU redesign: 2a is rejected; 2b, 2c and the linear PSU do not replace the phones' switch and leave
     console-side faults. The LM1084 start-up stall of 15 stays its own study;
   - the aux / sub mutes (16);
   - the wing state in the common mute (N29 first).

**Before anything is applied** (after the sign-off, and after the other session's SR4-SR7 schematic edits are
committed):
- **Fix the decks:**
  - corner thresholds in `photomos()`: one table for the SPICE element and the tracker, moving with temperature;
  - the TLP4176A's temperature curve, the AQV252G3S's 510 pF and the AQY212G3HS's data;
  - the TLP3555A in opt4hw's phones string.
- **One end-to-end run of the chosen design** at jack level, for main L / R, mono, C/R and phones: c2 + D + QG + the
  latch + the new timer. It adds:
  - relay bounce, Q1 at minimum hFE and an open coil;
  - the pass-element short through the real crowbar (`sim/psu.cir`) and a common return impedance;
  - the hot, dip and overlap tables at the strict corners.
- **Then** the generator, placement and records work of 11 and 14, with its check runs.

**What would change it:**
- a requirement for no relays at all: c3, with each output's B LEDs in series with its A string and a resistor in each
  B (needs design and runs);
- the bench showing that c1's floating line is silent with the actual monitors, the console off included: c1, which
  saves $36 per console and 7 parts.

## Sign-off
Signed off by Ruslan on 2026-11-13 ("Да, подписываю", to "c2 + D + QG + таймер 4M7"): option 4-c2 for K1-K5,
option D for the phones, the control fix QG, R55 4M7 (provisional; final after the bench measures the LRS skew).
Applied 2026-12-31 as master v0.15, after the end-to-end run of 17 (`om_e2e.py`, `om_e2e.out`) confirmed it. Changed on the way: coil resistors
560R → 390R, QG's lower gate resistor 470K → 1M, the phones string 1K69 → 1K5; the reasons are in `docs/decisions.md`.

**Changed 2026-12-31, master v0.16 (Ruslan):** option 4-c2 is withdrawn: main, mono and C/R have no PhotoMOS and no relay, so nothing extra is in the
signal path. Option D and QG stay for the phones, R55 is 2M2 again. The reason, the accepted risk and the checks are in `docs/decisions.md`; the phones
control on its own is `sim/review/output_mute/om_phones_only.py`.
