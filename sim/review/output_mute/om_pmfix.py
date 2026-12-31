"""Output mute without relays in the signal path (docs/proposals/output_mute_proposal.md), round 4, item "pmfix": the
PhotoMOS models fixed (Sol's review, proposal section 16, findings 1 and 2) before the end-to-end run of section 17.

Run:  cd sim/review/output_mute && python3 om_pmfix.py [SECTION ...] > om_pmfix.out
      SECTION = data, pmcheck, selftest, legacy, c2, strings, option, faults; none = all, in this order.
      At most OM_CTRL_JOBS (default 2) ngspice processes at once. Every run uses the local ngspice 46
      (/opt/homebrew/bin/ngspice, through a temporary PATH entry; the PATH's ngspice otherwise): the round-3 records were
      made with it before the remote shim existed, and the shim's Windows build differs by 0.01 ms where an LED current
      ramps slowly (checked: om_opt4hw.out c2 dip_p_1, 20.32 local / 20.31 remote). Raw files: raw/ (deleted after reading).

WHAT CHANGED (om_ctrl.py section (4), om_opt4hw.pm_state() / drive_text() / ph_part(), om_phones3.pm_override()):
  1. ONE threshold model, om_ctrl.pm_thresholds(part, T, corner), used by the SPICE element photomos() and by the
     tracker pm_track() (om_opt4hw.pm_state() now calls pm_track()); the tracker runs the element's own equations, so both
     give the same state for the same IF(t), T, corner (section 'selftest'). Round 3 had typical thresholds in the element
     at every corner and 3 mA / 0.1-0.4 mA in the tracker at 'max'.
  2. Thresholds and times move with the ambient temperature in every corner, from the datasheets' figures (section
     'data': figure, page and every value read); corners typ / max (slow) / min (fast) / fon (fast-on bound); the lit
     time's IF shape fitted to each part's IF figure (round 3: a power law, exponent 1.7 for the Panasonic parts).
  3. Part data: TLP4176A dark time vs T from fig. 12.7 (0.161 ms at 85 C; round 3 held 0.30 ms); AQV252G3S Coff
     510 pF; AQY212G3HS from ASCTB133E 202602 (Ron 0.08 / 0.15 ohm, 2.2 / 7.5 ms on, 0.1 / 0.5 ms off, IFon 1 / 3 mA,
     IFoff 0.2 / 0.9 mA, Coff ~235 pF); TLP3555A a first-class entry (Rev.4.0.A with its figures); AQY412S stays
     second-hand (ASCTB140E via om_ssr; no datasheet on disk).
  4. om_opt4hw: the phones part defaults to the TLP3555A (om_phones3's LED card, 1K69); its (a3) phones tracker follows.
  5. OM_PM_LEGACY=1 (or om_ctrl.set_pm_legacy(True)) restores round 3 exactly; section 'legacy' re-makes recorded rows
     of om_ctrl.out, om_opt4hw.out and om_phones3.out to the printed digits.
REPAIR PASS (2026-11-13, after the item's checker):
  6. The element's latch is centred by om_ctrl.latch_centres() so that its static switching points are exactly the
     operate / turn-off currents (they sat ~0.4 % inside: a constant 0.997 x operate closed the element, not the tracker).
  7. pm_track() integrates the element's output edge x (first order, tsw) instead of scheduling a switch dl after the
     timer: light back while the edge is under way is followed as the element follows it (was up to 22 us off).
  8. Corner 'fon' (fast-on bound): IFoff,min x r(T) as the turn-off current and 1.03 x that as the operate current,
     times x 0.5 - the lowest operate current the datasheets allow; it sets the up / dip margins.
  9. selftest: constants at +/-0.1 / 0.5 % of each threshold and the current changing while the edge is under way.
 10. c2: K1-K5 relay corners (L 0.4 / 1 / 3 H, mechanics typ / max, pick-up / drop-out mean / max) and the NC-closing
     margin; strings: the drive's min corner, the lowest bus RAIL_OK lets through (D7 VZ min, R50 / R51 1 %), the AQW212S
     VF at +0.25 V, the recommended 5 mA, MUTE_T started consistent with the bus (om_opt4hw._steady's start is the 17 V
     bus's); a design option for the string resistors; faults: 'fon' and a Coff check of the 85 C jack residual.

SECTIONS
  data      the figure readings as ratios against 25 C; thresholds and times per part, corner and T, round 3 against 4;
            the IF fits and their residuals
  pmcheck   om_ctrl.pm_check(): every element in its datasheet test circuit at typ / max / min and 0 / 25 / 85 C
  selftest  the tracker against the SPICE element: per part, corner and T (0 / 25 / 85 C), 24 current waveforms
            (steps, pulses shorter / longer than the times, a triangle through both thresholds, constants just below /
            above the operate current and between the thresholds from either state, an exponential decay, Sol's two
            counter-examples, constants at +/-0.1 / 0.5 % of each threshold, light / dark back +/-5 and +10 us from the
            datasheet points); the state transitions must match in number and time (1 % + 12.5 us + a slope term)
  legacy    a child process with OM_PM_LEGACY=1: om_ctrl.out (4) rows, om_opt4hw.out (a3) c2 rows, om_phones3.out (d)
            rows, each printed and compared with the record (MATCH / DIFF)
  c2        om_opt4hw's (a3) drive for c2 with QG (and the noQG crowbar row), at 0 / 25 / 85 C: events up, crow_n,
            crow_p, lrs_b, open_p_10, dips 0.2-20 ms on either rail at the 60 s timer state, K1-K5 at the relay corners
            that minimise each margin; old = round 3 on the round-3 drive (AQV252G3S phones, 1K8; the 25 C rows reproduce
            om_opt4hw.out), new = round 4 on the round-4 drive (TLP3555A phones, 1K69), corners typ / max / min / fon; A
            tracked on all three strings (main, C/R, mono); the verdicts (overlap with K1's NC, re-close, margins of the
            opening against the output's first move and K1's NC closing, of the closing against the NC opening, A /
            phones closing at all) compared and every change flagged
  strings   the c2 drive's steady LED currents: the first pass's rows (13.6 / 17 V, typ drive) and the drive's min
            corner just above RAIL_OK's +V threshold for D7 at 6.2 / 5.8 V and R50 / R51 nominal / 1 % low, LED VF max,
            0 / 25 / 85 C, against the slow corner's operate current and the recommended 5 mA; a design option
  option    the c2 rows that set the least margins with the design option's string resistors (787R / 1K1 / 1K43)
            against the built values
  faults    om_phones3's (d) fault rows (TLP3555A through photomos()) with round 4: typ 25 C against the recorded rows,
            then max / min / fon at 0 / 25 / 85 C (the whole deck at that temperature); changes flagged; the 85 C
            residual with the TLP3555A's Coff at 1 pF

Labels: ctrl = om_ctrl.control() at component level (sim/mute.cir models); the PhotoMOS states are the round-4 element
/ tracker (r4) or round 3 (r3); G6K: om_ctrl.g6k (L 0.4 / 1 / 3 H, ESTIMATE); DUT first moves quoted from om_ctrl.out (6) (beh0
/ bds0 / bdm0, main L Sense); PHO first move from om_ctrl.out (6) (ti 6.5 ms after a crowbar); phones faults: om_phones2
beh composites (vmin 0). R55 is the as-built 2M2 throughout (the timer change belongs to the end-to-end run).
"""
import os, re, sys, math, json, time, shutil, tempfile, subprocess, contextlib, io
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.chdir(HERE)
import om_ctrl as oc                                        # noqa: E402
import om_opt4hw as H                                       # noqa: E402
import om_phones3 as P3                                     # noqa: E402

JOBS = min(2, int(os.environ.get('OM_CTRL_JOBS', '2')))
LOCAL_NG = '/opt/homebrew/bin/ngspice'
REJ = []                     # rejected runs of this process (and its workers)
PARTS = list(oc._PM_R4)


def use_local_ngspice():
    """put a directory holding only a link to the local ngspice first on PATH (inherited by workers and children)"""
    if not os.path.exists(LOCAL_NG) or os.environ.get('OM_PMFIX_LOCALBIN'):
        return
    d = tempfile.mkdtemp(prefix='om_pmfix_ng_')
    os.symlink(LOCAL_NG, os.path.join(d, 'ngspice'))
    os.environ['PATH'] = d + os.pathsep + os.environ['PATH']
    os.environ['OM_PMFIX_LOCALBIN'] = d
    import atexit
    atexit.register(shutil.rmtree, d, True)


def _call(arg):
    fn, job = arg
    for L in (oc.REJECTED, H.REJECTED, P3.REJECTED):
        del L[:]
    try:
        r = fn(job)
    except (oc.SimError, P3.SimError) as e:
        r = ('ERROR', str(e)[:300])
    return r, list(oc.REJECTED) + list(H.REJECTED) + list(P3.REJECTED)


def pool(fn, jobs):
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=JOBS) as ex:
        res = list(ex.map(_call, [(fn, j) for j in jobs]))
    out = []
    for r, rej in res:
        REJ.extend(rej)
        out.append(r)
    return out


@contextlib.contextmanager
def legacy():
    """round 3 for the duration (this process only)"""
    was = oc.PM_LEGACY
    oc.set_pm_legacy(True)
    try:
        yield
    finally:
        oc.set_pm_legacy(was)


def fiv(iv):
    return ','.join(f"{a:.2f}-{'end' if b is None else f'{b:.2f}'}" for a, b in iv) or '-'


def ivs(t, cond, t0):
    return [(round((a - t0) * 1e3, 2), None if b is None else round((b - t0) * 1e3, 2)) for a, b in oc.intervals(t, cond)]


