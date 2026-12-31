"""Output mute without relays (docs/proposals/output_mute_proposal.md), round 2, item "rails": what the rails do to the
DRV135 outputs with no output relay, and "2c", a local switched supply on the master.

Sections (python3 sim/review/output_mute/om_rails.py SECTION; tables to stdout, kept in om_rails.out):
  tipclean   (a) the round-1 'ti' rows of om_drv.py, om_track.py and om_entry.py re-run with the patched TI macro ('tip',
             tipatch.py: its output clamps cannot cross below 5.6 V of supply), next to the published vendor-'ti' and beh
             numbers parsed from om_drv.out / om_track.out / om_entry.out
  neither    (b) the PSU as built, no relay, one un-muted DRV135: beh with SBOS094B's output swing and tip, the full PSU +
             console deck (the dead rail sits where the console's rail-to-rail current and the SS54 / MBR140 clamps put it)
  c2         (c) 2c at component level against the PSU as built: power-up, power-down, faults, restarts; and 2b (the
             MOSFET switch in the PSU, om_entry.py's fet2 + balancer) on the same cases; the PSU start-up with 2c
  c2sag      (c) only the 20 ms SMPS sags (edges ~0.4 ms; the first c2 run of 2026-11-13 had hard edges and its tip
             2b rows did not converge)
  c2var      (c) the 2c ramp variants (slave / common reference / two own references with a mismatch), component spreads
  c2varref   (c) only the common-reference / own-reference variants (their ramp now buffered: the first c2var run had
             it loaded by B's 10K, which stalled them)
  group      (d) a group module's DRV135 (sub out, 10R + 220u branch behind a wing PTC): every event as built, with 2b,
             with 2c; a wing PTC tripping on one rail
Raw files: raw/om_rails_<tag>_<pid>.* (git-ignored). At most OM_RAILS_JOBS ngspice processes at once (default 2).

The deck (this file; om_track.py's PSU, 2b switch and control, unchanged):
  PSU      psu_spec.md v0.2 as om_track.py (two LRS-150-24 as 21.6 V sources with an 8 A limit and no sinking, LM1084
           fold-back per SNVS037H fig. 5-2, 47u ADJ soft start, SS54, SCR crowbar latch); added here: an SMPS that comes
           back (tona2 / tonb2: mains returning) and an SMPS sag (dip).
  cable    34 mohm + 3 uH per rail; either conductor can open at the master's end (tcoa / tcob; 1 mohm -> 1 kohm in ~1 ms).
  console  as om_track.py (9.0 mF per rail; +V LEDs 0.52 A), but the load split re-counted from the netlists (master spec
           section 27's typical IQ): 2.77 A rail to rail above ~4 V of supply (strips 24 x 87 mA, groups 4 x 106 mA (om_track
           had 61), master VA 154 mA (12 OPA1612, 4 OPA1656, 7 DRV135), VP 22 mA idle (OPA1612 + 2 LME49600 at 7.3 mA),
           VM 40 mA, VL 17 mA) and 0.021 A per rail per wing to ground, so the totals stay 3.31 / 2.79 A.
           The two wings are separate: F1 / F2 (left) and F3 / F4 (right), 12 strips each; the left wing carries
           group G1 (the second DUT) and G2, the right wing G3 + G4. F1 or F2 can trip (tptcp / tptcn: 0.09 / 0.13 ohm ->
           rptc, 200 ohm ~ 1.5 W held at 17 V, in ~5 ms). Master: VA (1R + 470u) and VP (2R2 + 1000u) fed from the bus
           (as built) or from 2c's switched rails SWP / SWN; VM, VL from the bus; +VA also feeds the DG413's +5VL
           (R104 4K7 to a 5.1 V zener: ~2.5 mA to ground, the only ground load on the switched rails).
  DUTs     master main L (post-amp x3.14, 47R, 100u NP + 47K, DRV135, 22R + 10u in the Sense loop, BAV199 to +/-VA,
           100 pF + 10K per leg) and group G1's sub out (the same network on the group's 10R + 220u VA): both un-muted.
  models   'beh0' / 'beh3': om_drv.py's SBOS094B block-diagram DRV135 (2.5 V clamps both sides; vmin 0: drives at any
           supply, pessimistic; vmin 3: output stages off below 3 V total, optimistic). 'bds0' / 'bds3': the same with
           SBOS094B's swing, (V+) - 2.5 V / (V-) + 1.5 V typ, no load; 'bdm0': the minimum swing, (V+) - 3 / (V-) + 2 V.
           'tip': TI DRV134.LIB patched by tipatch.py; 'ti': the vendor macro (an active source below ~5.6 V of
           supply: only for comparison). Every DRV model is unproven below +/-4.5 V. The post-amps are om_drv.py's
           behavioural OPA1612 (vos 0.5 mV; no input bias current: the upstream steps are the upstream item's).

2c (component level; part numbers are the proposal's, models below):
  one back-to-back pair per rail between the bus and SWP / SWN (which feed R1 / R2 and R3 / R4): +V Vishay SQJ963EP
  (dual P, 60 V, PowerPAK SO-8L dual), -V a 60 V dual N in SO-8 (model: Rohm SP8K33); common source, common gate, 100K
  gate-source, 12 V zener (BZX84C12), 22 nF + 1K Miller capacitor from the load-side drain to the gate.
  enable: RAIL_OK as built (U10 LM393B on +/-VL, VREF6, +13.6 / -14.3 V, 10K pull-up; the 2.8 s timer stays on it).
  RAIL_OK is above ~9 V only with both rails present (with +V lost it can reach only +VL ~ 0 V; with -V lost it sits near
  +0.5 V), so each gate drive needs RAIL_OK > ~9 V (BZX84C8V2 + 47K into an enable transistor), not merely "not low".
  ramp: 220K / 1 uF from RAIL_OK, held at 0 V by a BC847B while the drives are disabled, clamped at -0.6 V.
  A (dual op-amp, 36 V, ~1 MHz, on +/-VL; LM2904B / OPA2990 class; OAG model): +V servo, SWP / 2 (10K / 10K2, 499K
    feedback) follows the ramp; BC847B sink (1N4148 + 2K2 emitter, enabled by QEA) pulls the P gate through 1N4148.
  B (the other half): -V slave, holds SWP + SWN = 0 (10K + 10K, 1M feedback; 'ref' mode: SWN = -2 x ramp); BC857B source
    (2K2 + 1N4148 emitter, enabled by QEB) pushes the N gate through 1N4148. A 10 V zener + 1N4148 (one way) + 100K from
    A's output into B's summing node drives B fully on once A saturates (ramp done).
  turn-off: self-powered emitter followers (BC847B on the P gate, BC857B on the N gate, base pulled to the pair's source
    through 100K) discharge each gate as soon as its drive current stops, whatever the controller's supplies do.
  balancer: op-amp C on the switched rails themselves: (SWP + SWN) / 2 x 51 into BC817-40 / BC807-40 (47R collector
    resistors) to ground; enabled by default (J112 off, gate pulled to SWN through 1M), disabled (J112 on, shorting its
    input) only while the ramp is above ~8.8 V (BZX84C8V2 + 1N4148 + 100K from the ramp).
  U20 path (pflnet): U22A holds PFL_ON_RAW at -VL while +/-VA is off; impact2's two BAT54 clamps (GNDD -> PFL_ON,
    GNDD -> +5VL) fitted by default (c2pfl = 2).
  Rule found on the way (first draft, 2026-11-13): nothing in the controller may feed the switched rails while the
    switch is open. The draft's slave hold-off (1N4148 + 47K from B's summing node into RAIL_OK, and the zener path
    conducting forward while A sat at -VL) drained ~0.5 mA through the 10K summing resistors and pre-biased the open
    domain; with -V missing, RAIL_OK at ~+0.5 V charged the ramp and A pushed ~75 uA in. Hence the one-way zener path,
    no hold-off (QEB already disables QB), and the ramp clamp.
Published models read at run time from LTspice's component library (not copied into the repository; set LTSPICE_LIB):
standard.mos (SQJ963EP_Q1, SP8K33), standard.bjt (BC847B, BC857B, BC817-40, BC807-40), standard.dio (1N4148, BAT54,
BZX84C12L, BZX84C10L, BZX84C8V2L); J112F from sim/review/pflswitch/models.lib; comparators: sim/mute.cir's LM393 model.
"""
import os, re, sys, subprocess, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tipatch
VENDOR = os.path.abspath(os.environ.get('TI_MODELS_VENDOR', os.path.join(HERE, '..', 'master', 'models')))
os.environ['TI_MODELS'] = VENDOR           # om_drv / om_track read it at import; 'tip' jobs switch their M per job
import om_drv, om_track
from om_drv import OA, DRV_BEH, DRV_TI, RAW, pk

TIP = tipatch.models_dir()
JOBS = int(os.environ.get('OM_RAILS_JOBS', '2'))
LTLIB = os.environ.get('LTSPICE_LIB', os.path.expanduser('~/Library/Application Support/LTspice/lib/cmp'))
PFLLIB = os.path.join(HERE, '..', 'pflswitch', 'models.lib')
sm = om_track.sm


# ---------------------------------------------------------------------------------------------------------------- models
def _cards(path):
    lines = open(path, 'rb').read().decode('latin-1').replace('\r', '').split('\n')
    out, cur = [], None
    for l in lines:
        if l.startswith('+') and cur is not None:
            cur += ' ' + l[1:]
        else:
            if cur is not None:
                out.append(cur)
            cur = l
    out.append(cur or '')
    return out


