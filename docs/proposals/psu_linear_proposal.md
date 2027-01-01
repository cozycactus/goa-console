# Linear PSU: proposal (2026-12-31)

**Signed off 2027-01-01 with LP2 = H; applied in `psu_spec.md` v0.3.** The text below is the proposal he decided on. Ruslan, 2026-12-31: "a linear PSU is
better", after asking why the console has two independent supplies.

Deck: `sim/review/psu_linear/psu_linear.py`, output `psu_linear.out`. It drives the console load and the unmuted DRV135 outputs of
the output-mute study (`om_rails.py`, `om_linpsu.py`). Labels: **sim** (model estimate), **ds** (data sheet), **est.** (estimate).

## 1. Short answer

1. **The linear supply can be built, and better than option A of `psu_spec.md`:** 2 × 18 V toroid of 400 VA, MOSFET regulators with
   about 0.5 V of dropout, one common reference for both rails. Regulator heat is 33 W typical at 230 V, close to today's 28 W; option A
   was 51 W (both sim).
2. **The transformer is not what removes the switch-on / switch-off step. The regulator is.** The same regulators fed from the two
   LRS-150-24 give the same result, even with one unit 300 ms late (section 4). What is wrong today is that each LM1084 starts and stops
   on its own.
3. **Noise is no argument either way.** Today's design and this one should both be well below the 1 mV pk-pk requirement.
4. **Recommendation: replace the regulator board, and keep the two LRS-150-24 as its raw supply (option H).** The linear version
   (option L) is sound, but costs about 150-200 € more, weighs 3-3.5 kg more, adds a 50 Hz field and makes the mains side ours to build
   and test. If a supply with no switching parts is wanted for its own sake, L has no hidden electrical penalty.
5. **No console board changes in either case.** The strip can be routed now. The headphone mute stays.

## 2. Load

| | +V | −V | Source |
|---|---|---|---|
| Typical, as in master v0.15 | 3.35 A | 2.79 A | master spec §27 |
| Typical once the main / mono / C/R mute is taken out | ≈ 3.26 A | 2.79 A | v0.15's 97 mA of coils and strings less ≤ 9.4 mA for the phones |
| Worst corner (every op-amp at maximum, every LED lit) | ≈ 4.58 A (≈ 4.49 A) | below 4 A | same |
| Rating per rail | 4 A | 4 A | `psu_spec.md` §1 |

- LEDs and relays are included. **There is no phantom supply:** the console is line level only and has no 48 V rail.
- The deck uses 3.3 / 2.8 A, 4 / 4 A and 4.5 / 2.8 A.

## 3. The linear design (option L)

```
230 V ─ inlet, 2-pole switch, fuse T3.15 A ─ 47R (bypassed by a relay after 0.3 s) ─ toroid 400 VA, 2 x 18 V, screen to earth
  winding 1 ─ bridge ─ 2 x 10 000 uF ─ fuse T10 A ─ N-MOSFET ─ 10 mohm ─ +V            winding 2 the same: its output is 0 V,
                                                    │ crowbar 19.1 V                    its return is -V
  common reference (soft start 85 V/s, soft stop 250 V/s) ─ +V error amplifier
  (+V) + (-V) = 0 ─ -V error amplifier: -V follows +V
  supervisor: both raw supplies up 0.4 s → start; either raw supply < 17.9 V → ramp both rails down together, restart by itself
  either crowbar fires, or the rails differ by > 2.5 V → both crowbars fire, both MOSFETs off
```

**Why these choices**
- **18 V, not 20 V.** A MOSFET follower with its gate supply taken from a doubler needs about 0.5 V, where option A's bipolar stage needs 3 V. The lower
  winding saves 16 W typical (33 against 49 W, sim, same regulator).
- **400 VA, not 300 VA.** At −10 % mains and the 4.5 A corner the 300 VA raw supply dips to 17.9 V and the supervisor cycles the
  console off and on (sim). With 400 VA the valley is 18.6 V. The primary draws 244 VA typical, 307 VA at 4 / 4 A, 343 VA at 4 / 4 A and
  +10 %.
- **Constant current limit (6.5 A), not the LM1084.** The LM1084 folds back and cannot restart the console from a linear raw supply
  (`output_mute_proposal.md` 9.5).
- **MOSFET: IXYS IXTH80N075L2** (TO-247), specified for linear use: 214 W at 75 V, 5 s, 75 °C case; 0.35 °C/W; 24 mΩ (ds). A dead short costs
  124 W until the crowbars latch, 164 W without them (sim).
- **The DC fuse sits after the reservoir**, so a shorted MOSFET plus the crowbar disconnects 20 mF as well as the winding. Its I²t against
  the 2N6505's surge rating is to be checked in the schematic step.

**Heat (sim, 400 VA / 18 V)**

| Mains | 3.3 / 2.8 A | 4 / 4 A | 4.5 / 2.8 A |
|---|---|---|---|
| −10 % | 18 W | 20 W | 19 W |
| 230 V | **33 W** | 40 W | 37 W |
| +10 % | 49 W | **61 W** | 56 W |