# ============================================================================================================ data
def t_data():
    print('=== data: the datasheet figures as used (round 4) - ratios against the figure\'s own 25 C value; thresholds and times\n'
          '    per part, corner and T (round 3 alongside); the lit-time IF fits. Sources and readings: om_ctrl.PM_FIG (vector\n'
          '    paths of the Panasonic PDFs, pixel runs of the Toshiba images; every reading is listed there with its figure)')
    figs = [('AQW212S', 'ASCTB141E 201209-T p.3', [('fig. 5 IFon', 'AQW212S_f5_ifon_mA'), ('fig. 6 IFoff', 'AQW212S_f6_ifoff_mA'),
                                                  ('fig. 3 ton', 'AQW212S_f3_ton_ms'), ('fig. 4 toff', 'AQW212S_f4_toff_ms')]),
            ('AQV252G3S', 'ASCTB388E 201703-T p.3', [('fig. 5 IFon', 'AQV252G3S_f5_ifon_mA'), ('fig. 6 IFoff', 'AQV252G3S_f6_ifoff_mA'),
                                                     ('fig. 3 ton', 'AQV252G3S_f3_ton_ms'), ('fig. 4 toff', 'AQV252G3S_f4_toff_ms')]),
            ('AQY212G3HS', 'ASCTB133E 202602 p.3 (PDF p.4)', [('fig. 5 IFon', 'AQY212G3HS_f5_ifon_mA'), ('fig. 6 IFoff', 'AQY212G3HS_f6_ifoff_mA'),
                                                             ('fig. 3 ton', 'AQY212G3HS_f3_ton_ms'), ('fig. 4 toff', 'AQY212G3HS_f4_toff_ms')]),
            ('TLP3555A', 'Rev.4.0.A p.6-7', [('fig. 16.1.6 IFT (trigger)', 'TLP3555A_f16.1.6_ift_mA'), ('fig. 16.1.8 tON', 'TLP3555A_f16.1.8_ton_us'),
                                              ('fig. 16.1.8 tOFF', 'TLP3555A_f16.1.8_toff_us')]),
            ('TLP4176A', 'Rev.3.0.A p.4-5', [('fig. 12.6 IFC (trigger)', 'TLP4176A_f12.6_ifc_mA'), ('fig. 12.7 tOFF (lit -> open)', 'TLP4176A_f12.7_lit_open_ms'),
                                              ('fig. 12.7 tON (dark -> closed)', 'TLP4176A_f12.7_dark_closed_ms')])]
    TT = (-40, -20, 0, 25, 40, 60, 85)
    print(f'  {"part / figure":44s} {"25 C value":>11s} | ratio at ' + ' '.join(f'{T:5d}' for T in TT) + ' C')
    for part, doc, items in figs:
        print(f'  {part} ({doc})')
        for lab, key in items:
            tab = oc.PM_FIG[key]
            v25 = float(np.interp(25.0, [a for a, _ in tab], [b for _, b in tab]))
            unit = key.rsplit('_', 1)[1]
            rng = f'{tab[0][0]:g}..{tab[-1][0]:g} C'
            print(f'    {lab:30s} {rng:11s} {v25:8.4g} {unit:3s}| ' + ' '.join(f'{oc._tab(tab, T):5.3f}' for T in TT))
    print('  (outside a figure\'s range the ratio is held at its last reading; TLP3555A / TLP4176A return currents follow the trigger\n'
          '   figure (ESTIMATE: no return-current figure); AQY412S uses the AQW212S figures (ESTIMATE))')
    print()
    print('  thresholds (operate / turn-off, mA) and times (lit / dark, ms; lit at 5 mA, dark after 5 mA) per corner and T:')
    print(f'  {"part":11s} {"corner":6s} | ' + ' | '.join(f'{T:>3.0f} C: r3 thr      r4 thr       r3 times      r4 times' for T in (0, 25, 85)))
    for part in PARTS:
        for c in oc.PM_CORNERS:
            cells = []
            for T in (0.0, 25.0, 85.0):
                r4 = oc.pm_thresholds(part, T, c)
                t4 = oc.pm_times(part, 5e-3, T, c)
                if part in oc._PM_R3 and c in ('typ', 'max'):
                    with legacy():
                        p3 = oc.PM[part]
                        r3sp = (p3['ifon'], p3['ifoff'])                      # the element (typ at every corner)
                        r3tr = (p3['ifon'], p3['ifoff']) if c == 'typ' else (3e-3, 0.1e-3 if part == 'TLP4176A' else 0.4e-3)
                        t3 = oc.pm_times(part, 5e-3, T, c)
                    th3 = f'{r3tr[0] * 1e3:.2f}/{r3tr[1] * 1e3:.2f}' + ('' if r3sp == r3tr else '*')
                    tm3 = f'{t3[0] * 1e3:.3f}/{t3[1] * 1e3:.3f}'
                else:
                    th3, tm3 = '-', '-'
                cells.append(f'{th3:>10s} {r4[0] * 1e3:5.2f}/{r4[1] * 1e3:5.2f} {tm3:>13s} {t4[0] * 1e3:6.3f}/{t4[1] * 1e3:5.3f}')
            print(f'  {part:11s} {c:6s} | ' + ' | '.join(cells))
    print('  (* round 3: the tracker\'s thresholds; its SPICE element kept the typical ones at every corner - finding 1)')
    print()
    print('  lit time against IF (25 C, typ, ms) - figure / round 4 fit / round 3 power law:')
    fits = [('AQW212S', 'AQW212S_f10_ton_IF', 0.65 / 0.65, 'fig. 10 (curve from 4.7 mA; 5 mA = the table\'s 0.65 ms)'),
            ('AQV252G3S', 'AQV252G3S_f10_ton_IF', None, 'fig. 10'), ('AQY212G3HS', 'AQY212G3HS_f10_ton_IF', None, 'fig. 10'),
            ('TLP3555A', 'TLP3555A_f16.1.7_ton_IF', None, 'fig. 16.1.7')]
    for part, key, _, lab in fits:
        tab = oc.PM_FIG[key]
        p = oc.PM[part]
        scale = 1e-3 if not key.endswith('ton_IF') or part != 'TLP3555A' else 1e-6
        ref = p['ton'][0]
        cells, errs = [], []
        for IF, v in tab:
            v = v * scale
            if part != 'AQW212S':                       # the figure's shape, anchored at the table's 5 mA value
                v5 = float(np.interp(5.0, [a for a, _ in tab], [b for _, b in tab])) * scale
                v = v / v5 * ref
            m4 = oc.pm_times(part, IF * 1e-3, 25.0, 'typ')[0]
            m3 = ref * (5.0 / IF) ** oc._PM_R3[part]['a_on'] if part in oc._PM_R3 else None
            errs.append(m4 / v - 1)
            cells.append(f'{IF:g}:{v * 1e3:.3f}/{m4 * 1e3:.3f}/' + ('-' if m3 is None else f'{m3 * 1e3:.3f}'))
        c0, c1, a = oc.PM_IF_FIT[part][0]
        print(f'    {part:10s} {lab}: c0 {c0:.4f} c1 {c1:.4f} a {a:.3f}, worst {max(abs(e) for e in errs) * 100:.1f} %; ' + ' '.join(cells))
    print('    dark time against IF: b = ' + ', '.join(f'{k} {v[1]:+.2f}' for k, v in oc.PM_IF_FIT.items()) +
          ' (toff ~ (IFn / 5 mA)^b; fig. 11 / 16.1.7, 5-20 mA); TLP4176A, AQY412S: b = 0, a = 1 / AQW212S shape (ESTIMATE)')
    print()
    print('  Coff (0 V, F) and Ron (typ, max ohm), round 3 -> round 4:')
    for part in PARTS:
        p4 = oc._PM_R4[part]
        p3 = oc._PM_R3.get(part)
        print(f'    {part:11s} Coff {"-" if p3 is None else f"{p3["coff"] * 1e12:.0f}"} -> {p4["coff"] * 1e12:.0f} pF; Ron '
              f'{"-" if p3 is None else p3["ron"]} -> {p4["ron"]}; ton {"-" if p3 is None else tuple(round(x * 1e3, 3) for x in p3["ton"])} -> '
              f'{tuple(round(x * 1e3, 3) for x in p4["ton"])} ms; toff {"-" if p3 is None else tuple(round(x * 1e3, 3) for x in p3["toff"])} -> '
              f'{tuple(round(x * 1e3, 3) for x in p4["toff"])} ms')
    print('  Corners: typ = typical thresholds and times; max (slow) = IFon,max and IFoff,min, maximum times (the table\'s max / typ\n'
          f'  ratio held at every IF and T), Ron max; min (fast) = the typical turn-off current and an operate current {oc.MIN_HYST:.2f} x it\n'
          '  (a unit cannot operate below its own turn-off current; no part publishes a minimum operate current), times x '
          f'{oc.TFAST}\n  (TFAST: no part publishes a minimum time; ESTIMATE), Ron typ; fon (fast-on bound, added in the repair pass) =\n'
          f'  IFoff,min as the turn-off current and {oc.MIN_HYST:.2f} x it as the operate current (the lowest operate current the datasheet\n'
          '  allows, since IFon >= IFoff >= IFoff,min), times x TFAST, Ron typ. Limits move with the typical curve (no limits over T).')
    print()
    print('  the element\'s latch (repair pass): its lit / dark tanh terms (2 % wide) are centred so that a constant current switches\n'
          '  it exactly at the operate / turn-off current (om_ctrl.latch_centres); first pass: centred on the thresholds, which put\n'
          '  the static switching points ~0.4 % inside them. Centre / threshold - 1 per corner (the same at every part and T):')
    for c in oc.PM_CORNERS:
        on, off = oc.pm_thresholds('AQW212S', 25.0, c)
        con, coff = oc.latch_centres(on, off)
        print(f'    {c:3s}: operate side {(con / on - 1) * 100:+.4f} %, turn-off side {(coff / off - 1) * 100:+.4f} %')
    print()


# ========================================================================================================= pmcheck
def t_pmcheck():
    n0 = len(oc.REJECTED)
    rows = oc.pm_check()
    REJ.extend(oc.REJECTED[n0:])
    print('=== pmcheck: om_ctrl.pm_check() (round 4): each element in its datasheet test circuit (Panasonic 10 V / 100R, Toshiba\n'
          '    20 V / 200R), a step of 5 mA (1.5 x the operate current where that is higher: a "max" unit at 85 C does not\n'
          '    operate at 5 mA), times to the datasheet point (form A 10 % on / 90 % off; form B 90 % open / 10 % closed); model\n'
          '    (r4, SPICE element) against pm_times() (the datasheet value scaled by the figures and the corner), ms; asserted 1 % + 5 us')
    worst, wabs = 0.0, 0.0
    for r in rows:
        e = max(abs(r['ton'] / r['want_on'] - 1), abs(r['toff'] / r['want_off'] - 1))
        worst = max(worst, e)
        wabs = max(wabs, abs(r['ton'] - r['want_on']), abs(r['toff'] - r['want_off']))
        print(f'    {r["part"]:11s} {r["corner"]:3s} {r["T"]:3.0f} C {r["IF"] * 1e3:4.1f} mA: lit {r["ton"] * 1e3:6.3f} '
              f'(pm_times {r["want_on"] * 1e3:6.3f}), dark {r["toff"] * 1e3:6.3f} (pm_times {r["want_off"] * 1e3:6.3f})')
    print(f'    {len(rows)} rows, worst relative difference {worst * 100:.2f} %, worst absolute difference {wabs * 1e6:.2f} us (the\n'
          '    element\'s latch needs ~0.7 us to flip after a 1 us current step: on a 25 us dark time that is the 2 %)')
    print()
    return rows


# ======================================================================================================== selftest
def _st_waves(part, corner, T):
    """(label, PWL points, start_lit, physical expectation) for one element; times scaled to its own numbers"""
    n = oc.pm_numbers(part, T, corner)
    on, off = n['on_th'], n['off_th']
    It = max(5e-3, 1.5 * on)
    ton = oc._ton_if(n, It)
    toff = n['toff']
    W = []
    t1 = 1e-3
    # 1 step
    a = t1 + 3 * ton
    W.append(('step', [(0, 0), (t1, 0), (t1 + 1e-6, It), (a, It), (a + 1e-6, 0), (a + 4 * toff + 1e-3, 0)], False, (1, 1)))
    # 2 pulses: lit 0.5 ton (no close), dark, lit 1.6 ton (close), dark 0.4 toff (no open), lit 1 ton, dark 2.5 toff (open)
    pts, t = [(0, 0), (t1, 0)], t1
    for lev, dur in ((It, 0.5 * ton), (0, 3 * toff + 0.2e-3), (It, 1.6 * ton), (0, 0.4 * toff), (It, 1.0 * ton), (0, 2.5 * toff + 0.5e-3)):
        pts += [(t + 1e-6, lev), (t + dur, lev)]; t += dur
    W.append(('pulses', pts, False, (1, 1)))
    # 3 triangle 0 -> 2.5 on -> 0, slow
    D = max(8 * ton, 4e-3)
    W.append(('triangle', [(0, 0), (t1, 0), (t1 + D, 2.5 * on), (t1 + 2 * D, 0), (t1 + 2 * D + 4 * toff + 1e-3, 0)], False, None))
    mid = math.sqrt(on * off)
    end = t1 + 6 * ton + 2e-3
    # 4 / 5 between the thresholds, from dark / from lit: no transition
    W.append(('mid_dark', [(0, mid), (end, mid)], False, (0, 0)))
    W.append(('mid_lit', [(0, mid), (end, mid)], True, (0, 0)))
    # 6 / 7 just below / above the operate current, from dark
    W.append(('below', [(0, 0.9 * on), (end, 0.9 * on)], False, (0, 0)))
    W.append(('above', [(0, 0), (t1, 0), (t1 + 1e-6, 1.1 * on), (t1 + 3 * oc._ton_if(n, 1.1 * on) + 1e-3, 1.1 * on)], False, (1, 0)))
    # 8 exponential decay from It (lit), tau = 2 toff
    tau = max(2 * toff, 0.1e-3)
    pts = [(0, It), (t1, It)] + [(t1 + k * tau / 8, It * math.exp(-k / 8)) for k in range(1, 81)]
    pts.append((pts[-1][0] + 4 * toff + 1e-3, pts[-1][1]))
    W.append(('decay', pts, True, (0, 1)))
    # Sol's counter-examples (proposal 16, finding 1): AQW212S 'max' 25 C at a constant 1.5 mA must stay open; 'typ' 85 C
    # at 2 mA: fig. 5 (scaled to the table) puts the typical operate current at 2.29 mA, so it stays open too
    if part == 'AQW212S' and corner == 'max' and T == 25.0:
        W.append(('sol_1.5mA', [(0, 1.5e-3), (end, 1.5e-3)], False, (0, 0)))
    if part == 'AQW212S' and corner == 'typ' and T == 85.0:
        W.append(('sol_2mA', [(0, 2e-3), (end, 2e-3)], False, (0, 0)))
    # repair pass (pmfix check 'adv'): constants within +/-0.5 % of each threshold - from dark at the operate current
    # (below: no transition; above: closes after the lit time there), from lit at the turn-off current (below: opens;
    # above: no transition)
    end_on = 1.3 * oc._ton_if(n, on) + 1e-3
    end_off = 1.3 * toff + 1e-3
    for f in (0.995, 0.999, 1.001, 1.005):
        W.append((f'on{(f - 1) * 100:+.1f}%', [(0, f * on), (end_on, f * on)], False, (0, 0) if f < 1 else (1, 0)))
    for f in (0.995, 0.999, 1.001, 1.005):
        W.append((f'off{(f - 1) * 100:+.1f}%', [(0, f * off), (end_off, f * off)], True, (0, 1) if f < 1 else (0, 0)))
    # the LED current changing while the output edge is under way: light back d after the datasheet opening point
    # (d = -5 us: x still above the point, no opening; +5 / +10 us: opened, then re-closes from a partial x), dark again
    # d after the closing point (-5 us: no closing; +5 / +10 us: closed, then opens from a partial x). The element is
    # within ~1 us of pm_times() (section pmcheck), so +/-5 us is outside its own accuracy.
    for d_ in (-5e-6, 5e-6, 10e-6):
        tr = t1 + 1e-6 + toff + d_
        W.append((f'relight{d_ * 1e6:+.0f}us', [(0, It), (t1, It), (t1 + 1e-6, 0), (tr, 0), (tr + 1e-6, It),
                                                (tr + 3 * ton + 1e-3, It)], True, (0, 0) if d_ < 0 else (1, 1)))
        td = t1 + 1e-6 + ton + d_
        W.append((f'redark{d_ * 1e6:+.0f}us', [(0, 0), (t1, 0), (t1 + 1e-6, It), (td, It), (td + 1e-6, 0),
                                               (td + 4 * toff + 1e-3, 0)], False, (0, 0) if d_ < 0 else (1, 1)))
    return W, n