def model(path, name, rename=None):
    """one .model card, made ngspice-friendly: LTspice-only fields dropped, Rohm's Cgso read as Cgs"""
    for c in _cards(path):
        m = re.match(r'(?i)\s*\.model\s+(\S+)\s+(.*)$', c)
        if m and m.group(1).lower() == name.lower():
            body = re.sub(r'(?i)\b(mfg|type|Vds|Ron|Qg|Vceo|Icrating|Iave|Vpk)\s*=\s*[^\s)]+', '', m.group(2))
            body = re.sub(r'(?i)\bCgso\s*=', 'Cgs=', body)
            return f'.model {rename or m.group(1)} {body}'
    raise KeyError(f'{name} not in {path}')


def parts_models():
    lt = lambda f: os.path.join(LTLIB, f)
    if not os.path.exists(lt('standard.mos')):
        raise FileNotFoundError(f"LTspice's component library not found in {LTLIB} (set LTSPICE_LIB)")
    return '\n'.join([
        '* 2c parts: published models (LTspice component library, Vishay / Rohm / NXP / onsemi cards; J112F: Fairchild card)',
        model(lt('standard.mos'), 'SQJ963EP_Q1', 'PMOD'), model(lt('standard.mos'), 'SP8K33', 'NMOD'),
        model(lt('standard.bjt'), 'BC847B', 'QN847'), model(lt('standard.bjt'), 'BC857B', 'QP857'),
        model(lt('standard.bjt'), 'BC817-40', 'QN817'), model(lt('standard.bjt'), 'BC807-40', 'QP807'),
        model(lt('standard.dio'), '1N4148', 'D1N4148'), model(lt('standard.dio'), 'BAT54', 'DBAT'),
        model(lt('standard.dio'), 'BZX84C12L', 'DZ12'), model(lt('standard.dio'), 'BZX84C10L', 'DZ10'), model(lt('standard.dio'), 'BZX84C8V2L', 'DZ8V2'),
        model(PFLLIB, 'J112F'), '* BZT52C6V2 (VREF6), as sim/mute.cir', '.model DZ62 D(BV=6.2 IBV=5m IS=1e-14 RS=10)'])


# comparator: sim/mute.cir's LM393 (open collector to vn, sinks up to 16 mA, works above 2 V of supply)
CMP = """.subckt CMP inp inn out vp vn
B1 out vn I = 0.25*(1+tanh(1e3*(V(inn)-V(inp))))*(1+tanh(5*(V(vp)-V(vn)-2)))*16m*tanh((V(out)-V(vn))/0.8)
COUT out 0 10p
.ends"""

# op-amp for the controller: single pole (gbw), output hh below V+ / hl above V-, current limit, off below vmn of
# supply, output current drawn from the rails, iq rail to rail
OAG = """.subckt OAG p n o vp vn hh=1.5 hl=0.1 vos=0 ilim=20m gbw=1e6 vmn=3 iq=0.25m
B1 0 y I=1e-3*(V(p)-V(n)+{vos})
Ry y 0 1e8
Cy y 0 {1e-3/(6.2832*gbw)}
Bmid mid 0 V=(V(vp)+V(vn))/2
Blo lo 0 V=min(V(vn)+{hl}, V(mid))
Bhi hi 0 V=max(V(vp)-{hh}, V(mid))
Bc y 0 I=0.01*(max(V(y)-V(hi),0)+min(V(y)-V(lo),0))
Bo o1 0 V=max(min(V(y),V(hi)),V(lo))
Bk k 0 V=0.5*(1+tanh((V(vp)-V(vn)-{vmn})/0.2))
Bsrc vp o I=V(k)*max(0, {ilim}*tanh((V(o1)-V(o))/(5*{ilim})))
Bsnk o vn I=V(k)*max(0, -{ilim}*tanh((V(o1)-V(o))/(5*{ilim})))
Bq vp vn I={iq}*V(k)
Rlk o 0 1e9
.ends"""

# DRV135 'behs': om_drv.py's block diagram with SBOS094B's asymmetric output swing (hdp below V+, hdn above V-);
# below the swing the output is held at mid-supply, as in om_drv.py's OA
OAS = OA.replace('.subckt OA p n o vp vn h=1.5 vos=0 ilim=1', '.subckt OAS p n o vp vn hp=2.5 hn=1.5 vos=0 ilim=1') \
        .replace('V(vn)+{h}', 'V(vn)+{hn}').replace('V(vp)-{h}', 'V(vp)-{hp}')
DRV_BEHS = DRV_BEH.replace('OA h={hdrv}', 'OAS hp={hdp} hn={hdn}')
assert OAS.count('{hn}') == 1 and OAS.count('{hp}') == 1 and DRV_BEHS.count('OAS') == 3

MODELS = {'beh0': ('beh', 0, None), 'beh3': ('beh', 3, None),
          'bds0': ('behs', 0, (2.5, 1.5)), 'bds3': ('behs', 3, (2.5, 1.5)), 'bdm0': ('behs', 0, (3.0, 2.0)),
          'ti': ('ti', 0, VENDOR), 'tip': ('ti', 0, TIP)}
LABEL = {'beh0': 'beh vmin 0', 'beh3': 'beh vmin 3', 'bds0': 'beh SBOS094B swing typ, vmin 0',
         'bds3': 'beh SBOS094B swing typ, vmin 3', 'bdm0': 'beh SBOS094B swing min, vmin 0',
         'ti': 'TI vendor macro', 'tip': 'TI macro, patched (tip)'}


def drvtext(name):
    kind, vmin, x = MODELS[name]
    if kind == 'beh':
        return f'.param vmin={vmin} hdrv=2.5\n{DRV_BEH}'
    if kind == 'behs':
        return f'.param vmin={vmin} hdrv=2.5 hdp={x[0]} hdn={x[1]}\n{OAS}\n{DRV_BEHS}'
    return f'.param vmin=0 hdrv=2.5\n{DRV_TI.format(M=x)}'


# ----------------------------------------------------------------------------------------------- (a) TI clean-up runs
def _w_drv(job):
    """om_drv.py case with the vendor or patched TI macro: returns the arrays om_drv.cases() measures"""
    which, cmap, p, tag = job
    om_drv.M = TIP if which == 'tip' else VENDOR
    try:
        d = om_drv.run('ti', cmap, p, tag=tag)
    except Exception as e:
        return dict(err=str(e)[-300:])
    keep = ('t', 'xp', 'xn', 'ip', 'in', 'en', 'vop', 'op', 'von', 'on')
    out = {k: d[k] for k in keep}
    os.unlink(os.path.join(RAW, f'{tag}_{os.getpid()}.txt'))
    return out


def _w_track(job):
    which, j = job
    om_track.M = TIP if which == 'tip' else VENDOR
    return om_track._one(j)


def pool(fn, jobs, workers=None):
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(workers or JOBS) as ex:
        return list(ex.map(fn, jobs))


def parse_drv_out(path):
    """om_drv.out: {(section model, 'up'|'dn', case, map): [diff, cm, leg, i(, step diff, step cm)]}"""
    res, model_, part = {}, None, None
    for l in open(path):
        m = re.match(r'=== (\w+): (power-up|power-down)', l)
        if m:
            model_, part = m.group(1), ('up' if m.group(2) == 'power-up' else 'dn'); continue
        if model_ is None or l.startswith('case') or not l.strip():
            continue
        w = 26 if part == 'up' else 50
        name, rest = l[:w].strip(), l[w:].split()
        if len(rest) < 5:
            continue
        try:
            nums = [float(x) for x in rest[1:5]]
        except ValueError:
            continue
        if part == 'up' and '|' in rest and len(rest) > rest.index('|') + 5:
            k = rest.index('|')
            nums += [float(rest[k + 3]), float(rest[k + 5])]
        res[(model_, part, name, rest[0])] = nums
    return res


ROWRE = re.compile(r'^(.{70,}?) +(up|ok|never up|ERROR|STALL \S+) +(\S+) +(\S+) +(\S+) +(\S+)(.*)$')


def parse_rows(path):
    """om_track.out / om_entry.out rows: {(section, name): (state, diff, cm, leg, imbal, extra)}; section = 'beh0',
    'beh3' or 'ti' from the === headers"""
    res, sec = {}, None
    for l in open(path):
        m = re.match(r'=== (beh), vmin (\d)|=== (ti) ', l)
        if m:
            sec = f'beh{m.group(2)}' if m.group(1) else 'ti'; continue
        m = ROWRE.match(l.rstrip('\n'))
        if sec and m:
            try:
                res[(sec, m.group(1).rstrip())] = (m.group(2), float(m.group(3)), float(m.group(4)), float(m.group(5)),
                                                   float(m.group(6)), m.group(7))
            except ValueError:
                pass
    return res


def parse_neither(path):
    res, sec = {}, None
    for l in open(path):
        m = re.match(r'=== (beh), vmin (\d)|=== (ti) ', l)
        if m:
            sec = f'beh{m.group(2)}' if m.group(1) else 'ti'; continue
        m = re.match(r'^(.{56}) +(up|ok|STALL \S+) +(\S+) +(\S+) +(\S+) +(\S+) +(\S+)\s*$', l.rstrip('\n'))
        if sec and m:
            res[(sec, m.group(1).rstrip())] = (m.group(2), float(m.group(3)), float(m.group(5)), float(m.group(7)))
    return res


