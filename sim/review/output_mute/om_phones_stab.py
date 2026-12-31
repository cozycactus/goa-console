"""Phones composite stability (master U26A / U26B: OPA1612 + LME49600) for the output-mute study, option B2: the shunt
contact map on K6 (the jack wired to PHO, COM on the line, NC to PHONESGND, NO unused) with the 4K7 feedback tap moved
from PHO to the buffer side of the output resistor (R131 / R135 pin 1 onto R130 / R134 pin 1, the LME49600 output),
and the output resistor R130 / R134 at 2R2 / 4R7 / 10R / 22R / 47R. 'A' is the board as built (series K6, tap at PHO).

The whole master deck (sim/review/master/masterdeck.py: TI's OPA161x model, the fitted LME49600 macro, DRV134s) with a
Tian probe at each op-amp output (mstab.run_config); nothing in sim/review/master is edited. Trace models as placed
(boards/master, sim/review/master/master_len.json): 0.065 pF/mm on every net over 20 mm (configs.PLACED), and for the
R channel, whose LME49600 U28 sits at y 168.7 while U26 is at y 284, two-section LC lines (0.6 nH/mm, 0.065 pF/mm,
as run_phv.py): U26 pin 7 -> U28 pin 2 (163 mm) and the feedback run back to R135 (as built from PHO_R at R134 pin 2,
152 mm; B2 from R134 pin 1, 155 mm).

Cases per variant: PHONES pot RV6 at 0 / 0.75 / 1.0 (RV5 C/ROOM 0.75); cans 32R + 220p, 32R + 1n, 300R + 220p,
16R + 1n, none; and 'muted' (every relay released: as built K6 opens the line and grounds the jack; B2 shorts the
line, i.e. R_out, to PHONESGND through the NC contact).

usage (from any folder; TI's models in sim/review/master/models or $TI_MODELS):
  python3 sim/review/output_mute/om_phones_stab.py all [workers]   -> runs every variant (one process each), then the table
  python3 sim/review/output_mute/om_phones_stab.py run VARIANT     -> one variant -> raw/om_phones_stab_VARIANT.json
  python3 sim/review/output_mute/om_phones_stab.py table           -> the table from the JSON files
Raw ngspice output goes to sim/review/master/raw/om_phones_stab_* (git-ignored), results to
sim/review/output_mute/raw/om_phones_stab_*.json (git-ignored); the table is appended to om_phones.out.
"""
import os, sys, json, subprocess, time
HERE = os.path.dirname(os.path.abspath(__file__))
MD = os.path.abspath(os.path.join(HERE, '..', 'master'))
RAW = os.path.join(HERE, 'raw'); os.makedirs(RAW, exist_ok=True)

ROUT = {'2R2': 2.2, '4R7': 4.7, '10R': 10, '22R': 22, '47R': 47}
VARIANTS = ['A'] + [f'B2_{k}' for k in ROUT]
LOADS = {'32R_220p': (32, 220e-12), '32R_1n': (32, 1e-9), '300R_220p': (300, 220e-12), '16R_1n': (16, 1e-9), 'none': (None, 0)}
POTS = (0.0, 0.75, 1.0)


def trc(a, b, mm, nm):
    """Two-section LC line, 0.6 nH/mm and 0.065 pF/mm (as sim/review/master/run_phv.py)."""
    L = 0.6e-9 * mm / 2; C = 0.065e-12 * mm / 2
    return [(f'L{nm}1', a, f'{nm}m', f'{L}'), (f'C{nm}1', f'{nm}m', '0', f'{C}'), (f'L{nm}2', f'{nm}m', b, f'{L}'),
            (f'C{nm}2', b, '0', f'{C}')]


def variant_cfg(var):
    import masterdeck
    from configs import PLACED
    nd = lambda ref, pin: masterdeck.san(masterdeck.pins_fix[(ref, str(pin))])   # the netlist as drawn, not a moved pin
    buf_l, buf_r = nd('R130', 1), nd('R134', 1)                                   # the LME49600 outputs (U27 / U28 pin 4)
    u28in = nd('U28', 2)
    loads = {k: v for k, v in PLACED.items() if k not in ('Net-(U28-IN)', 'PHO_R')}   # those two get LC lines below
    pinmove = {('U28', '2'): 'U28IN_FAR'}
    extra = trc(u28in, 'U28IN_FAR', 163, 'TD')
    omit = []
    if var == 'A':
        pinmove[('R135', '1')] = 'PHO_RF'
        extra += trc('PHO_R', 'PHO_RF', 152, 'TF')
    else:
        r = ROUT[var.split('_')[1]]
        # tap moved: R131 / R135 pin 1 from PHO onto the buffer side of R130 / R134
        pinmove[('R131', '1')] = 'Net-(R130-Pad1)'
        pinmove[('R135', '1')] = 'BUF_RF'
        extra += trc(buf_r, 'BUF_RF', 155, 'TF')
        extra += [('CTAPL', buf_l, '0', '1.7e-12')]                           # ~26 mm from U27 pin 4 to R131
        # output resistors at the new value
        omit += ['R130', 'R134']
        extra += [('RXOUT_L', buf_l, 'PHO_L', f'{r}'), ('RXOUT_R', buf_r, 'PHO_R', f'{r}')]
        # shunt map: the jack line wired to PHO; K6 COM stays on the jack line (PHJ), NO unused, NC to PHONESGND
        pinmove[('K6', '4')] = 'K6NO_L'
        pinmove[('K6', '5')] = 'K6NO_R'
        extra += [('RJW_L', 'PHO_L', 'PHJ_L', '1e-3'), ('RJW_R', 'PHO_R', 'PHJ_R', '1e-3')]
        loads['K6NO_L'] = 1e-12; loads['K6NO_R'] = 1e-12
    return dict(pinmove=pinmove, extra=extra, omit=omit, loads=loads)