SLOPE_FRAC = 0.002      # selftest tolerance: the time the current takes to move this fraction of the threshold


def _st_job(job):
    part, corner, T = job
    W, n = _st_waves(part, corner, T)
    p = oc.PM[part]
    VL, RL = p['test']
    tstop = max(w[1][-1][0] for w in W)
    txt = oc.PM_MODELS + oc.photomos('E', part, corner, T)
    ic = []
    for k, (lab, pts, lit, _) in enumerate(W):
        pts = pts + [(tstop, pts[-1][1])] if pts[-1][0] < tstop else pts
        txt += (f"I{k} 0 la{k} PWL({' '.join(f'{a:.9g} {b:.6g}' for a, b in pts)})\nR{k} vl o{k} {RL}\n"
                f"X{k} la{k} 0 o{k} 0 PM_E\n")
        ic.append(f'v(x{k}.h)={1 if lit else 0} v(x{k}.u)={1.5 if lit else 0} v(x{k}.w)={0 if lit else 1.5} v(x{k}.x)={1 if lit else 0}')
    txt += f'VCC vl 0 {VL}\n'
    vecs = [f'i(v.x{k}.vf)' for k in range(len(W))] + [f'x{k}.x' for k in range(len(W))]
    d = oc.run(txt, f'pmfix_st_{part}_{corner}_{T:g}', tstop, vecs, tstep='2u', tmax='2u', ic=' '.join(ic))
    t = d['t']
    res = []
    for k, (lab, pts, lit, expect) in enumerate(W):
        I = d[f'i(v.x{k}.vf)']
        x = d[f'x{k}.x']
        # SPICE state at the datasheet points (hysteretic): to 1 when x rises through x_lit, to 0 when it falls through x_dark
        s, sp = (1 if lit else 0), []
        for j in range(1, len(t)):
            if s == 0 and x[j] >= n['x_lit'] > x[j - 1]:
                f = (n['x_lit'] - x[j - 1]) / (x[j] - x[j - 1]); sp.append((t[j - 1] + f * (t[j] - t[j - 1]), 1)); s = 1
            elif s == 1 and x[j] <= n['x_dark'] < x[j - 1]:
                f = (x[j - 1] - n['x_dark']) / (x[j - 1] - x[j]); sp.append((t[j - 1] + f * (t[j] - t[j - 1]), 0)); s = 0
        st, trx = oc.pm_track(t, I, part, corner, T, start_lit=lit, times=True)
        # the tracker's transitions at its computed crossing times, as x-states (1 = lit long enough), like sp
        tr = [(a, b if p['form'] == 'A' else 1 - b) for a, b in trx]
        ok = len(tr) == len(sp) and all(a[1] == b[1] for a, b in zip(tr, sp))
        dts = [abs(a[0] - b[0]) for a, b in zip(tr, sp)]
        # tolerance: 1 % of the switching time that ends in the transition (the lit time at the current then, or the
        # dark time) + 10 us + one 2 us SPICE step + the element's latch passage near its fold: the time the current takes
        # to move 0.2 % of the threshold at its crossing (the latch's static points are on the thresholds since the repair
        # pass; on a slow ramp h needs a few us of overdrive to pass the fold; pass 1 allowed 1 % here)
        def slope_tol(ts, up):
            thr = n['on_th'] if up else n['off_th']
            j = np.where((t[1:] <= ts) & ((I[:-1] <= thr) & (I[1:] > thr) if up else (I[:-1] >= thr) & (I[1:] < thr)))[0]
            if not len(j):
                return 0.0
            j = j[-1] + 1
            sl = abs(I[j] - I[j - 1]) / max(t[j] - t[j - 1], 1e-12)
            return min(SLOPE_FRAC * thr / max(sl, 1e-12), 1e-3)
        tols = [10e-6 + 2.5e-6 + 0.01 * (oc._ton_if(n, float(np.interp(a, t, I))) if s_ == 1 else n['toff'])
                + slope_tol(a, s_ == 1) for a, s_ in sp]
        ok = ok and all(e <= tl for e, tl in zip(dts, tols))
        phys = None
        if expect is not None:
            ncl = sum(1 for a in sp if a[1] == 1); nop = sum(1 for a in sp if a[1] == 0)
            phys = (ncl, nop) == expect
        res.append(dict(lab=lab, n_sp=len(sp), n_tr=len(tr), dt=max(dts) if dts else 0.0, ok=ok, phys=phys,
                        sp=[(round(a * 1e3, 4), b) for a, b in sp], tr=[(round(a * 1e3, 4), b) for a, b in tr],
                        imax=float(I.max())))
    return dict(part=part, corner=corner, T=T, on=n['on_th'], off=n['off_th'], rows=res)


def t_selftest():
    jobs = [(p, c, T) for p in PARTS for c in oc.PM_CORNERS for T in (0.0, 25.0, 85.0)]
    t_start = time.time()
    out = pool(_st_job, jobs)
    print('=== selftest: the tracker (om_ctrl.pm_track, r4) against the SPICE element (om_ctrl.photomos, r4) on the same LED\n'
          '    current (the element\'s own i(VF), 2 us steps), per part, corner (typ / max / min / fon) and T. Waveforms (scaled\n'
          '    to the element\'s numbers; It = max(5 mA, 1.5 x operate)): step; pulses (lit 0.5 ton: no close, 1.6 ton: close; dark\n'
          '    0.4 toff: no open, 2.5 toff: open); a slow triangle 0 -> 2.5 x operate -> 0; between the thresholds from dark / from\n'
          '    lit; 0.9 / 1.1 x the operate current; an exponential decay (tau 2 toff) from lit; Sol\'s AQW212S max 25 C 1.5 mA and\n'
          '    typ 85 C 2 mA; added in the repair pass: constants at 0.995 / 0.999 / 1.001 / 1.005 x the operate current (from\n'
          '    dark) and x the turn-off current (from lit), and the current changing while the output edge is under way (light\n'
          '    back -5 / +5 / +10 us from the datasheet opening point, dark again -5 / +5 / +10 us from the closing point).\n'
          '    "agree" = the same transitions (number, direction) at times within 1 % of the switching time + 12.5 us + the time\n'
          f'    the current takes to move {SLOPE_FRAC * 100:.1f} % of the threshold at its crossing (tracker: its computed crossing times;\n'
          '    SPICE: x through the datasheet points, interpolated); "physics" = the expected number of closings / openings\n'
          '    where one is stated (constants, step, pulses, decay, near-threshold, edge waveforms).')
    bad, nrow, worst = [], 0, 0.0
    by_lab = {}
    for r in out:
        if isinstance(r, tuple):
            print('    ERROR', r); bad.append(r); continue
        cells = []
        for w in r['rows']:
            nrow += 1
            worst = max(worst, w['dt'])
            key = w['lab'] if not w['lab'].startswith(('on+', 'on-', 'off+', 'off-', 'relight', 'redark')) else \
                w['lab'].rstrip('0123456789.%us+-')
            bl = by_lab.setdefault(key, [0, 0.0, None])
            bl[0] += 1
            if w['dt'] >= bl[1]:
                bl[1], bl[2] = w['dt'], (r['part'], r['corner'], r['T'], w['lab'])
            flag = '' if w['ok'] and w['phys'] in (None, True) else ' <-- ' + ('DISAGREE' if not w['ok'] else 'PHYSICS')
            if flag:
                bad.append((r['part'], r['corner'], r['T'], w))
            cells.append(f"{w['lab']} {w['n_sp']}/{w['n_tr']} {w['dt'] * 1e6:.0f}us{flag}")
        print(f"    {r['part']:11s} {r['corner']:3s} {r['T']:3.0f} C (operate {r['on'] * 1e3:.3f} / turn-off {r['off'] * 1e3:.3f} mA): " + '; '.join(cells))
    for r in out:
        if isinstance(r, tuple):
            continue
        for w in r['rows']:
            if w['lab'].startswith('sol'):
                print(f"    Sol's counter-example {r['part']} {r['corner']} {r['T']:.0f} C, {w['lab'][4:]} constant (operate {r['on'] * 1e3:.3f} mA): "
                      f"SPICE transitions {w['sp'] or 'none'}, tracker {w['tr'] or 'none'} -> {'stays open (both)' if not w['sp'] and not w['tr'] else 'SWITCHES'}")
    print('    worst transition time difference per waveform kind (us; where):')
    for k, (cnt, dt, where) in by_lab.items():
        print(f"      {k:10s} {cnt:4d} waveforms, worst {dt * 1e6:6.1f} us" + (f" ({where[0]} {where[1]} {where[2]:.0f} C {where[3]})" if where else ''))
    print(f'    {nrow} waveforms in {len(out)} decks; worst transition time difference {worst * 1e6:.1f} us; disagreements / physics '
          f'failures: {len(bad)}; wall {time.time() - t_start:.0f} s')
    for b in bad[:20]:
        print('     ', b)
    print()
    assert not bad, bad
    return out


# ========================================================================================================== legacy
REC_OPT4HW = [('c2', 'crow_n', 25.0, True, 1.3), ('c2', 'crow_n', 25.0, False, 1.3), ('c2', 'crow_p', 25.0, True, 1.3),
              ('c2', 'lrs_b', 25.0, True, 1.3), ('c2', 'dip_p_1', 25.0, True, 0.8), ('c2', 'up', 85.0, True, 0.8)]
REC_PHONES3 = [('-V crowbar (real bus)', dict(event='crow_n'), 0.06, 'PRE', 0, False),
               ('+V crowbar (real bus)', dict(event='crow_p'), 0.06, 'PRE', 0, False),
               ('one LRS stops: -V (rail lost)', dict(event='lrs_b'), 0.3, 'PRE', 1, False),
               ('U27 out -> +VP 0.5R', dict(fail='u27p_l'), 0.35, 0.02, 0, False)]


def faults_line(nm, prog, ro, r, tev):
    """om_phones3.t_faults()'s row format, verbatim"""
    ms = lambda x: '   -  ' if x is None else f'{(x - tev) * 1e3:6.2f}'
    rcl = '' if r.get('reclose') is None else f' RECLOSED {ms(r["reclose"])}-{ms(r["reopen"])}'
    return (f'  {nm:32s} {"0dBu" if prog else "sil":4s}{" +D_ro" if ro else "      "} ok {ms(r["t_ok"])} led {ms(r["t_led"])} open {ms(r["t_open"])}{rcl}'
            f' flt {ms(r["t_det"])} | jack after open+1ms {P3.fmv3(r["after"])} mV, LF {r["lf"] * 1e3:7.1f} mV first {ms(r["first"])}'
            f' E {r["e"] * 1e6:8.2f} uJ | PHO {r["pho"]:5.2f} V | LED max after open {P3.fmv3(r["iled_after"])} mA')


