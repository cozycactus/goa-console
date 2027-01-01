# Headphone safety with PSU v0.3 (2027-01-01; option B signed off and applied as master v0.17)

**Question:** is what reaches the headphones before the phones mute opens safe, now that the PSU is v0.3?
**Status:** Ruslan chose option B on 2027-01-01, saw its design (the last section) and signed it off the same day. Applied as master v0.17; the deviations are marked "as built".
**Simulation:** `sim/review/output_mute/om_phones_safety.py` / `.out`, 113 runs, 0 failed. Behavioural amplifiers; every figure is an estimate.

## Result

**1. Supply events: harmless.** PSU v0.3 as drawn, master v0.16, 16 / 32 / 300 ohm.

| Event | Mute opens | Amplifier first moves | At the jack, no programme |
|---|---|---|---|
| Switch-on, together or one LRS 300 ms late | closes 3.5-3.8 s after mains-on | - | 6 mV (the standing offset) |
| Switch-off, one LRS dies | 11-15 ms | 62-72 ms | 6 mV, nothing added |
| A rail shorted at the PSU | 0.3 ms (1.3 ms slowest) | 8.3-8.5 ms | 6 mV, nothing added |
| A PSU MOSFET shorts | 0.3 ms (1.4 ms slowest) | 9.1-9.5 ms | 6 mV, nothing added |
| A supply conductor opens at the master | 7-8 ms | 48-51 ms | 6 mV (11 mV into 300 ohm) |

With programme (2.4 V rms) the music stops; no peak is higher than the music's own.

**2. The 0.5-1.4 J was never a PSU fault.** It is an amplifier IC (U26 / U27) failing with its output stuck at a rail; the PSU doesn't change it. The
guard trips on DC and needs 91-311 ms, because it must ignore 10 Hz programme. Over both ICs, both rails and the slowest guard:

| Load | Peak | Mean power while it lasts | Energy, nominal to slowest |
|---|---|---|---|
| 16 ohm | 14.2 V | 8.8 W | 0.71-1.60 J |
| 32 ohm | 15.3 V | 5.6 W | 0.52-0.90 J |
| 64 ohm | 16.0 V | 3.2 W | 0.30-0.48 J |
| 300 ohm | 16.5 V | 0.8 W | 0.07-0.11 J |

The PHONES knob doesn't reduce it. If the amplifier is already dead at switch-on, the mute never closes (simulated, both polarities).

## Against known limits