- Fischer SK 47 100 SA (200 × 40 × 100, 0.7 °C/W by the distributor): 23 °C over the room typical, 43 °C in the hottest cell. Junction below
  110 °C there in a 35 °C room (0.35 + about 0.5 °C/W for case and pad). No fan.
- The bridges add about 12 W and the toroid about 12 W inside the case (est.): roughly 57 W in all against about 42 W for option H.

**Ripple:** 0.06-0.18 mV pk-pk at the mains rate (sim). The op-amps are ideal single-pole models and wiring is not in the model: charging pulses of
tens of amperes in a shared 0 V wire can do far worse than this figure, so the reservoir's return and the output's 0 V must be separate.

**Load step:** 1 A gives −38 / −46 mV and settles without sustained ringing (sim). Phase margin with real op-amps is still to be run.

## 4. Start, stop and faults, with no output mute

Peak at the master's main L, differential / common mode; the range covers four DRV135 models. "Today" is from `output_mute_proposal.md` 9.5-9.6.

| Event | Today: 2 × LRS + LM1084 | H: 2 × LRS + new regulators | L: linear + new regulators |
|---|---|---|---|
| Switch-on | 0.38-1.0 / 1.3-4.5 V, one unit 10-300 ms late | 5 / 50-90 mV, one unit 300 ms late | 5 / 50-80 mV |
| Switch-off | 0.09-1.63 / 0.003-2.67 V | 6-20 / 14-35 mV | 7-12 / 14-22 mV; CM up to 84 mV at 4.5 A |
| One raw supply lost | 0.80-1.85 / 1.94-3.51 V | not run separately; as switch-off (same supervisor) | 7-12 / 13-22 mV |
| Crowbar | 0.76-1.88 / 1.73-3.36 V | as L (same circuit) | 8-19 / 16-34 mV |
| +V shorted at the PSU | - | as L | 0.18-0.28 / 0.27-0.43 V |
| Mains gap | 1.4-1.5 / 2.2-4.3 V (0.1-0.3 s) | not run | 20 ms: rides through; 100-300 ms: 7-12 / 29-98 mV and an automatic restart |
| A supply wire opens at the console | 1.5-1.6 / 2.9-3.2 V | no PSU can help | 1.6-1.95 / 3.2-3.7 V |

- **The soft stop is what makes it robust.** With tracking alone and reservoirs 20 % apart, switch-off still gives 0.23-0.31 V.
- **An offset of ±20 mV in the tracking amplifier** raises the switch-on step to 5-11 mV differential, 0.13-0.30 V common mode. Use a precision op-amp there.
- **What remains in every option:** the op-amps ahead of the drivers settle as the rails rise: −55 mV at main L typical, −265 mV at maximum bias current,
  mono about twice (`output_mute_proposal.md` 8). "Monitors on last, off first" stays good practice.
- **The group outputs** get 7-12 mV differential and 0.13-0.27 V common mode at switch-on, against volts today.
- The common-mode figures at switch-on arise below ±2.8 V, where no DRV135 model is backed by data. A bench item.

## 5. Mains side and safety (option L)

- **Class I:** the case, the transformer's screen, the heatsink and pin 1 of the NC7 go to one earth stud. 0 V stays isolated in the PSU and meets earth only
  at the console's star, as now.
- **Transformer:** a safety isolating type to EN 61558-2-6 with 4 kV primary-to-secondary test (Block RKD: ds). Ask the maker for a built-in thermal fuse: these
  toroids are not short-circuit proof.
- **Fuse:** T3.15 A at 230 V as a start (1.36 A RMS at 4 / 4 A and +10 %, sim); confirm against the maker's figure.
- **Inrush:** 26 A peak at 230 V without the 47 Ω resistor, 5-6 A with it (sim). Core saturation is not modelled and adds much more, so the soft start
  is not optional. The resistor must survive a relay that never closes: a fusible or thermally protected part.
- **Mounting bolt:** it must not touch the case at both ends, or it forms a shorted turn.
- **Before the first mains connection:** earth continuity to every metal part, insulation at 500 V DC from primary to secondary and earth, then a series
  lamp or a variac. The build needs someone competent with mains wiring.
- Option H also has mains wiring (inlet to two LRS units), but the isolation barrier is inside a certified module. In L it is the transformer plus our wiring.

## 6. Where the supply stands

- **Stay with an external box.** A dipole field falls with the cube of distance. The ground study's bound for the ribbon ground route is −108.6 dBu at main L for 1 µT at 50 Hz,
  and it passes the target up to about 10 µT; inside the console a toroid could exceed that.
- Target: at most 1 µT at the console. Put the box at the far end of the 2 m cable, at least 1 m from the console, off the desk that carries it. No maker publishes the
  field, so measure it. An LRS adds no 50 Hz field of this kind.
- **Case:** by size a toroid of 131-150 mm fits where the LRS units (159 mm) stand in the Hammond 1402KV, but the 100 mm heatsink does not fit its 93 mm
  front, and the 75 mm one runs 0.85 °C/W or more. A 3U case (for example 330 × 313 × 124 mm with side heatsinks) is the likely choice. Not drawn yet.