def legacy_child():
    """runs with OM_PM_LEGACY=1 (fresh imports): re-make recorded rows and compare them with the .out files"""
    assert oc.PM_LEGACY
    n_ok = n_all = 0
    print('  om_ctrl.out (4), om_ctrl.pm_check() (round 3: its _pm_check_r3, unchanged):')
    rec = open(os.path.join(HERE, 'om_ctrl.out')).read().splitlines()
    for r in oc.pm_check():
        l = (f'    {r["part"]:11s} {r["corner"]:3s}: lit {r["ton"] * 1e3:6.3f} (ds {r["want_on"] * 1e3:6.3f}), dark {r["toff"] * 1e3:6.3f} '
             f'(ds {r["want_off"] * 1e3:6.3f})')
        m = l in rec; n_ok += m; n_all += 1
        print(('    MATCH ' if m else '    DIFF  ') + l.strip())
    print('  om_opt4hw.out (a3), om_opt4hw._timing() + print_timing() (round 3 PhotoMOS model and drive):')
    rec = open(os.path.join(HERE, 'om_opt4hw.out')).read().splitlines()
    rows = [H._timing(v, e, T=T, qg=q, qgv=g) for v, e, T, q, g in REC_OPT4HW]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        H.print_timing(rows)
    for l in buf.getvalue().splitlines():
        if l.startswith('    c2'):
            m = l in rec; n_ok += m; n_all += 1
            print(('    MATCH ' if m else '    DIFF  ') + l.strip())
    print('  om_phones3.out (d), om_phones3.faults_run() + fault_summary() (round 3: its pm_override adds the TLP3555A):')
    rec = open(os.path.join(HERE, 'om_phones3.out')).read().splitlines()
    for nm, kw, span, tev, prog, ro in REC_PHONES3:
        tev = oc.PRE if tev == 'PRE' else tev
        vs = 0.7746 * 1.4142 if prog else 0.0
        d = P3.faults_run('flt', tev + span, vsig=vs, **dict(kw, ro=ro))
        l = faults_line(nm, prog, ro, P3.fault_summary(d, tev, 32), tev)
        m = l in rec; n_ok += m; n_all += 1
        print(('    MATCH ' if m else '    DIFF  ') + l.strip())
    print(f'  legacy rows matching the records to the printed digits: {n_ok} / {n_all}; rejected runs '
          f'{len(oc.REJECTED) + len(H.REJECTED) + len(P3.REJECTED)}')


def t_legacy():
    print('=== legacy: OM_PM_LEGACY=1 in a child process (fresh imports, local ngspice): recorded rows re-made and compared with\n'
          '    the .out files line by line (MATCH = identical to the printed digits)')
    env = dict(os.environ, OM_PM_LEGACY='1')
    r = subprocess.run([sys.executable, os.path.abspath(__file__), '_legacy_child'], capture_output=True, text=True,
                       env=env, cwd=HERE, timeout=3600)
    sys.stdout.write(r.stdout)
    if r.returncode:
        print('  CHILD FAILED:', r.stderr[-1500:])
    m = re.search(r'rejected runs (\d+)', r.stdout)
    if m:
        REJ.extend([('legacy child', 'rejected')] * int(m.group(1)))
    print()
    assert r.returncode == 0 and 'DIFF' not in r.stdout


# ============================================================================================================== c2
FIRST_MOVE = {   # main L Sense first move > 10 mV after the event, ms (om_ctrl.out (6); beh0 / bds0 / bdm0): the minimum
    'crow_n': (1.98, 3.45, 2.51), 'crow_p': (1.98, 1.98, 1.66), 'lrs_b': (63.06, 67.41, 65.24)}
PHO_MOVE = 6.5   # ms, PHO first move > 10 mV after a crowbar (ti; om_ctrl.out (6), om_phones2 (d))
DIPS2 = ['dip_p_0.2', 'dip_p_0.5', 'dip_p_1', 'dip_p_2', 'dip_p_3', 'dip_p_5', 'dip_p_10', 'dip_p_20',
         'dip_n_0.2', 'dip_n_0.5', 'dip_n_2', 'dip_n_4', 'dip_n_10', 'dip_n_20']
STRS = ('S_main', 'S_cr', 'S_mono')
# K1-K5 relay corners (om_ctrl.g6k; repair pass, pmfix check): 'nom' as om_opt4hw (a3) and the first pass (L 1 H, mech
# typ 1.3 ms, pick-up / drop-out 'mean'); 'relF' the earliest NC closing on a release: L 0.4 H (om_ctrl.LS's lowest), the
# release mechanics at 'typ' = 1.3 ms (= the fastest bin of the G6K datasheet p.5 must-release-time histogram, 1.3-1.7
# ms at 23 C: no faster figure exists), drop-out 'max' (18-29 % of rated: the coil current crosses it soonest); 'opS1' /
# 'opS3' the latest NC opening on an operate: L 1 / 3 H, mechanics 'max' (3.0 ms, p.1), pick-up 'max' (55-81 %); 'opS04'
# the same at L 0.4 H (om_ctrl.g6k fits the operate mechanics to p.1's 3 ms operate time: the smaller L, the longer the
# mechanics, 2.51 ms at 0.4 H). L 3 H is beyond what p.1's 3 ms operate time allows (om_ctrl.g6k clamps its operate
# mechanics to 0.4 ms and flags it); it stays in as the bound. Coil L is an ESTIMATE throughout.
RELAYS = {'nom': dict(L=1.0, mech='typ', corner='mean'), 'relF': dict(L=0.4, mech='typ', corner='max'),
          'opS04': dict(L=0.4, mech='max', corner='max'), 'opS1': dict(L=1.0, mech='max', corner='max'),
          'opS3': dict(L=3.0, mech='max', corner='max')}
EV_RELAYS = {'up': ('nom', 'opS04', 'opS1', 'opS3'), 'crow_n': ('nom', 'relF'), 'crow_p': ('nom', 'relF'),
             'lrs_b': ('nom', 'relF')}
ALL_RELAYS = ('nom', 'relF', 'opS04', 'opS1', 'opS3')  # open_p_10 and the dips: both ends of the dip matter


def _g6k_pct(tab, T):
    """om_ctrl.g6k_numbers' pick-up / drop-out percentage of a corner at T (linear between -40 and 70 C)"""
    return tab[0] + (tab[1] - tab[0]) * (T + 40) / 110.0


# the dip sweep (85 C, where Q2's VGS(th) and so the bbm delay are lowest): the NC re-opens latest when the coil current
# only just reaches the drop-out level before the dip ends, so the drop-out level is swept (its min / mean / max at 85
# C, g6k ido_pct) with the pick-up at its max level (ipu_pct), mechanics max, L 0.4 / 1 / 3 H
for _L in (0.4, 1.0, 3.0):
    for _do in ('min', 'mean', 'max'):
        RELAYS[f'd{_L:g}{_do}'] = dict(L=_L, mech='max', corner='max', ido_pct=_g6k_pct(oc._DO[_do], 85.0),
                                        ipu_pct=_g6k_pct(oc._PU['max'], 85.0))
DIP_SWEEP = tuple(k for k in RELAYS if k[0] == 'd')


def c2_jobs():
    J = []
    for T in (0.0, 25.0, 85.0):
        for ev, qg, vths in (('up', True, (1.3, 0.8)), ('crow_n', True, (1.3, 0.8)), ('crow_n', False, (1.3,)),
                             ('crow_p', True, (1.3, 0.8)), ('lrs_b', True, (1.3,)), ('open_p_10', True, (1.3,))):
            for v in vths:
                J += [(ev, T, qg, v, rs) for rs in (EV_RELAYS.get(ev, ALL_RELAYS) if qg else ('nom',))]
        J += [(ev, T, True, 0.8, rs) for ev in DIPS2 for rs in ALL_RELAYS]
    J += [(ev, 85.0, True, 0.8 if ev.startswith('dip') else 1.3, rs) for ev in DIPS2 + ['open_p_10'] for rs in DIP_SWEEP]
    return J


@contextlib.contextmanager
def relay_corner(rs):
    """om_ctrl.control() with the K1-K5 coils at relay corner rs (this process only)"""
    spec = RELAYS[rs]
    orig = oc.control

    def ctl(*a, coils=6, **k):
        if isinstance(coils, list):
            coils = [dict(c, **spec) for c in coils]
        return orig(*a, coils=coils, **k)
    oc.control = ctl
    try:
        yield
    finally:
        oc.control = orig


def _c2_run(job, rnd):
    """one c2 drive run (om_opt4hw._timing's deck and sources) on the round-3 (rnd 'r3') or round-4 drive ('r4'),
    K1-K5 at relay corner job[4]; returns the raw arrays"""
    ev, T, qg, qgv, rs = job
    php, rph = ('AQV252G3S', H.R_PH) if rnd == 'r3' else ('TLP3555A', H.R_PH_TLP)
    with relay_corner(rs):
        t, on_drv, on_y, names = H.drive_text('c2', T=T, qg=qg, qgv=qgv, php=php, rph=rph)
    mt = oc.MT60
    if ev.startswith('dip'):
        _, rail, ms = ev.split('_')
        ms = float(ms)
        src = oc.dip_src(rail, 12.0 if rail == 'p' else -12.0, ms)
        t0, tstop = oc.T_DIP, oc.T_DIP + ms * 1e-3 + 45e-3
        ic = H.ic_text(names, mt=mt, g2=6.2)
    elif ev == 'up':
        src = 'VBP vbusp 0 17\nVBN vbusn 0 -17\n'
        t0, tstop = 0.0, 0.08
        ic = H.ic_text(names, mt=6.18, g2=0.0, energised=False)
    else:
        z = oc.bus_event(ev)
        src = oc.bus_pwl(ev)
        t0 = float(z['t_ev']) - float(z['t'][0])
        tstop = t0 + 0.06
        ic = H.ic_text(names, mt=mt, g2=6.2)
    vecs = ['rail_ok', 'mute_go', 'rly_drv', 'vbusp', 'vbusn', 'g2', 'k1_snc', 'k1_sno'] + [f'i(V_{s})' for s in on_drv + on_y]
    tag = f'pmfix_{rnd}_{ev}_{T:g}_{qg}_{qgv}' + ('' if rs == 'nom' else f'_{rs}')
    d = H.run(src + t, tag, tstop, vecs, tstep='5u', tmax='10u', ic=ic, options=f'temp={T}')
    d['t0'] = t0
    return d


def _c2_states(d, ev, T, rnd):
    """PhotoMOS states on the run's LED currents: r3 (typ / max, start state as om_opt4hw) or r4 (every corner)"""
    tt, t0 = d['t'], d['t0']
    start_lit = ev != 'up'
    pre = tt < t0 - 0.2e-3 if t0 > 1e-3 else tt >= tt[-1] - 1e-3
    out = {}
    if rnd == 'r3':
        with legacy():
            for c in ('typ', 'max'):
                for s in STRS:
                    out[(s, c)] = H.pm_state(tt, d[f'i(V_{s})'], 'AQW212S', c, T, start_lit) > 0.5
                out[('S_ph', c)] = H.pm_state(tt, d['i(V_S_ph)'], 'AQV252G3S', c, T, start_lit) > 0.5
    else:
        for c in oc.PM_CORNERS:
            for s in STRS:
                IFn = max(float(np.mean(d[f'i(V_{s})'][pre])), 1e-3)
                out[(s, c)] = oc.pm_track(tt, d[f'i(V_{s})'], 'AQW212S', c, T, IFn, start_lit=start_lit) > 0.5
            IFn = max(float(np.mean(d['i(V_S_ph)'][pre])), 1e-3)
            out[('S_ph', c)] = oc.pm_track(tt, d['i(V_S_ph)'], 'TLP3555A', c, T, IFn, start_lit=start_lit) > 0.5
    return out


