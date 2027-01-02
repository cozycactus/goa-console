# goa-console — decisions made, in full

Moved out of `CLAUDE.md` on 2026-10-28 (`docs/reviews/project_review.md` RV13), text unchanged. `CLAUDE.md` keeps one line per decision;
this is the record with the reasons, the rejected alternatives and the dates. Do not silently change any of them.

- Strip panel (2026-10-22): 8 HP × 12U Eurorack-style, two pot columns, jacks on the panel (Neutrik
  NJ6FD-V); custom frame with rails only at the panel ends. Columns at x 8.84 / 29.16 (2026-10-23, Ruslan): an even
  20.32 mm pitch within and across modules (`placer.py` XL / XR), every pot's pins turned to the centre line, knobs
  Ø14.5 since KN1 (planned at Ø13 then; Delta: 14 mm, 12.5 mm on MID frequency); was x 10 / 28 with 3 mm between Ø15 knobs.
- Master section as modules (2026-10-22, M1): four identical 8 HP group modules on the ribbon (sub n, aux n
  master, return n; solder-jumper SUB/AUX bus select; local GCANCEL buffer; strip-style power/grounds) and a
  16 HP master module (everything else, aux 5-6). master_section_spec.md header.
- PSU (2026-10-22): option B, two isolated LRS-150-24 at 21.6 V → 10 µH / 2200 µF → LM1084-ADJ (17.0 V,
  47 µF ADJ soft start) as identical floating rails; TL431 + PNP + 2N6505G SCR crowbar at 19.1 V per rail.
- Power (2026-10-22): strip v4.0 draws ~85 / 72 mA, console ~2.65 / 2.23 A typical (≤ 3.8 A on +V). Strip v4.3 (HPF):
  ~92 / 79 mA, console ~2.82 / 2.40 A, worst corner (max IQ, every LED) ~4.0 A on +V = the PSU rating; since MET1 / RET1
  (2026-10-26, current) console ~3.31 / 2.79 A typical, worst corner ~4.54 A on +V, wing ~2.07 A (accepted).
  PSU 4 A per rail; inlet 7-pin XLR NC7MD-LX (the plenum's rear wall since TB3, two 5 A contacts per rail, wired to a 7-way terminal);
  wing PTCs: +V Bourns MF-RX250/72 since 2026-10-25 (`docs/proposals/wing_power_proposal.md` W2: 2.5 A hold on three conductors,
  0.83 A per contact at hold; own 10.16 mm footprint; F1 in its row, F3 vertical by the right edge), −V MF-RX185/72
  since 2026-10-24 (`docs/proposals/hpf_proposal.md` H4; was MF-RX160/72, still on the jig stub; 72 V: a pin 31/32 short puts 34 V
  across one PTC). Master spec 24–27.
- Mid-band tuning (2026-10-22): the Delta's Wien band-pass with a 100K C-law dual (not stocked) is
  replaced by a KHN state-variable band-pass with the same response (peak 0.407, Q 0.275), tuned by a
  stocked Alpha A10K dual as dividers (430R / 13K wiper-to-top / 4K7; since strip v5.5 (EQM1) HI-MID 392R / 13K / 4K99,
  LO-MID 430R / 13K / 4K22) into the two integrators. CW = higher frequency, within 0.33 oct of a log sweep. U12–U14 OPA1612. A10K, not A100K: 100K was
  5.7–8.6 dB noisier. Spec 6.2.
- Routing (2026-10-22): the PVA2 routing switches carry logic only. Pole A drives a DG413 (U9–U11, at the
  bus header) that moves each 4K7's bus end between the bus (D side) and AGND; pole B drives a yellow
  routing LED. VL = +5VL from +VA via 4K7 + BZX84C5V1. Replaces the 4PDT idea (no vertical part exists).
- Jack board (2026-10-22): a 1/4" plug goes ~30 mm deep, so J1/J2/J5 sit on a separate 38 × 43 mm board
  24.0 mm under the panel (Neutrik's drawing), linked to the main board by a 2x5 IDC ribbon (CN5 ↔ CN3, both bottom side).
- Delta clone without mic stage (2026-10-22), replacing "no EQ, no trim". Input = our receiver +
  separate inverting gain stage (Delta line topology rejected, 4.7 dB noisier); HPF unity-gain
  Butterworth 87 Hz (Delta's has +3 dB; replaced by the sweepable HPF, strip v4.3, below); EQ with Delta values. Then: line gain −15 to +15 dB
  (centre detent 0 dB), Ø switch, switched HPF and 4-band EQ as the Delta (OPA1612), EQ IN, insert
  post-EQ (jumper for pre-EQ), ON switch with green LED (replaces MUTE), PAN switch, routing LEDs,
  PRE switch per aux pair (jumper: pre-fader / pre-EQ), direct out (aux 6 doubles as its level via
  DIR). Internal level stays 0 dBu; 4K7 summing stays.
- One 34-pin header per strip on a daisy-chained ribbon with crimped sockets (decided 2026-10-19;
  CN2 dropped).
- Bus = real Delta motherloom pinout (read from Delta ED3344C): GRP1-4 = SUB1-4 on pins 15/13/11/9,
  MIX R 17, MIX L 18, AUX6..1 on 20-25 (AUX1=24, AUX2=25), GND CANCEL 26, PFL 27, PFL DET 29,
  -V 30-31, +V 32-34 (pin 34 is the Delta's +48 V; a third +V conductor since 2026-10-25, `docs/proposals/wing_power_proposal.md` W1,
  Ruslan: the IDC sockets are 1 A per contact). Spares: 19 (and 28 on the strips). **Pins 1, 3, 5, 7 are reserved for
  SUB 5-8** (Ruslan, 2026-10-27; the Venue pinout: groups 5 / 6 on 7 / 5, 7 / 8 on 3 / 1, `docs/studies/eight_groups_study.md`). Keep
  them unconnected on every board; the master joins its two wing headers on them (SPARE1-7) and, since D13 (`docs/reviews/delta_crosscheck.md`,
  signed off 2026-10-28), grounds each spare (1 / 3 / 5 / 7, 19) through a bridged solder jumper JP3-JP7 beside CN2 on the
  bottom, as the Delta's LH master J2-J9 do: open them for an 8-group build. Pin 28 stays open everywhere (a Venue stereo
  input uses it as a PFL input when its inverting mute is fitted, D22: a borrowed Venue module won't PFL on our bus; a Venue
  mono input would PFL 6 dB hot through its two 22Ks, D24). Even pins 2-16 = GND.
  The 200 Delta Technical Manual (p. 134, `ref/`) lists 17 = Mix left / 18 = Mix right, the opposite of ED3344C;
  kept the ED3344C order (Ruslan, 2026-10-23; console_architecture.md 2). It confirms pin 28 = PFL Audio −VE.
- Ground cancel: 10 Ω from strip AGND to pin 26; master summing amps reference that line.
  Each master summing amp is followed by a unity differential re-inverter (sum − GCANCEL).
  No tie from GCANCEL to master ground at the master end (2026-10-19; sim: a 22 Ω tie costs ~45 dB). A 100K keeper to
  master GNDA (Ruslan, 2026-10-23) only defines the line when the master runs alone (−79 dB at N = 32); not a tie.
  Replaces SSL-style impedance-balanced bus (dropped unless the test jig says otherwise).
- Power on the ribbon (2 conductors on −V, 3 on +V since W1: pins 30-31 / 32-34); heavy ground via a 6.3 mm spade per strip.
- MIX/SUB summing resistors 4K7 (master feedback must also be 4K7). AUX/PFL 22K.
  (10K would keep real Delta modules compatible; 4K7 is ~3 dB quieter.)
- Fader post-amp +10 dB (R38 2K2; omit for unity). Hot synths >~+12 dBu clip with fader at top.
- Channel path is non-inverting (tip = hot). Master summing inverts → master must re-invert once.
- Routing switch off = resistor's bus end to clean ground (Delta practice).
- AC coupling 100 µF NP + 47K on every node feeding the bus (was 220 µF; MUSE ES, 2026-10-24); JFET (J112) soft mute;
  separate logic rails +VL/−VL and logic ground GNDD joined to GNDA at one point (NT1).
- OPA1612 in noise-critical stages and on the MIX/SUB/aux sums: an aux bus always carries every strip's 22K (noise gain
  25), where it beats NE5534 / OPA1656 by ~2 dB. OPA1656 on the PFL sum (switched bus, 1-4 sources) and the CRS
  followers (Ruslan, 2026-10-23, master parts review; replaces "NE5534 good for sub/aux summing").
- 4 subs (with inserts), 6 aux (AFL on masters), 8 stereo returns (two per group, RET1 2026-10-26), PFL only (no SIP),
  mute relay on mains.
- SSL bus compressor (Gyraf clone) as an external unit on the master insert.
- Strip v4.1 (signed off by Ruslan 2026-10-23, `docs/reviews/strip_parts_review.md` T1-T11):
  - stability caps: 10p across both 22Ks of U6A/U6B and 22p across R67; 10p across the KHN summers' feedback and 22p
    on their + inputs; 33p across R9; 10p on PANWL/PANWR/M2/FPIN, 22p on DIRSRC;
  - parts: R15 4K7 (OL LED ~3 mA), R99 1K in series with the insert return plus C84 100p at U7B's + input (the 1K
    alone cost U7B 30-45° of margin), D10 BAT54W on +5VL (also on the master);
  - BOM: X7R 50 V ceramics, anti-surge R1/R2/R11/R71, MPNs;
  - kept: R71/R11 at 75R; no phantom on the insert send or direct out (spec note, not 50 V caps);
  - the same balanced 33p on every master/group receiver.