def f2(x):
    return f'{x:7.1f}' if abs(x) < 999.5 else f'{x:7.0f}'


def tipclean():
    print('\n=== (a) TI DRV134 macro clean-up: round-1 rows re-run with the patched macro (tip) ===')
    print('vendor ti and beh: the published om_drv.out / om_track.out / om_entry.out; tip: re-run here (tipatch.py; '
          'TI DRV134.LIB with VC / VE unable to cross below 5.6 V of supply). Every figure is a peak at the connector, '
          'mV, diff / CM (and pin mA where shown); TI figures are not normalised for the macro\'s +0.78 dB gain error')
    # ---- om_drv.py (rails as ideal ramps, 1R + 470u, 100R loads; contact maps none / series / shunt)
    ref = parse_drv_out(os.path.join(HERE, 'om_drv.out'))
    jobs, keys = [], []
    for part, cases in (('up', om_drv.UP), ('dn', om_drv.DOWN)):
        for name, p in cases:
            for cmap in ('none', 'series', 'shunt'):
                jobs.append(('tip', cmap, p, 'om_rails_drv_tip')); keys.append((part, name, cmap))
    res = pool(_w_drv, jobs)
    print('\n-- om_drv.py cases (rails 0 -> 17 V in 180 ms; the late rail at 0 V). up: muted window 0-2.9 s ("none" '
          'is un-muted), then the step at un-mute; dn: from 3.99 s')
    print(f'{"case":50s} {"map":6s} | {"beh diff / CM / pin mA":>24s} | {"vendor ti":>24s} | {"tip":>24s} | '
          f'{"un-mute step diff / CM: beh":>27s} {"ti":>15s} {"tip":>15s}')
    for (part, name, cmap), d in zip(keys, res):
        if 'err' in d:
            print(f'{name:50s} {cmap:6s} | ERROR {d["err"][:80]}'); continue
        if part == 'up':
            tu = om_drv.unmute_time(d) if cmap != 'none' else None
            w = om_drv.win(d, 0, 2.9 if cmap == 'none' else tu - 0.002)
        else:
            w = om_drv.win(d, 3.99, 4.4)
        r = om_drv.resid(w)
        tipv = [r['diff'] * 1e3, r['cm'] * 1e3, r['leg'] * 1e3, r['i'] * 1e3]
        step = ''
        if part == 'up' and cmap != 'none':
            a, b = om_drv.win(d, tu - 0.003, tu - 0.001), om_drv.win(d, tu, tu + 0.3)
            d0, c0 = np.mean(a['xp'] - a['xn']), np.mean((a['xp'] + a['xn']) / 2)
            sd, sc = pk(b['xp'] - b['xn'] - d0), pk((b['xp'] + b['xn']) / 2 - c0)
            step = (f'{ref.get(("beh", part, name, cmap), [0] * 6)[4]:9.3f} / {ref.get(("beh", part, name, cmap), [0] * 6)[5]:7.3f}'
                    f'   {ref.get(("ti", part, name, cmap), [0] * 6)[4]:6.3f} / {ref.get(("ti", part, name, cmap), [0] * 6)[5]:6.3f}'
                    f'   {sd * 1e3:6.3f} / {sc * 1e3:6.3f}')
        b_, t_ = ref.get(('beh', part, name, cmap)), ref.get(('ti', part, name, cmap))
        fmt = lambda v: f'{f2(v[0])} / {f2(v[1])} / {v[3]:5.2f}' if v else ' ' * 24
        print(f'{name:50s} {cmap:6s} | {fmt(b_)} | {fmt(t_)} | {fmt(tipv)} | {step}')
    # ---- om_track.py (option 2a and the PSU as built)
    ref = parse_rows(os.path.join(HERE, 'om_track.out'))
    jobs, names = [], []
    for name, p in om_track.UP:
        for vn, v in om_track.VUP:
            jobs.append(('tip', ('ti', dict(p, vmin=0, **v), 1.4, 'om_rails_trk_tip', 0, 1.4))); names.append((vn + ' ' + name, True))
    for name, p in om_track.DOWN:
        for vn, v in om_track.VDN:
            if v.get('xtrig') and 'crowbar' not in name:
                continue
            jobs.append(('tip', ('ti', dict(p, vmin=0, **v), 2.2, 'om_rails_trk_tip', 1.59, 2.2))); names.append((vn + ' ' + name, False))
    res = pool(_w_track, jobs)
    print('\n-- om_track.py (full PSU + console, PSU as built and option 2a): state, diff / CM mV')
    _cmp_table(names, res, ref)
    # ---- om_entry.py (2b, option 3, neither)
    import om_entry
    ref = parse_rows(os.path.join(HERE, 'om_entry.out'))
    jobs, names = [], []

    def add(p, tstop, a, name, up):
        jobs.append(('tip', ('ti', dict(p, vmin=0), tstop, 'om_rails_ent_tip', a, tstop))); names.append((name, up))
    for sw in ('relay', 'fet', 'fet2'):
        for name, p in om_entry.UPC:
            if sw in ('relay', 'fet') and name not in ('both SMPS together', 'SMPS B 300 ms late'):
                continue
            add(dict(p, sw=sw), 1.4, 0, f'{sw:5s} srate 100 V/s  {name}', True)
    for sr in (50, 200):
        add(dict(sw='fet2', srate=sr), 1.4, 0, f'fet2  srate {sr:3d} V/s  both SMPS together', True)
    for nm, p in [('-V slaved, servo offset eps 0.2 V', dict(eps=0.2)),
                  ('own ramps (no slave), -V 2 % faster', dict(slave=0, dn=0.02)),
                  ('own ramps, -V 5 % faster', dict(slave=0, dn=0.05)), ('own ramps, -V 10 % faster', dict(slave=0, dn=0.10)),
                  ('own ramps, equal, -V started 1 ms later', dict(slave=0, tdn=1e-3)),
                  ('own ramps, equal, -V started 5 ms later', dict(slave=0, tdn=5e-3))]:
        add(dict(sw='fet2', **p), 1.4, 0, f'fet2  srate 100 V/s  together, {nm}', True)
    for nm, p in [('linear 70 V/s', dict(srate=70, sfast=70)),
                  ('3 V pedestal (1000 V/s), then 70 V/s', dict(srate=70, sfast=1000, vknee=3)),
                  ('4 V pedestal (3000 V/s), then 70 V/s', dict(srate=70, sfast=3000, vknee=4)),
                  ('3 V pedestal, then 70 V/s, slave offset ~5 mV', dict(srate=70, sfast=1000, vknee=3, eps=-0.045)),
                  ('3 V pedestal, then 70 V/s, slave offset ~-45 mV (-V ahead)', dict(srate=70, sfast=1000, vknee=3, eps=-0.095)),
                  ('3 V pedestal, then 70 V/s, slave offset 0.25 V', dict(srate=70, sfast=1000, vknee=3, eps=0.2)),
                  ('3 V pedestal, then 70 V/s, SMPS B 300 ms late, limits x0.69',
                   dict(srate=70, sfast=1000, vknee=3, tb=0.3, kila=0.69, kilb=0.69))]:
        add(dict(sw='fet2', **p), 1.4, 0, f'fet2  {nm}', True)
    for name, p in om_entry.DNC:
        for vn, v in om_entry.VARS:
            if v.get('xtrig') and v['sw'] == 'none' and 'crowbar' not in name:
                continue
            if vn.startswith('relay') and 'crowbar' in name and ('balancer' in vn or '15 ms' in vn):
                continue
            add(dict(p, **v), 2.2, 1.59, f'{vn} {name}', False)
    for name, p, t, a in [('power-up, SMPS B 100 ms late (un-mute at ~3.3 s)', dict(tb=0.1), 3.6, 0),
                          ('power-up, both together', dict(), 3.6, 0),
                          ('mains-off at 3.6 s, SMPS A stops 16 ms before B', dict(toffa=3.6, toffb=3.616), 4.2, 3.59),
                          ('-V crowbar at 3.6 s', dict(tcrowb=3.6), 4.2, 3.59)]:
        for vn, v in [('1 alone (as built)', dict(sw='none', mute=1)), ('1 + 2b fet2 + bal ', dict(sw='fet2', bal=1, mute=1)),
                      ('2b alone (no relay)', dict(sw='fet2', bal=1))]:
            add(dict(p, **v), t, a, f'{vn}  {name}', 'power-up' in name)
    res = pool(_w_track, jobs)
    print('\n-- om_entry.py (2b in the PSU, option 3): state, diff / CM mV; "pin" = DRV135 pin mA (option 3 rows)')
    print('   the 50 / 200 V/s and beh 3 relay rows of om_entry.out come from an older deck (round-1 checker); their beh '
          'columns here are that file\'s, the round-1 checker\'s re-run is in its notes')
    _cmp_table(names, res, ref, pin=True)


def _cmp_table(names, res, ref, pin=False):
    print(f'{"case":70s} | {"beh vmin 0":>17s} | {"beh vmin 3":>17s} | {"vendor ti":>28s} | {"tip":>28s} | tip state')
    for (name, up), m in zip(names, res):
        if 'err' in m:
            print(f'{name:70s} | ERROR {m["err"][:100]}'); continue
        cells = []
        for sec in ('beh0', 'beh3', 'ti'):
            v = ref.get((sec, name))
            if v is None:
                cells.append(' ' * (28 if sec == 'ti' else 17)); continue
            c = f'{f2(v[1])} / {f2(v[2])}'
            if sec == 'ti':
                c = f'{v[0][:10]:>10s} {c}'
            cells.append(c)
        r = m['r']
        st = om_track.status(m, up)
        x = f'  pin {m["ipin"] * 1e3:.2f} mA' if pin and name[:1] in '12' else ''
        print(f'{name:70s} | {cells[0]} | {cells[1]} | {cells[2]} | {st[:10]:>10s} {f2(r["diff"] * 1e3)} / '
              f'{f2(r["cm"] * 1e3)} | imbal {m["imb"]:.2f} V{x}')