def _c2_job(job):
    res = {}
    for rnd in (('r3', 'r4') if job[4] == 'nom' else ('r4',)):
        d = _c2_run(job, rnd)
        st = _c2_states(d, job[0], job[1], rnd)
        tt, t0 = d['t'], d['t0']
        nc = d['k1_snc'] > 0.5
        r = dict(rok=ivs(tt, d['rail_ok'] < 1.0, t0), drv_off=ivs(tt, d['rly_drv'] > 0.5 * np.maximum(d['vbusp'], 1.0), t0),
                 NC=ivs(tt, nc, t0), st={}, ov={},
                 i_pre={s: float(np.mean(d[f'i(V_{s})'][tt < max(t0 - 0.2e-3, tt[1])])) for s in STRS + ('S_ph',)},
                 i_end={s: float(np.mean(d[f'i(V_{s})'][tt > tt[-1] - 1e-3])) for s in STRS + ('S_ph',)})
        for k, v in st.items():
            r['st'][k] = ivs(tt, v, t0)
            if k[0] != 'S_ph':
                r['ov'][k] = ivs(tt, v & nc, t0)
        if rnd == 'r4':
            anyA = np.zeros(len(tt), bool)
            for k, v in st.items():
                if k[0] != 'S_ph':
                    anyA |= v
            r['ov_any'] = ivs(tt, anyA & nc, t0)
        res[rnd] = r
    return dict(job=job, **res)


def _first_open(iv):
    """end of the first conducting interval that covers the event (the switch opening), ms, or None"""
    for a, b in iv:
        if a <= 0.0 + 1e-9 and (b is None or b > 0):
            return b
    return 0.0 if not iv or iv[0][0] > 0 else None


def _reclose(iv):
    """a conducting interval that starts after the event (ms) or None"""
    for a, b in iv:
        if a > 0.0:
            return a
    return None


def _fv(v):
    """a verdict dict as text (floats to 0.01 ms)"""
    f = lambda x: '-' if x is None else (f'{x:.2f}' if isinstance(x, (float, np.floating)) else
                                         ('(' + ', '.join(f(y) for y in x) + ')' if isinstance(x, tuple) else str(x)))
    return '{' + ', '.join(f'{k} {f(x)}' for k, x in v.items()) + '}'


def _arg(d, fn):
    """(value, key) of fn over a dict of values that are not None, or (None, None) if any is None"""
    if not d or any(x is None for x in d.values()):
        return None, None
    k = fn(d, key=lambda q: d[q])
    return d[k], k


def _verdict(ev, r, rnd):
    """the verdict items of one row: overlap (A conducting while K1's NC is closed), re-close after a permanent event,
    margins of the latest opening against the first output move and against K1's NC closing, the first closing against
    the NC opening ('up') and re-opening (dips); '..._by' = the string / corner that sets the number"""
    corners = ('typ', 'max') if rnd == 'r3' else oc.PM_CORNERS
    v = {}
    ov = [k for k, x in r['ov'].items() if x]
    v['overlap'] = 'yes ' + ','.join(f'{s[2:]}/{c}' for s, c in ov) if ov else 'no'
    nc_close = next((a for a, b in r['NC'] if a > 0.0), None)          # K1's NC closing after the event
    by = lambda k: f'{k[0][2:]}/{k[1]}'
    if ev in ('crow_n', 'crow_p', 'lrs_b'):
        lastA, kA = _arg({(s, c): _first_open(r['st'][(s, c)]) for s in STRS for c in corners}, max)
        lastP, kP = _arg({('S_ph', c): _first_open(r['st'][('S_ph', c)]) for c in corners}, max)
        rc = [k for k, x in r['st'].items() if _reclose(x) is not None]
        v['reclose'] = 'yes ' + ','.join(f'{s[2:]}/{c}' for s, c in rc) if rc else 'no'
        fm = min(FIRST_MOVE[ev])
        v['A_margin'] = None if lastA is None else round(fm - lastA, 2)
        if ev != 'lrs_b':
            v['ph_margin'] = None if lastP is None else round(PHO_MOVE - lastP, 2)
        v['nc_margin'] = None if lastA is None or nc_close is None else round(nc_close - lastA, 2)
        v['A_last_open'], v['A_last_by'] = lastA, None if kA is None else by(kA)
        v['ph_last_open'], v['ph_last_by'] = lastP, None if kP is None else by(kP)
    if ev == 'up':
        never = [f'{s[2:]}/{c}' for s in STRS + ('S_ph',) for c in corners if not r['st'][(s, c)]]
        v['closes'] = 'all' if not never else 'NEVER ' + ','.join(never)
        firstA, kA = _arg({(s, c): _reclose(r['st'][(s, c)]) for s in STRS for c in corners if r['st'][(s, c)]}, min)
        v['NC_open'] = r['NC'][0][1] if r['NC'] and r['NC'][0][1] is not None else None
        v['up_margin'] = None if firstA is None or v['NC_open'] is None else round(firstA - v['NC_open'], 2)
        v['A_first_close'], v['A_first_by'] = firstA, None if kA is None else by(kA)
    if ev.startswith('dip') or ev == 'open_p_10':
        backs = {(s, c): _reclose(r['st'][(s, c)]) for s in STRS for c in corners}
        first, kb = _arg(backs, min)
        v['A_back'] = None if first is None else (first, max(backs.values()))
        v['A_back_by'] = None if kb is None else by(kb)
        ncr = [b for a, b in r['NC'] if b is not None]
        v['NC_reopen'] = max(ncr) if ncr else None
        v['dip_margin'] = None if first is None or v['NC_reopen'] is None else round(first - v['NC_reopen'], 2)
        lastA, kA = _arg({(s, c): _first_open(r['st'][(s, c)]) for s in STRS for c in corners}, max)
        v['nc_margin'] = None if lastA is None or nc_close is None else round(nc_close - lastA, 2)
        v['A_last_open'], v['A_last_by'] = lastA, None if kA is None else by(kA)
    return v


_NOCMP = ('last_open', 'first_close', 'NC_open', 'A_back', 'NC_reopen', '_by', 'nc_margin', 'up_margin', 'dip_margin')


def t_c2():
    jobs = c2_jobs()
    t_start = time.time()
    out = pool(_c2_job, jobs)
    print('=== c2: om_opt4hw\'s (a3) drive for c2 (ctrl: control() as built + QG + the strings on Q2 + bbm with Q_r; no\n'
          '    programme), MUTE_T at its 60 s state, R55 2M2; times in ms after the event (the SCR firing, the -V unit stopping,\n'
          '    the J1 opening, the dip start; "up" from MUTE_T 10 mV under VREF6 with C_g empty). old = round 3 PhotoMOS model (r3:\n'
          '    typ / max) on the round-3 drive (phones AQV252G3S, 1K8); new = round 4 (r4: typ / max / min / fon) on the round-4\n'
          '    drive (phones TLP3555A, 1K69). A: AQW212S on S_main / S_cr / S_mono ("A on" lists S_main; every check uses all\n'
          '    three). K1-K5 relay corner (last field of the row): nom = L 1 H, mech typ, pick-up / drop-out mean (the first pass,\n'
          '    om_opt4hw (a3)); relF = L 0.4 H, mech typ (1.3 ms, the G6K p.5 histogram\'s fastest release), drop-out max (the\n'
          '    earliest NC closing); opS04 / opS1 / opS3 = L 0.4 / 1 / 3 H, mech max, pick-up max (the latest NC opening);\n'
          '    d0.4min ... d3max (85 C dips and open_p_10) = L 0.4 / 1 / 3 H, mech max, pick-up at its max level, drop-out at its\n'
          '    min / mean / max level (the NC re-opens latest when the coil current only just reaches drop-out before the dip\n'
          '    ends); old only at nom.\n'
          '    Conducting intervals: "x-y" ms. Verdicts: overlap = A conducting while K1\'s NC is closed (r4: any corner, and the\n'
          '    union of the corners); reclose = conducting again after a permanent event; A margin = the main L Sense first move\n'
          '    (min of beh0 / bds0 / bdm0, om_ctrl.out (6)) minus the latest A opening; phones margin = PHO\'s first move (6.5 ms,\n'
          '    ti) minus the latest phones opening; nc margin = K1\'s NC closing minus the latest A opening; up margin = A\'s first\n'
          '    closing minus the NC opening; dip margin = A\'s first re-closing minus the NC re-opening; _by = the string / corner\n'
          '    that sets the number. FLAG = a verdict that differs old -> new (nom rows).')
    nflag, flags, W = 0, [], []
    for r in out:
        if isinstance(r, tuple):
            print('    ERROR', r); continue
        ev, T, qg, qgv, rs = r['job']
        n = r['r4']
        o = r.get('r3')
        vn = _verdict(ev, n, 'r4')
        vo = _verdict(ev, o, 'r3') if o else None
        head = f"    {ev:10s} T{T:3.0f} {'QG ' if qg else 'noQG'} Vth{qgv} {rs:8s}"
        print(f"{head}: RAIL_OK low {fiv(n['rok'])}; drive off {fiv(n['drv_off'])}; K1 NC closed {fiv(n['NC'])}"
              + (f" (old drive: {fiv(o['NC'])})" if o else '') +
              f"; I pre / end mA main {n['i_pre']['S_main'] * 1e3:.2f}/{n['i_end']['S_main'] * 1e3:.2f}, "
              f"mono {n['i_pre']['S_mono'] * 1e3:.2f}/{n['i_end']['S_mono'] * 1e3:.2f}, phones {n['i_pre']['S_ph'] * 1e3:.2f}/{n['i_end']['S_ph'] * 1e3:.2f}")
        same3 = all(n['st'][(s, c)] == n['st'][('S_main', c)] for s in STRS for c in oc.PM_CORNERS)
        print(f"{'':36s} A on   " + (f"old typ {fiv(o['st'][('S_main', 'typ')])} / max {fiv(o['st'][('S_main', 'max')])}  |  " if o else '')
              + 'new ' + ' / '.join(f"{c} {fiv(n['st'][('S_main', c)])}" for c in oc.PM_CORNERS)
              + ('' if same3 else '  (C/R ' + ' / '.join(fiv(n['st'][('S_cr', c)]) for c in oc.PM_CORNERS) + '; mono ' +
                 ' / '.join(fiv(n['st'][('S_mono', c)]) for c in oc.PM_CORNERS) + ')'))
        print(f"{'':36s} phones " + (f"old typ {fiv(o['st'][('S_ph', 'typ')])} / max {fiv(o['st'][('S_ph', 'max')])}  |  " if o else '')
              + 'new ' + ' / '.join(f"{c} {fiv(n['st'][('S_ph', c)])}" for c in oc.PM_CORNERS))
        diffs = []
        if vo:
            for k in [k for k in vn if k in vo and not k.endswith(_NOCMP)]:
                a, b = vo[k], vn[k]
                if isinstance(a, float) or isinstance(b, float) or a is None or b is None:
                    if (a is None) != (b is None) or (a is not None and (a < 0) != (b < 0)):
                        diffs.append(k)
                elif a.split()[0] != b.split()[0]:
                    diffs.append(k)
        fl = ' FLAG: ' + ', '.join(diffs) if diffs else ''
        if diffs:
            nflag += 1; flags.append((r['job'], diffs, vo, vn))
        print(f"{'':36s} verdict " + (f"old {_fv(vo)}  |  " if vo else '') + f"new {_fv(vn)}; union-of-corners overlap "
              f"{fiv(n['ov_any'])}{fl}")
        W.append((r['job'], vo, vn))
    print(f"    {len(out)} rows ({sum(2 if j[4] == 'nom' else 1 for j in jobs)} runs), {nflag} with a changed verdict; wall "
          f"{time.time() - t_start:.0f} s")
    for job, diffs, vo, vn in flags:
        print(f'      FLAG {job}: {diffs}: old {_fv({k: vo[k] for k in diffs})} -> new {_fv({k: vn[k] for k in diffs})}')
    # the worst case of each check over the QG rows: the corner (PhotoMOS, relay, T, Vth) that minimises the margin
    print('    worst cases over the QG rows (every T and Vth; old = r3 typ / max at relay nom; new = r4 typ / max / min / fon at\n'
          '    every relay corner; "nom only" = the new model at the first pass\'s relay corner):')
    sel = lambda key, f: [(v[key], j, v) for j, v in f if v and v.get(key) is not None]
    for lab, key, rows_ in (('old', 1, [w for w in W if w[1]]), ('new nom only', 2, [w for w in W if w[0][4] == 'nom']),
                            ('new', 2, W)):
        g = [(w[0], w[key]) for w in rows_ if w[0][2]]

        def fm(L, byk=None):
            if not L:
                return '-'
            m = min(L, key=lambda q: q[0])
            j, v = m[1], m[2]
            return (f'{m[0]:.2f} ms ({j[0]} {j[1]:.0f} C Vth {j[3]} {j[4]}' + (f', {v.get(byk)}' if byk and v.get(byk) else '') + ')')
        ov = [j for j, v in g if v['overlap'] != 'no']
        rc = [j for j, v in g if v.get('reclose', 'no') != 'no']
        nv = [j for j, v in g if v.get('closes', 'all') != 'all']
        if lab == 'new':
            for k in ('A_margin', 'ph_margin', 'nc_margin', 'up_margin', 'dip_margin'):
                Lk = sel(k, g)
                if Lk:
                    C2_WORST[k] = min(Lk, key=lambda q: q[0])[1]
        print(f"      {lab}: A open before the main L Sense moves {fm(sel('A_margin', g), 'A_last_by')}; phones open before PHO "
              f"moves {fm(sel('ph_margin', g), 'ph_last_by')};\n"
              f"           K1 NC closes after the latest A opening (crowbars, lrs_b, dips) {fm(sel('nc_margin', g), 'A_last_by')};\n"
              f"           up: A first closing after the NC opens {fm(sel('up_margin', g), 'A_first_by')}; dips: A back after the NC "
              f"re-opens {fm(sel('dip_margin', g), 'A_back_by')};\n"
              f"           overlaps {len(ov)}, re-closes after a permanent event {len(rc)}, a switch that never closes after up {len(nv)}"
              + (f" ({', '.join(map(str, ov[:4]))})" if ov else ''))
    print()
    return out


