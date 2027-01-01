# Headphone safety with PSU v0.3 (2027-01-01, not signed off)

**Question:** is what reaches the headphones before the phones mute opens safe, now that the PSU is v0.3?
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
  - Cost: about 10 parts on the master, the ±VP window and DC detector re-set, stability and 10 Hz immunity re-checked. None of that is designed yet.
- **C. A series resistor in each output.** 47 ohm takes 8 dB off at 32 ohm, but only 1.3 dB at 300 ohm, and it changes the frequency response of
  low-impedance headphones. It is in the signal path. Rejected.
- **D. A faster guard alone.** Cuts energy, not the peak the ear gets, and starts to trip on deep bass. Rejected.

**Why B:** it is the only option that lowers the peak for every headphone without touching the signal, and it is cheap while the master is unrouted.
Settle it before the phones area of the master is routed.