# ------------------------------------------------------------------------------------------ deck for (b), (c) and (d)
DEF = dict(om_track.DEF)
DEF.update(tona2=100, tonb2=100, dipa=0, dipb=0, tdip=100, ddip=0.02, tcoa=100, tcob=100, tptcp=100, tptcn=100, rptc=200,
           c2=0, c2mode='slave', c2bal=1, c2rr=220e3, c2cr=1e-6, c2dm=0, c2cm=22e-9, c2thr=13.6, c2rgs=100e3,
           c2vosb=0, c2vosc=0, kva=1, c2thrn=14.3, c2pfl=2)
STR = ('sw', 'c2mode')


def psu2(q):
    """om_track.psu() with an SMPS that can come back (tona2 / tonb2, the same rise) and an SMPS sag (dipa / dipb: the
    output set to (1 - dip) x 21.6 V from tdip for ddip, edges ~0.4 ms)"""
    t = om_track.psu(q)
    oa = 'BVSA vsa 0 V=21.6*max(0,min(1,(time-{ta})/{tr}))*max(0,min(1,1-(time-{toffa})/{tf}))'
    ob = 'BVSB vsb 0 V=21.6*max(0,min(1,(time-{tb})/{tr}))*max(0,min(1,1-(time-{toffb})/{tf}))'
    assert oa in t and ob in t
    na = ('BVSA vsa 0 V=21.6*max(max(0,min(1,(time-{ta})/{tr}))*max(0,min(1,1-(time-{toffa})/{tf})),'
          'max(0,min(1,(time-{tona2})/{tr})))*(1-{dipa}*0.25*(1+tanh((time-{tdip})/0.2m))*(1+tanh(({tdip}+{ddip}-time)/0.2m)))')
    nb = ('BVSB vsb 0 V=21.6*max(max(0,min(1,(time-{tb})/{tr}))*max(0,min(1,1-(time-{toffb})/{tf})),'
          'max(0,min(1,(time-{tonb2})/{tr})))*(1-{dipb}*0.25*(1+tanh((time-{tdip})/0.2m))*(1+tanh(({tdip}+{ddip}-time)/0.2m)))')
    return t.replace(oa, na).replace(ob, nb)


def G(a, b):
    return f'0.5*(1+tanh((V({a})-V({b})-{{gc}})/{{gw}}))'


def dut(pre, vp, vn):
    """post-amp (x3.14), 47R, 100u NP + 47K, DRV135, 22R + 10u per leg (Sense loop), BAV199 to the module's +/-VA,
    100 pF + 10K per leg (cable and receiver); Sense nodes {pre}op / {pre}on"""
    n = lambda s: f'{pre}{s}'
    return f"""R{n('FIN')} {n('fin')} 0 100k
X{n('PA')} {n('fin')} {n('fn')} {n('fo')} {vp} {vn} OA h={{hopa}} vos=0.5m
R{n('F1')} {n('fo')} {n('fn')} 4.7k
R{n('F2')} {n('fn')} 0 2.2k
R{n('BO')} {n('fo')} {n('fo2')} 47
C{n('POST')} {n('fo2')} {n('post')} 100u
R{n('POST')} {n('post')} 0 47k
X{n('D')} {n('post')} {n('vop')} {n('von')} {n('op')} {n('on')} {vp} {vn} DRVX
R{n('XP')} {n('vop')} {n('vopr')} 22
C{n('VP')} {n('vopr')} {n('op')} 10u
R{n('XN')} {n('von')} {n('vonr')} 22
C{n('VN')} {n('vonr')} {n('on')} 10.2u
C{n('CP')} {n('op')} 0 100p
R{n('RP')} {n('op')} 0 10k
C{n('CN')} {n('on')} 0 100p
R{n('RN')} {n('on')} 0 10k
D{n('K1')} {n('op')} {vp} DBAV
D{n('K2')} {vn} {n('op')} DBAV
D{n('K3')} {n('on')} {vp} DBAV
D{n('K4')} {vn} {n('on')} DBAV
"""


def pflnet(q):
    """U20 (DG413) / +5VL cross-domain path (impact2 item, section 1.2), modelled with 2c only (as built and with 2b, +/-VA
    rise with +/-VL and the lumped 2.5 mA zener load stands for it): U22A (LM393 on +/-VL) holds PFL_ON_RAW at -VL with
    no PFL key pressed; R118 10K into the DG413's logic pins (ESD diodes to +/-VA), R116 100K into +5VL (R104 4K7 from
    +VA, D14 BZX84C5V1 to GNDD, D15 BAT54W to +VA, C110 1u + C115 100n). c2pfl = 2: BAT54 clamps GNDD -> PFL_ON and
    GNDD -> +5VL (impact2's fix, the proposal's 2c); 1: as generated; 0: left out (the lumped zener load only)"""
    if not (q['c2'] and q['c2pfl']):
        return 'BGA vap 0 I=max(0,V(vap)-5.1)/4.7k\n'
    t = f"""* ---- U20 / +5VL cross-domain path; clamps {'fitted' if q['c2pfl'] == 2 else 'not fitted (as generated)'}
BU22 pfr vln I={sm('V(vlp)-V(vln)-2', 0.2)}*(V(pfr)-V(vln))/200
R116 v5l pfr 100k
R118 pfr pon 10k
DESDN van pon DESD
DESDP pon vap DESD
R104 vap v5l 4.7k
D14 0 v5l DZ51
D15 v5l vap DBAT
C110 v5l 0 1.1u
.model DESD D(IS=1e-14 N=1 RS=100)
.model DZ51 D(BV=5.1 IBV=5m IS=1e-14 RS=10)
"""
    if q['c2pfl'] == 2:
        t += 'DCL1 0 pon DBAT\nDCL2 0 v5l DBAT\n'
    return t


def console2(q):
    fp, fn = ('swp', 'swn') if q['c2'] else ('cbp', 'cbn')
    opn = lambda node, a, b: f"0.001*pow(1e6, {sm(f'time-{{{node}}}-0.5m', '0.15m')})"
    return f"""* ---- output terminals (J3): 2b power-down options (om_track.py), enabled by pd
BBALP tp 0 I={{bal}}*V(pd)*min({{imax}}, {{gb}}*max(0, (V(tp)+V(tn))/2-{{db}}))*{sm('V(tp)-V(tn)-{vbmin}', 0.2)}
BBALN 0 tn I={{bal}}*V(pd)*min({{imax}}, {{gb}}*max(0, -(V(tp)+V(tn))/2-{{db}}))*{sm('V(tp)-V(tn)-{vbmin}', 0.2)}
BDMP tp 0 I={{dump}}*V(pd)*max(0,V(tp))/{{rd}}
BDMN 0 tn I={{dump}}*V(pd)*max(0,-V(tn))/{{rd}}
* ---- 2 m cable; either conductor opens at the master's end at tcoa (+V) / tcob (-V), 1 mohm -> 1 kohm in ~1 ms
RCABA tp cxp 34m
LCABA cxp cxp2 3u
BOPA cxp2 cbp I=V(cxp2,cbp)/({opn('tcoa', 0, 0)})
RCABB tn cxn 34m
LCABB cxn cxn2 3u
BOPB cbn cxn2 I=V(cbn,cxn2)/({opn('tcob', 0, 0)})
* ---- master power entry (J1), SS54 D1 / D2
D1C 0 cbp DSK54
D2C cbn 0 DSK54
* ---- wing PTCs: F1 / F2 left wing, F3 / F4 right wing; F1 trips at tptcp, F2 at tptcn (to rptc in ~5 ms)
BF1 cbp wlp I=V(cbp,wlp)/(0.09+({{rptc}}-0.09)*{sm('time-{tptcp}-2.5m', '0.8m')})
RF3 cbp wrp 0.09
BF2 wln cbn I=V(wln,cbn)/(0.13+({{rptc}}-0.13)*{sm('time-{tptcn}-2.5m', '0.8m')})
RF4 wrn cbn 0.13
* ---- 12 strips per wing: VA 10R + 220u, VL 10R + 47u each; MBR140 on VA; loads (om_track.py per wing)
{''.join(f'''RSA{w}P w{w}p sa{w}p 0.8333
CSA{w}P sa{w}p 0 {{2.64e-3*kcon}}
RSL{w}P w{w}p sl{w}p 0.8333
CSL{w}P sl{w}p 0 {{0.564e-3*kcon}}
RSA{w}N w{w}n sa{w}n 0.8333
CSA{w}N sa{w}n 0 {{2.64e-3*kcon}}
RSL{w}N w{w}n sl{w}n 0.8333
CSL{w}N sl{w}n 0 {{0.564e-3*kcon}}
DSA{w}P 0 sa{w}p DMBR12
DSA{w}N sa{w}n 0 DMBR12
BRS{w} sa{w}p sa{w}n I=1.045*{G(f"sa{w}p", f"sa{w}n")}
RSY{w}P sa{w}p 0 810
RSY{w}N sa{w}n 0 810
BLED{w} sl{w}p 0 I=0.26*max(0,V(sl{w}p)-2.5)/14.5
''' for w in 'lr')}* ---- groups: G1 (the DUT group) and G2 on the left wing, G3 + G4 lumped on the right; 10R + 220u (VA), 10R + 47u
*      (VL), MBR140 on VA, 106 mA rail to rail each (group.net: 9 OPA1612, 4 OPA1656, 2 DRV135 on VA)
{''.join(f'''RG{g}P {wp} g{g}p {r}
CG{g}P g{g}p 0 {{{c}e-6*kcon}}
RG{g}N {wn} g{g}n {r}
CG{g}N g{g}n 0 {{{c}e-6*kcon}}
DG{g}P 0 g{g}p DMBR1
DG{g}N g{g}n 0 DMBR1
BRG{g} g{g}p g{g}n I={i}*{G(f"g{g}p", f"g{g}n")}
RG{g}LP {wp} g{g}lp {r}
CG{g}LP g{g}lp 0 {{{cl}e-6*kcon}}
RG{g}LN {wn} g{g}ln {r}
CG{g}LN g{g}ln 0 {{{cl}e-6*kcon}}
''' for g, wp, wn, r, c, cl, i in (('1', 'wlp', 'wln', 10, 220, 47, 0.106), ('2', 'wlp', 'wln', 10, 220, 47, 0.106),
                                  ('34', 'wrp', 'wrn', 5, 440, 94, 0.212)))}* ---- master: VA 1R + 470u, VP 2R2 + 1000u fed from {fp} / {fn}; VM, VL 10R + 47u from the bus
RVAP {fp} vap 1
CVAP vap 0 {{470e-6*kcon}}
RVAN {fn} van 1
CVAN van 0 {{470e-6*kcon*kva}}
RVPP {fp} vpp 2.2
CVPP vpp 0 {{1e-3*kcon}}
RVPN {fn} vpn 2.2
CVPN vpn 0 {{1e-3*kcon*kva}}
RVMP cbp vmp 10
CVMP vmp 0 {{47e-6*kcon}}
RVMN cbn vmn 10
CVMN vmn 0 {{47e-6*kcon}}
RVLP cbp vlp 10
CVLP vlp 0 {{47e-6*kcon}}
RVLN cbn vln 10
CVLN vln 0 {{47e-6*kcon}}
BRA vap van I=0.154*{G('vap', 'van')}
{pflnet(q)}BRP vpp vpn I=0.022*{G('vpp', 'vpn')}
BRM vmp vmn I=0.04*{G('vmp', 'vmn')}
BRL vlp vln I=0.017*{G('vlp', 'vln')}
* ---- DUT 1: master main L on +/-VA
{dut('', 'vap', 'van')}* ---- DUT 2: group G1's sub out on the group's +/-VA
{dut('gd', 'g1p', 'g1n')}"""