# ========================================================================================================= strings
# The c2 drive's steady LED currents against the currents the PhotoMOS need (repair pass: the corner that minimises the
# margin, pmfix check). Drive corners as om_opt4hw (a2): 'typ' = Q1 sim/mute.cir's MMBT3904 card, QG / Q2 BSS138 VGS(th)
# 1.3 V, KP 0.31 (RDS(on) ~1 ohm); 'min' = Q1 with BF scaled to the datasheet minimum hFE 60 at 50 mA (q1min_cal), QG /
# Q2 VGS(th) 1.5 V, KP 0.056 (RDS(on) 6 ohm at 4.5 V). LED VF: typ, or max = +0.15 V (om_opt4hw ESTIMATE, Panasonic) /
# +0.16 V (TLP3555A, its 1.80 V max at 10 mA), and for the AQW212S also +0.25 V (ASCTB141E p.2: VF 1.25 typ / 1.5 V max at
# 50 mA, taken at the strings' 8 mA: est.). The lowest bus the drive runs on = RAIL_OK's +V threshold: D7 BZT52C6V2-7-F
# at BV 6.2 V (the model card) or 5.8 V (the minimum VZ at 5 mA of the BZT52C family table: ESTIMATE, no D7 datasheet on
# disk), R50 / R51 nominal or R50 -1 % / R51 +1 % (1 % parts assumed: the lowest threshold); the zener's temperature
# coefficient is not modelled (a 6.2 V zener's is small and positive: it would raise the threshold when hot, i.e. help).
# MUTE_T starts at its steady value for that bus (D8 off): om_opt4hw._steady starts every bus from the 17 V bus's 60 s
# state (16.11 V), which at 13.6 V holds RAIL_OK at ~14.8 V through D8 / R56 (deck bug, reported).
STR_R = {'built': (1000.0, 1300.0, 1690.0),           # (S_main = S_cr, S_mono, R_ph): the proposal's values
         'cand': (787.0, 1100.0, 1430.0)}            # a design option (repair pass): >= +10 % / >= 5 mA at the lowest bus
VZ_DIV = {'nom': (6.2, 1.0, 1.0), 'vzmin': (5.8, 1.0, 1.0), 'low': (5.8, 0.99, 1.01)}   # (D7 BV, R50 x, R51 x)
REC_IF = 5e-3                # recommended LED current: AQW21xS 'input LED current 5 mA'; TLP3555A Rev.4.0.A section 9 IF min 5 mA


@contextlib.contextmanager
def drive_corner(vz=6.2, r50=1.0, r51=1.0, aqw_dv=0.15, rvals=STR_R['built'], qmin_bf=None):
    """om_ctrl / om_opt4hw patched for one strings run (this process only): D7's BV, R50 / R51, the AQW212S VF max
    offset, the string resistors, Q1's 'min' BF scale"""
    o_models, o_control, o_led, o_line, o_rph, o_bf = oc.MODELS, oc.control, H.led_model, H.STR_LINE, H.R_PH_TLP, H.QMIN_BF
    m = oc.MODELS.replace('.model DZ62 D(BV=6.2 ', f'.model DZ62 D(BV={vz:g} ')
    assert f'BV={vz:g} ' in m
    oc.MODELS = m

    def ctl(*a, **k):
        txt, names = o_control(*a, **k)
        for old, new in ((' sense_p 56k\n', f' sense_p {56e3 * r50:.6g}\n'), ('R51 sense_p 0 47k\n', f'R51 sense_p 0 {47e3 * r51:.6g}\n')):
            assert txt.count(old) == 1
            txt = txt.replace(old, new)
        return txt, names
    oc.control = ctl

    def led(part, corner='typ'):
        if part == 'AQW212S' and corner == 'max':
            IS = H.LED_IS[H.LED_FAM[part]] * math.exp(-aqw_dv / (H.N_LED * H.VT25))
            return f'.model DL_{part}_{corner} D(IS={IS:.4e} N={H.N_LED} RS={H.LED_RS[part]} EG=1.47 XTI=3 CJO=30p)\n'
        return o_led(part, corner)
    H.led_model = led
    H.STR_LINE = [('S_main', 4, rvals[0]), ('S_cr', 4, rvals[0]), ('S_mono', 2, rvals[1])]
    H.R_PH_TLP = rvals[2]
    if qmin_bf is not None:
        H.QMIN_BF = qmin_bf
    try:
        yield
    finally:
        oc.MODELS, oc.control, H.led_model, H.STR_LINE, H.R_PH_TLP, H.QMIN_BF = o_models, o_control, o_led, o_line, o_rph, o_bf


def _thr_job(job):
    """RAIL_OK's +V threshold (bus V where RAIL_OK falls; +VBUS ramped 0.4 V/100 ms, -VBUS -17 V) for one D7 / R50 / R51"""
    key, = job
    vz, r50, r51 = VZ_DIV[key]
    est = 13.53 * vz / 6.2 * (r50 * 56 + r51 * 47) / (r51 * 103)
    with drive_corner(vz, r50, r51):
        txt, _ = oc.control(coils=0)
        src = f'VBP vbusp 0 PWL(0 {est + 0.25:.4f} 2m {est + 0.25:.4f} 102m {est - 0.25:.4f})\nVBN vbusn 0 -17\n'
        d = oc.run(src + txt, f'pmfix_thr_{key}', 0.102, ['rail_ok', 'vbusp', 'vref6'], tstep='20u', tmax='20u')
    tc = oc.cross(d['t'], d['rail_ok'], 0, rising=False)
    return dict(key=key, thr=float(np.interp(tc, d['t'], d['vbusp'])), vref6=float(np.interp(tc, d['t'], d['vref6'])))


def _str_job(job):
    """one steady run of the c2 drive: (bus, T, drive, ledc, aqw_dv, R set, VZ / divider key, Q1 min BF scale)"""
    bus, T, drive, ledc, aqw_dv, rkey, vzkey, qbf = job
    vz, r50, r51 = VZ_DIV[vzkey]
    q1, qgv, qgk = ('typ', 1.3, 0.31) if drive == 'typ' else ('min', 1.5, 0.056)
    rv = STR_R[rkey] if isinstance(rkey, str) else rkey
    mt = (10 * (bus - 0.3) + 7.2) / 11            # MUTE_T's steady value: R55 from RAIL_OK (~bus - 0.3 V), R57 from MUTE_GO
    with drive_corner(vz, r50, r51, aqw_dv, rv, qbf):
        t, on_drv, on_y, names = H.drive_text('c2', T=T, qg=True, q1=q1, qgv=qgv, qgk=qgk, ledc=ledc)
        src = f'VBP vbusp 0 {bus:.6g}\nVBN vbusn 0 -17\n'
        allstr = on_drv + on_y
        vecs = ['rail_ok', 'mute_go', 'mute_t', 'rly_drv', 'q1c', 'q1e', 'vref6', 'g2', 'y', 'i(VIC)', 'i(VQ2)'] + \
               [f'i(V_{s})' for s in allstr]
        tag = f'pmfix_str_{bus:.3f}_{T:g}_{drive}_{ledc}_{aqw_dv}_{vzkey}'
        d = H.run(src + t, tag, 4e-3, vecs, tstep='10u', tmax='20u', ic=H.ic_text(names, mt=mt, g2=vz - 0.04),
                  options=f'temp={T}')
    e = {k: float(v[-1]) for k, v in d.items()}
    return dict(job=job, s={s: e[f'i(V_{s})'] for s in allstr}, rok=e['rail_ok'], go=e['mute_go'], mt0=mt, mt1=e['mute_t'],
                vref6=e['vref6'], ic=e['i(VIC)'], vce=e['q1c'] - e['q1e'], vds=e['q1e'], vy=e['y'], g2=e['g2'],
                drv=e['rly_drv'])


def _margins(r):
    """per string: (I, operate current needed at T (slow corner), margin vs it, margin vs the recommended 5 mA)"""
    T = r['job'][1]
    out = {}
    for s in STRS + ('S_ph',):
        part = 'TLP3555A' if s == 'S_ph' else 'AQW212S'
        I = r['s'][s]
        on_m = oc.pm_thresholds(part, T, 'max')[0]
        out[s] = (I, on_m, I / on_m - 1, I / REC_IF - 1)
    return out


def _t_cross(I85, I25, part):
    """the ambient (C) above which a slow-corner unit (r4 'max') no longer closes on this string current: the current
    taken linear in T between the 25 and 85 C runs; None if it closes up to 85 C"""
    for T10 in range(250, 851):
        T = T10 / 10
        I = I25 + (I85 - I25) * (T - 25) / 60
        if oc.pm_thresholds(part, T, 'max')[0] > I:
            return T
    return None