- Master parts (signed off by Ruslan 2026-10-23, `docs/reviews/master_parts_review.md` S1-S8, applied in master spec v0.7):
  - GCANCEL buffer kept; 22 pF C0G on both legs of every re-inverter, 100 pF across every level buffer's 4K7.
  - Six G6K-2F-Y mute relays (main L/R/mono, C/Room L/R, phones), COM = connector, NO = driver, NC = ground;
    LM393B; reset / fast-release 4K7.
  - PFL switcher = one DG413 (the series J112s did not switch), OPA1656 CRS followers, 1 µF PFLDET debounce; PFLDET
    clamp 2 x 1N4148 + 330K reference (stops back-feed into released keys' LEDs).
  - Meters: LM2901B, BCP53-16 SOT-223 current sources with 120R, Kingbright GaP / GaAsP LEDs (no InGaN).
  - Sub AFL kept.
- Master / group stability and ratings (signed off by Ruslan 2026-10-24, `docs/reviews/master_group_review.md` MG1-MG20, applied in
  master spec v0.8, group rev 0.2):
  - EXT receiver outputs EXT_BL/BR (they were on the R jack's ring net) + 100R build-out.
  - Phones: the 100p from the OPA1612's output, not PHO; 22p at the + input; LME49600 beside it.
  - Build-outs at the op-amp pins: solo 100R, post-amps 47R (`post_amp()`), CRS 100R, insert return 75R, meter DET
    470R (with the U3 feedback 10K on its pin side).
  - + input C0G: 10p post-amps, level buffers, group pan buffers; 22p solo, C/Room, phones. 10p not 22p in
    `level_buffer()`.
  - Insert returns 1K + 100p at the + input (`insert()`).
  - Meter peak detector reads the diode cathode, 220R, 22p; 22p across the summers; TL072HIDR.
  - Ratings: phones / ±VP 2R2 in 2512 1.5 W; anti-surge 0805 for R52/R48, the rude-solo 3K3, ±VA feeds, insert-send
    75R; 50 V X7R / C0G ceramics and MPNs (`master_lib.CAP_MPN`).
  - Kept: wing PTCs MF-RX160/72 (changed to MF-RX185/72 with the sweepable HPF, below). No mute relays on the aux outputs,
    a spec note instead (§13). No phantom on any balanced output (spec note).
  - Group bus select: one SUB and one AUX jumper per board, unique across the four (both summers rail otherwise);
    "GRP __" on the silk.
- Sweepable HPF (signed off by Ruslan 2026-10-24, `docs/proposals/hpf_proposal.md` H1-H4; strip v4.3, master spec v0.9): a KHN
  high-pass, 21-403 Hz (85 Hz at mid rotation), unity, non-inverting, Q 0.707, tuned by RV16 (stocked Alpha A10K dual,
  dividers 330R / 13K / 5K6 into U15's integrators; U5A summer, 10p / 22p stability caps). SW11 selects HP or HIN (HPF
  out = a wire, no added noise). C91 33 µF MUSE ES doubles C38 (HIN feeds the EQ directly with the HPF out). Panel:
  Ø key y 50, HPF IN key y 61, HPF FREQ knob y 76 (right column), OL LED at (20.6, 50); CN3 to y ≈ 131.5 (ribbon
  ~136 mm). Wing PTCs MF-RX185/72 (H4), fixed in place.
- Film couplers and audio bipolars (signed off by Ruslan 2026-10-24, `docs/proposals/film_np_proposal.md` F1-F4; strip v4.2, master
  spec v0.8 note): no X7R in the signal path. Every 2.2 µF wiper coupler and the meter averaging caps are WIMA
  MKS2C042201K00KSSD PET film (order code KEMET MMK5225K63J06L4BULK since FE1, 2026-10-29: the WIMA is obsolete, the KEMET a last-time
  buy in the same box), THT on the bottom side (13 mm: too tall for the 11.5 mm top gap). Bipolars are Nichicon
  MUSE ES 25 V in the existing footprints: 47 → 33 µF (UES1E330MPM), 220 → 100 µF (UES1E101MPM), 10 µF UES1E100MDM (discontinued: Panasonic ECE-A1EN100U since
  2026-10-25, `docs/build/sourcing.md` S1, Ruslan; DRV135 sense legs and LME49600 ±VP bypasses, inside the loop / off the path).
  End-to-end LF −3 dB 2.3 Hz. Not DC coupling (rejected: faders, switches, synth DC); no polypropylene (too large at
  2.2 µF).
- All balanced outputs use the TI DRV134 family (2026-10-19): the SO-8 part, TI DRV135UA (design review R1, 2026-10-25:
  the DRV134 itself is DIP-8 / SOL-16 only), Sense pins after a 10 µF NP per leg, mute
  relay after that. Replaced THAT1646, which went EOL (THAT memo 2026-09-01). The same memo
  kills THAT 2180/2181 (bus-compressor VCA, strip VCA option) and THAT 124x.
- Design review (signed off by Ruslan 2026-10-25, `docs/reviews/design_review.md`): group sub pan RV2 = ALPS RK09L1240015 (as RV8);
  jig R45 ERJ-P06J332V; silk "2" beside pads 1/4 of every PVA2 (placer); ON also mutes the pre-fade sends and the direct
  out (pre taps JP2-JP4 from MUTEOUT; the pre-EQ jumper setting stays ahead of the mute; PFL stays at PRE).
- Pan pot RV8 (2026-10-25, Ruslan): ALPS RK09L1240015, vertical dual 10K 1B with a centre detent (no Alpha B10K dual
  with a detent exists; the Alpha without one was the alternative). Stocked at Mouser (177) / Verical (565) on
  2026-10-25. M9 x 0.75 bushing (panel hole Ø9.5, M9 nut), Ø6 flatted shaft (the 6 mm D version of the strip's knob),
  mounting face 10 above the board like the Alpha; footprint Potentiometer_Alps_RK09L_Double_Vertical, shaft at (10, 2.5)
  from pin 1 (`placer.pot(..., sx=10)`); model `tools/models3d/alps_rk09l.py` (catalogue RV01 Drawing No.7). Netlist
  unchanged. RK097121TD57, named before, is a right-angle part.
- Ground and hum (signed off by Ruslan 2026-10-25, `docs/studies/ground_study.md` G1-G3; strip spec v4.4, master spec v0.10):
  - G1 harness: one 14 AWG wire per strip / group, tied under its wing's motherloom, down the master's free edge strip
    to its wing's copper bar (14 tabs) under the M4 star stud; cut list in master spec §26; never along the tub floor.
    `sim_console.py` models it by default (`SPADE_WIRE`); `console_3d.py` draws it.
  - G2 balanced-input sleeves on CHASSIS: strip J1 / J5 (+ C8 / C9), group returns, master EXT; plated CHASSIS standoff
    holes in the schematic (`MHPAD`, jack boards H1-H2 / H1-H2 / H1-H3) bond them to the panel; inserts, phones and the
    DRV134 TRS outputs keep GNDA. Group: CHASSIS off the link (`link_pins(skip=)`).
  - G3 strip receiver buffered: U16 OPA1656 followers, 1M per leg (R10, R112), 220R in (R110, R111), 100 pF C0G at
    each + input (C94, C95: without them the 220R and the OPA1656's input capacitance cost ~13°), 100R build-outs
    (R113, R114; ≥ 48.5° for any load, 54° in the strip deck, fitted model; 61.7° on TI's own OPA1656 model, 2026-10-28); J1's normals short both legs to GNDA when empty. CMRR vs a 1K synth output
    26 -> 54 dB (worst 5 %). U16 stays OPA1656: the PSU worst corner of ~4.24 A on +V is accepted (Ruslan, 2026-10-25).
- Ground and hum, part 2 (signed off by Ruslan 2026-10-25, `docs/studies/ground_study.md` §10 G2b / G3b): every DRV134 TRS output's
  sleeve on CHASSIS (group sub / aux, master aux 5 / 6, C/Room); the group return and master EXT receivers buffered as
  the strip's U16 (`master_lib.receiver()`; followers created last via `master_lib.DEFER`, so no existing ref moves);
  L jack normals short an empty return / EXT. +78 mA per rail; worst corner ~4.33 A on +V.
- Strip v4.5 (signed off by Ruslan 2026-10-25, `docs/proposals/gaps_proposal.md` K1 / K3): C96 2.2 µF film in series with R32 (PFL
  send DC block); overload detector C12 100n and U4B as a ~150 ms hold stage (R115 1M, C97 220n).
- Strip v4.7 (signed off by Ruslan 2026-10-26, `docs/reviews/feature_gaps.md` MET1): D2 = Kingbright WP3VEGW red / green bicolour
  (common cathode; own footprint LED_D3.0mm-3_P2.00mm) in the OL hole; green = signal from ~-20 dBu with U17 (LM393B,
  as U4 one level lower, ~150 ms hold), red = overload as before; PNP high-side switches Q3 / Q4 (lit only), Q5 holds
  Q4 off during overload (red alone). Detector left of the fader (y 298-324). +~4 mA per strip on +V; worst corner
  ~4.38 A. `sim/review/gaps/ol.py` covers both colours. `panel_layout.layout()` takes parts in reference order (the
  artwork had depended on the board's footprint order).
- Strip v4.8 (signed off by Ruslan 2026-10-26, `docs/proposals/pan_buffer_proposal.md` PAN1): pan buffer L is U8B (beside U3 and the
  pan pot), U2B the tied-off spare; netlist unit swap only, parts and BOM unchanged. `place_strip.py` fixes U2, U3, U8,
  C16 / C17 / C79 and U2's post-amp parts (R18, R38, JP1, R44) so the packer keeps them.
- Group v0.12 (signed off by Ruslan 2026-10-26, `docs/reviews/feature_gaps.md` RET1): a second stereo return on every group
  (`stereo_return()` in gen_group.py; U12-U15, RV5, SW8-SW11, D4; every old ref kept). Jack board 7 jacks (4th row
  RET 2 L / R at y 78), 38 x 93.5 mm, standoffs below the last row, return 2 on its own 2x5 link (CN2 <-> CN4) beside
  the unchanged 2x8. Main board from y 94.5; RET 1 / RET 2 knobs + PFL at y 106 / 128, return 2's MIX / 1-2 / 3-4 at
  y 150, AUX at 172; links on the bottom at y ~190. Console ~3.31 / 2.79 A typical, worst corner ~4.54 A on +V (wing
  ~2.07 A, above the MF-RX250/72's hold): accepted (Ruslan, 2026-10-26), as the 4.33 A corner before.
- Knobs (signed off by Ruslan 2026-10-25, `docs/proposals/knob_proposal.md` KN1-KN3): Elma classic collet knob Ø14.5, matt black with
  a line, 021-3525 (1/4", 349) and 021-3425 (6 mm, RK09L pans, 28); no nut covers. Caps Elma 040-30x5 matt without a
  line: GAIN / SOLO red, EQ gains / C/ROOM / PHONES grey, FREQs / HPF / RETURN blue, AUX 1-2 yellow, AUX 3-4 green, AUX
  5-6 / PAN / SUB PAN black. C/ROOM takes the same knob. Print and model at Ø14.5 (`models3d/knob.py`, `panel_layout.py`).
  Key caps (KC1): C&K PV round, PVGY / PVWH (routing, group MIX) / PVRD (PFL, AFL) / PVBK (ON only; no green PV cap
  exists, DIR grey). Fader caps (KC2): Sifam LK111 01 black with a white line; coloured 8 x 1.2 caps (white strips, red
  groups, yellow master) only if a trial at the fader sample check fits the BP blade.
- Frame rails (signed off by Ruslan 2026-10-25, `docs/proposals/frame_proposal.md` FR1-FR3): two 6060-T6 / 6082 flat bars 50 x 10
  on edge, 1227.2 mm (2 mm into each walnut cheek's rebate, 2 x M4 per end), on the panel screw lines y -8 / 500,
  30 M3 tapped holes each from the panel screw pattern (`panel_layout.rail_holes()`); 0.21 mm sag under the console,
  0.53 mm under 100 N at mid-span, no centre post. Panels bond through bare tapped holes + star washers; one 2.5 mm2
  bond per rail to the M4 star. Drawing `frame/` (`python3 tools/frame_fab.py`).
- PSU case (signed off by Ruslan 2026-10-26, `docs/proposals/psu_case_proposal.md` PC1-PC3): Hammond 1402KV (254 x 244 x 99 vented
  aluminium); Fischer SK 47 75 SA on the FRONT end panel (the 1402K's sides are split by an extrusion), the TO-220s
  through a window onto it (tab backs 1.68 mm proud of the board edge, `place_psu.py` OVERHANG); LRS-150s stacked
  behind the board; rear Schurter DD11 (inlet + 2-pole switch + fuse), NC7FD-LX, M4 earth stud; front LED only.
  +V LDO junction 108 / 113 C at 30 / 35 C room at the 4.33 A worst corner (~111 / 116 C at today's 4.54 A, `psu_spec.md`). Drilling `psu_case/`.
- PSU ADJ divider (2026-10-28, `docs/reviews/project_review.md` RV1): R2 / R11 (1K5, 15.7 V across them = 164 mW) are Panasonic
  ERJ-P06F1501V, 1206 0.5 W (the 0805 code was at 131 % of its rating); PSU re-placed (23 parts re-packed, DRC clean).
- Console thermal (signed off by Ruslan 2026-10-26, `docs/studies/thermal_study.md` TH1-TH3): 98 W inside the tub; closed it would
  run ~41 K above the room (31-60 K; MUSE ES ~1.8 years at 4 h/day). Vented tub: floor inlet slots inside the front rail
  (>= 1.2 m x 20 mm, mesh; the underside open, `docs/proposals/tub_proposal.md`), the back rail's 30 vent slots 30 x 25 mm on its neutral axis
  (`panel_layout.vent_slots()`), a back-trim plenum with a top slot (>= 1.2 m x 20 mm): ~16 K. No fan (a 120 mm fan is the
  fallback if the built console's rise exceeds 20 K); MUSE ES kept. Model `sim/review/thermal/tub_thermal.py`.
- Tub (signed off by Ruslan 2026-10-26, `docs/proposals/tub_proposal.md` TB1-TB4): walnut cheeks (601 x 212, carrying the 9 deg tilt,
  on the desk), 12 mm birch-ply floor in dados with 30 inlet slots 100 x 10 + mesh, walnut arm-rest, plenum (12 mm rear
  wall with the NC7MD-LX, 14 mm cap strip; the 21 mm channel's open top is the outlet, 0.026 m2), open underside; console
  raised 25 mm (panel front edge 99 mm above the desk). Supply cable through back-rail vent slot 14. Geometry in
  `panel_layout.py`; drawings `tub/` (`python3 tools/tub_fab.py`).
- Strip v4.9 (signed off by Ruslan 2026-10-27; `docs/reviews/met1_ret1_review.md` P1 / P2, `docs/studies/emc_placement_study.md` E6):
  - **P1 / P2:** R126 / R127 1K between U4A / U17A and their hold caps (discharge peak 15.9 mA, inside the LM393B's
    25 mA); C100 100n on VREF.
  - **E6:** C101 / C102 10n base to emitter on Q3 / Q4 (SIG_B's 0.75 V edges 17.6 us / 1.04 ms; the LED current still
    switches in us).
  - **Declined / decided:** P3 declined. P4: welded blind M3 studs on the panel backs if the maker offers them
    (pressed-in PEM studs need a 1.6 mm sheet; the panels are 1.5), else the main-board standoffs are spacers. The
    jack-board standoffs (CHASSIS bond, G2) then get countersunk M3 screws (Ø3.4, 90° to Ø6.5) with star washers.
    Positions are in `panels/` (DXF layers STUDS / CSK_NO_STUDS, hole tables), clear of cut-outs and print.
  - **Placement:** placed by `placer.py` `moves_only` (never packed), so no other part moved.
- Strip v5.0 (signed off by Ruslan 2026-10-27, `docs/proposals/cs1_proposal.md` CS1, from `docs/studies/console_survey.md`): the overload LED reads
  RECV, GOUT, EQOUT, PRESRC and FPOST, each through 1K into a BAV99 (D1, D12-D15). Positive peaks charge PK (U4A, as
  before); negative peaks pull OL_NN (C103 // R134 470K, PK's mirror), read by U18A (new LM393B, U18B spare) through
  R132 4M99 / R133 10M from +VL, wired-OR onto OL_HOLD through R135 1K. Thresholds are ratios of +VL only (+18.4 dBu;
  pulses +9.01 / -9.30 V). Placement by `moves_only`: only D1 moved (DO-35 -> SOT-23 on the bottom). PK / OL_NN are
  Switching class (`netrules.py` DETECTOR), ~390 mm. 902 pins, 310 parts; +~0.5 mA per strip on +VL.
- DRV135 coupler pairs (signed off by Ruslan 2026-10-27, `docs/proposals/cs11b_proposal.md` CS11b): each console DRV135's two 10 uF
  couplers (groups and master; not the jig stub or the LME49600 bypasses) are a pair sorted within 2 % at 100 Hz; BOM MPN
  note, 10 sorting spares in `order_bom.py`, the sorting rule in `docs/build/offboard_bom.md`. Output balance worst 5 % at 1 kHz /
  100 Hz -32 / -20 -> -60 / -47 dB.
- DRV135 loop resistors (signed off by Ruslan 2026-10-27, `docs/proposals/cs4c_proposal.md` CS4c): 22R ERJ-P06J220V between each
  DRV135 output pin and its 10 uF, inside the Sense loop (group R119-R122, master R222-R235; jig stub without, `rx=False`),
  made last by `master_lib.drv_loop_rs()`. 8 kV into the output pin 5.9 -> 0.84 A; differential output impedance
  52.6 -> 73.8 ohm, -0.16 dB into 600R. Group 789 pins / 283 parts, master 1786 / 617.
- Group / master jack-link clamps (signed off by Ruslan 2026-10-27, `docs/proposals/cs4b_proposal.md` CS4b): a BAV199 on every
  jack-link signal at the header, as the strip's (group D7-D20 at CN3 / CN4, 14 per board; master D79-D102 at CN5, 24),
  made last by `master_lib.link_clamps()` so no ref moved. Phantom on a DRV135 output now leaves its 10 uF 25 V coupler
  and Sense pin at 17.7 V (47.7 before); the no-phantom note stays. Group 781 pins / 279 parts, master 1758 / 603.
- Strip v5.6 / master v0.13 / group (signed off by Ruslan 2026-10-28, `docs/proposals/clicks_proposal.md` RV3 / RV4 / RV7 / RV8 / RV9 from
  `docs/reviews/project_review.md`): strip R142 1M from GOUT to U1B's − input (the gain pot's wiper was its only DC feedback) and
  C107 33 µF NP in the direct out's cold leg (R73, the same ERJ-P06J750V as R71; both legs 75R + 33 µF, CMRR limit at
  50 Hz ~46 → ~60 dB); master C194 / C195 2.2 µF films ahead of the aux 5 / 6 AFL 22Ks and group C98 the same (the
  level buffers' 6-25 mV DC no longer ticks onto PFL), master C196 / C197 33 µF NP in the phones gain-set legs (DC gain
  1: 19 / 79 mV → 6 / 25 mV on the cans under the relay; 2.2 Hz, a D10 100 µF found no spot), the −V-loss comparator U10B's + input on +1.0 V (R238 51K /
  R239 10K from VREF6) with R53 51K → 64K9 (trip −14.3 V, was −14.4; with −V lost the inputs stay inside the LM393B's
  range: SENSE_N +0.34 V normal, +4.7 V fault). Made last (the proposal's DEFER would have shifted 17 / 18 refs: the
  parts are created at the end of gen_master.py / gen_group.py instead), placed by moves_only at probed spots,
  nothing else moved. Strip 941 pins / 327 parts, master 1818 / 631, group 807 / 292.
- Strip v5.5 (signed off by Ruslan 2026-10-28, `docs/proposals/eqmid_proposal.md` EQM1): the mid ranges are the Delta's measured ones
  (Audio Precision plots, 200 Delta Tech Manual p.17): HI-MID R86 / R87 392R and R56 / R57 4K99 (598 Hz-9.93 kHz), LO-MID
  R60 / R61 4K22 (165 Hz-2.54 kHz); the mid-band tuning entry's 430R / 13K / 4K7 is now per band. Boost / Q / noise /
  stability unchanged; FREQ numerals and four sim_netlist peak checks follow.
- Strip v5.4 (signed off by Ruslan 2026-10-27, `docs/proposals/cs2_proposal.md` CS2 Option A): the Delta's -4.4 dB pan law. U8B / U3A at
  1.22x (R137 / R140 2K2, R138 / R141 10K, C105 / C106 22p C0G across the 2K2s for stability) with R136 / R139 3K3 from
  each output back to its wiper: -2.7 dB centre, +1.7 dB hard. Mix +3.3 dB at centre (S/N unchanged, summer headroom
  29.5 -> 26.2 dB per source); PAN off stays POST (1.7 dB under a hard pan). The old -6 dB was never a decision.
  937 pins, 325 parts.
- C/Room DIM (signed off by Ruslan 2026-10-28, `docs/proposals/cs7_proposal.md` CS7; reverses console_architecture's "monitor dim"
  exclusion): SW4 (PVA2, latching, grey cap) beside POWER at (29.16, 178); R236 / R237 91K between CRSB and each C/ROOM pot
  top (CRP_L / R), shorted by the released key: -20.0..-20.75 dB on C/Room only. Main R's DRV135 U8 and C47 / C48 / C50 on
  the bottom beside the key, C49 / R224 / R225 on top above it. Master 1796 pins / 620 parts.
- Group sub pan law (signed off by Ruslan 2026-10-28, `docs/proposals/cs2b_proposal.md` CS2b): the strip's (CS2) on every group, so the
  sub pan copies the strip again (master spec §12). U3B / U5A at 1.22x (R124 / R127 2K2 with C96 / C97 22p C0G across
  them, R125 / R128 10K), R123 / R126 3K3 from each output back to its wiper: -2.7 dB centre, +1.7 dB hard (ED2778A, the
  Delta's group module, pans passively at -4.6 dB). Sub to MIX +3.3 dB at centre. Made last, placed by moves_only under
  U3 / U5 (<= 5.9 mm from the - inputs); nothing else moved. Group 805 pins / 291 parts.
- Strip v5.3 / group (signed off by Ruslan 2026-10-27, `docs/proposals/cs6_proposal.md` CS6): R1-R4 (10R to +VA / -VA / +VL / -VL) on
  every strip and group are Vishay M25SI fusibles (M251206BB1009JP500, 1206, 0.25 W): a short behind one opens it in
  < 0.07 s and only that module goes quiet (the wing PTC never reached its trip current). **Power the console down
  before plugging or unplugging a module** (a live plug can open them; `docs/build/offboard_bom.md`). Strip R1-R4 placed by
  moves_only (C2 / C4 fixed, old spots kept out); the group's packed as before.
- Strip v5.2 (signed off by Ruslan 2026-10-27, `docs/proposals/cs4_proposal.md` CS4): a BAV199 at CN3 on each jack-link signal (D18
  IN_T, D19 IN_R, D20 RET_RAW, D21 SEND, D22 DO_T; pin 3 the signal, pin 2 +VA, pin 1 -VA), ahead of every series
  part: ESD into the op-amps 50-100x lower, phantom on SEND / DO_T clamped (C51 / C52 17.7 V, not 41.9; the no-phantom
  rule stays). TVS at the jacks rejected for its distortion. 921 pins, 317 parts; a "JACK LINK CLAMPS" block, 18 pages.
- Strip v5.1 / group (signed off by Ruslan 2026-10-27, `docs/proposals/cs10_proposal.md` CS10, from `docs/studies/console_survey.md` §7): a reverse
  Schottky across each audio rail of every ribbon board, Nexperia PMEG4010CEH (40 V 1 A, SOD-123F; onsemi MBR140SFT1G since SS2, below): strip D16 (K +VA,
  A GNDA) / D17 (K GNDA, A -VA) beside C1 / C3; group D5 / D6 beside its C1 / C2, created last so no group ref moved.
  A lost supply rail (wing PTC, open ribbon conductor) no longer reverses the polar 220 uF reservoirs (simulated
  2.5-12.7 V without, 0.36 V with). Logic rails (+-VL) need none. 906 strip pins, 312 parts; group 739 pins, 265 parts.
- Board layers (Ruslan, 2026-10-27, `docs/studies/layer_study.md`): the strip, group and master main boards are 4-layer (In1.Cu "GND" a
  solid GNDA plane, the return for F.Cu; In2.Cu "GND2" GNDA fill, the return for B.Cu, with the rails and the GNDD spine
  only in a left-edge rail corridor, rule area RAILS, `placer.py` `rails=`; branches to the ICs on F.Cu / B.Cu; signals
  on F.Cu / B.Cu; the fab's 1.6 mm stackup; `placer.py` `layers=4`), every jack board, both jig boards and the PSU 2-layer. JLCPCB quotes
  2026-10-27: +$27 for phase 1, +$93 for the whole console. 4-layer DRC rules in `tools/netrules.py`.
- Faders (2026-10-23): Bourns PTB0143-2010BPA103 (strips, groups) / PTB0144-2010BPA103 (master), stocked, BP lever
  (8.0 x 1.3 mm flat blade, 5.0 mm above the panel), caps Sifam LK110 tang 01 (8.0 x 1.2, socket 4.0 deep: 1.0 mm
  above the panel; the Delta's "SIF low profile" knob; black LK111 01 with a white line (KC2, 2026-10-25;
  coloured bodies are Sifam made-to-order, MOQ 1000); sample-check the 1.2 socket on a real blade). Rejected after
  research: the AP 4 mm-fork audio codes (not sold, factory MOQ ~800), ALPS RSA0N (T-bar lever, sits too low), TT PS100,
  Song Huei, Penny+Giles; no stocked 100 mm A10K fader with a 4 mm lever exists. Panel slot >= 108 x 1.3 (model 110 x 2.4).
- VCA (decided 2026-10-19): Sound Semiconductor SSI2162 for the bus compressor (sidechain
  rescaled 6.1 → 33 mV/dB; THAT2181 backorder route rejected) and as a plug-in module for the
  strip VCA option.

## Added 2026-10-28 (after the move; the one-liners were in CLAUDE.md, since 2026-11-11 in `docs/decisions_summary.md`)
- Insert jacks tip = send, ring = return, console-wide (D1, `docs/reviews/delta_crosscheck.md`, decided by Ruslan 2026-10-28; strip
  spec §7 / 16.4, master spec §4, `docs/studies/delta_clone_comparison.md` §2). The Delta is wired the other way round everywhere
  (ring = send: ED3344A JSK2, ED2780 sht 2 JSK1, manual p.124 / 128); no document had recorded ours and it was never
  decided (gen.py's `{'T': 'SEND', 'R': 'RET_RAW'}` followed the common convention). Kept because electrically the
  two are identical (75R build-out, 47K bleed, the normalling works both ways), so only which cables fit is at stake:
  tip = send is what the commercial insert lead (TS marked SEND on the tip), Mackie, A&H, Yamaha, Behringer and the
  later Soundcraft (Spirit, Ghost) use; ring = send serves Delta-era looms only. Switch (a T / R swap in four
  generators) only if Delta-wired looms or a ring = send patchbay are to be reused. Panel legend "INSERT tip = send" at
  the next panel regeneration.
- Soft mute topology (D3 / D11, 2026-10-28, documentation only): ours is two shunt J112s in a 4K7 ladder into a
  follower with one 220K / 100n ramp from the key, not the Delta's series J112 into a virtual earth plus a shunt J112
  with a cap-isolated source and a MUTE / MUTE-bar inverter pair. Kept: no series FET and no remote-mute input to
  drive; depth (86 dB simulated vs 100-110 dB) is measured at the jig (CS8); the Delta's cap-isolated shunt source is
  the fallback for RV5's DC on the fader top. `docs/studies/delta_clone_comparison.md` §2 and `console_survey/delta.md` T7 had
  called it "the same circuit"; corrected.
- XLR shells on CHASSIS (2026-10-28, `docs/reviews/project_review.md` §2 minor items): the NC3MAV / NC3MAH footprints' shell pad G
  had no symbol pin, so the master jack board's J3-J5 and the jig stub's XLR shells were unconnected although master
  spec §7 said "shell to chassis"; with anodised panels they would have floated. Project symbol `XLR3_Shell` (KiCad's
  XLR3 plus pin G) with G on CHASSIS in `master_lib` / gen_master.py / gen_jig.py; nothing moved on either board.
- Resistor film TF1 (signed off by Ruslan 2026-10-29, `docs/proposals/thin_film_proposal.md`): every plain 0805 resistor up to 1M is
  Yageo RT0805FRE07 thin film (1 %, 50 ppm/°C, 0.125 W, 150 V) by the sourcing rule in `order_bom.py`; RC0805FR thick
  film stays above 1M (DC positions, no thin-film part) and as the fallback for a value out of stock; the anti-surge
  ERJ-P06 positions (build-outs, DRV loop 22R, feeds, rude-solo 3K3, PSU ADJ), the 2512 2R2 and the fusibles keep
  their parts. Why: thick film's voltage coefficient is a measurable third-harmonic distortion near full swing in
  every feedback / EQ / summing resistor of 24 channels, its drift and tempco are 2-4× worse, and the Delta's own
  resistors are metal film 2 %; the noise argument does not apply (no DC across the audio resistors). ~€80-150 over
  the console. Rejected: thin film only in the ~20 full-swing values (a list to maintain for ~€30), deciding on the
  jig's THD (the fear is about the part class, not a number); MELF (Ruslan, 2026-10-29, "so no MELFs"): the same
  metal-film physics as the thin-film chips, better only in pulse energy, power and voltage, none of which this design
  needs (the pulse positions are the 188 anti-surge parts, where the film type cannot show: < 1 % of the signal across
  a build-out, the 22R inside the DRV135 loop, the rest DC); it would cost a footprint change on every plain resistor
  (MicroMELF +12 % courtyard, MiniMELF +77 %), so a full re-placement of every board, round bodies in assembly and
  3-10× the price (~€400-600).
- Strip v5.7 / master v0.14 (signed off by Ruslan 2026-10-29, `docs/proposals/clicks_followup_proposal.md` RV3b / RV9b, from the
  independent review of the clicks batch): strip R143 47K from DO_R to AGND and D23 BAV199 on DO_R at CN3, so the
  direct out's ring has the DC bleed and the clamp the tip has (RV3's C107 had left it with neither: phantom would have
  charged the 25 V cap to ~48 V; with the clamp 17.7 V as C52); master R240 4K7 from the relay driver Q1's base to
  GNDD: with −V lost, −VL sits at ~+0.5 V and the comparators' low output is referenced to it, so the base saw
  0.65-1.0 V and a closed relay could stay held at 11-21 % of its coil current at the LM393B's V_OL corner; divided 2:1
  the coil current is 0.2 µA, the 2.80 s close unchanged (`sim/review/clicks/mute_rbe.cir`, `sim/mute.cir` v5). Both
  made last and placed by moves_only (D23 beside D22, R143 beside C107, R240 under Q1), nothing else moved. Strip 946
  pins / 329 parts, master 1820 / 632. Bench item: open the −V wire with the relays closed.

## Added 2026-11-04
- Second sources for what held up stage A (signed off by Ruslan 2026-11-03, `docs/proposals/second_source_proposal.md` SS1-SS3; read at Mouser
  2026-11-03). Nexperia's small-signal diodes went to zero stock with 53-week lead times, BAV99,215 among them since 28 Oct.
  - **SS1, same part in other packing, order lists only (`ORDER_AS` in `order_bom.py`; the schematics keep the first code, so a line
    goes when stock returns):** OPA1612AID tube for the AIDR reel (not OPA1612AIDRGR, which is SON-8), BAV199,235 for ,215,
    DG413DY-T1-E3 for -E3.
  - **SS2, other maker on the same footprint:** Diodes BZX84C5V1-7-F, Diodes BAV99-7-F, onsemi MBR140SFT1G for PMEG4010CEH (strip D16 /
    D17, group D5 / D6; the feet land on the D_SOD-123F pads; `rail_loss.py mbr` holds a dead rail to ±0.36 V, 0 mA, at its maximum
    Vf; more reverse leakage, about 10 mA across the console's 56 diodes in the tub by estimate), Rubycon 63ZLH47MEFC6.3X11, Panasonic
    EEU-FR1E221 (25 V against 17 V rails; the 35 V Rubycon 35ZLQ passed over because its pitch couldn't be confirmed).
  - **SS3, the keys:** PVA2 EE H1 is due 2027-03-01 and nobody else makes this footprint. H3 is in stock at the same price, with the
    same pads and latching read from low-resolution drawings (check on a sample) and PV caps fit only H1 and H3. Phase 1's bench strips
    take H3 (`BENCH_KEY`), the console stays H1, and check 3's samples stay H1 because H3 can't settle the cap clearance or panel stack.
  - **R64 on the bench strips (2026-11-04, TF1's stated fallback, no sign-off needed):** Yageo RT0805FRE071K5L is at zero stock, 9,942 due 2027-01-26, so phase 1 orders
    RC0805FR-071K5L. R64 is in the LF bell's signal path, so a measured distortion figure there is on thick film; the N1 A/B compares the same strip with itself and isn't affected.

## Added 2026-11-09

- **Published.** `cozycactus/goa-console` is public, from a filtered copy of the history: `ref/` and `docs/img/delta_d201_top.png` (Soundcraft, Mackie and API copyright) are out of all 227 commits and the commit email is GitHub's noreply address. The old private repo is `goa-console-archive`, kept as the backup with those documents. Rejected: rewriting the private repo and flipping it public, because GitHub can keep serving force-pushed-over commits by hash; a new repo never held them.
- **Licence.** CERN-OHL-S-2.0 over the whole repo. Rejected: MIT on `tools/`, because the generators there hold the design itself (the netlists in the `P(...)` calls, the drawings, the placement), so MIT would have let anyone take the design without the reciprocal terms.
- **Repository layout (RV12's second step).** 57 proposals, reviews, studies and build notes moved to `docs/{proposals,reviews,studies,build}/`, BOM exports and order lists to `bom/`, schematic PDFs to `pdf/`. Staying at the root: the five live specs and `routing_guide.md`, because the generated schematics and DRC rules name them; and each board's `.kicad_sch` / `.kicad_pcb` / `.kicad_pro` / `.kicad_dru` / `.net` / `_intended.json`, because KiCad resolves the library tables and sheets per project and every tool assumes the flat root, so a per-board tree would rewrite the whole toolchain just before routing. Code strings that end up in generated files (`layer_study.md`, `frame_proposal.md`, `thermal_study.md`, `tub_proposal.md`, `offboard_bom.md`, `met1_ret1_review.md`) keep the bare name, so no design file was regenerated.
- **One folder per board (2026-11-09, reverses the previous bullet's "stay at the root" for the KiCad files).** Ruslan asked for a shorter root after the docs moved, and the best moment is before routing starts: all nine projects now live in `boards/<name>/` (schematic, board, `.kicad_pro`, `.kicad_dru`, `.net`, `_intended.json`, `_parts.json`, the hierarchical `*_sheets/`), the root keeps 13 files. Why it works: each folder carries its own `fp-lib-table` / `sym-lib-table` pointing at the shared libraries in the root (`${KIPRJMOD}/../../goa-console.*`), the 3D model paths use the same prefix (`tools/footprints.py`, `tools/placer.py`), and the generators write the jack boards as sibling folders (`schgen.sibling_sch`). The five live specs and `routing_guide.md` stay at the root. Checked by exporting every netlist again: all nine are identical to the pre-move netlists except the library path line in four of them. Cost: ~45 scripts changed their paths; commands now name `boards/<name>/<file>`.

## Added 2026-11-11

- **Jig bus headers turned (Ruslan, 2026-11-11; `tools/place_jig.py`, test jig spec v0.11).** Drawing the jig on a bench (`tools/jig_3d.py`) showed that the master stub and the load board had their 34-way header with pin 1 at the far end, while the strip, the group and the master all have it at the fader end (bottom side, y 345.64). A flat ribbon keeps conductor 1 on one edge, so a jig board had to lie turned by 180° or the ribbon had to take a half twist; the console itself has no such twist. Changed, since neither jig board is routed: the stub's CN2 turned by 180° on its own pads (one part changed), the load board's CN1 moved to the right edge with pin 1 at the front (10 parts changed: the header, the spade CN2, R1, J1, the three 1 nF jumpers and their caps). The spade, the 10 Ω ground-cancel tap and the dummy-load terminal went with the header, as on a strip, so GCANCEL is 26 mm (a header on the far edge alone left it at 118 mm) and the dummy load's 1 A returns at the header instead of across the board's ground. Rejected: leaving the boards and twisting the ribbon (works, but the ribbon is the thing under test); turning the load board by 180° on the bench (its legends then read upside down). Order on the ribbon: load board, strips, stub.
- **Strip jack-board link: CN5 turned (Ruslan, 2026-11-11; `tools/place_strip.py`, strip spec 16.4).** The 3D model drew the 10-way link with quarter twists, which hid a pin-order fault: a 45° fold turns a flat cable over, and with CN5's pin 1 at the front end and CN3's at the right end the spec's "one 90° fold" lands the stripe on CN3's left end. As first placed the cable needed a fold away from CN3 plus a double-back, three layers under the jack board. CN5 is turned by 180° instead, so one fold fits. Turned on its own pads, the footprint's pin-1 arrow ran over the board edge (two new silkscreen warnings; the old comment in `place_strip.py` gave that as the reason for the first orientation), so the header also moved 0.5 mm in: pins at x 30.5 / 33.04, the arrow 0.27 mm inside the edge, 0.28 mm between its courtyard and the standoff holes'. Rejected: turning CN3 on the main board instead (the BAV199 clamps and the shortened input nets sit round its pins; the jack board has eight parts); leaving the cable to leave CN5 outwards (the fold would lie under the neighbouring module). `console_3d.py`'s `link_ribbon` now takes the fold count from pin 1 of the two headers, so the drawing can no longer hide this.
- **Strip jack-board link: CN5 across, no fold (Ruslan, 2026-11-11, replaces the bullet above the same day).** Ruslan asked why the header isn't simply turned so the cable runs straight, and corrected my objection: the panel drawings have not gone to any maker, so moving a standoff costs only a regenerated drawing. Two placements were tried in a copy outside the repository, each with DRC and the panel checks: A, the header at the bottom edge with only H2 moved (3.6 mm off CN3's line, J1's sleeve path unchanged at 24.4 mm), and B, the header in the middle band with both standoffs in the bottom band (1.7 mm off, the sleeve path 29.6 mm). B chosen: the point is a cable that lies without side strain, and 5 mm more of wide CHASSIS copper is small beside the 24 mm standoff it leads to. It does change E5's figure, so it is recorded here and in the routing guide. Neither variant reaches CN3's line exactly: J5's peg and tip pin are in the way; only moving CN3 on the main board would, and that was not tried. Why a straight cable at all: the fold worked on paper, but it is made by hand on 24 cables and can be folded the wrong way, while a straight cable between two headers with pin 1 on the same end can only be made one way. Applied: `place_strip.py` (CN5 `29.5 25.4 90`, H1 `21 36`, H2 `32 36`), `panels/strip.dxf` and `strip_holes.csv` regenerated (the two stud positions), `console_3d.py`'s `link_ribbon` draws the straight run and asserts pin 1 on the same end.
- **One record per change; the decision one-liners out of `CLAUDE.md` (Ruslan, 2026-11-11, to spend fewer tokens).** `CLAUDE.md` is loaded into every session; 11.5 KB of its 25 KB was the one-line decision list, now `docs/decisions_summary.md` (text unchanged), read before any design change. And a change is now recorded once, here, with its reason, the rejected options and the check results; the specs, the summary and the state table get only the fact that changed. Before, one change was written up in five to seven places (today's three took about a third of the session's output). `docs/verification_log.md` stays for check runs that belong to no decision. Also in `CLAUDE.md`'s rules: one topic per session, numbers before pictures, long tool output into a log.
- **Group jack-board links: CN1 turned, two folds and a strain-relief wrap per cable (Ruslan, 2026-11-11; `tools/place_group.py`, placement only, unrouted).** The group's two links were checked as the strip's was, from pin 1 of the four headers read with pcbnew. All four lie along the boards, bottom side, so a cable leaves sideways and needs two folds; a fold swaps travel and stripe directions, (t, w) -> (w, t) or (-w, -t), which fixes the side a cable must enter the main header from. Main board: CN3 (2 × 8) pins x 4.72 / 7.26, y 190.65-208.43, CN4 (2 × 5) x 28.23 / 30.77, y 190.65-200.81, pin 1 of both at the jack end. Jack board as first placed: CN1 (2 × 8) pins x 31.0 / 33.54, y 24.52-42.3, CN2 (2 × 5) x 19.9 / 22.44, y 28.84-39.0, pin 1 of both at the fader end.
  - **10-way, CN2 -> CN4: right as placed.** Out of CN2 to the left, down the board with the stripe on the left edge, into CN4 from the left; 185 mm between the socket centres. The run slants 3.5 mm (1.25°, the creases a little off 45°) so its second fold clears CN3's socket.
  - **16-way, CN1 -> CN3: wrong as placed.** Its two two-fold routes put the run 17.3 mm (at CN3) or 17.6 mm (at CN1) outside the board, under the next module; inside the module it took a fold away and a double-back. **CN1 is turned by 180°**, pin 1 at the jack end like CN3's, and sits 0.5 mm in (`'CN1': (33.04, 24.52, 0, 'B')`, pins x 30.5 / 33.04; on its own pads the pin-1 arrow ran over the board edge, three silk warnings, as on the strip). Now: out of CN1 to the left, down the board with the stripe on the right edge, into CN3 from the right; 192 mm between the socket centres. So the two jack-board headers have pin 1 at opposite ends, because CN3 can only be entered from the right and CN4 only from the left.
  - **The dress (computed, not yet tried on a cable).** Neither cable can lie in the sockets' ribbon plane (9.4-10.3 mm under a board; socket cover bottom 12.9): on the jack board CN2's socket is 4.6 mm from CN1's, in the 16-way's way out; on the main board the two sockets are 17.5 mm apart, CN4's overlaps the 16-way's fold by 2.82 mm, and C81 (33 µF, 11.5 mm tall) and C82 (2.2 µF film, 13 mm) stand in the gap, 3.9 mm from CN3's socket and 5.0 mm from CN4's. So the cables take the Würth sockets' strain-relief wrap and lie one cover lower: the 16-way leaves CN1 on the right and CN3 on the left and is doubled back under each cover, the 10-way the same at CN4 (leaves on the right); the 16-way lies under the 10-way all the way. 3.0-5.5 mm of board beside each socket for the wrap. C82 at 13.0 mm touches a cable at 12.9. Cut lengths about 230 mm (16-way) and 210 mm (10-way); cut the first one long.
  - **Rejected.** Turning CN3 on the main board instead (the same pin order, but the CS4b clamps sit round its pins; the jack board has 11 parts). A header across the jack board for one fold or none, as the strip's CN5: probed every 0.25 mm with the placer's rules, a 2 × 8 fits nowhere even without the standoffs, a 2 × 5 only at centre x 24.6-26.7 where one fold into CN4 needs x <= 20.15. Swapping CN1 and CN2 (the 16-way's run 2.15 mm outside the board). Turning CN2 as well (its cable would leave through CN1's socket and slant 10.4 mm). Moving CN3 / CN4 apart or across on the main board with C81 / C82 kept out of the gap, which would let the cables land without wraps: it re-places 292 parts and the measured trace table behind the group's stability runs, for four modules; not trialled.
  - **Checks.** Placer run on the jack board alone (the main board's file byte for byte the old one); placement diff against HEAD one part, CN1 `31 42.3` -> `33.04 24.52 180`. Read back: pin 1 SUB_SEND (33.04, 24.52), pin 16 GNDA (30.5, 42.3), courtyard 0.61 mm from CN2's. DRC 28 violations, the same 28 as before (the NJ6FD-V's own), 0 parity. Manhattan MST of the jack board's nets 912 -> 811 mm (SUB_SEND 43 -> 23, SUB_RETRAW 31 -> 16, Return_RR 35 -> 15, Return_RT 28 -> 12, S_ON 45 -> 34; A_ON 19 -> 20). `netrules.py group_jack_board`, `check_all.py --full` 72 / 72 (296 s), the three `order_bom.py` runs leave `bom/` unchanged, `render/group.json` re-exported (CN1 only). The master's 40-way link read at the same time: its CN1 and CN5 both lie across, pin 1 at x 15.0 on both, so no fold and no fault. The model draws this dress since the same day: `cable.folded_link` (new) works the route out from pin 1 of the two headers by mirroring the stripe in each crease, and `console_3d.py`'s `link_ribbon` uses it for two headers along the boards (`GROUP_DRESS`: which cable is wrapped where), so the build stops on a header with pin 1 at the wrong end; the quarter twists are gone. Checked without Blender from `render/group.json`: both cables inside the board (x 0.78-36.99), the stripe on the pin-1 side at all four sockets, the 10-way 2.0-3.5 mm above the 16-way along the run and 0.20 mm clear of it at the main board's fold, the placement before the turn refused, an unwrapped 16-way refused. Centre-line lengths in the model 217 mm (16-way) and 198 mm (10-way). The group module alone built in Blender 5.2.2 and one small view rendered (`render/group_links.png`); the console's blend and renders not rebuilt.
- **Group jack-board links: all four headers across, no fold (Ruslan, 2026-11-11, replaces the bullet above the same day; `tools/place_group.py`, `tools/placer.py`, placement only, unrouted).** Ruslan pointed out that two folds and a wrap per cable is not a straight connection, and that straight ribbons are always better: a straight cable between two headers with pin 1 on the same end can only be made one way, and eight of these are made by hand. A first trial in a copy showed that the jack board is easy and the main board is not; this is the main board worked out, in a copy outside the repository, and applied after sign-off.
  - **Jack board (three parts).** J3 (AUX OUT, alone in its row) 3 mm up, row y 31: a header across needs a pad-free band of 10.2 mm and the 22 mm rows leave 7.63. CN1 (16-way) centre (16.0, 43.4), CN2 (10-way) centre (26.6, 25.0) in the slot beside J3, both `90, 'B'`, pin 1 on the right end as the strip's CN5. The panel's AUX OUT hole moves 3 mm (`panels/group.*` regenerated, `panel_fab.py` 0 problems).
  - **Main board (46 of 298 footprints).** CN3 across at centre (16.0, 183.5), CN4 at (26.6, 204.25), pin 1 right, on CN1's / CN2's lines, so every pin pair has the same x (0.00 mm offset, pin n to pin n on all 26, read from the placed boards). The packing is kept as it was: the two headers are still packed along the board and `LINKS` (placer `moves`) then lays them across and re-seats only what they, their pin-1 arrows and the cables' keepouts displace. Moved: U12 3.0 mm down and U4 6.75 mm up (both stood on the new header pads), eight tall capacitors, the 14 CS4b clamps to the new pins, and 20 small parts of U12 / U13 / U15 / U4 / U9 (R119 / R120, C76, R55 / R57 and R21 among them). The small parts went to the free spot nearest to their own pins, found by a probe with the placer's rules; the tall capacitors to the few spots free on both sides, chosen by hand: C80 / C82 / C81 in the column CN3 left, C62 beside U9, C56 on C55's spot, C55 where C61 stood, C61 and C22 by the pan row. CN4 is at y 204.25 and not 205 because 0.75 mm more lets a 33 µF can stand between it and C88 / C21 (the run between the two sockets is then 14.75 mm).
  - **The cables.** The 16-way is the short upper one (140.1 mm between the socket centres, cut about 160 mm); the 10-way (179.25 mm, cut about 200 mm) passes under CN1's and CN3's socket covers and rises 3.7 mm in 14.75 mm into CN4. The jack board's ribbon plane is 12.5 mm lower than the main board's, so each cable comes up into its socket over its last centimetres. `placer.py` got a keepout with a height for that room (`keepout` with a sixth field, `heights` = seated maximum per footprint: 100 µF 10 × 16 can 17.5 mm, 33 µF 13.0, 10 µF 12.5, 2.2 µF film 13.0, the 100 µF and the film from distributor listings): under the 16-way no 100 µF can for 30 mm before CN3's socket and nothing over 9 mm for 17.5 mm; under the 10-way where it runs alone no 100 µF can for 30 mm and nothing over 9 mm for 7 mm (it lies 3.7 mm lower there); nothing over 9 mm between the two sockets. The packer keeps the parts it places out of such an area, a move or turn into one is refused, the finished board is checked once more, and a missing height table, an unknown side or a tall footprint without a height stops the run. The distances are a model of the cable's shape and have not been tried on a cable: both cables must be cut with about 10 mm of slack (a taut 16-way would bear on C14 / C20, unchanged, 38-49 mm before CN3), and both must be tried together on real boards before boards are ordered.
  - **What it costs.** The board has almost no spot left where a through-hole part is free on both sides (a scan found them only between the pan row and the routing rows), so three coupling capacitors stand far from where they were: C55 59.6 mm (RT_R 24 → 98 mm, RT_PRER 94 → 169), C61 54.7 mm (RT_BL 70 → 130, beside the routing resistors it feeds), C22 65.5 mm (S_ON 50 → 85; it is inside U4's sense loop, 46.9 mm from pin 2 against C21's 22.8, were 33.8 / 16.0). C56 is 16.3 mm from U9 pin 3 (was 3.8) and C62 2.9 mm from pin 5 (was 16.5): only one film fits beside U9. One new line in `emc_check.py`'s closest couplings: U9A+ 4.9 mm from D3's LED net at R68, on the other side of the board. The group's placed-trace table and TI-model stability runs were repeated the same day (below).
  - **Rejected.** Letting the packer re-place with the headers fixed across: 156 parts move (11 op-amps) and C0G caps stand up to 56.6 mm from their pins before any fix-up; with every op-amp held as well, 193 parts and 15.5 mm. The headers further down the board (CN3 at y 188-192, CN4 beyond the standoff H3 at 223.5 or more): seven tall capacitors displaced, two 100 µF and the high-impedance film C88 among them, less room for them and cables 16-19 mm longer. CN4 at y 205: C55 misses its spot by 0.5 mm and goes to y 281. A blanket 30 mm keepout for everything tall: it closes y 150-210 at nearly the full width. The jack board's mirrored variant (10-way as the near cable): its keepout between the sockets covers the column CN3 left, the only free through-hole room. C22 near U4 in C55's place: C55 then stands about 125 mm from its spot (still the swap to make if the DRV135 loop's symmetry turns out to matter). Turning the moved resistors by 180° (`ratsnest.py`): every one makes the crossings worse.
  - **Checks.** Placement diff against HEAD: main board 46, jack board 3 (J3, CN1, CN2). DRC main board 0 violations, jack board 28, the same 28 as before (the NJ6FD-V's own); 0 parity issues on both; every footprint linked (292 / 292, 11 / 11). Placer report, before → after: decouplers median 2.9 → 2.7 mm, max 5.1 → 4.4, over 5 mm 1 → 0; high-impedance inputs median 7.5 → 7.0, max 20.2 → 20.2, over 6 mm 26 → 22. C0G caps on op-amp inputs worst 6.1 → 6.1 mm (C76 0.0 → 3.3: CN3's body lies under U15's pin 3). Clamps, pad to header pin, 8.2-20.2 → 2.1-9.5 mm; R119 / R120 to U4's output pins 1.7 / 8.3 → 0.2 / 0.9. Manhattan MST of the 159 signal nets 9952 → 9995 mm, the 14 link nets 1719 → 1556, U12's nets 88 → 101, U4's 270 → 290; ratsnest crossings 1752 → 1822; jack board 509 → 615 mm (610 before the CN1 turn). `netrules.py group` / `group_jack_board`, `check_all.py --full` 72 / 72 (267 s), the three `order_bom.py` runs leave `bom/` unchanged, `render/group.json` and `docs/escape/group_*` regenerated (`escape_plan.py` wrote them under `boards/group/docs/escape/`, its path predates the boards' folders; moved by hand). `console_3d.py` takes the strip's straight branch for both links (pin 1 asserted, the 10-way 4 mm lower; the dip under each socket is not drawn); the blend and the renders not rebuilt. Reviewed by Codex Sol, DeepSeek and Grok before the apply (Gemini's quota was exhausted): the pin mapping confirmed on every pad; taken from them, the keepout's refusals and the 30 mm for the 100 µF cans under the 10-way; left open, the cable trial (the stability runs followed, next sub-bullet).
  - **Stability on the moved board (2026-11-11, ngspice 46, TI's OPA161x + OPA1656, `.options itl1=500`, 0.08 pF/mm).** `sim/review/group/mst_all.json` re-measured from the placed board (48 of its 179 nets changed; the method checked first: from the old board it gives the old table byte for byte), then the five sweeps as on 2026-11-04: 222 states, 1835 unit results, none without data, 2434 s. `ins` and `bus` unchanged (worst 65.3° U2A, 56.8° U1B with the ferrite shorted). `pots` worst 59.7 → 60.1° and `ret` 59.1 → 59.5° (U14B both); the followers 59.5-60.3° (were 59.1-60.9). The units whose output nets grew lose margin: U8B (RT_R 24 → 98 mm, C55) 66.1 → 61.9°, U9A (RT_BL 70 → 130 mm, C61) 68.6 → 65.9°, U12B (RT2_R, C81) 64.9 → 63.4°; U3B gains, 73.6 → 76.0° (S_PANL shorter). With +22 / +47 pF on every long output net (`loads`) the worst is now U8B at 45.8° where it was U6B at 46.1°, U9A 48.8 → 47.2°, U12B 47.9 → 46.9°, peaking at most 2.76 → 2.99 dB (U9A). Not covered: the DRV135s are not in this deck, so C22's place in U4's sense loop is not simulated.

## Added 2026-11-13

- **Footprint links checked as KiCad pairs them (Ruslan, 2026-11-13; `tools/check_links.py`, `tools/check_all.py`, a tool change, no board change).** KiCad lists a multi-unit part once, from the first page in the hierarchy that holds one of its units, with that page's units only (`eeschema/netlist_exporters/netlist_exporter_base.cpp`, `findNextSymbol`), in an order set by the order the page's R-tree yields them: the larger uuid of the first two yielded comes first, the smallest last (`netlist_exporter_xml.cpp`, `makeSymbols`). Update PCB writes a footprint's path with the first-listed unit, but pairs a footprint with any unit of its symbol on its sheet (`pcbnew/netlist_reader/board_netlist_updater.cpp`, `UpdateNetlist`; the same rule as `NETLIST::GetComponentByPath`). So a drawing edit on that page can change the first-listed unit of a part listed with three or more units, with nothing changed in the circuit or on the board: the readability edits of 2026-11-12 (`docs/verification_log.md`) did it for strip U9 / U10 (DG413, five units on sheets 15 / 16) and group U3 (OPA1612, sheet 04). `check_links.py` compared the first unit only, so it would have reported the three unlinked once the `.net` was re-exported, and `check_all.py`'s test of the committed `.net` compared pins and nets only. 23 parts are listed with three or more units (strip U9-U11; group U3, U6, U13; master U1, U3, U6, U15, U20, U22, U31, U32, U44; the jig stub's U1-U7 and U9); a part listed with two cannot move (its larger uuid always comes first), nor can master U34, U35, U38, U39, U41 and U42, which have four units on one page but are listed from the page that holds their power unit alone. KiCad's editor can also list another first unit than kicad-cli, depending on the pages it has shown: showing a page re-inserts its symbols into the page's R-tree, and its global labels while inter-sheet references are shown (`sch_edit_frame.cpp` `DisplayCurrentSheet`, `schematic.cpp` `RecomputeIntersheetRefs`); not tried in the editor, but kicad-cli emulations of it moved master U20, U31 and U32, or group U3 and master U31, depending on the emulation. Now `check_links.py` fails when the footprint with a symbol's reference is missing or its path names no unit of that symbol on its sheet (KiCad's pairing rule, per reference): the break the check was made for on 2026-10-26, where Update PCB, pairing by path unless re-link by reference is ticked, would not find the footprint, would add a second one for the symbol and clear the old one's path (or delete the old one with 'Delete footprints with no symbols' ticked; tracks stay either way). A path naming another unit is linked and printed apart, 'first unit moved (Update PCB re-points)', which `check_all.py` shows on its footprint-links line; its committed-`.net` test also compares each symbol's sheet and unit set now, not their order, so a part that changes page shows (tried: without `pages['newpage']` 135 strip parts change page, which the old test passed while `check_links.py` read the stale `.net`). A `.net` stale only in unit order still passes, and `check_links.py`, which reads the committed `.net`, then shows no moved unit either: the order no longer decides a link, and the moved unit shows once the `.net` is re-exported, as `CLAUDE.md`'s loop does after every generator run. Rejected: re-running the strip and group placers so that the boards take the new first units (tried in a scratch copy: positions, sides, pads and nets the same, but the strip and group board files rewritten with new footprint uuids, 79 k and 72 k changed lines by git, the group jack board's too, and so again at every such drift; the placer refuses a routed board anyway); rewriting the three paths in the board files as text (a hand edit of a generated file); bringing the old unit order back by drawing (for U3 a four-way junction comes back, and any later edit on the page can move it again). **Checks:** in a scratch copy, a path on another sheet (U3), one naming an unknown uuid (R1) and a flat `/uuid` path fail, exit 1, and a path naming another unit passes as moved; the nine boards 1534 / 1534 linked, first unit moved on strip U9 / U10 and group U3; `check_all.py --full` 72 / 72 (macOS, 355 s). Brought into the repository 2026-12-31, after the SR2-SR6 redraw (PR 1-7): the part names above are those of the 2026-11-13 drawing; on the merged one a fresh export moves the first unit of strip U9 and group U6 / U11, which the old check reported unlinked (328 / 329, 290 / 292). `check_all.py --full` 72 / 72 again (macOS, its commands run in parallel).

## Added 2026-12-31

- **Master v0.15: the output mute in the schematics and on the board (signed off by Ruslan 2026-11-13, applied 2026-12-31 on his go-ahead; `docs/proposals/output_mute_proposal.md`; placement only, unrouted).** A PhotoMOS in series with each main / mono / C/R leg does the switching and K1-K5 only hold the muted line at ground; the phones mute on two TLP3555A with a latched guard. The circuit and its values are in the master spec §8 and §21, the reasons and rejected options in the proposal's sections 14-17.
  - **End-to-end run first, as section 17 asked** (`sim/review/output_mute/om_e2e.py`, `om_e2e.out`; TI's DRV135 model, relay bounce, Q1 at minimum hFE, strict corners, the real crowbar, a common return impedance). Console silent, 30 supply faults: no contact overlap, largest step at a jack 2.7 mV differential, PhotoMOS open 0.04-0.29 ms after a crowbar. Four cold starts, one supply 100 or 300 ms late included: ≤ 0.1 mV main / mono, 1.7 mV C/R. Phones, 22 runs: open 0.3 ms after a crowbar (1.4 ms at the slowest corner), the amplifier moves after 7.9 ms; the jack sees 6-7 mV. With programme the DRV135's own step stays (up to 0.27 V main, 0.55 V mono at 50 Hz, +20 dBu), as the proposal says. A common return impedance shows up to 0.4 V common-mode with ≤ 2 mV differential.
  - **Changed against the signed text, with reasons:** coil resistors 560R → 390R (a +10 % coil at 85 °C needs up to 16.3 V with 560R, the lowest normal bus is 16.0 V; 15.1 V with 390R; a relay that stays in now shorts its own output); QG's lower gate resistor 470K → 1M (more gate drive; the value simulated); the phones string 1K69 → 1K5 (≥ 5 mA in the LEDs at the lowest bus). Q1 is a BC817-40, the re-sizing section 17 asked for.
  - **Rejected: a coil monitor and bus qualifier** (about 25-30 parts). It would catch an open coil, whose effect is one output shorted to ground at 85 mA pin current, the stress of a shorted cable; it doesn't see a stuck armature, and its own faults could mute the mains. The run's default drive is the one drawn.
  - **Placement:** `place_master.py` `OMUTE` (moves only) at spots found with `freespot.py`'s rules for the shortest runs. The packer would have re-packed parts because the relays' NO pins and Q1's emitter changed nets, so `placer.py` got `unseen` / `pack_as`: it reads those pins as before, the pads carry the real nets. Cost: MAIN_R_XP / XN 86 / 69 → 137 / 112 mm (U46 has no nearer free spot), RLY_DRV 204 → 249 mm, PHO_L / R 159 / 165 → 215 / 210 mm.
  - **Checks:** old against new netlist: 63 parts added, none gone; changed values R46-R48, R127, R128, R55, Q1 only; changed pins K1-K5 4 / 5 (now open) and Q1's emitter only; jack board unchanged. verify 2007 pins, 0 mismatches; ERC 0; placement diff exactly the 63 new parts; DRC 0 violations, 0 parity; 695 / 695 linked; sim_console 108 / 108 (PhotoMOS at their typical on-resistance); `check_all.py --full`, run in parallel parts, 71 / 72 (panel_fab needs the macOS Arial Narrow; panels unchanged). TI-model stability was not repeated: no op-amp or feedback net changed except the longer PHO runs, which sit behind the 2R2.
  - **Open:** `render/master.json` re-exported on the Mac (this container has no 3D models); the AQW212S's LED polarity on a sample (Panasonic's drawing could not be opened); R55's final value after the two LRS-150-24s' skew is measured; whether 0.5-1.4 J before the phones mute opens is safe for headphones; about +0.04 A on +V (console ≈ 3.35 A typical, worst corner ≈ 4.58 A, was 4.54 A).
- **Master v0.16: the output mute stays on the phones only; no switch in or across main, mono and C/R (Ruslan, 2026-12-31; replaces the line-output part of the decision signed off 2026-11-13 and applied as v0.15 the same day; placement only, unrouted).** Removed: K1-K5, the five AQW212S (U45-U49), their coil and string resistors, diodes and the break-before-make switch, 30 parts (K1-K5, R46-R48, R127, R128, D4-D6, D20, D21, U45-U49, R241-R243, Q7, Q8, R246-R249, C198). Between the DRV135 and the jack only its 10 µF NP and 22R are left in series, both inside the Sense loop; the BAV199 clamps of CS4b stay across the line.
  - **Reason:** Ruslan wants nothing extra in the signal path. Of the reference consoles, the 19 whose output circuits were checked have no protection in series with a line output; the Soundcraft Series Two uses the DRV135 without a mute.
  - **Accepted risk (calculated, not measured):** with two independent LRS-150-24s a step of about 0.4-1.9 V on main when the supplies start apart or one fails (proposal sections 8, 9.6 and the "neither" columns). Rule instead: monitors and power amps on last, off first; it does not cover a supply fault during use.
  - **Why the phones keep theirs:** the amplifier is DC-coupled to the jack, so with one rail gone about 1.5 V DC would stand on the headphones. The two TLP3555A with the latched guard, and QG, are unchanged.
  - **Rejected:** relays to ground only (with programme the DRV135 drives a short and heats, a stuck relay can destroy it); reserved relay footprints on the line outputs (the same risk, for a part nobody plans to fit); keeping R55 4M7 (it waited out the main outputs' tails; at 2.8 s the phones amplifier has ≤ 0.01 mV left to settle, the same as at 7.7 s).
  - **Changed values:** R55 4M7 → 2M2 (phones open 2.9 s after a cold start, 3.1-3.3 s with one supply 100-300 ms late); Q1 BC817-40 → MMBT3904 (RLY_DRV carries the phones string alone, about 8 mA). Console +V falls by ≈ 0.09 A to ≈ 3.26 A typical, ≈ 4.49 A worst corner (calculated).
  - **The control without the removed part** (`sim/review/output_mute/om_phones_only.py`, 35 runs, 0 failed): open 0.3 ms after a crowbar or shorted pass element (1.4 ms slowest corner), the amplifier moves after 7.9 ms or more, jack ≤ 7.1 mV; no false trip of the guard at a cold start.
  - **Placement:** the removed parts' space stays free and no other part moved. The packer would have closed the gaps, so `placer.py` got `ghosts` (outlines kept for removed parts); `retired()` in `master_lib.py` leaves the removed references unused, so nothing is renumbered.
  - **Checks:** old against new netlist: 30 parts gone, none new; values changed on Q1 and R55 only; nets _XP / _XN merged into _P / _N, the jack board changes net names only. verify 1885 pins, 0 mismatches; ERC 0; placement diff exactly the 30 removed parts; DRC 0 violations, 0 parity; 665 / 665 linked; sim_console 108 / 108; `check_all.py --full`, run in parallel parts, passes except panel_fab (it needs the macOS Arial Narrow; panels unchanged). The escape plan was re-run on this placement. TI-model stability was not repeated: the drivers lose a series switch, no feedback net changed.
  - **Open:** `render/master.json` re-exported on the Mac; the step on main at power-up and mains-off measured with the real PSU; whether 0.5-1.4 J before the phones mute opens is safe for headphones. The AQW212S polarity check and the supplies' skew for R55 are no longer needed.

## Added 2027-01-01

- **PSU v0.3: MOSFET regulators with one shared reference ramp, still from the two LRS-150-24 (LP1-LP3, chosen by Ruslan 2027-01-01 from `docs/proposals/psu_linear_proposal.md`; `tools/gen_psu.py`, `tools/place_psu.py`; placement only, unrouted).** Why: the two independent LM1084-ADJ let one rail start or stop without the other, which puts 0.4-1.0 V on the main outputs in the model. A common reference removes that with either raw supply, so the mains toroid (3-3.5 kg, 150-200 EUR, a new case) would have bought nothing more. Circuit: `psu_spec.md` §5.
  - **Settled while drawing, different from the proposal's model:** LRS #1 stays at its factory 24.0 V (not 21.6) so that the +V gate needs no boost converter: about 8 W more heat. First set to 23.0 V; corrected the same day, because the model had taken the MOSFET's transconductance about twice too high, and with the data sheet's minimum (24 S) a 4.5 V threshold part dropped to 16.9 V at 4.5 A, no switching node on the board. No constant-current loop: a 13-15 A peak limiter, and the LRS's own limit for the rest. No fault latch: the supervisor retries after 0.4 s, and with a shorted MOSFET the crowbar holds the rail down.
  - **Effect on master v0.16:** the 0.4-1.9 V step on main accepted there belonged to the LM1084 supply; with this one it is ≤ 8 mV at switch-on, ≤ 61 mV at switch-off, ≤ 86 mV at a fault (calculated, not measured). The phones mute and the rule "monitors on last, off first" stay.
  - **Rejected:** the OPA2197 as error amplifier (0 in stock at DigiKey until May 2027; the OPA1656 is in the BOM already); an SCR fault latch (8 more parts, no fault case needed it).
  - **Simulated from the board's own netlist** (`sim/review/psu_linear/psu_board.py`, `psu_board.out`): `psu_spec.md` §6. Main outputs ≤ 8 mV at switch-on with either unit 300 ms late, ≤ 47 mV at switch-off (≤ 61 mV at 4.5 A); phase margin ≥ 50° at the working load, ≥ 29° at the worst corner (0.2 A, +2 mF, minimum gfs).
  - **Board:** the same 120 × 60 mm, holes and TO-220 positions, so the window and heatsink drawings change only in the part names. Parts 52 → 107.
  - **Checks:** verify 264 pins, 0 mismatches; ERC 0; DRC 0 errors, 0 parity issues, 20 silkscreen warnings (the TO-220 outlines over the edge); 107 / 107 footprints linked; every part of `check_all.py --full` 71 / 72 on Linux (run as four parallel parts; `panel_fab` needs the macOS Arial Narrow, panels untouched). `psu_case.pdf` was exported without that font: re-export it on the Mac.
  - **Sheet redrawn 2027-01-01 (Ruslan: too fragmented, the signal path must show):** one wired drawing, LRS to output left to right, both voltage loops closed by wire, no net joined by labels; the same 54 nets, 107 parts and values.
  - **What the two rail-matching extras buy** (simulated with the parts taken out): without "rails apart" (Q11, Q12, R49-R53, C21; 8 parts) nothing changes in normal use, but a shorted rail or MOSFET puts up to 1.9 V on the main outputs instead of 0.09 V; without the lag detector (Q10, R45-R48; 5 parts) a dying LRS gives up to 0.2 V on main and 0.29 V on a sub instead of 0.04 / 0.03 V. Both kept.
  - **Placement optimised 2027-01-01 (Ruslan asked; the first one was only packed by zones):** simulated annealing of every free part (`moves` in `tools/place_psu.py`). Gate resistors 18-20 to 4-7 mm from the gates; bypass 8 to under 3 mm from the supply pin; SCR gate resistors 13 to 3 mm; L1 to C1 22 to 15 mm, L2 to C6 50 to 24; signal ratsnest 1048 to 653 mm, crossings (signal and raw-supply nets, straight lines) 93 to 8. Longer: C1 to Q1 10 to 15 mm. C1 and C6 (25 mm tall) stand between the tab screws' axes, 3.5 mm or more clear: C1 had stood behind Q1's screw, out of a screwdriver's reach once soldered; `place_psu.py` asserts it.
  - **Terminals J1-J4 turned the same day:** since v0.2 their wire openings had faced into the board (the 180° turn took the 5.2 mm side for the wire side; it is the 4.6 mm one). Now at 0°, pin 1 on the left, J3 reads E +V +V 0V 0V -V -V, each label over its pin. The LRS stack moves 16 mm back (`psu_case/`): 22 mm for the wires, about 22 mm left before the rear connectors. PSU checks 7 / 7.
  - **Open:** on the bench: both LRS settings, the real start and hiccup under the console's load, loop response with the real MOSFETs, heatsink temperature. On the parts, before drilling: the LRS-150's two bottom holes, Neutrik's D-size pattern, the LED clip.
  - **Case drawings corrected 2027-01-01, before any drilling** (`tools/psu_case_fab.py`, checked against Hammond's 1402KV, Mean Well's LRS-150, IXYS's IXTP80N075L2 and onsemi's 221A drawings):
    - *Height of the TO-220 holes:* the base floor is 0.2 mm below the end panel's bottom edge, not above it; the tab hole is 12.4 mm up the body, not 12.9; and the bodies stand 6 mm above the board, not 2, because the leads' wide part (1.15-1.65 mm, up to 5.84 long) doesn't enter the 1.1 mm holes. Heatsink holes z 21.7 to 24.8, window 14.4-32.4 on the panel.
    - *TO-220 leads:* the real parts have the tab 2.0-2.8 mm behind the leads, KiCad's outline 3.4, so the leads are pre-bent about 1 mm towards the heatsink. Bolt the tabs first, solder last. Rejected: moving the pins closer to the edge (the pads would leave the board).
    - *LED:* from mid height, where its clip would hit the side extrusion (9.7 mm in from the panel's edge, z 27.5-65.7), to z 80.
    - *LRS-150s:* two M3 x 5 screws each from below (the datasheet allows 3 mm into the unit); `shelf.dxf` added, 159 x 113 x 2 mm. Terminals to the left seen from the front, so the AC ends are at the rear.
    - *Base:* measured from the loose base's outer edges; before, the origin was between the extrusions, about 12 mm off anything one can measure from. Depth between the panels 238.1, not 234.6.
  - **Jig terminals J1 turned too (stub and load board, neither routed):** the same mistake, openings facing into the board. Now at 180°, 1 mm closer to the edge, left to right −V 0V +V; placement diff: J1 only on each. `tools/jig_3d.py` follows; its renders and the two `render/jig_*.json` need a re-run on the Mac.
- **Master v0.17: the phones amplifiers on ±8.94 V instead of ±17 V (Ruslan, 2027-01-01, option B of `docs/proposals/phones_safety_proposal.md`, then its design; `tools/gen_master.py`, placement only, no copper).**
  - **Why:** a phones amplifier IC stuck at a rail put 14-16.5 V and up to 1.6 J into the headphones before the guard opened; that is not shown safe for headphones and can pass the 140 dB peak limit. Now 7.4-8.6 V and about a third of the energy (simulated). PSU v0.3's own faults add nothing at the jack either way.
  - **What:** U54 LM317 (TO-263) and U55 LM337 (TO-252) after the present 2R2 / 1000 µF, which become ±VPR; 180R / 1K1, 47 µF and an MBR140SFT1G each; 2K2 in series with each OPA1612 + input (CRS swings past the new supply); DC detector 294K / 73K2, ±VP window 33K / 73K2. 12 new parts, 6 new values.
  - **22 pF at the pin:** the first drawing had it in front of the 2K2; on the real netlist that left 35° and 5 dB of peaking. Moved behind the 2K2: 76° worst, 0.43 dB, as on ±17 V.
  - **Cost:** the largest clean level falls 3.4 dB at 16 Ω, 5.8 at 32, 6.1 at 64, 6.3 at 300; the gain stays. +7 mA per rail.
  - **Rejected:** leaving ±17 V; a series resistor in each output (in the signal path, changes low-impedance headphones' response, 1.3 dB at 300 Ω); a faster guard alone (cuts energy, not the peak, trips on deep bass); the OPA1612 left on ±17 V (overdrives the LME49600's input); the LM317M (0.5 A guaranteed limit); an over-voltage window for a shorted regulator (4 parts for a second fault).
  - **Checks:** 677 parts + 7 holes, 1911 pins / 0 mismatches, ERC 0, DRC 0, parity 0, links 1634 / 1634; placement diff: the 12 new parts only; `check_all.py --full` 71 / 72 (panel_fab needs the macOS Arial Narrow); sim_console 108 / 108, sim_netlist 45 / 45.
  - **Open:** on the bench: ±VP, regulator temperature, the LM337 with its real capacitors, clipping with CRS overdriven. `render/master.json` needs a re-export on the Mac.
- **PSU sense resistor and TO-220 pads corrected (found 2027-01-01 while pricing the parts; sign-off is the merge of its PR).** No change of circuit, value, footprint or placement.
  - **R1, R12: Vishay WSLP2512R0500FEA → Bourns CRA2512-FZ-R050ELF.** Why: the old code doesn't exist, the WSLP2512 series ends at 10 mΩ. The CRA2512 is 50 mΩ 1 %, 3 W up to 70 °C, derated to zero at 170 °C; the resistor takes 1.01 W at the 4.5 A corner. In stock at Mouser (170 448, Findchips 2027-01-01).
    - *Footprint:* KiCad's R_2512 stays. The body is 6.4 × 3.2 mm with 0.9 mm terminals; the pads are 1.225 × 3.35 with 4.7 between them, so about 0.85 of each terminal lands on copper. Bourns draws larger pads, 2.1 × 4.0 with 4.1 between: give R1 and R12 wide copper on both ends, which the 4 A path's ≥ 3 mm asks for anyway.
  - **Pads under the four TO-220s: ordinary silicone → Parker CHO-THERM T500, 0.25 mm, `60-12-D394-T500`.** Why: the 0.8 °C/W assumed before is not what an ordinary pad does. Sil-Pad K-10's data sheet gives 1.76-2.35 °C/W on a TO-220, which puts the +V MOSFET at 141-152 °C at the worst corner in a 35 °C room, against 150. With the T500 (1.07 °C/W, calculated from 0.19 °C·in²/W at 300 psi plus the adhesive) it is 116-127 °C; table in `psu_spec.md` §8. Same 0.25 mm, so the case drawings don't change.
    - *Alternative with more margin:* Kerafol 86/82, 0.25 mm (0.5 °C/W, estimated): 99-110 °C. Not the first choice because it needs its own parcel (Rapid, UK), with the delivery cost to Israel shown only at checkout; the T500 comes with the Mouser order (990 in stock, Findchips 2027-01-01).
  - **Rejected:** Vishay WSL2512R0500FEA (right value, but rated 1 W and it would run at 1 W); a ceramic insulator (1 mm or more thick, moves the tabs off the drawn plane).
  - **Checks:** verify 264 pins, 0 mismatches; ERC 0; DRC 0 errors, 0 parity, the same 20 silkscreen warnings; placement diff 0; in `psu.kicad_pcb` only the hidden MPN text of R1 and R12 changed; `check_all.py --full` 71 / 72 on Linux (`panel_fab` needs the macOS Arial Narrow).
  - **Open:** the pad's real resistance, by the tab and heatsink temperatures on the bench.
- **Four corrections from the KiCad-skills check: D90, F3, the LM317's input capacitor, the NJ6FD-V's SN pad (Ruslan, 2027-01-02; master v0.18; placement only, no copper).**
  - **D90 (master, back) 45.25 / 130.0 → 46.75 / 129.75.** Why: its body stood 2.6 mm from H1's centre, under the screw head; ISO 7045 and ISO 4762 M3 heads have a radius of 2.8 and 2.75 mm, a DIN 7985 one 3.0. Now 3.4 mm to the body and 4.1 to the nearest pad. A Ø7 washer (radius 3.5) still doesn't fit there, so no flat washer under H1's screw.
  - **F3 (master, back) 1.75 mm lower, pin 1 at 69.5 / 235.92.** Why: its body stood 2.3 mm from H3's centre; now 4.0, which clears a Ø7 washer too. Done by `MOVES` after packing: changed in `FIX`, it re-packs R19.
  - **C209, 100n X7R 50 V 0805 (the board's usual Samsung CL21B104KBCNNNC), +VPR to GNDA, back at 33.42 / 244.39.** Why: U54's only input capacitor, C3, is 45 mm away; onsemi's LM317 sheet wants an input capacitor at an appreciable distance from the supply filter and recommends 0.1 µF. C209's pad is 4.2 mm from U54 pin 3. A recommendation followed, not a measured fault. U55 has C4 at 9 mm and stays as it is.
  - **NJ6FD-V: SN pad Ø3.0 → Ø2.4, hole 1.2 as before, in our own copy of KiCad's footprint (`goa-console.pretty`, written by `tools/footprints.py`).** Why: KiCad's pad ran 0.015 mm into the 1.6 mm peg hole, 4 DRC items on each of the 19 jacks (12 / 28 / 36). Now 0.285 mm from copper to the hole (rule 0.25) and a 0.6 mm ring. `fab_out.py`'s `KNOWN` exception for the three jack boards is gone, so a new item there fails the check.
  - **Rejected:** SN at 2.5 mm (0.235 mm, under the rule); D90 2.5 mm to the right, which would also take a washer (a longer move for a washer nobody specified); 1 µF ceramic for C209 (onsemi names tantalum at that value); leaving F3 and lifting it when soldering (depends on the assembly).
  - **Checks:** placement diff on the master: D90, F3, C209 and nothing else. The three jack boards changed only in the footprint's name, its description and the SN pad; each equals a fresh placer run, UUIDs aside. Master 678 parts, 1913 pins / 0 mismatches; ERC 0; DRC 0 and parity 0 on the master and the three jack boards; links 1635 / 1635; `check_all.py --full` 71 / 72 on Linux (`panel_fab` did not run there: no fontTools, no macOS Arial Narrow; panels untouched). `netrules.py` also replaced net names in `master_jack_board.kicad_pro` that v0.16 had left behind (MAIN_L_XP and the like), so those nets are in the Entry class again.
  - **Open:** the SN pad's position on a 1:1 print and a real jack, as before (`docs/build/sample_order.md` check 6; Neutrik gives no pad size). `render/*.json` need a re-export on the Mac.
- **C208 7 mm high, and a −V wing PTC spot that takes either part (Ruslan, 2027-01-02, after the two audits of that day; master v0.19; placement only, no copper).**
  - **C208 (master, front, −VP): Panasonic EEAGA1V470, 47 µF 35 V, Ø8 × 7 mm, lead pitch 3.5.** Why: the usual Nichicon UPW1J470MPD is 11.5 mm high (+1.5 at most) and the panel is 11.5 mm above the board, so the panel would press on the can's vent. Now 4.5 mm stay free; Nichicon asks for 2 mm over a vent at this diameter. Same footprint, same spot. The other 47 µF cans are on the back and keep the UPW. Check the lead pitch on a sample: DigiKey's page says 2.5 mm, Panasonic's own 3.5.
  - **F2 / F4 (−V): one footprint for the MF-RX185/72 (inner holes, 5.08 mm) or the MF-RX250/72 (outer, 10.16 mm), the 185 fitted.** Why: H4 and W2 kept the 185 on −V for 1.05 A, the twelve strips alone. With the wing's two group modules it is 1.26 A typical and 1.59 A with every op-amp at maximum IQ, against a hold of 1.50 / 1.33 A at 40 / 50 °C. The right part depends on the temperature inside the closed console, which is not measured yet; the footprint keeps both open without a new board. Limits of each: master spec §25.
  - **Placement:** the new footprint is 18.3 mm wide and the row at J1 is not. F1 (18.33, 186.75) → (23.4, 184.05), F2 (14.44, 192.44) → (19.3, 189.2) in the row below it, F4 (68.74, 192.44) → (72.3, 255.2), vertical below F3. The packer still sees the old F2 / F4 as `ghosts`, so R57 / R58 stay put; Price: −VBUS runs unfused to F4, 140 mm of net instead of 93, as +VBUS already does to F3. `placer.py` now lets any moved part take a ghost's spot (before, only an `unseen` one).
  - **H1:** its screw at the board goes in without a flat washer (`docs/build/offboard_bom.md`).
  - **Rejected:** C208 on the back (the nearest free spot is 30 mm away, a longer LM337 output); the MF-RX250/72 at once (at its 2.5 A hold 1.25 A per IDC contact on two conductors, rated 1 A, which is why W2 kept it off −V); a third −V conductor (changes the bus on every module); leaving the 185's own footprint (a new master board if it trips).
  - **Checks:** placement diff on the master: F1, F2, F4 and nothing else; verify 1913 pins, 0 mismatches; check_fp 0; ERC 0; DRC 0 and parity 0; the two pads of each F2 / F4 pin are 0.54 mm apart; `netrules.py`, BOMs, order lists, escape plan (same crossings) and `pdf/master.pdf` regenerated; all five `render/*.json` re-exported, which also brings J1 of both jig boards to its 2026-11-11 position in the 3D data; `check_all.py --full` 72 / 72 on macOS.
  - **Open:** the −V current and the temperature beside F2 / F4 in the closed console, then the choice of part.