**Headphones: not shown safe.** Ratings are 100 mW ([DT 770 PRO](https://www.bpm-media.de/media/pdf/d2/44/48/DE_beyerdynamic_DT_770_PRO.pdf)),
200 mW ([HD 25](https://www.sennheiser.com/globalassets/digizuite/47558-en-hd-25-product-specification-en.pdf)), 210 mW short-term
([DT 770 PRO X](https://audiomonkey.ro/cdn/shop/files/DAT_DT770PROX_EN.pdf)), 1 W ([MDR-7506](https://pro.sony/ue_US/pdf/mdr-7506)),
1.6 W ([ATH-M50x](https://audio-technica.com/ath-m50x)). The fault puts roughly 2.5-5 W into these impedances, for 0.1-0.2 s.
- **Heat:** probably survivable. With no heat loss and 3-5 m of copper wire in the coil the energy warms it by 17-61 K; with 2 m, 108-137 K. The wire
  lengths are assumptions.
- **Excursion:** no data. No maker found states a single-pulse or DC limit.

**Hearing: can pass the limit.** The peak limit is 140 dB(C), action value 137 dB(C) ([2003/10/EC](https://www.legislation.gov.uk/eudr/2003/10/section/I));
NIOSH also caps impulses at 140 dBA ([98-126](https://stacks.cdc.gov/view/cdc/6376/cdc_6376_DS1.pdf)). Scaling sensitivity linearly to the peak voltage:
- DT 770 PRO X (112 dB at 1 V): about 136 dB.
- MDR-7506 (106 dB, read as per 1 mW): about 142 dB.

This is an upper-side estimate: a real driver compresses, and its response to a step is not its 500 Hz or 1 kHz sensitivity. These are workplace limits, not
headphone limits; no standard for one fault pulse in headphones was found. The same amplifier reaches the same peaks with a hot signal and PHONES at the top.

## Options

- **A. Leave it.** It takes an IC failure while someone is listening. Costs nothing.
- **B. Feed the phones amplifiers from about ±9 V instead of ±17 V (recommended).** Two small regulators in the ±VP feed, nothing in the signal path.
  - Simulated with the guard's capacitors halved: peak 7.4-8.6 V (−5.7 dB), worst energy 0.46 J at 16 ohm, 0.25 J at 32 ohm, 0.03 J at 300 ohm.
    The two examples above fall to about 130 and 136 dB, both under 137.
  - Also caps what a hot signal can do. Leaves about 6 dB above 0 dBu at full PHONES (3.4 V peak; estimate).
  - Cost: about 10 parts on the master, the ±VP window and DC detector re-set, stability and 10 Hz immunity re-checked. Designed below.
- **C. A series resistor in each output.** 47 ohm takes 8 dB off at 32 ohm, but only 1.3 dB at 300 ohm, and it changes the frequency response of
  low-impedance headphones. It is in the signal path. Rejected.
- **D. A faster guard alone.** Cuts energy, not the peak the ear gets, and starts to trip on deep bass. Rejected.

**Why B:** it is the only option that lowers the peak for every headphone without touching the signal, and it is cheap while the master is unrouted.
Settle it before the phones area of the master is routed.

## Option B, as designed and applied

Simulations: `sim/review/output_mute/om_phones_9v.py` / `.out` (117 runs, 0 failed) and `om_phones_9v_stab.py` / `.out` (TI's OPA161x model).
The regulators and, except for stability, the amplifiers are behavioural: every figure is an estimate.

**Circuit, 12 new parts and 6 new values.** The present 2R2 + 1000 uF per rail (R3 / C3, R4 / C4) stays, on the 17 V side. After it:

| Part | Value | Why |
|---|---|---|
| Regulators | LM317D2TR4G (TO-263), LM337KVURG3 (TO-252) | 1.5 A each; the peak demand is about 0.7 A (16 ohm, both channels clipping). LM317M's guaranteed 0.5 A limit is too low |
| Set resistors, 2 x 2 | 180R / 1K1 | 8.94 V nominal, 8.6-9.3 V over the reference tolerance; both values are in the BOM |
| Output capacitors, 2 | 47 uF 25 V aluminium | the LM337 needs 10 uF aluminium or 1 uF tantalum to be stable |
| Reverse diodes, 2 | MBR140SFT1G, output to input (as built; 1N4148 proposed, its leaded body found no spot within 15 mm) | the output capacitors must not discharge through the regulators when a bus is shorted |
| **Series resistors, 2** | **2K2 in each OPA1612 + input** | see below |
| DC detector (values) | 590K / 147K to 294K / 73K2, both sides | same +/-2 V threshold, half the time: the largest bass swing it must ignore has halved |
| +/-VP window (values) | 68K to 33K, 100K to 73K2 | trips at +6.1 / -6.1 V (was +9.6 / -9.3 V), and now watches the regulated rails |

**The one thing in the signal path.** The choice offered said nothing would be there; the design needs 2K2 in series with each + input. CRS can swing to about
+/-15 V, past the amplifier's new +/-9 V supply, and the OPA1612's input protection takes 10 mA at most. 2K2 holds it to about 2.5 mA, and to 7 mA with a
dead rail. It carries no load current and costs about 6 nV/rtHz (calculated), less than the pot's own source resistance at mid travel. Keeping
the OPA1612 on +/-17 V instead would overdrive the LME49600's input, which is limited to 3 V from its output. Rejected.

**Largest clean level,** 1 kHz, THD 1 %, both channels, PHONES at the top:

| Load | +/-17 V (now) | +/-9 V | Change | Clips at CRS |
|---|---|---|---|---|
| 16 ohm | 5.5 V rms, 1.9 W | 3.7 V rms, 850 mW | -3.4 dB | +3.8 dBu |
| 32 ohm | 8.6 V rms, 2.3 W | 4.4 V rms, 620 mW | -5.8 dB | +5.4 dBu |
| 64 ohm | 9.9 V rms, 1.5 W | 4.9 V rms, 370 mW | -6.1 dB | +6.2 dBu |
| 300 ohm | 10.9 V rms, 400 mW | 5.3 V rms, 93 mW | -6.3 dB | +6.9 dBu |

The volume at any knob position doesn't change; only the ceiling does. 93 mW into 300 ohm headphones of 97 dB/mW (an example) is about 117 dB SPL.

**An amplifier stuck at a rail,** worst of both ICs, both rails, slowest guard:

| Load | Peak, now / +/-9 V | Energy, now / +/-9 V |
|---|---|---|
| 16 ohm | 14.2 / 7.4 V | 1.60 / 0.53 J |
| 32 ohm | 15.3 / 8.0 V | 0.90 / 0.29 J |
| 64 ohm | 16.0 / 8.3 V | 0.48 / 0.15 J |
| 300 ohm | 16.5 / 8.6 V | 0.11 / 0.03 J |

**Other checks**
- Supply events of PSU v0.3: as before, nothing added at the jack (6 mV standing; 11 mV into 300 ohm for an open conductor). The mute closes 3.5-3.8 s after
  switch-on and never onto a stuck amplifier.
- Bass: no false trip at 10 Hz, 2x overdriven, at the detector's fastest corner; the worst excursion is 83 % of the trip level (90 % today).
- R3, R4 or the +VP regulator open: the mute opens first, nothing added. The -VP regulator open: up to 0.26 V at the jack before the mute opens at 20 ms.
- Stability, from the netlist as built: worst phase margin 76 deg (the same as on +/-17 V), closed-loop peak 0.43 dB. The 82 deg first given here was one channel's.
  The 22 pF has to stay at the + pin, behind the 2K2: in front of it the margin is 35 deg. The LME49600 macro is fitted to its +/-15 V curves; there are none at 9 V.
- Heat (calculated): 1.2 W per regulator at the largest clean sine into 32 ohm, 1.8 W into 16 ohm, 0.2 W idle. Both tabs need copper, about 6 cm2 or more
  (a guess, to be checked on the bench). The LM317's tab is its output, the LM337's its input (-17 V).
- Room on the board, as built: U54 (TO-263) on the back at (22.0, 241.0), U55 (TO-252) on the front at (55.0, 208.0). The spots first named here lay in J1's wire
  keepout. C208, the LM337's output capacitor, is 18 mm away; no nearer spot is free.
- Stock (Findchips, 2027-01-01): LM317D2TR4G 22 772 at Mouser, $0.87; LM337KVURG3 16 419 at Mouser, $2.15.

**What it doesn't cover.** A regulator shorted input to output puts 17 V back on that rail and nothing reports it: the music goes on and the guard still works, but the
lower ceiling is gone until someone measures +/-VP. An over-voltage window would catch it for about 4 more parts; not fitted, as it takes a second fault to matter.

**Bench:** +/-VP at the amplifiers, regulator temperature, clipping with CRS overdriven (the OPA1612 data sheet says it is free from phase reversal), the LM337 with its real capacitors.