def t_strings():
    t_start = time.time()
    H.QMIN_BF = None
    cal = H.q1min_cal()                                     # (h0, BF scale, hFE(50 mA), hFE(100 mA), typ hFE(100 mA))
    qbf = H.QMIN_BF
    thr = {r['key']: r for r in pool(_thr_job, [(k,) for k in VZ_DIV])}
    jobs = []
    # (A) the first pass's rows (typ drive, 13.6 / 17 V, VZ 6.2), now with MUTE_T at its steady value for the bus
    for T in (0.0, 25.0, 85.0):
        for bus in (13.6, 17.0):
            for ledc in ('typ', 'max'):
                jobs.append((bus, T, 'typ', ledc, 0.15, 'built', 'nom', qbf))
            jobs.append((bus, T, 'typ', 'max', 0.15, (1000.0, 1300.0, 1800.0), 'nom', qbf))
    # (B) the drive's min corner just above RAIL_OK's threshold (+20 mV) for each D7 / divider case, VF max (+0.15 / +0.25
    # V on the AQW212S), R_ph 1K69 / 1K8
    for key in VZ_DIV:
        bus = round(thr[key]['thr'] + 0.02, 3)
        for T in (0.0, 25.0, 85.0):
            for dv in (0.15, 0.25):
                jobs.append((bus, T, 'min', 'max', dv, 'built', key, qbf))
                jobs.append((bus, T, 'min', 'max', dv, (1000.0, 1300.0, 1800.0), key, qbf))
    # (C) the design option 'cand' (S_main / S_cr 787R, S_mono 1K1, R_ph 1K43): the lowest bus at the min corner, and
    # the highest currents (17 V and the PSU's 19.7 V fault peak, typ drive, VF min, 0 C) for the parts' ratings
    bl = round(thr['low']['thr'] + 0.02, 3)
    for T in (0.0, 25.0, 85.0):
        jobs.append((bl, T, 'min', 'max', 0.25, 'cand', 'low', qbf))
        jobs.append((bl, T, 'min', 'max', 0.15, 'cand', 'low', qbf))
    for bus in (17.0, 19.7):
        jobs.append((bus, 0.0, 'typ', 'min', 0.15, 'cand', 'nom', qbf))
        jobs.append((bus, 0.0, 'typ', 'min', 0.15, 'built', 'nom', qbf))
    out = pool(_str_job, jobs)
    print('=== strings: the round-4 c2 drive in its steady un-muted state (ctrl: control() as built + QG + the strings on Q2 /\n'
          '    RLY_DRV, 4 ms at a fixed bus, MUTE_T at its steady value for that bus) - each string\'s LED current against the\n'
          '    operate current of the slow corner (r4 pm_thresholds \'max\' at T: AQW212S 3.0 mA x fig. 5 ratio, TLP3555A 3.0 mA x\n'
          '    fig. 16.1.6 ratio: the ratio-scaled limits, est.) and against the recommended 5 mA (AQW21xS p.2; TLP3555A\n'
          '    Rev.4.0.A section 9 IF min 5 mA). Once closed, a switch holds down to its turn-off current (<= 1.1 mA here).')
    print(f'  Q1 "min" (om_opt4hw q1min_cal): BF x {cal[1]:.4f} -> hFE {cal[2]:.1f} at 50 mA (datasheet min 60), {cal[3]:.1f} at 100 mA')
    print('  RAIL_OK +V threshold (the lowest +VBUS with the drive on; +VBUS ramped down, -VBUS -17 V; ctrl):')
    for k, (vz, a, b) in VZ_DIV.items():
        print(f"    {k:6s} D7 BV {vz:.1f} V, R50 x {a:.2f}, R51 x {b:.2f}: threshold {thr[k]['thr']:.3f} V (VREF6 there {thr[k]['vref6']:.3f} V)")
    rows = [r for r in out if not isinstance(r, tuple)]
    for r in out:
        if isinstance(r, tuple):
            print('    ERROR', r)
    # every row must have the drive on (RAIL_OK and MUTE_GO high) and MUTE_T steady with D8 off
    bad = [r['job'] for r in rows if not (r['rok'] > 1 and r['go'] > 1 and r['mt1'] < r['rok'] + 0.3 and abs(r['mt1'] - r['mt0']) < 0.05)]
    print(f'  rows with the drive off or MUTE_T not steady: {bad or "none"}')
    hdr = (f'    {"+VBUS":>6s} {"T":>3s} {"drive":5s} {"VF":>8s} {"D7/div":6s} | ' +
           ' | '.join(f'{s[2:]:>4s} mA vs op (margin) vs 5 mA' for s in STRS + ('S_ph',)) + ' | Q1 IC VCE, QG VDS, Q2 VDS, RAIL_OK')
    print('  (A) the first pass\'s rows, MUTE_T fixed (typ drive, VZ 6.2 V, R_ph 1K69; "1K8" = the phones string with 1K8):')
    print(hdr)

    def line(r, tag=''):
        bus, T, drive, ledc, dv, rk, vk, _ = r['job']
        m = _margins(r)
        vf = ledc if ledc in ('typ', 'min') else f'max+{dv:.2f}'
        cells = ' | '.join(f'{m[s][0] * 1e3:5.2f} vs {m[s][1] * 1e3:4.2f} ({m[s][2] * 100:+5.1f} %) {m[s][3] * 100:+4.0f} %' for s in STRS + ('S_ph',))
        return (f'    {bus:6.3f} {T:3.0f} {drive:5s} {vf:>8s} {vk:6s} | {cells} | {r["ic"] * 1e3:4.1f} mA {r["vce"]:.3f}, '
                f'{r["vds"]:.3f}, {r["vy"]:.3f}, {r["rok"]:.2f}{tag}')
    for r in rows:
        if r['job'][2] == 'typ' and r['job'][3] != 'min':
            print(line(r, '  1K8' if not isinstance(r['job'][5], str) else ''))
    print('  (B) the drive\'s min corner just above RAIL_OK\'s threshold, VF max (+0.15 / +0.25 V on the AQW212S), R_ph 1K69 / 1K8:')
    print(hdr)
    for r in rows:
        if r['job'][2] == 'min' and r['job'][5] != 'cand':
            print(line(r, '  1K8' if not isinstance(r['job'][5], str) else ''))
    # least margins and where they are
    print('  least margins (B rows with the built values; the 1K8 phones rows separately):')
    built = [r for r in rows if r['job'][2] == 'min' and r['job'][5] == 'built']
    alt = [r for r in rows if r['job'][2] == 'min' and not isinstance(r['job'][5], str)]
    worst = {}
    for lab, rs, strs in (('built', built, STRS + ('S_ph',)), ('R_ph 1K8', alt, ('S_ph',))):
        for s in strs:
            ms = [(_margins(r)[s], r) for r in rs]
            (I, op, mop, m5), r = min(ms, key=lambda q: q[0][2])
            (I5, _, _, m55), r5 = min(ms, key=lambda q: q[0][3])
            bus, T, drive, ledc, dv, rk, vk, _ = r['job']
            print(f'    {lab:8s} {s:6s}: vs the slow operate current {mop * 100:+5.1f} % ({I * 1e3:.2f} vs {op * 1e3:.2f} mA; {bus:.3f} V, '
                  f'{T:.0f} C, VF max+{dv:.2f}, {vk}); vs 5 mA {m55 * 100:+5.1f} % ({I5 * 1e3:.2f} mA; {r5["job"][0]:.3f} V, '
                  f'{r5["job"][1]:.0f} C, {r5["job"][6]})')
            worst[(lab, s)] = (mop, m55, r, r5)
    # the ambient above which a slow unit no longer closes on the lowest bus (current linear in T between 25 and 85 C)
    print('  the ambient above which a slow-corner unit stays open on the lowest bus (string current linear in T between the 25 and\n'
          '  85 C rows; min drive, VF max):')
    for vk in VZ_DIV:
        for dv in (0.15, 0.25):
            cells = []
            for s in STRS + ('S_ph',):
                part = 'TLP3555A' if s == 'S_ph' else 'AQW212S'
                g = {r['job'][1]: r['s'][s] for r in built if r['job'][6] == vk and r['job'][4] == dv}
                tc = _t_cross(g[85.0], g[25.0], part)
                cells.append(f"{s[2:]} {'> 85' if tc is None else f'{tc:.1f}'} C")
            print(f"    {vk:6s} (bus {thr[vk]['thr'] + 0.02:.3f} V) VF max+{dv:.2f}: " + ', '.join(cells))
    print('  (C) a design option, not the proposal (needs Ruslan): S_main / S_cr 787R, S_mono 1K1, R_ph 1K43 - the lowest bus\n'
          '  (\'low\'), the min drive corner, VF max; then the highest currents (typ drive, LED VF min, 0 C) at 17 V and at the\n'
          '  PSU\'s 19.7 V fault peak, built values against the option, with the string resistors\' dissipation:')
    print(hdr)
    for r in rows:
        if r['job'][5] == 'cand' and r['job'][2] == 'min':
            print(line(r, '  cand'))
    for r in rows:
        if r['job'][3] == 'min':
            rv = STR_R[r['job'][5]]
            pw = [r['s'][s] ** 2 * R for s, R in (('S_main', rv[0]), ('S_mono', rv[1]), ('S_ph', rv[2]))]
            print(line(r, f"  {r['job'][5]}; P(R) main {pw[0] * 1e3:.0f} / mono {pw[1] * 1e3:.0f} / ph {pw[2] * 1e3:.0f} mW; "
                          f"+VBUS LED total {sum(r['s'].values()) * 1e3:.1f} mA"))
    print(f'  wall {time.time() - t_start:.0f} s')
    print()
    return dict(rows=rows, thr=thr, qbf=qbf, worst=worst)


# ========================================================================================================== option
C2_WORST = {}      # set by t_c2: check -> the row (job) with the least margin (new model, every relay corner)
OPT_JOBS = [('up', 85.0, True, 0.8, 'opS3'), ('dip_p_1', 85.0, True, 0.8, 'opS1'), ('crow_n', 0.0, True, 1.3, 'nom'),
            ('crow_p', 0.0, True, 1.3, 'nom'), ('open_p_10', 0.0, True, 1.3, 'relF')]     # if c2 was not run here


def _opt_job(job):
    """one c2 row (r4 only) with the strings at resistor set job[5] ('built' / 'cand')"""
    rv = STR_R[job[5]]
    o_line, o_rph = H.STR_LINE, H.R_PH_TLP
    H.STR_LINE = [('S_main', 4, rv[0]), ('S_cr', 4, rv[0]), ('S_mono', 2, rv[1])]
    H.R_PH_TLP = rv[2]
    try:
        d = _c2_run(job[:5], 'r4')
    finally:
        H.STR_LINE, H.R_PH_TLP = o_line, o_rph
    st = _c2_states(d, job[0], job[1], 'r4')
    tt, t0 = d['t'], d['t0']
    nc = d['k1_snc'] > 0.5
    r = dict(NC=ivs(tt, nc, t0), st={k: ivs(tt, v, t0) for k, v in st.items()},
             ov={k: ivs(tt, v & nc, t0) for k, v in st.items() if k[0] != 'S_ph'},
             i_pre={s: float(np.mean(d[f'i(V_{s})'][tt < max(t0 - 0.2e-3, tt[1])])) for s in STRS + ('S_ph',)},
             i_end={s: float(np.mean(d[f'i(V_{s})'][tt > tt[-1] - 1e-3])) for s in STRS + ('S_ph',)})
    return dict(job=job, r=r)


def t_option():
    """the c2 timing rows that set the least margins, built string resistors against the design option of section
    strings (S_main / S_cr 787R, S_mono 1K1, R_ph 1K43): more LED current closes A and the phones sooner"""
    t_start = time.time()
    rows = list(dict.fromkeys(list(C2_WORST.values()) or OPT_JOBS)) + [('crow_n', 0.0, False, 1.3, 'nom')]
    out = pool(_opt_job, [j + (rk,) for j in rows for rk in ('built', 'cand')])
    print('=== option: the c2 rows that set the least margins (section c2\'s worst cases' + ('' if C2_WORST else ', fixed list: c2 not run') +
          '; and the noQG -V crowbar row)\n    with the string resistors of the design option (S_main / S_cr 787R, S_mono 1K1, R_ph 1K43)'
          ' against the built values\n    (1K0 / 1K3 / 1K69); ctrl + r4 (every corner), K1-K5 at the relay corner of the row; margins as section c2 (ms)')
    by = {}
    for r in out:
        if isinstance(r, tuple):
            print('    ERROR', r); continue
        by[r['job']] = r
    keys = ('overlap', 'A_margin', 'ph_margin', 'nc_margin', 'up_margin', 'dip_margin', 'reclose', 'closes')
    for j in rows:
        cells = []
        for rk in ('built', 'cand'):
            r = by.get(j + (rk,))
            if not r:
                cells.append(f'{rk}: ERROR'); continue
            v = _verdict(j[0], r['r'], 'r4')
            cells.append(f"{rk}: I main / mono / ph {r['r']['i_end']['S_main'] * 1e3:.2f} / {r['r']['i_end']['S_mono'] * 1e3:.2f} / "
                         f"{r['r']['i_end']['S_ph'] * 1e3:.2f} mA " + _fv({k: v[k] for k in keys if k in v}))
        print(f"    {j[0]:8s} T{j[1]:3.0f} {'QG ' if j[2] else 'noQG'} Vth{j[3]} {j[4]:4s}: " + '\n' + ' ' * 40 + ('\n' + ' ' * 40).join(cells))
    print(f'    {len(out)} runs; wall {time.time() - t_start:.0f} s')
    print()
    return out


# ========================================================================================================== faults
FAULT_CASES = [('-V crowbar (real bus)', dict(event='crow_n'), 0.06, 'PRE'),
               ('+V crowbar (real bus)', dict(event='crow_p'), 0.06, 'PRE'),
               ('mains-off, +V first', dict(event='off_pfirst'), 0.3, 'PRE'),
               ('mains-off, -V first', dict(event='off_nfirst'), 0.3, 'PRE'),
               ('one LRS stops: +V (rail lost)', dict(event='lrs_a'), 0.3, 'PRE'),
               ('one LRS stops: -V (rail lost)', dict(event='lrs_b'), 0.3, 'PRE'),
               ('U27 out -> +VP 0.5R', dict(fail='u27p_l'), 0.35, 0.02),
               ('U26A out -> -VP 10R', dict(fail='u26n_l'), 0.35, 0.02),
               ('R3 open (+VP feed)', dict(fail='r3'), 1.0, 0.02),
               ('R4 open (-VP feed)', dict(fail='r4'), 1.0, 0.02)]
PH_IFN = 7.6e-3     # the phones string's current at 17 V, 25 C (c2 section, r4 drive: 7.6-7.7 mA) = the dark time's IFn