## 7. Cost

Prices read 2026-12-31, some from the search service's stored copies; without shipping; confirm before ordering. Mouser refused automated reading, so none are Mouser's.

| Part | L | H | Source |
|---|---|---|---|
| Raw supply | Toroidy 400 VA audio, 2 × 18 V, screened, 3.9 kg: 147.89 € net, up to 21 working days, stock unclear | 2 × LRS-150-24: 2 × $18.78, 1,873 in stock | [Toroidy](https://sklep.toroidy.pl/en_US/p/TTSAS0400-SUPREME-AUDIO-grade-transformer-TSAS400VA-voltage-to-50V/409), [TME](https://www.tme.com/us/en-us/details/lrs-150-24/built-in-power-supplies/mean-well/) |
| the alternative | Block RKD 400/2x18, 4.1 kg: 191.06 € net, 3 in stock | - | [RS](https://ie.rs-online.com/web/p/toroidal-transformers/7529393) |
| Soft start | 41.91 € gross (Toroidy's module) | none | as above |
| Reservoirs | 4 × 10 000 µF 50 V: about $2.90 each | as today (2 × 2200 µF) | [TME](https://www.tme.com/us/en-us/details/he1h109m35040ha/snap-in-electrolytic-capacitors/samwha/) |
| MOSFETs | 2 × $8.29, 269 in stock | the same | [TME](https://www.tme.com/us/en-us/details/ixth80n075l2/tht-n-channel-transistors/ixys/) |
| Heatsink | SK 47 100 SA: £38.71 | SK 47 75 SA, as today | [Farnell](https://uk.farnell.com/fischer-elektronik/sk-47-100-sa/heat-sink-100mm-0-45-1-05-c-w/dp/4621890) |
| Case | 3U with side heatsinks: 165.83 € net | Hammond 1402KV: £71.25, as today | [Audiophonics](https://www.audiophonics.fr/en/mini-dissipante-3u/hifi2000-minidissipante-chassis-heatsink-3u-300mm-10mm-black-front-panel-p-10694.html), [Farnell](https://uk.farnell.com/hammond/1402kv/enclosure-instrument-aluminium/dp/2912219) |

The raw supply, soft start and reservoirs make L about 150-200 € dearer; a larger case comes on top. The new regulator board is common to both.

## 8. Comparison

| | Today | H | L |
|---|---|---|---|
| Switch-on / off step | volts | tens of mV | tens of mV |
| Audible noise | none expected | none expected | none expected |
| Start with a cold console | LM1084 fold-back may stall in low corners (low confidence) | constant current limit | constant current limit |
| Heat in the box, typical | about 42 W (est.) | about 42 W (est.) | about 57 W (est.) |
| Weight | about 1.5 kg + case | the same | about 5 kg + case |
| Low mains | no effect | no effect | holds to −10 % |
| 50 Hz field near the console | no | no | yes: distance needed |
| Mains side | certified modules | certified modules | our wiring, inrush, transformer protection |
| Work | done, not routed | new regulator schematic and placement | the same, plus a new case and mains drawings |

## 9. What it touches

- **Strip, group, jack boards: nothing.** Same ±17 V, same current, same connector. Routing of the strip does not wait for this.
- **Master: no board change required.** The inlet, D1 / D2 and the RAIL_OK thresholds stay. With both rails rising together the long un-mute delay (R55 4M7) is no longer
  needed for supply skew; it may go back to 2M2 later, a value change only.
- **Headphone mute: keep it, in H and L alike.** The phones output is DC-coupled, and its switch also covers faults no supply sees: an amplifier stuck at a rail (0.5-1.4 J into
  the headphones even with the detector), an open feed resistor, an open supply wire.
- **`psu` board:** replaced (schematic, placement, rules). It is not routed, so no routing is lost.
- **Timing:** stage A of the jig runs from a bench supply, so nothing waits. Do not order the LM1084s, and the LRS units only if H is chosen.

## 10. Not proven

- The op-amps, supervisor, current limit and SCRs are behavioural. The schematic step needs real parts, a loop run with their models, and the DC fuse / SCR check.
- LRS-150-24: modelled as a 21.6 V source with an 8 A limit; the real unit hiccups. Its real start under this load is a bench item for H.
- Transformer: resistances derived from Block's losses; leakage inductance is assumed.
- The deck's console load below ±6 V is an estimate, as in the output-mute study.
- **Found in passing:** RS lists the SK 47 75 mm heatsink at 1.05 °C/W, others at 0.85. With 1.05 today's LM1084 on +V would reach about 119 °C at the 4.54 A corner in a 30 °C room, against its 125 °C limit. Read
  Fischer's curve before ordering it.

## Sign-off

- [x] **LP1** (2027-01-01) New regulators: common reference, tracking, soft stop, joint crowbar, constant current limit (replaces the LM1084 pair).
- [x] **LP2** = H (2027-01-01). Raw supply: **H** two LRS-150-24 (recommended) or **L** toroid 400 VA 2 × 18 V.
- [x] **LP3** (2027-01-01) Headphone mute stays with either.