def cases():
    out = {}
    for p in POTS:
        pos = {'RV6': p, 'RV5': 0.75}
        for k, ld in LOADS.items():
            out[f'pot{p}_{k}'] = dict(pos=pos, phones=ld)
        out[f'pot{p}_muted'] = dict(pos=pos, phones=(32, 220e-12), relays=False)
    return out


def run_variant(var):
    sys.path.insert(0, MD); os.chdir(MD)                  # masterdeck / configs read models/ and master_len.json there
    from mstab import run_config
    base = variant_cfg(var)
    res = {}
    for k, c in cases().items():
        cfg = dict(c, **base)
        tag = f'om_phones_stab_{var}_{k}'.replace('.', 'p')
        t0 = time.time()
        r = run_config(tag, cfg, ['U26A', 'U26B'])
        res[k] = r
        print(f'{var:8s} {k:18s} ' + '  '.join(f"{s}: pm {r[s].get('pm')} fc {r[s].get('fc')} n{r[s].get('ncross')} "
                                               f"gm {r[s].get('gm')} clpk {r[s].get('clpk')}@{r[s].get('fclpk')} "
                                               f"ngpk {r[s].get('ngpk')}" for s in ('U26A', 'U26B'))
              + f'  ({time.time() - t0:.0f} s)', flush=True)
        json.dump(res, open(os.path.join(RAW, f'om_phones_stab_{var}.json'), 'w'), indent=1)
    return res


def table():
    print('\n=== Phones composite stability, TI OPA161x + fitted LME49600 macro (masterdeck), placed trace models ===')
    print('per variant, case and PHONES pot position, each side: phase margin (deg) / crossover (MHz) / closed-loop peak '
          'above 1 MHz (dB); L = U26A (its LME49600 U27 beside it), R = U26B (163 mm to U28); no gain-margin crossing found')
    hdr = f'{"variant":8s} {"case":16s}'
    print(hdr + ''.join(f' {"pot " + str(p):>26s}' for p in POTS))
    worst_all = {}
    for var in VARIANTS:
        fn = os.path.join(RAW, f'om_phones_stab_{var}.json')
        if not os.path.exists(fn):
            print(f'{var:8s} (not run)'); continue
        r = json.load(open(fn))
        for k in list(LOADS) + ['muted']:
            row = f'{var:8s} {k:16s}'
            for p in POTS:
                x = r.get(f'pot{p}_{k}')
                if not x: row += f' {"-":>26s}'; continue
                cells = []
                for s in ('U26A', 'U26B'):
                    pm = x[s].get('pm')
                    if pm is None: cells.append(f'{s} err'); continue
                    cells.append(f'{"L" if s == "U26A" else "R"} {pm:5.1f}/{x[s].get("fc", 0):4.1f}/{x[s].get("clpk", 0):4.2f}')
                    w = worst_all.get(var)
                    if w is None or pm < w[0]: worst_all[var] = (pm, k, p, s, x[s].get('fc'), x[s].get('clpk'), x[s].get('gm'))
                row += ' ' + ' | '.join(cells)
            print(row)
    print('\nworst per variant: pm deg, case, pot, unit, fc MHz, clpk dB, gm dB')
    for var, w in worst_all.items():
        print(f'  {var:8s} {w[0]:5.1f}  {w[1]:10s} pot {w[2]}  {w[3]}  fc {w[4]}  clpk {w[5]}  gm {w[6]}')


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'table'
    if what == 'run':
        run_variant(sys.argv[2])
    elif what == 'all':
        nw = int(sys.argv[2]) if len(sys.argv) > 2 else 3
        todo = list(VARIANTS); procs = []
        while todo or procs:
            while todo and len(procs) < nw:
                v = todo.pop(0)
                procs.append((v, subprocess.Popen([sys.executable, os.path.abspath(__file__), 'run', v],
                                                  stdout=open(os.path.join(RAW, f'om_phones_stab_{v}.log'), 'w'),
                                                  stderr=subprocess.STDOUT)))
            time.sleep(5)
            for v, p in list(procs):
                if p.poll() is not None: procs.remove((v, p))
        table()
    else:
        table()