def c2block(q):
    """2c, component level (see the module docstring)"""
    mode = q['c2mode']
    if mode == 'slave':
        bsum = 'RMB1 swp x2mb 10k\nRMB2 swn x2mb 10k\nRFFB x2ob x2mb 1Meg'
    elif mode == 'ref':
        # the ramp node (220K source) needs a buffer (a third op-amp) before B's 10K summing resistor
        bsum = 'XRB x2r x2rbf x2rbf vlp vln OAG\nRMB1 x2rbf x2mb 10k\nRMB2 swn x2mb 20k\nRFFB x2ob x2mb 2Meg'
    elif mode == 'own':
        bsum = ('XRB2 x2r2 x2rbf2 x2rbf2 vlp vln OAG\nRMB1 x2rbf2 x2mb 10k\nRMB2 swn x2mb 20k\nRFFB x2ob x2mb 2Meg\n'
                '* the -V side\'s own ramp reference, its capacitor (1 + c2dm) x the +V one\n'
                'RR2 x2en x2r2 {c2rr}\nCR2 x2r2 0 {c2cr*(1+c2dm)}\nQRC2 x2r2 x2rcb2 0 QN847\nRRCB2 x2ae x2rcb2 47k\n'
                'DRC2 0 x2r2 D1N4148')
    else:
        raise ValueError(mode)
    r50 = 47e3 * (q['c2thr'] / 6.2 - 1)
    r53 = 22e3 * (6.2 + q['c2thrn']) / 5.2 - 22e3
    bal = """* C: balancer on the switched side (op-amp on SWP / SWN): (SWP + SWN) / 2 x 51 into BC817-40 / BC807-40 (47R
*    collector resistors) to ground. Enabled by default (J112 off, its gate pulled to SWN through 1M); disabled (J112
*    on, shorting its input) only while the ramp is above ~8.8 V (BZX84C8V2 + 1N4148 + 100K from the ramp)
RMC1 swp x2mc 10k
RMC2 swn x2mc 10k
JBAL x2mc x2jg 0 J112F
RJG x2jg swn 1Meg
DJZ x2jz x2r DZ8V2
DJG x2jz x2jd D1N4148
RJG2 x2jd x2jg 100k
XOC x2mc x2nc x2oc swp swn OAG vos={c2vosc}
RC1 x2nc 0 1k
RC2 x2oc x2nc 50k
RBBP x2oc x2bbp 4.7k
QBP x2qbpc x2bbp 0 QN817
RCBP swp x2qbpc 47
RBBN x2oc x2bbn 4.7k
QBN x2qbnc x2bbn 0 QP807
RCBN x2qbnc swn 47
""" if q['c2bal'] else '* (no balancer)\n'
    return f"""* ==== 2c: local switched supply on the master: +/-VBUS (cbp / cbn) -> back-to-back pairs -> SWP / SWN
* RAIL_OK, as built (sim/mute.cir; U10 LM393B on +/-VL): +VBUS > {q['c2thr']:.1f} V and -VBUS < -{q['c2thrn']:.1f} V; node x2en
RZ6 cbp x2v6 4.7k
DZ6 0 x2v6 DZ62
R50 cbp x2sp {r50:.0f}
R51 x2sp 0 47k
R52 x2v6 x2sn 22k
R53 x2sn cbn {r53:.0f}
R238 x2v6 x2sr 51k
R239 x2sr 0 10k
XCA x2sp x2v6 x2en vlp vln CMP
XCB x2sr x2sn x2en vlp vln CMP
RPU vlp x2en 10k
* the 2.8 s timer on RAIL_OK (R55 2M2 / C57 2.2u film, D9 clamp, D8 + R56 4K7 reset): a load on RAIL_OK
RT x2en x2mt 2.2meg
CT x2mt 0 2.2u
DT x2mt x2dt D1N4148
RDT x2dt x2en 4.7k
DCT 0 x2mt D1N4148
* ramp reference: 220K / 1u from RAIL_OK. QRC (BC847B, 47K from x2ae) holds it at 0 V while the drives are disabled
* (RAIL_OK below ~9 V: QEA off, x2ae pulled to +VL), so the servo asks for nothing while a rail is missing (RAIL_OK
* then sits near +0.5 V, the dragged -VL, and would charge the ramp); a 1N4148 clamps it at -0.6 V when +VL is missing
* too. (Round 2 first draft: reset through 1N4148 + 4K7 into RAIL_OK only.)
RR x2en x2r {{c2rr}}
CR x2r 0 {{c2cr}}
QRC x2r x2rcb 0 QN847
RRCB x2ae x2rcb 47k
DRC 0 x2r D1N4148
* A (op-amp on +/-VL): +V servo, SWP = 2 x ramp
RFA1 swp x2fa 10k
RFA2 x2fa 0 10.2k
RFFA x2oa x2fa 499k
XOA x2r x2fa x2oa vlp vln OAG
RBA x2oa x2ba 4.7k
DBA1 0 x2ba D1N4148
DBA2 x2ba x2bad D1N4148
RBA2 x2bad x2en 4.7k
* QA: BC847B sink. Its emitter returns (1N4148, 2K2) to x2ae, which QEA holds at ground only while RAIL_OK is above
*     ~9 V (BZX84C8V2 + 47K into QEA's base); otherwise x2ae sits at +VL (10K) and QA cannot conduct. RAIL_OK is above
*     9 V only with both rails present: with +V lost it can only reach +VL (~0 V), with -V lost it sits near +0.5 V
QA x2xp x2ba x2ea QN847
DEA x2ea x2ea2 D1N4148
REA x2ea2 x2ae 2.2k
RAE vlp x2ae 10k
QEA x2ae x2eab 0 QN847
RAEB x2eab 0 100k
RAEZ x2eaz x2eab 47k
DAEZ x2eaz x2en DZ8V2
* +V pair (SQJ963EP, dual P): bus side MPA, load side MPB; common source x2ps, common gate x2pg; the drive pulls the
* gate through DXP; QOP (BC847B emitter follower, base pulled to the source through 100K) turns it off when the drive stops
DXP x2pg x2xp D1N4148
RX2P x2xp x2ps 100k
QOP x2ps x2xp x2pg QN847
RGSP x2pg x2ps {{c2rgs}}
DZP x2pg x2ps DZ12
CMIP swp x2cmp {{c2cm}}
RMIP x2cmp x2pg 1k
VQPA cbp x2qpa 0
MPA x2qpa x2pg x2ps PMOD
VQPB x2qpb swp 0
MPB x2qpb x2pg x2ps PMOD
* B (op-amp on +/-VL): -V ({mode}); its output low = more drive
XOB 0 x2mb x2ob vlp vln OAG vos={{c2vosb}}
{bsum}
* once A saturates (ramp done) B is driven fully on: 10 V zener + 1N4148 + 100K from A's output into B's summing node,
* one way only. (Round 2, 2026-11-13: the first draft also pulled the summing node down through the zener's forward
* drop while A sat at -VL, and through a 1N4148 + 47K into RAIL_OK, to hold B off; with -VL up and RAIL_OK low that
* drained 0.15 + 0.34 mA out of the open switched rails through the 10K summing resistors and pre-biased them. QEB
* already disables QB while RAIL_OK is below ~9 V, and B with its 1M feedback sits in its linear range at the start.)
DZF x2zf x2oa DZ10
DZF2 x2zf x2zg D1N4148
RZF x2zg x2mb 100k
RBB x2ob x2bb 4.7k
DBB1 x2bb 0 D1N4148
* QB: BC857B source. Its emitter is fed (2K2, 1N4148) from x2qe, which QEB (BC847B, collector at ground) lifts to ground
*     only while RAIL_OK is above ~9 V; otherwise x2qe sits at -VL (10K) and QB cannot conduct
QB x2xn x2bb x2eb QP857
DEB x2qe2 x2eb D1N4148
REB x2qe x2qe2 2.2k
RQE x2qe vln 10k
QEB 0 x2qeb x2qe QN847
RQEB x2qeb x2qe 100k
RQEZ x2qez x2qeb 47k
DQEZ x2qez x2en DZ8V2
* -V pair (dual N): bus side MNA, load side MNB; common source x2ns, common gate x2ng; QON (BC857B) turns it off
DXN x2xn x2ng D1N4148
RX2N x2xn x2ns 100k
QON x2ns x2xn x2ng QP857
RGSN x2ng x2ns {{c2rgs}}
DZN x2ns x2ng DZ12
CMIN swn x2cmn {{c2cm}}
RMIN x2cmn x2ng 1k
VQNA x2qna cbn 0
MNA x2qna x2ng x2ns NMOD
VQNB swn x2qnb 0
MNB x2qnb x2ng x2ns NMOD
* switched-side decoupling, 10 uF + 100 nF per rail
CSWP swp x2cswp 10u
RCSWP x2cswp 0 0.05
CSWP2 swp 0 100n
CSWN 0 x2cswn 10u
RCSWN x2cswn swn 0.05
CSWN2 0 swn 100n
{bal}"""