def fault_rows():
    rows = []
    for nm, kw, span, tev in FAULT_CASES:
        for prog, ro in ((0, False), (1, False), (1, True)):
            if prog and kw.get('event', '').startswith('off'):
                continue
            if ro and not kw.get('event'):
                continue
            rows.append((nm, kw, span, tev, prog, ro))
    return rows


def _fault_job(job):
    (nm, kw, span, tev, prog, ro), corner, T, pin = job[:4]
    coff = job[4] if len(job) > 4 else None           # Coff override (F) for the 85 C residual check
    tev = oc.PRE if tev == 'PRE' else tev
    vs = 0.7746 * 1.4142 if prog else 0.0
    orig = oc.photomos
    oc.photomos = lambda name, part, c='typ', T_=25.0, IF=None, tsw=20e-6: orig(name, part, corner, T, IF or PH_IFN, tsw,
                                                                               dc=1 if pin else None)
    c0 = oc.PM['TLP3555A']['coff']
    if coff is not None:
        oc.PM['TLP3555A']['coff'] = coff
    try:
        P3.pm_override(oc)
        txt = (P3.faults_deck(oc, vsig=vs, **dict(kw, ro=ro)) +
               f'.options reltol=1e-4 abstol=1e-10 vntol=1e-6 method=gear itl4=200 cshunt=1e-12 temp={T:g}\n')
    finally:
        oc.photomos = orig
        oc.PM['TLP3555A']['coff'] = c0
    d = P3.run_tran(txt, f'pmfix_{corner}_{T:g}', tev + span, 20e-6, 20e-6, P3.FVECS, P3.FCOLS, timeout=1800)
    t = d['t']
    dt = np.diff(t)
    if np.any(dt < 0):
        P3.REJECTED.append(('pmfix faults', 'time vector decreasing'))
        raise P3.SimError('time vector decreasing')
    keep = np.append(dt != 0, True)            # repeated print of one time point: keep the last (om_ctrl.run's rule)
    d = {k: v[keep] for k, v in d.items()}
    r = P3.fault_summary(d, tev, 32)
    return dict(row=(nm, prog, ro), corner=corner, T=T, pin=pin, coff=coff, line=faults_line(nm, prog, ro, r, tev),
                r={k: (None if v is None else float(v)) for k, v in r.items()}, tev=tev,
                pho_pk=float(np.max(np.abs(d['phol'][d['t'] > tev]))) if 'phol' in d else None)


def _parse_fault_line(l):
    g = lambda pat: (lambda m: None if m is None or m.group(1).strip() == '-' else float(m.group(1)))(re.search(pat, l))
    return dict(open=g(r' open\s+([-0-9.]+|\s+-\s)'), reclose=('RECLOSED' in l), after=g(r'after open\+1ms\s+([-0-9.]+)'),
                E=g(r' E\s+([-0-9.]+)'), first=g(r'first\s+([-0-9.]+|\s+-\s)'), lf=g(r' LF\s+([-0-9.]+)'))


def t_faults():
    rows = fault_rows()
    combos = [('typ', 25.0), ('max', 0.0), ('max', 25.0), ('max', 85.0), ('min', 0.0), ('min', 25.0), ('min', 85.0),
              ('typ', 0.0), ('typ', 85.0), ('fon', 0.0), ('fon', 25.0), ('fon', 85.0)]
    # the recorded deck at typ 25 C as it was (no DC pin); every corner / T with the element pinned lit for the operating
    # point (photomos(dc=1)): without it the latch's hysteresis band makes gmin / source stepping fail at node xu?.h at
    # 0 C and with the 'max' band at 85 C (60 of 198 runs rejected in the first pass, 'singular matrix'); typ 25 C is run
    # both ways to show the pin changes nothing else
    jobs = [(row, 'typ', 25.0, False) for row in rows] + [(row, c, T, True) for c, T in combos for row in rows]
    # the 85 C jack residual after the opening (first pass: 9-14 mV at 85 C against 0.2-2.8 mV at 0 / 25 C): the same
    # rows with the TLP3555A's Coff cut from 250 pF to 1 pF - if the residual came through the open switch it would drop
    cof = [r for r in rows if r[0].startswith(('mains-off', 'one LRS')) and not r[4]]
    jobs_c = [(row, 'typ', T, True, cf) for row in cof for T in (25.0, 85.0) for cf in (1e-12,)]
    t_start = time.time()
    out_c = pool(_fault_job, jobs_c)
    out = pool(_fault_job, jobs)
    rec = {}
    sec = False
    for l in open(os.path.join(HERE, 'om_phones3.out')).read().splitlines():
        if l.startswith('=== (d)'):
            sec = True; continue
        if sec and l.startswith('==='):
            break
        if sec and l.startswith('  ') and (' sil ' in l or ' 0dBu' in l):
            key = (l[2:34].strip(), 0 if l[35:39].strip() == 'sil' else 1, '+D_ro' in l[39:46])
            rec[key] = l
    print('=== faults: om_phones3 (d) (the as-built control without QG on the real bus, the phones string / shunt / detector / VP\n'
          '    window at component level, om_phones2 beh composites, vmin 0) with the round-4 TLP3555A element (photomos(), IFn\n'
          f'    {PH_IFN * 1e3:.1f} mA) per corner and T (the whole deck at that temperature: .options temp). Columns as om_phones3.out (d): ms\n'
          '    after the event; "open" = both PhotoMOS past the datasheet opening point. First the typ 25 C rows under the recorded\n'
          '    (round 3) ones, then every corner / T; FLAG = a change of: re-close, open time by > 0.05 ms, jack after open+1ms by\n'
          '    > 10 % and > 1 mV, energy by > 10 % and > 1 uJ, first move')
    by, nopin = {}, {}
    for r in out:
        if isinstance(r, tuple):
            print('    ERROR', r); continue
        if r['pin']:
            by[(r['row'], r['corner'], r['T'])] = r
        else:
            nopin[r['row']] = r
    same = sum(1 for k, r in nopin.items() if by.get((k, 'typ', 25.0)) and by[(k, 'typ', 25.0)]['line'] == r['line'])
    print(f'  typ 25 C with the DC pin against without it: {same} / {len(nopin)} rows identical to the printed digits; the others:')
    for k, r in nopin.items():
        q = by.get((k, 'typ', 25.0))
        if q and q['line'] != r['line']:
            a, b = r['r'], q['r']
            dd = []
            for key, lab, sc in (('t_open', 'open', 1e3), ('reclose', 'reclose', 1e3), ('after', 'after', 1e3), ('lf', 'LF', 1e3),
                                 ('e', 'E', 1e6), ('t_det', 'flt', 1e3)):
                x, y = a.get(key), b.get(key)
                if x is None or y is None:
                    if x != y: dd.append(f'{lab} {x} / {y}')
                elif abs(x - y) * sc >= 0.005:
                    dd.append(f'{lab} {x * sc:.3f} / {y * sc:.3f}')
            print(f"    {k[0][:30]:30s} {'0dBu' if k[1] else 'sil ':4s}{' +D_ro' if k[2] else '      '}: (no pin / pin) " + '; '.join(dd))
    by.update({(k, 'typ', 25.0): r for k, r in nopin.items()})       # the old-vs-new comparison uses the unpinned deck
    nflag = 0
    for row in rows:
        key = (row[0], row[4], row[5])
        n = by.get((key, 'typ', 25.0))
        o = rec.get(key)
        print('  old ' + (o.strip() if o else '(no record)'))
        if not n:
            print('  new (failed)'); continue
        print('  new ' + n['line'].strip())
        if o:
            a, b = _parse_fault_line(o), _parse_fault_line(n['line'])
            d = []
            if a['reclose'] != b['reclose']: d.append('reclose')
            if (a['open'] is None) != (b['open'] is None) or (a['open'] is not None and abs(a['open'] - b['open']) > 0.05): d.append('open')
            if a['after'] is not None and b['after'] is not None and abs(a['after'] - b['after']) > max(1.0, 0.1 * abs(a['after'])): d.append('after')
            if a['E'] is not None and b['E'] is not None and abs(a['E'] - b['E']) > max(1.0, 0.1 * abs(a['E'])): d.append('E')
            if (a['first'] is None) != (b['first'] is None): d.append('first')
            if d:
                nflag += 1
                print('      FLAG ' + ', '.join(d))
    print()
    print('  every corner / T (open = the later of the two switches; reclose = RECLOSED a-b; after / LF / E as above):')
    print(f'  {"row":42s} ' + ' '.join(f'{c}{T:3.0f}C'.rjust(22) for c, T in combos))
    worst = {}
    for row in rows:
        key = (row[0], row[4], row[5])
        cells = []
        for c, T in combos:
            r = by.get((key, c, T))
            if not r:
                cells.append(' ' * 15 + 'ERROR'); continue
            q = r['r']; tev = r['tev']
            op = '-' if q['t_open'] is None else f"{(q['t_open'] - tev) * 1e3:.2f}"
            rc = '' if q.get('reclose') is None else f"R{(q['reclose'] - tev) * 1e3:.1f}"
            af = '-' if q['after'] is None else f"{q['after'] * 1e3:.1f}"
            cells.append(f'{op}{rc}/{af}/{q["e"] * 1e6:.1f}'.rjust(22))
            w = worst.setdefault(key, dict(open=-1, combo=None, rc=[]))
            if q['t_open'] is not None and q['t_open'] - tev > w['open']:
                w['open'] = q['t_open'] - tev; w['combo'] = (c, T)
            if q.get('reclose') is not None:
                w['rc'].append((c, T))
        lab = f"{row[0][:30]} {'0dBu' if row[4] else 'sil'}{' +D_ro' if row[5] else ''}"
        print(f'  {lab:42s} ' + ' '.join(cells))
    print('  (cell: open ms [R = re-closed from ms] / jack after open+1ms mV / energy uJ)')
    print('  latest opening per row and the corners with a re-close:')
    for row in rows:
        key = (row[0], row[4], row[5])
        w = worst.get(key)
        if w:
            print(f"    {row[0][:30]:30s} {'0dBu' if row[4] else 'sil ':4s}{' +D_ro' if row[5] else '      '}: latest open "
                  f"{w['open'] * 1e3:.2f} ms ({w['combo'][0]} {w['combo'][1]:.0f} C); re-close at {w['rc'] or 'none'}")
    print('  the jack residual after the opening against the TLP3555A\'s Coff (typ; pinned; mV after open+1ms): Coff 250 pF (the\n'
          '  table above) / 1 pF')
    for r in out_c:
        if isinstance(r, tuple):
            print('    ERROR', r); continue
        q = by.get((r['row'], 'typ', r['T']))
        a = '-' if not q or q['r']['after'] is None else f"{q['r']['after'] * 1e3:.2f}"
        b = '-' if r['r']['after'] is None else f"{r['r']['after'] * 1e3:.2f}"
        pa = '-' if not q or q.get('pho_pk') is None else f"{q['pho_pk']:.3f}"
        print(f"    {r['row'][0][:30]:30s} sil {r['T']:3.0f} C: {a} / {b} mV (PHO L peak after the event {pa} / "
              f"{r['pho_pk']:.3f} V)")
    print(f'    {len(out) + len(out_c)} runs, {nflag} typ-25 C rows flagged against the record; wall {time.time() - t_start:.0f} s')
    print()
    return out


# ============================================================================================================ main
SECTIONS = ['data', 'pmcheck', 'selftest', 'legacy', 'c2', 'strings', 'option', 'faults']

if __name__ == '__main__':
    use_local_ngspice()
    if sys.argv[1:] == ['_legacy_child']:
        legacy_child()
        sys.exit(0)
    assert not oc.PM_LEGACY, 'run om_pmfix.py without OM_PM_LEGACY (its legacy section sets it in a child)'
    sec = [s for s in SECTIONS if s in sys.argv[1:]] or SECTIONS
    t0 = time.time()
    v = subprocess.run(['ngspice', '-v'], capture_output=True, text=True).stdout.split('\n')
    print('om_pmfix.py (round 4, item pmfix), ngspice', (v[1] if len(v) > 1 else v[0]).strip()[:40],
          f"({shutil.which('ngspice')}) - every run checked: no abort / timestep / singular-matrix / doAnalyses message, "
          'time vector to tstop and strictly increasing, no interp / linearize')
    print()
    for s in sec:
        globals()['t_' + s]()
        sys.stdout.flush()
    print(f'rejected runs: {len(REJ)} {REJ[:10]}; sections {sec}; wall {time.time() - t0:.0f} s')