VEC = ['vp', 'vn', 'tp', 'tn', 'cbp', 'cbn', 'vap', 'van', 'op', 'on', 'vop', 'von', 'vopr', 'vonr',
       'g1p', 'g1n', 'gdop', 'gdon', 'gdvop', 'gdvon', 'gdvopr', 'gdvonr', 'salp', 'saln', 'wlp', 'wln', 'la', 'lb',
       'kp', 'kn', 'i(VSA)', 'i(VSB)']
VEC2 = ['swp', 'swn', 'x2en', 'x2pg', 'x2ps', 'x2ng', 'x2ns', 'i(VQPA)', 'i(VQPB)', 'i(VQNA)', 'i(VQNB)']
VECB = ['x2qbpc', 'x2qbnc']


OPTS = ['.options reltol=1e-4 abstol=1e-10 method=gear cshunt=1e-12 itl4=100',
        '.options reltol=3e-4 abstol=1e-9 vntol=3e-6 method=gear cshunt=1e-11 itl4=200 gmin=1e-11']


def deck(model_, p, tstop, out, tmax=50e-6, attempt=0):
    q = dict(DEF); q.update(p)
    vecs = VEC + (VEC2 + (VECB if q['c2bal'] else []) if q['c2'] else [])
    par = ' '.join(f'{k}={v}' for k, v in q.items() if k not in STR + ('vmin',))
    return f"""* om_rails.py: PSU, 2b / 2c options, console with two DUTs; DRV model {model_}, switch {q['sw']}, 2c {q['c2']}
.param {par}
.param hopa=0.6
{drvtext(model_)}
{OA}
{OAG}
{CMP}
{psu2(q)}
* 2b control and switch (om_track.py)
{om_track.control(q)}
{om_track.switch(q)}
{console2(q)}
{c2block(q) if q['c2'] else '* (no 2c)'}
.model DPROT D(IS=1e-12 N=1.8 RS=0.05)
.model DSK54 D(IS=1e-5 N=1.2 RS=0.02)
.model DMBR12 D(IS=6e-6 N=1.05 RS=0.008)
.model DMBR1 D(IS=0.5e-6 N=1.05 RS=0.08)
.model DBODY D(IS=1e-9 N=1.3 RS=0.01)
.model DZ60 D(IS=1e-12 N=1.5 RS=0.05 BV=60 IBV=1m)
.model DBAV D(IS=2e-12 N=1.4 RS=1 CJO=1.5p)
{parts_models() if q['c2'] else ''}
{OPTS[attempt]}
.control
set noaskquit
set wr_singlescale
set numdgt=7
tran 20u {tstop} 0 {tmax} uic
wrdata {out} {' '.join(v if v.startswith('i(') else f'v({v})' for v in vecs)}
quit
.endc
.end
""", ['t'] + vecs


def run(model_, p, tstop, tag, tmax=50e-6):
    """one transient; on a convergence stop, one retry with looser tolerances and a 20 us step limit (marked 'retry')"""
    base = os.path.join(RAW, f'om_rails_{tag}_{os.getpid()}')
    out, cir = base + '.txt', base + '.cir'
    err = ''
    for attempt, tm in ((0, tmax), (1, min(tmax, 20e-6))):
        if os.path.exists(out):
            os.unlink(out)
        text, cols = deck(model_, p, tstop, out, tm, attempt)
        open(cir, 'w').write(text)
        try:
            r = subprocess.run(['ngspice', '-b', cir], capture_output=True, text=True, cwd=HERE, timeout=2400)
            log = (r.stdout + r.stderr)
        except subprocess.TimeoutExpired:
            err = f'{tag}: ngspice timed out'; continue
        if not os.path.exists(out):
            err = f'{tag}: no output\n' + log[-1500:]; continue
        d = np.loadtxt(out)
        os.unlink(out)
        if d[-1, 0] < tstop * 0.999:
            err = f'{tag}: stopped at {d[-1, 0]} s ' + ' '.join(l for l in log.splitlines() if 'too small' in l)[:300]
            continue
        res = {k: d[:, i] for i, k in enumerate(cols)}
        res['_retry'] = attempt
        return res
    raise RuntimeError(err)


def win(d, a, b):
    m = (d['t'] >= a) & (d['t'] <= b)
    return {k: v[m] for k, v in d.items() if not k.startswith('_')}


def resid(w, p='op', n='on'):
    return dict(diff=pk(w[p] - w[n]), cm=pk((w[p] + w[n]) / 2), leg=max(pk(w[p]), pk(w[n])))


def imbal(w, a='vap', b='van', alive=2.5):
    m = np.maximum(w[a], -w[b]) > alive
    return float(np.max(np.abs(w[a][m] + w[b][m]))) if m.any() else 0.0


def first(t, cond, after=0.0):
    k = np.where(cond & (t >= after))[0]
    return float(t[k[0]]) if len(k) else None


def metrics(d, q, a, b):
    w = win(d, a, b)
    dt = np.diff(w['t'], prepend=w['t'][0])
    e = win(d, d['t'][-1] - 0.01, d['t'][-1])
    kd, kc = int(np.argmax(np.abs(w['op'] - w['on']))), int(np.argmax(np.abs(w['op'] + w['on'])))
    m = dict(r=resid(w), rg=resid(w, 'gdop', 'gdon'), imb=imbal(w), imbg=imbal(w, 'g1p', 'g1n'), retry=d.get('_retry', 0),
             at=(float(w['vap'][kd]), float(w['van'][kd]), float(w['vap'][kc]), float(w['van'][kc])),
             vend=(float(np.mean(e['vap'])), float(np.mean(e['van']))),
             vendg=(float(np.mean(e['g1p'])), float(np.mean(e['g1n']))),
             vendb=(float(np.mean(e['cbp'])), float(np.mean(e['cbn']))),
             ia=float(w['i(VSA)'].max()), ib=float(w['i(VSB)'].max()))
    k28 = np.minimum(w['vap'], -w['van']) > 2.8            # both DUT rails beyond +/-2.8 V (the TI macro's valid range)
    m['r28'] = resid({k: v[k28] for k, v in w.items()}) if k28.any() else dict(diff=0.0, cm=0.0, leg=0.0)
    k45 = np.minimum(w['vap'], -w['van']) > 4.5            # both DUT rails beyond +/-4.5 V (SBOS094B's minimum supply)
    m['r45'] = resid({k: v[k45] for k, v in w.items()}) if k45.any() else dict(diff=0.0, cm=0.0, leg=0.0)
    m['ipin'] = float(max(pk(w['vop'] - w['vopr']), pk(w['von'] - w['vonr'])) / 22)
    m['ipin_g'] = float(max(pk(w['gdvop'] - w['gdvopr']), pk(w['gdvon'] - w['gdvonr'])) / 22)
    p10 = np.maximum((w['salp'] - w['wlp']) ** 2, (w['saln'] - w['wln']) ** 2) / 10
    m['p10'] = float(p10.max())
    m['iscr'] = float(np.max(np.maximum(w['la'] * np.maximum(0, w['vp'] - 0.7), w['lb'] * np.maximum(0, -w['vn'] - 0.7)) / 0.03))
    if q['sw'] in ('fet', 'fet2'):
        pp = w['kp'] * (w['vp'] - w['tp']) ** 2 / q['rsw']
        pn = w['kn'] * (w['tn'] - w['vn']) ** 2 / q['rsw']
        m.update(b2pp=float(pp.max()), b2ep=float(np.sum(pp * dt)), b2pn=float(pn.max()), b2en=float(np.sum(pn * dt)))
    if q['c2']:
        P = dict(pa=w['i(VQPA)'] * (w['cbp'] - w['x2ps']), pb=w['i(VQPB)'] * (w['x2ps'] - w['swp']),
                 na=w['i(VQNA)'] * (w['x2ns'] - w['cbn']), nb=w['i(VQNB)'] * (w['swn'] - w['x2ns']))
        for k, v in P.items():
            m[f'c2{k}_pk'] = float(v.max()); m[f'c2{k}_e'] = float(np.sum(np.maximum(v, 0) * dt))
        m['c2ipk'] = float(max(pk(w['i(VQPB)']), pk(w['i(VQNB)'])))
        m['imbsw'] = imbal(w, 'swp', 'swn')
        if q['c2bal']:
            ip = (w['swp'] - w['x2qbpc']) / 47; inn = (w['x2qbnc'] - w['swn']) / 47
            pt = ip * w['x2qbpc'] - inn * w['x2qbnc']
            pr = 47 * (ip ** 2 + inn ** 2)
            m.update(balipk=float(max(ip.max(), inn.max())), balpt=float(pt.max()), balet=float(np.sum(pt * dt)),
                     balpr=float(pr.max()), baler=float(np.sum(pr * dt)))
        # 2c switching times in the window: EN2C edges, gates on / off
        t = w['t']
        vsg, vgs = w['x2ps'] - w['x2pg'], w['x2ng'] - w['x2ns']
        m['t_en_up'] = first(t, w['x2en'] > 9)            # RAIL_OK high enough to enable the drives
        m['t_en_dn'] = first(t, w['x2en'] < 5, after=(m['t_en_up'] or a) + 1e-3) if m['t_en_up'] else None
        m['t_full'] = first(t, (vsg > 11) & (vgs > 11))
        if m['t_en_dn'] is not None:
            m['t_off_p'] = (first(t, vsg < 1.5, after=m['t_en_dn']) or 0) - m['t_en_dn']
            m['t_off_n'] = (first(t, vgs < 1.5, after=m['t_en_dn']) or 0) - m['t_en_dn']
            k = np.searchsorted(t, m['t_en_dn'])
            m['sw_at_off'] = (float(w['swp'][k]), float(w['swn'][k]))
    return m


def _one(job):
    model_, p, tstop, tag, a, b = job
    q = dict(DEF); q.update(p)
    try:
        d = run(model_, p, tstop, tag)
    except Exception as e:
        return dict(err=str(e)[-400:])
    try:
        return metrics(d, q, a, b)
    except Exception as e:
        return dict(err='metrics: ' + repr(e)[-300:])


def status(m, up=True, key='vend'):
    if 'err' in m:
        return 'ERROR'
    a, b = m[key]
    if up and (a < 15 or b > -15):
        return f'STALL {a:+.1f}/{b:+.1f}'
    return 'up' if up else 'ok'


def mv(x):
    return f'{x * 1e3:7.1f}' if x < 0.9995 else f'{x * 1e3:7.0f}'


# ------------------------------------------------------------------------------------------------------------ cases
UPC = [('together', dict()), ('SMPS B 10 ms late', dict(tb=0.01)), ('SMPS B 30 ms late', dict(tb=0.03)),
       ('SMPS B 100 ms late', dict(tb=0.1)), ('SMPS B 300 ms late', dict(tb=0.3)), ('SMPS A 100 ms late', dict(ta=0.1)),
       ('SMPS A 300 ms late', dict(ta=0.3))]
UPX = [('together, SMPS rise 20 ms', dict(tr=0.02)), ('together, SMPS rise 10 ms', dict(tr=0.01)),
       ('together, LM1084 limits x0.8', dict(kila=0.8, kilb=0.8)),
       ('together, LM1084 limits x0.69', dict(kila=0.69, kilb=0.69)),
       ('SMPS B 300 ms late, limits x0.69', dict(tb=0.3, kila=0.69, kilb=0.69)),
       ('SMPS B 300 ms late, rise 10 ms', dict(tb=0.3, tr=0.01))]
T0 = 1.6
DNC = [('mains-off, SMPS A 16 ms first', dict(toffa=T0, toffb=T0 + 0.016)),
       ('mains-off, SMPS A 7 ms first', dict(toffa=T0, toffb=T0 + 0.007)),
       ('mains-off, SMPS B 7 ms first', dict(toffb=T0, toffa=T0 + 0.007)),
       ('mains-off, SMPS B 16 ms first', dict(toffb=T0, toffa=T0 + 0.016)),
       ('mains-off, together', dict(toffa=T0, toffb=T0)),
       ('SMPS B alone stops', dict(toffb=T0)), ('SMPS A alone stops', dict(toffa=T0)),
       ('-V crowbar', dict(tcrowb=T0)), ('+V crowbar', dict(tcrowa=T0)),
       ('-V conductor opens at the master', dict(tcob=T0)), ('+V conductor opens at the master', dict(tcoa=T0)),
       ('20 ms SMPS sag to 13.3 V, both', dict(tdip=T0, dipa=0.384, dipb=0.384)),
       ('20 ms SMPS sag to 13.3 V, +V only', dict(tdip=T0, dipa=0.384))]
# mains interruptions: LRS hold-up at our loads ~87 ms (+V unit) / ~103 ms (-V unit) (1/P scaling of 40 ms at 156 W,
# a lower bound); the output returns set-up (0.5 s at a cold start; LRS note 6: may be longer after a quick off-on) after
# the mains returns, rising in 30 ms
RSC = [('mains off 100 ms: +V unit drops at +87 ms, back at +0.6 s', dict(toffa=T0 + 0.087, tona2=T0 + 0.6), 3.2),
       ('mains off 300 ms: both drop (+87 / +103 ms), back together at +0.8 s',
        dict(toffa=T0 + 0.087, toffb=T0 + 0.103, tona2=T0 + 0.8, tonb2=T0 + 0.8), 3.4),
       ('mains off 300 ms, -V unit back 100 ms after +V',
        dict(toffa=T0 + 0.087, toffb=T0 + 0.103, tona2=T0 + 0.8, tonb2=T0 + 0.9), 3.4),
       ('mains off 300 ms, +V unit back 100 ms after -V',
        dict(toffa=T0 + 0.087, toffb=T0 + 0.103, tona2=T0 + 0.9, tonb2=T0 + 0.8), 3.4),
       ('mains off 150 ms, both back at +0.25 s (quick restart, partly charged console)',
        dict(toffa=T0 + 0.087, toffb=T0 + 0.103, tona2=T0 + 0.25, tonb2=T0 + 0.25), 3.0)]
OPT = {'as built': dict(), '2b': dict(sw='fet2', bal=1), '2c': dict(c2=1)}


def _row(name, m, up, extra=''):
    if 'err' in m:
        return f'{name:66s} ERROR {m["err"][:160]}'
    r, g = m['r'], m['rg']
    at = m['at']
    return (f'{name:66s} {status(m, up):>15s} {mv(r["diff"])} {mv(r["cm"])} {mv(r["leg"])} {m["imb"]:6.2f} '
            f'[{at[0]:+5.1f}/{at[1]:+5.1f} {at[2]:+5.1f}/{at[3]:+5.1f}]{"*" if m.get("retry") else " "}'
            f'{mv(m["r28"]["diff"])} {mv(m["r28"]["cm"])} | {mv(g["diff"])} {mv(g["cm"])} {m["imbg"]:6.2f}' + extra)


HDR = (f'{"case":66s} {"state":>15s} {"diff":>7s} {"CM":>7s} {"leg":>7s} {"imbal":>6s} {"[VA at diff pk, at CM pk]":26s}'
       f'{">2.8V df":>8s} {"CM":>7s} | {"G diff":>7s} {"G CM":>7s} {"imbal":>6s}')
NOTE = ('peaks at the un-muted connectors in mV: master main L (diff, CM, either leg) and group G1 sub (G); imbal = '
        'largest |V+ + V-| (V) on that DUT\'s rails while either is above 2.5 V; [..] = the master DUT\'s +VA / -VA (V) '
        'when its diff and its CM peaks occurred (a peak with both rails under ~2.8 V is in every DRV model\'s unknown '
        'region); ">2.8V" = the same peaks taken only while both DUT rails are beyond +/-2.8 V; * = converged only with '
        'looser tolerances; state = the master VA at the end')


def neither():
    print('\n=== (b) "neither": the PSU as built, no output relay, un-muted DRV135s ===')
    print(NOTE)
    models = ('bds0', 'bds3', 'bdm0', 'tip')
    cases = [(n, p, 1.4, 0, True) for n, p in UPC] + [(n, p, 2.2, 1.59, False) for n, p in DNC[:9]]
    jobs, names = [], []
    for mo in models:
        for n, p, t, a, up in cases:
            jobs.append((mo, dict(p, vmin=MODELS[mo][1]), t, f'nei_{mo}', a, t)); names.append((mo, n, up))
    res = pool(_one, jobs)
    for mo in models:
        print(f'\n-- {LABEL[mo]}')
        print(HDR + '  dB re +4 dBu pk: diff / leg')
        for (m_, n, up), m in zip(names, res):
            if m_ != mo:
                continue
            ex = '' if 'err' in m else (f'  {20 * np.log10(max(m["r"]["diff"], 1e-9) / 1.74):6.1f} / '
                                        f'{20 * np.log10(max(m["r"]["leg"], 1e-9) / 1.74):6.1f}')
            print(_row(n, m, up, ex))


def r45ex(m):
    return '' if 'err' in m or 'r45' not in m else f'  >4.5V {m["r45"]["diff"] * 1e3:.1f} / {m["r45"]["cm"] * 1e3:.1f}'


def c2ex(m):
    if 'err' in m or 'c2pb_pk' not in m:
        return r45ex(m)
    s = r45ex(m) + (f'  QPB {m["c2pb_pk"]:5.2f} W / {m["c2pb_e"]:5.3f} J, QNB {m["c2nb_pk"]:5.2f} / {m["c2nb_e"]:5.3f}, '
         f'QPA/QNA {max(m["c2pa_pk"], m["c2na_pk"]):5.2f} W, I {m["c2ipk"]:5.2f} A')
    if 'balpt' in m:
        s += f', bal {m["balipk"]:4.2f} A {m["balpt"]:4.2f} W {m["balet"] + m["baler"]:5.3f} J'
    if m.get('t_off_p') is not None:
        s += f', off in {m["t_off_p"] * 1e6:5.1f} / {m["t_off_n"] * 1e6:5.1f} us at {m["sw_at_off"][0]:+.1f}/{m["sw_at_off"][1]:+.1f} V'
    return s


def b2ex(m):
    if 'err' in m or 'b2pp' not in m:
        return ''
    return f'  2b FET {m["b2pp"]:5.1f} W / {m["b2ep"]:4.2f} J, {m["b2pn"]:5.1f} / {m["b2en"]:4.2f}'


def c2(models=('beh0', 'beh3', 'tip'), what=('up', 'upx', 'down', 'restart', 'sag')):
    print('\n=== (c) 2c (local switched supply on the master, component level) against the PSU as built and 2b ===')
    print(NOTE)
    print('2c columns: QPB / QNB = the load-side (regulating) MOSFET of each pair, peak W / energy J over the window; '
          'QPA/QNA = the bus-side ones; I = peak switch current; bal = balancer peak A, transistor W, energy J (with '
          'its 47R); off = EN2C low -> gate below 1.5 V (P / N), and SWP / SWN at that moment')
    blocks = []
    if 'up' in what:
        blocks.append(('power-up (0-1.4 s)', [(n, p, 1.4, 0, True) for n, p in UPC]))
    if 'upx' in what:
        blocks.append(('power-up, PSU start-up corners (0-1.4 s)', [(n, p, 1.4, 0, True) for n, p in UPX]))
    if 'down' in what:
        blocks.append(('power-down and faults at 1.6 s (1.59-2.2 s)', [(n, p, 2.2, 1.59, False) for n, p in DNC]))
    if 'restart' in what:
        blocks.append(('mains interruptions at 1.6 s (1.59 s to the end)', [(n, p, t, 1.59, False) for n, p, t in RSC]))
    if 'sag' in what:
        blocks.append(('20 ms SMPS sags at 1.6 s, edges ~0.4 ms (1.59-2.2 s; supersedes the hard-edged sag rows above)',
                       [(n, p, 2.2, 1.59, False) for n, p in DNC if 'sag' in n]))
    for title, cases in blocks:
        jobs, names = [], []
        for mo in models:
            for n, p, t, a, up in cases:
                for on, o in OPT.items():
                    if 'upx' in what and title.startswith('power-up, PSU') and mo != models[0]:
                        continue
                    jobs.append((mo, dict(p, vmin=MODELS[mo][1], **o), t, f'c2_{mo}', a, t))
                    names.append((mo, n, on, up))
        res = pool(_one, jobs)
        print(f'\n-- {title}')
        for mo in models:
            if not any(x[0] == mo for x in names):
                continue
            print(f'\n   {LABEL[mo]}')
            print(f'   {HDR}')
            for (m_, n, on, up), m in zip(names, res):
                if m_ == mo:
                    print('   ' + _row(f'{on:9s} {n}', m, up, c2ex(m) + b2ex(m)))


def c2var(models=('beh0', 'beh3'), only=None):
    print('\n=== (c) 2c ramp variants and spreads (power-up together and SMPS A 300 ms late; mains-off A 16 ms first; -V crowbar) ===')
    print('beh0 / beh3 only: the patched TI macro draws ~4.8 mA at 0 V of supply and inverts the open 2c domain before it closes, '
          'which would swamp the differences between variants (see the c2 tables)')
    print(NOTE)
    V = [('slave (B holds SWP + SWN = 0), 220K / 1u ramp', dict()),
         ('common reference (B: SWN = -2 x ramp)', dict(c2mode='ref')),
         ('two own references, -V cap +2 %', dict(c2mode='own', c2dm=0.02)),
         ('two own references, -V cap +5 %', dict(c2mode='own', c2dm=0.05)),
         ('two own references, -V cap -5 %', dict(c2mode='own', c2dm=-0.05)),
         ('slave, B offset +5 mV', dict(c2vosb=5e-3)), ('slave, B offset -5 mV', dict(c2vosb=-5e-3)),
         ('slave, fast ramp 47K / 1u', dict(c2rr=47e3)), ('slave, slow ramp 1M / 1u', dict(c2rr=1e6)),
         ('slave, Miller 4.7 nF', dict(c2cm=4.7e-9)), ('slave, Miller 100 nF', dict(c2cm=100e-9)),
         ('slave, -V caps (470u, 1000u) -20 %', dict(kva=0.8)), ('slave, -V caps +20 %', dict(kva=1.2)),
         ('slave, no balancer', dict(c2bal=0)), ('slave, no balancer, -V caps -20 %', dict(c2bal=0, kva=0.8)),
         ('slave, balancer offset 5 mV', dict(c2vosc=5e-3)), ('slave, window at +/-15 V', dict(c2thr=15, c2thrn=15)),
         ('slave, U20 path without the two clamps (as generated)', dict(c2pfl=1)),
         ('slave, U20 path left out', dict(c2pfl=0))]
    if only:
        V = [x for x in V if any(o in x[0] for o in only)]
    cases = [('up together', dict(), 1.4, 0, True), ('up A 300 ms late', dict(ta=0.3), 1.4, 0, True),
             ('mains-off A 16 ms first', dict(toffa=T0, toffb=T0 + 0.016), 2.2, 1.59, False),
             ('-V crowbar', dict(tcrowb=T0), 2.2, 1.59, False)]
    jobs, names = [], []
    for mo in models:
        for vn, v in V:
            for n, p, t, a, up in cases:
                if 'kva' in v and n.startswith('up'):
                    continue
                jobs.append((mo, dict(p, c2=1, vmin=MODELS[mo][1], **v), t, f'c2v_{mo}', a, t)); names.append((mo, f'{vn}: {n}', up))
    res = pool(_one, jobs)
    for mo in models:
        print(f'\n   {LABEL[mo]}')
        print(f'   {HDR}')
        for (m_, n, up), m in zip(names, res):
            if m_ == mo:
                print('   ' + _row(n, m, up, c2ex(m)))


def group(models=('beh0', 'beh3', 'tip')):
    print('\n=== (d) the group module\'s DRV135 (G1 sub out, 10R + 220u behind F1 / F2): wing PTC trips; the other events '
          'are in the (b) / (c) tables, column G ===')
    print(NOTE)
    cases = [('F2 (-V, left wing) trips at 1.6 s', dict(tptcn=T0)), ('F1 (+V, left wing) trips at 1.6 s', dict(tptcp=T0)),
             ('F2 trips, rptc 1 kohm (fully open)', dict(tptcn=T0, rptc=1000))]
    jobs, names = [], []
    for mo in models:
        for n, p in cases:
            for on, o in OPT.items():
                jobs.append((mo, dict(p, vmin=MODELS[mo][1], **o), 2.6, f'grp_{mo}', 1.59, 2.6)); names.append((mo, f'{on:9s} {n}'))
    res = pool(_one, jobs)
    for mo in models:
        print(f'\n   {LABEL[mo]}')
        print(f'   {HDR}  group VA at the end')
        for (m_, n), m in zip(names, res):
            if m_ == mo:
                ex = '' if 'err' in m else f'  {m["vendg"][0]:+.2f} / {m["vendg"][1]:+.2f} V'
                print('   ' + _row(n, m, False, ex))


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if what in ('tipclean', 'all'):
        tipclean()
    if what in ('neither', 'all'):
        neither()
    if what in ('c2', 'all'):
        c2(what=('up', 'upx', 'down', 'restart', 'sag'))
    if what == 'c2sag':
        c2(what=('sag',))
    if what in ('c2var', 'all'):
        c2var()
    if what == 'c2varref':            # the common-reference / own-reference variants only (ramp buffered, 2026-11-13)
        c2var(only=('common reference', 'own references'))
    if what in ('group', 'all'):
        group()
    if what == 'one':                     # python3 om_rails.py one MODEL 'dict(...)' TSTOP A
        m = _one((sys.argv[2], eval(sys.argv[3]), float(sys.argv[4]), 'one', float(sys.argv[5]), float(sys.argv[4])))
        print(m)
