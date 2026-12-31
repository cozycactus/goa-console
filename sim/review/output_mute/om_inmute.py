"""Relay-free INPUT MUTE for the master's outputs (output-mute proposal, round 2, item "inmute", R-free part (i)), and the
same input mute as the companion of option 1 (shunt-only relay contacts, om_shunt.py).

The circuit (per output, six of them: main L / R at U5A / U5B, C/Room L / R at U23A / U23B, phones L / R at U26A /
U26B; mono follows main L / R through POST_L / POST_R):

  wiper (MW_L / CRW_L / PHW_L) - Ra - M1 - Rb - M2 - existing 2.2u film (C29 / C124 / C138) - op-amp + input
                                       |          |                                        (R31 / R125 / R129 100K,
                                     J1 to GNDA  J2 to GNDA                                  C32 10p / C127 22p / C141 22p)
  J1, J2 = MMBFJ112 (as the strip's soft mute, channel_strip_schematic_spec.md section 9), D = node, S = GNDA,
  G = MGATE (one net for all twelve). Gates at 0 V = muted (also with no supply at all), at -VL = playing.
  Ladders (LADDERS): A 2K2 + 2K2 (R-free alone: more depth), B 1K + 1K (option 1's companion: less noise and level
  loss), S 4K7 + 4K7 (the strip's values), C 1K8 + 680R + 680R (three sections).

  The ladder sits BEFORE the coupling capacitor ("pre"), not between it and the + input ("post", the reference node of
  the brief): there the JFETs carry no DC and the + input's DC (OPA1612 IB x 100K: 6 mV typ, 25 mV max, SBOS450C) is
  the same muted and playing, so neither engaging nor releasing steps the post-amp. Both nodes are simulated below.

  Gate drive (shared, from the existing mute control of master spec section 8 / sim/mute.cir; tools/gen_master.py):
    MGATE: Cg to GNDD; Rrel from MGATE to -VL (playing level and the release ramp, tau = Rrel x Cg);
           Dcl (anode -VL, cathode MGATE): the gate never sits more than a diode below a collapsing -VL;
    Qe (PNP, MMBT3906): emitter GNDD, collector - Reng - MGATE (the fast engage);
    Qe base: Rbias to -VL (on by default: muted); MUTE_GO - Rd (Dd across) - MUTE_GD (Cd to +VL) - BZT52C3V3 - Rb2
           lifts it (Qe off, outputs play) ~24 ms after MUTE_GO rises; Df + Rf to RAIL_OK pulls it back on within
           0.3 ms of a window trip (as D10 / R60 do for Q1); Dbc (anode base, cathode GNDD) keeps the base-emitter
           junction under its 5 V reverse rating.

Models (every number in om_inmute.out says which):
  J112: F = Fairchild MMBFJ112 card (Dec 2004; sim/review/pflswitch/models.lib, as published; Ron 60 ohm at VGS = 0,
        IDSS 15 mA: a little outside the J112 grade's 50 ohm maximum), L = LTspice standard.jft J112 (Linear Systems;
        Ron 45 ohm), P1 / P5 = onsemi MMBFJ113/D Rev. 5 corners built on the Fairchild card (VGS(off) -1 / -5 V, Ron
        50 ohm = the datasheet maximum; no BETATCE: no temperature dependence). ngspice ignores the cards' ISR / ALPHA /
        VK (leakage is IS only).
  Op-amps: ideal gain blocks for depth; om_drv.OA / om_shunt.OAX (behavioural OPA1612, + an input bias current source)
        for the transients; TI's OPA161x (git-ignored, sim/review/master/models) for the noise and stability checks.
  DRV135: om_shunt.py's 'beh' (vmin 0) and 'tip' (TI's DRV134 macro patched by tipatch.py so its clamps cannot cross
        below 5.6 V of supply; TI's +0.78 dB gain error is not normalised).
  Mute control: sim/mute.cir's comparator model (LM393: open collector to -VL, works above 2 V of supply), its
        BZT52C6V2 / 1N4148 / MMBT3904 models, the master's values (R49-R60, R238-R240, C57, D7-D11), the G6K coil (1315R +
        560R, 1 H assumed) with contacts from the coil current, plus the gate drive.

usage: python3 sim/review/output_mute/om_inmute.py [section ...]     (no argument: every section, as om_inmute.out)
  sections: ac noise thd gate click drv opt1 unmute gap make fail cap stab parts
  Runs at most OM_JOBS (default 2) ngspice processes at a time; each run times out after OM_TIMEOUT s (900).
"""
import os, sys, subprocess, itertools, threading, numpy as np
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
RAW = os.path.join(HERE, 'raw'); os.makedirs(RAW, exist_ok=True)
JLIB = os.path.abspath(os.path.join(HERE, '..', 'pflswitch', 'models.lib'))
TIM = os.environ.get('TI_MODELS', os.path.join(HERE, '..', 'master', 'models'))
JOBS = int(os.environ.get('OM_JOBS', '2'))
TIMEOUT = float(os.environ.get('OM_TIMEOUT', '900'))
_ctr = itertools.count()
_lock = threading.Lock()

VL = 16.85                   # -VL / +VL magnitude: +/-VBUS 17 V through R7 / R8 10R (~15 mA logic load)
JMODELS = {'F': 'J112F', 'L': 'J112L', 'P1': 'J112P1', 'P5': 'J112P5'}
LADDERS = {                  # series resistors, wiper side first
    'A': (2200, 2200),       # proposed
    'S': (4700, 4700),       # the strip's values
    'B': (1000, 1000),
    'C': (1800, 680, 680),   # three sections, same noise as ~3K2 of series R
}


def ng(text, tag, keep=False):
    """Run one ngspice deck (cwd = this folder, for .spiceinit); return stdout+stderr. Raw names om_inmute_<tag>_<pid>_<n>."""
    with _lock:
        n = next(_ctr)
    base = os.path.join(RAW, f'om_inmute_{tag}_{os.getpid()}_{n}')
    cir = base + '.cir'
    text_in = text
    text = text.replace('@OUT@', base + '.txt')
    open(cir, 'w').write(text)
    try:
        r = subprocess.run(['ngspice', '-b', cir], capture_output=True, text=True, cwd=HERE, timeout=TIMEOUT)
        out = r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        out = 'TIMEOUT'
    if not keep and (os.path.exists(base + '.txt') or '@OUT@' not in text_in):
        os.unlink(cir)                       # the shared disk is nearly full: decks are re-made by re-running
    return base + '.txt', out


def load(fn, cols):
    try:
        d = np.loadtxt(fn)
    except ValueError as e:
        raise RuntimeError(f'{fn}: unreadable (truncated? disk full?): {e}')
    if d.ndim == 1: d = d[None, :]
    return {k: d[:, i] for i, k in enumerate(cols)}


def pmap(fn, items):
    with ThreadPoolExecutor(JOBS) as ex:
        return list(ex.map(fn, items))


def hdr(s):
    print('\n' + s, flush=True)


def dbu(v):
    return 20 * np.log10(max(v, 1e-30) / 0.7746)


def db(x):
    return 20 * np.log10(max(abs(x), 1e-30))


def vpk(l):
    return 0.7746 * 10 ** (l / 20) * np.sqrt(2)


def law(x):
    """A10K taper as tools/sim_netlist.py / masterdeck.py: fraction of the track below the wiper."""
    return 0.30 * x if x <= 0.5 else 0.15 + 1.70 * (x - 0.5)


POS0 = 0.5 + (10 ** (-10 / 20) - 0.15) / 1.70          # the "0" mark: -10 dB of travel

# ---------------------------------------------------------------------------------------------------- the ladder
def ladder(tag, rs, win, plus, gate, jm, node='pre', cin=2.2e-6, rin=100e3, cpin=10e-12, ex=''):
    """Netlist lines: the wiper net `win`, the ladder, the coupler and the + input net `plus`.
    node 'pre': win - R - M1 (J) - R - M2 (J) ... - C - plus;  'post': win - C - R - M1 (J) - ... - plus.
    ex: extra text per JFET instance (e.g. temperature). Returns lines and the last ladder node."""
    L = []
    a = win if node == 'pre' else f'{tag}cx'
    if node == 'post':
        L.append(f'C{tag}IN {win} {a} {cin}')
    for i, r in enumerate(rs):
        m = f'{tag}m{i + 1}'
        L.append(f'R{tag}{i + 1} {a} {m} {r}')
        L.append(f'J{tag}{i + 1} {m} {gate} 0 {JMODELS[jm]}{ex}')
        a = m
    if node == 'pre':
        L.append(f'C{tag}IN {a} {plus} {cin}')
    else:
        L.append(f'R{tag}LK {a} {plus} 1m')
    L += [f'R{tag}B {plus} 0 {rin}', f'C{tag}P {plus} 0 {cpin}']
    return L


PATHS = {   # wiper source (pot top driven from rtop), coupler, + input R and C, gain
    'main': dict(rtop=1.0, cin=2.2e-6, rin=100e3, cpin=10e-12, gain=1 + 4.7 / 2.2, pos=POS0, label='main (U5A, x3.14)'),
    'cr': dict(rtop=100.0, cin=2.2e-6, rin=100e3, cpin=22e-12, gain=1.0, pos=0.75, label='C/Room (U23A, x1)'),
    'ph': dict(rtop=100.0, cin=2.2e-6, rin=100e3, cpin=22e-12, gain=1 + 4.7 / 2.2, pos=0.75, label='phones (U26A, x3.14)'),
}


def ac_deck(path, lad, jm, vg, node='pre', pos=None, temp=25):
    p = PATHS[path]
    x = law(p['pos'] if pos is None else pos)
    L = [f'* om_inmute ac: {path} ladder {lad} {jm} gate {vg} node {node}', f'.include {JLIB}', f'.temp {temp}',
         'VS src 0 DC 0 AC 1', f'RTOP src top {p["rtop"]}',
         f'RPT top w {1e4 * (1 - x) + 0.01}', f'RPB w 0 {1e4 * x + 0.01}', f'VG g 0 DC {vg}']
    rs = LADDERS[lad] if lad != '-' else ()
    if rs:
        L += ladder('x', rs, 'w', 'pin', 'g', jm, node, p['cin'], p['rin'], p['cpin'])
    else:
        L += [f'CXIN w pin {p["cin"]}', f'RXB pin 0 {p["rin"]}', f'CXP pin 0 {p["cpin"]}']
    L += [f'EO out 0 pin 0 {p["gain"]}', '.options gmin=1e-15',
          '.control', 'set noaskquit', 'set wr_singlescale', 'ac dec 20 1 100k', 'wrdata @OUT@ vm(out) vm(w)',
          'op', 'print v(g)', 'quit', '.endc', '.end']
    return '\n'.join(L)


FQ = (1, 10, 100, 1000, 10000, 20000)


def ac():
    hdr('=== (1) The ladder, small signal: level change playing, and the mute depth (muted / playing at the output) ===\n'
        'Ideal gain blocks after each + input; pot 10K A law (main at the "0" mark, -10 dB of travel; C/Room and phones at\n'
        '0.75), fed from 1 ohm (main: PRE_L) / 100R (C/Room, phones: CRSB_L). Muted = gates 0 V, playing = gates -16.85 V.\n'
        '"loss" = playing level against the as-built path (no ladder), 1 kHz. Depth in dB at the frequencies shown.')
    print(f'{"path":21s} {"ladder":14s} {"J":3s} {"node":4s} {"loss dB":>8s} ' + ' '.join(f'{f:>7g}' for f in FQ) +
          '   (depth dB at Hz)')
    jobs = []
    for path in PATHS:
        for lad in LADDERS:
            for jm in JMODELS:
                if lad != 'A' and jm in ('P1',): continue
                jobs.append((path, lad, jm, 'pre', 25))
        jobs.append((path, 'A', 'P5', 'pre', 70))
        jobs.append((path, 'A', 'F', 'post', 25))

    def one(j):
        path, lad, jm, node, temp = j
        r = {}
        for vg, k in ((0.0, 'mut'), (-VL, 'play')):
            fn, out = ng(ac_deck(path, lad, jm, vg, node, temp=temp), f'ac_{path}')
            r[k] = load(fn, ('f', 'out', 'w'))
            os.unlink(fn)
        fn, out = ng(ac_deck(path, '-', 'F', 0.0), f'ac_{path}')
        r['ref'] = load(fn, ('f', 'out', 'w')); os.unlink(fn)
        return r
    res = pmap(one, jobs)
    for (path, lad, jm, node, temp), r in zip(jobs, res):
        f = r['play']['f']
        loss = db(np.interp(1000, f, r['play']['out']) / np.interp(1000, f, r['ref']['out']))
        dep = [db(np.interp(fq, f, r['mut']['out']) / np.interp(fq, f, r['play']['out'])) for fq in FQ]
        lab = '+'.join(f'{v / 1e3:g}K' for v in LADDERS[lad]) + (f' {temp}C' if temp != 25 else '')
        print(f'{PATHS[path]["label"]:21s} {lab:14s} {jm:3s} {node:4s} {loss:8.3f} ' + ' '.join(f'{d:7.1f}' for d in dep))
    # DC attenuation of an upstream step (the wiper side: the ladder's last node over the wiper), as the coupler then
    # passes only what changes after the release
    print('\nHand, worst case (Ron 50 ohm, 25 C; wiper source 0 ohm): depth = sum of 20 log(Ron / (R + Ron)) per section:')
    for lad, rs in LADDERS.items():
        d = sum(db(50 / (r + 50)) for r in rs)
        d70 = sum(db(62 / (r + 62)) for r in rs)
        print(f'  {"+".join(f"{v/1e3:g}K" for v in rs):14s} {d:6.1f} dB (25 C), {d70:6.1f} dB with Ron 62 ohm (~70 C, '
              f'BETATCE -0.46 %/C of the Fairchild card)')



# ---------------------------------------------------------------------------------------------------- noise
K4T = 4 * 1.380649e-23 * 300.0
FN = np.logspace(np.log10(20), np.log10(20000), 4000)


def _en(f): return 1.1e-9 * np.sqrt(1 + 23 / f)       # OPA1612, SBOS450C p. 5: 1.1 nV @ 1 kHz, 2 nV @ 10 Hz
def _in(f): return 1.7e-12 * np.sqrt(1 + 21 / f)      # 1.7 pA @ 1 kHz, 3 pA @ 10 Hz


def self_noise(rlad, pos, rtop, gain=True, cin=2.2e-6, rin=100e3):
    """Hand model: noise at the stage's output (V rms, 20 Hz-20 kHz) from the wiper, the ladder, R_in, the op-amp's
    en / in and (gain stage) its 4K7 / 2K2 network. The off JFETs add nothing (checked with ngspice below)."""
    a = law(pos); rl = 1e4 * a + 0.01; rh = 1e4 * (1 - a) + rtop + 0.01
    zw = rl * rh / (rl + rh); w = 2 * np.pi * FN
    zser = zw + rlad + 1 / (1j * w * cin)
    zs = zser * rin / (zser + rin)
    v2 = K4T * (zw + rlad) * np.abs(rin / (zser + rin)) ** 2 + K4T * rin * np.abs(zser / (zser + rin)) ** 2 + \
        (_in(FN) * np.abs(zs)) ** 2 + _en(FN) ** 2
    G = 1.0
    if gain:
        rp = 4.7e3 * 2.2e3 / 6.9e3; G = 1 + 4.7 / 2.2
        v2 = v2 + K4T * rp + (_in(FN) * rp) ** 2
    return G * float(np.sqrt(np.trapezoid(v2, FN)))


def psum(*l):
    return 10 * np.log10(sum(10 ** (x / 10) for x in l))


NGNOISE = """* ngspice .noise: ideal amplifier with explicit OPA1612 en (73.3R at 300 K = 1.1 nV) and in (5.73K noise current =
* 1.7 pA, copied into each input by F sources), ladder JFETs (Fairchild card) off; main post-amp at the "0" mark
.include {jlib}
VS src 0 DC 0 AC 1
RTOP src top 1
RPT top w 6840
RPB w 0 3160
VG g 0 -16.85
{lad}
RB pin 0 100k
CP pin 0 10p
REN pin pin2 73.3
VIS a 0 0
RIN a 0 5733
FIP 0 pin VIS 1
VIS2 b 0 0
RIN2 b 0 5733
FIM 0 fb VIS2 1
EOA o 0 pin2 fb 1e7
RF o fb 4.7k
RG fb 0 2.2k
.options temp=26.85 tnom=26.85
.control
set noaskquit
noise v(o) VS dec 50 20 20k
print onoise_total
quit
.endc
.end
"""


def noise():
    hdr('=== (2) Noise, 20 Hz-20 kHz unweighted (hand model: OPA1612 en 1.1 nV / in 1.7 pA with their 1/f corners, SBOS450C;\n'
        'thermal noise of the pot, the ladder and the 100K; the 4K7 / 2K2 network). The off JFETs add no noise: checked\n'
        'with ngspice .noise below. Main: mix part at POST from spec section 9 (-99.1 dBu total at the "0" mark with 24\n'
        'channels routed, of which the post-amp is -106): -100.2 dBu by this model. Connector = 2 x POST (+6 dB) plus the\n'
        'DRV135\'s own -98 dBu floor (spec section 7).')
    print(f'{"path / position":34s} ' + ' '.join(f'{("none" if k == "-" else "+".join(f"{v/1e3:g}K" for v in LADDERS[k])):>16s}'
                                             for k in ('-', 'A', 'C', 'S', 'B')))
    def rl(k): return 0.0 if k == '-' else float(sum(LADDERS[k]))
    s0 = dbu(self_noise(0.0, POS0, 1.0))
    mix0 = 10 * np.log10(10 ** (-9.91) - 10 ** (s0 / 10))
    rows = [('main U5A self, POST, "0" mark', POS0, 1.0, True, None),
            ('main U5A self, POST, fader top', 1.0, 1.0, True, None),
            ('main U5A self, POST, fader closed', 0.0, 1.0, True, None),
            ('main total at POST, "0", 24 ch', POS0, 1.0, True, 'mix'),
            ('main connector diff, "0", 24 ch', POS0, 1.0, True, 'conn'),
            ('main connector diff, fader closed', 0.0, 1.0, True, 'conn0'),
            ('C/Room U23A self at CRO, pot 0.75', 0.75, 100.0, False, None),
            ('C/Room U23A self at CRO, pot top', 1.0, 100.0, False, None),
            ('C/Room total at CRO, pot 0.75, 24 ch', 0.75, 100.0, False, 'mixcr'),
            ('C/Room connector diff, pot 0.75', 0.75, 100.0, False, 'conncr'),
            ('phones U26A self, pot 0.75', 0.75, 100.0, True, None),
            ('phones U26A self, pot top', 1.0, 100.0, True, None),
            ('phones total at PHO, pot 0.75, 24 ch', 0.75, 100.0, True, 'mixph')]
    for name, pos, rtop, g, kind in rows:
        vals = []
        for k in ('-', 'A', 'C', 'S', 'B'):
            s = dbu(self_noise(rl(k), pos, rtop, g))
            if kind == 'mix': s = psum(s, mix0)
            elif kind == 'conn': s = psum(psum(s, mix0) + 6.02, -98.0)
            elif kind == 'conn0': s = psum(s + 6.02, -98.0)
            elif kind == 'mixcr': s = psum(s, mix0 + db(law(pos)))            # MIX noise at CRS x the C/Room pot
            elif kind == 'conncr': s = psum(psum(s, mix0 + db(law(pos))) + 6.02, -98.0)
            elif kind == 'mixph': s = psum(s, mix0 + db(law(pos)) + db(1 + 4.7 / 2.2))
            vals.append(s)
        print(f'{name:34s} ' + ' '.join(f'{v:9.1f} ({v - vals[0]:+4.1f})' for v in vals))
    print(f'(mix part at POST, "0" mark: {mix0:.1f} dBu; as-built post-amp self-noise {s0:.1f} dBu against the spec\'s -106)')
    print('ngspice .noise cross-check (white en / in, so ~0.1 dB under the hand model with 1/f), main at the "0" mark:')
    for k in ('-', 'A', 'C', 'S'):
        if k == '-':
            lad = 'CIN w pin 2.2u'
        else:
            lad = '\n'.join(ladder('x', LADDERS[k], 'w', 'pin', 'g', 'F', 'pre')[:-2])
        txt = NGNOISE.format(jlib=JLIB, lad=lad)
        fn, out = ng(txt, 'noise')
        m = [l for l in out.splitlines() if 'onoise_total' in l]
        v = float(m[0].split('=')[1]) if m else float('nan')
        h = self_noise(rl(k), POS0, 1.0)
        print(f'  {("none" if k == "-" else "+".join(f"{v_/1e3:g}K" for v_ in LADDERS[k])):16s} ngspice {dbu(v):7.1f} dBu, '
              f'hand {dbu(h):7.1f} dBu')
    print('The cost is the 4.4K\'s own thermal noise (8.5 nV/rtHz) and the OPA1612\'s input current noise in it (1.7 pA x\n'
          '4.4K = 7.5 nV/rtHz), against the wiper\'s 6.0 nV (2.16K at the "0" mark) and the 4K7 / 2K2 network\'s 5.0 nV;\n'
          'C/Room and phones totals take the MIX noise at CRS as at POST (-100.2 dBu) times the pot.')



# ---------------------------------------------------------------------------------------------------- distortion, headroom
def thd_deck(lad, jm, lvl, f, rw, vg=-VL, cin=2.2e-6, cpin=22e-12, nper=12, vgate_ac=0.0):
    per = 1.0 / f
    L = [f'* om_inmute thd: ladder {lad} {jm} {lvl} dBu {f} Hz rw {rw}', f'.include {JLIB}',
         f'VS src 0 DC 0 SIN(0 {vpk(lvl)} {f})', f'RW src w {rw + 0.01}', f'VG g 0 DC {vg}']
    if lad == '-':
        L += [f'CXIN w pin {cin}', 'RXB pin 0 100k', f'CXP pin 0 {cpin}']
    else:
        L += ladder('x', LADDERS[lad], 'w', 'pin', 'g', jm, 'pre', cin, 100e3, cpin)
    t0 = 0.25           # the coupler (0.22 s) settles first: the sine starts at 0, so only its own HP transient
    L += ['.options reltol=1e-5 abstol=1e-13 vntol=1e-8 method=gear',
          '.control', 'set noaskquit', 'set wr_singlescale',
          f'tran {per / 512} {t0 + nper * per} {t0} {per / 512}', 'wrdata @OUT@ v(pin) v(w) i(VG)', 'quit', '.endc', '.end']
    return '\n'.join(L), t0, per, nper


def harm(t, x, f, n=6):
    """Amplitudes of harmonics 1..n by least squares over whole periods (with a linear trend for the coupler's tail)."""
    cols = [np.ones_like(t), t - t.mean()]
    for k in range(1, n + 1):
        cols += [np.sin(2 * np.pi * k * f * t), np.cos(2 * np.pi * k * f * t)]
    A = np.vstack(cols).T
    c, *_ = np.linalg.lstsq(A, x, rcond=None)
    return np.array([np.hypot(c[2 + 2 * k], c[3 + 2 * k]) for k in range(n)])


def thd():
    hdr('=== (3) Playing (gates at -16.85 V): distortion added by the off JFETs, and the negative-peak headroom ===\n'
        'Ideal sine through the wiper\'s source resistance Rw into the ladder, the 2.2u and 100K (+22 pF); harmonics 2-6\n'
        'of V(+ input) by least squares over 12 periods after 0.25 s. Main / phones nodes carry at most ~+12.5 dBu (POST at\n'
        'the DRV135 input clip, +22.4 dBu, over x3.14); the C/Room node is unity to the DRV135, up to ~+22 dBu.')
    print(f'{"case":44s} {"J":3s} {"THD+ dB":>8s} {"H2 dB":>7s} {"H3 dB":>7s} {"peak gate mA":>12s}')
    jobs = []
    for lad in ('A', 'B', 'C', 'S'):
        for f in (1000, 20000):
            jobs.append((f'main/phones node +12.5 dBu {f/1e3:g} kHz Rw 2.16K', lad, 'F', 12.5, f, 2160))
            jobs.append((f'C/Room node +20 dBu {f/1e3:g} kHz Rw 2.45K', lad, 'F', 20, f, 2450))
    for lad in ('A', 'B'):
        jobs.append(('C/Room node +10 dBu 20 kHz Rw 2.45K', lad, 'F', 10, 20000, 2450))
        jobs.append(('C/Room node +10 dBu 10 kHz Rw 2.45K', lad, 'F', 10, 10000, 2450))
    for jm in ('L', 'P1', 'P5'):
        jobs.append(('C/Room node +20 dBu 20 kHz Rw 2.45K', 'A', jm, 20, 20000, 2450))
    for lv in (19, 20, 20.5, 21, 22):
        jobs.append((f'C/Room node {lv:+g} dBu 1 kHz Rw 2.45K (headroom)', 'A', 'P5', lv, 1000, 2450))
    for lv in (21, 22):
        jobs.append((f'C/Room node {lv:+g} dBu 1 kHz Rw 2.45K (headroom)', 'A', 'L', lv, 1000, 2450))

    def one(j):
        name, lad, jm, lv, f, rw = j
        txt, t0, per, nper = thd_deck(lad, jm, lv, f, rw)
        fn, out = ng(txt, 'thd')
        d = load(fn, ('t', 'pin', 'w', 'ig')); os.unlink(fn)
        m = d['t'] >= t0 + 2 * per
        h = harm(d['t'][m], d['pin'][m], f)
        return h, float(np.max(np.abs(d['ig'][m])))
    res = pmap(one, jobs)
    for (name, lad, jm, lv, f, rw), (h, ig) in zip(jobs, res):
        lab = '+'.join(f'{v/1e3:g}K' for v in LADDERS[lad]) + ' ' + name
        th = db(np.sqrt(np.sum(h[1:] ** 2)) / h[0])
        print(f'{lab:44s} {jm:3s} {th:8.1f} {db(h[1] / h[0]):7.1f} {db(h[2] / h[0]):7.1f} {ig * 1e3:12.4f}')
    print('Hand: a J112 conducts on negative peaks below -VL + |VGS(off)| = -16.85 + 5 = -11.85 V at the worst-case part\n'
          '(+20.7 dBu), as the strip (spec section 9); the C/Room path reaches it first (unity to the DRV135, which itself\n'
          'clips at about +22.4 dBu at VIN). VDG at +15 V on the node: 31.9 V of the 35 V rating (MMBFJ113/D).')



# ---------------------------------------------------------------------------------------------------- mute control + gate drive
MODELS_CTL = """.model DZ62 D(BV=6.2 IBV=5m IS=1e-14 RS=10)
.model DZ33 D(BV=3.3 IBV=5m IS=1e-14 RS=20)
.model D1N4148 D(IS=2.52n RS=0.568 N=1.752 CJO=4p M=0.4 TT=20n BV=100)
.model Q3904 NPN(IS=6.734f XTI=3 EG=1.11 VAF=74.03 BF=416.4 NE=1.259 ISE=6.734f IKF=66.78m XTB=1.5 BR=.7371
+ NC=2 ISC=0 IKR=0 RC=1 CJC=3.638p MJC=.3085 VJC=.75 FC=.5 CJE=4.493p MJE=.2593 VJE=.75 TR=239.5n TF=301.2p ITF=.4 VTF=4 XTF=2 RB=10)
* 2N3906 (LTspice standard.bjt, Fairchild) for the MMBT3906 (same die)
.model Q3906 PNP(IS=1.41f XTI=3 EG=1.11 VAF=18.7 BF=180.7 NE=1.5 ISE=0 IKF=80m XTB=1.5 BR=4.977 NC=2 ISC=0 IKR=0 RC=2.5
+ CJC=9.728p MJC=.5776 VJC=.75 FC=.5 CJE=8.063p MJE=.3677 VJE=.75 TR=33.42n TF=179.3p ITF=.4 VTF=4 XTF=6 RB=10)
.subckt CMP inp inn out vp vn
* sim/mute.cir: sinks when inn > inp, only with > 2 V across the supply pins, up to 16 mA
B1 out vn I = 0.25*(1+tanh(1e3*(V(inn)-V(inp))))*(1+tanh(5*(V(vp)-V(vn)-2)))*16m*tanh((V(out)-V(vn))/0.8)
COUT out 0 10p
.ends
.subckt COIL top drv cur
* G6K-2F-Y DC12 coil 1315R (inductance assumed 1 H, as sim/mute.cir), 560R from +VBUS, 1N4148 flyback; cur = coil mA as V
RS top c 560
RW c m 1315
LW m drv 1
DFW drv c D1N4148
BI cur 0 V=(V(c)-V(m))/1315*1000
.ends"""

GDEF = dict(rd=10e3, cd=2.2e-6, rb2=2.2e3, rbias=100e3, rf=10e3, reng=470, cg=47e-9, rrel=47e3, relays=1, gate=1,
            ct=2.2e-6, vlload=1e3, zen=1)
GSLOW = dict(rd=1, cd=1e-12, rb2=22e3, reng=1e3, cg=330e-9, rrel=1e6, zen=0)   # first draft: no delay, 0.33 s ramp


def ctl_lines(q):
    """The master's mute control (tools/gen_master.py values) on vbp / vbn (+/-VBUS), plus the gate drive on MGATE.
    q: GDEF keys. Nets: vlp / vln (+/-VL), rok (RAIL_OK), mt (MUTE_T), go (MUTE_GO), rb (RLY_B), drv (RLY_DRV),
    mg (MGATE), qeb (Qe base), kcur (K1 coil current in mA, as a voltage)."""
    L = ['* ---- logic branch +/-VL: R7 / R8 10R, C7 / C8 47u, the logic load',
         'R7 vbp vlp 10', 'C7 vlp 0 47u', f'RLLP vlp 0 {q["vlload"]}', 'R8 vbn vln 10', 'C8 vln 0 47u', f'RLLN vln 0 {q["vlload"]}',
         '* ---- reference, rail sense (R49-R53, R238, R239, D7), window U10A / U10B, R54',
         'R49 vbp vref 4.7k', 'D7 0 vref DZ62', 'R50 vbp sp 56k', 'R51 sp 0 47k', 'R52 vref sn 22k', 'R53 sn vbn 64.9k',
         'R238 vref sref 51k', 'R239 sref 0 10k', 'XU10A sp vref rok vlp vln CMP', 'XU10B sref sn rok vlp vln CMP',
         'R54 vlp rok 10k',
         '* ---- timer R55 / C57, reset D8 + R56, clamp D9; Schmitt U11A, R57 22M, R58',
         'R55 rok mt 2.2meg', f'C57 mt 0 {q["ct"]}', 'D8 mt d8k D1N4148', 'R56 d8k rok 4.7k', 'D9 0 mt D1N4148',
         'XU11A mt vref go vlp vln CMP', 'R57 go mt 22meg', 'R58 vlp go 4.7k']
    if q['relays']:
        L += ['* ---- relay driver: R59, D10 + R60 fast release, D11, R240, Q1, six coils',
              'R59 go rb 4.7k', 'D10 rb d10k D1N4148', 'R60 d10k rok 4.7k', 'D11 0 rb D1N4148', 'R240 rb 0 4.7k',
              'Q1 drv rb 0 Q3904', 'XK1 vbp drv kcur COIL'] + [f'XK{i} vbp drv kc{i} COIL' for i in range(2, 7)]
    if q['gate']:
        L += ['* ---- gate drive (new): Qe PNP on by default (Rbias to -VL), held off only while MUTE_GO is high, after the delay',
              '* Rd / Cd (Cd returned to +VL: a collapsing +VL drags GD down; Dd discharges Cd at once when MUTE_GO falls), a',
              '* BZT52C3V3 so MUTE_GO must exceed ~+3 V; pulled on at once by RAIL_OK low (Df + Rf); Dbc clamps',
              '* the base at +0.7 V; Reng, Cg to GNDA, Rrel to -VL (the release ramp), Dcl (gate never a diode below -VL)',
              f'RD go gd {q["rd"]}', f'CD gd {q.get("cdref", "vlp")} {q["cd"]}', 'DD gd go D1N4148',
              ('DZR gdz gd DZ33' if q['zen'] else 'RZR gd gdz 1m'), f'RB2 gdz qeb {q["rb2"]}',
              f'RBIAS qeb vln {q["rbias"]}', 'DF qeb dfk D1N4148', f'RF dfk rok {q["rf"]}',
              'DBC qeb 0 D1N4148', 'QE qec qeb 0 Q3906', f'RENG qec mg {q["reng"]}', f'CG mg 0 {q["cg"]}',
              f'RREL mg vln {q["rrel"]}', 'DCL vln mg D1N4148']
    return L


def rails_pwl(kind, t0=4.0, **k):
    """+/-VBUS as PWL lists for the control / gate runs. Fall rates: the loads' 0.288 / 0.243 V/ms (+V / -V)."""
    up = k.get('up', 0.05); dn = k.get('dn', 0.0); dp = k.get('dp', 0.0)
    # a rail whose unit has not started yet sits at its reverse diode's clamp (SS54 D1 / D2, the PSU's D7: about
    # 0.45 V of the wrong polarity, spec section 8 RV9) once the other rail is up: the rail-to-rail load pulls it there
    cl = 0.45
    if dp > dn + up * 0.2:
        P = [(0, 0), (dn + up * 0.15, 0), (dn + up * 0.3, -cl), (dp, -cl), (dp + up, 17)]
    else:
        P = [(0, 0), (dp, 0), (dp + up, 17)]
    if dn > dp + up * 0.2:
        N = [(0, 0), (dp + up * 0.15, 0), (dp + up * 0.3, cl), (dn, cl), (dn + up, -17)]
    else:
        N = [(0, 0), (dn, 0), (dn + up, -17)]
    end = k.get('tend', 6.0)
    if kind == 'up':
        P.append((end, 17)); N.append((end, -17))
    elif kind in ('off+', 'off-'):            # mains off: the first rail falls at t0, the other `skew` later
        sk = k.get('skew', 0.016)
        tp_, tn_ = (t0, t0 + sk) if kind == 'off+' else (t0 + sk, t0)
        P += [(tp_, 17), (tp_ + 17 / 288, 0), (end, 0)]
        N += [(tn_, -17), (tn_ + 17 / 243, 0), (end, 0)]
    elif kind == 'crow-':
        P.append((end, 17)); N += [(t0, -17), (t0 + 1e-3, -0.9), (end, -0.9)]
    elif kind == 'crow+':
        N.append((end, -17)); P += [(t0, 17), (t0 + 1e-3, 0.9), (end, 0.9)]
    elif kind == 'lost-':                      # -V's unit stops: its rail falls by its load to the +0.45 V clamp
        P.append((end, 17)); N += [(t0, -17), (t0 + 0.068, 0.45), (end, 0.45)]
    elif kind == 'dip':
        P += [(t0, 17), (t0 + 1e-3, 12), (t0 + 0.02, 12), (t0 + 0.021, 17), (end, 17)]
        N += [(t0, -17), (t0 + 1e-3, -12), (t0 + 0.02, -12), (t0 + 0.021, -17), (end, -17)]
    elif kind == 'gap':                        # mains off for `gap` s: both fall (hold-up 87 / 103 ms), back 0.5 s after
        g = k['gap']; hp, hn = 0.087, 0.103
        def fall(v0, rate, tstart, tback):
            pts = [(tstart, v0)]
            tz = tstart + abs(v0) / rate
            if tback > tz: pts += [(tz, 0), (tback, 0)]
            else: pts += [(tback, v0 * (1 - (tback - tstart) * rate / abs(v0)))]
            return pts
        tb = t0 + g + 0.5
        if g > hp:
            P += fall(17, 288, t0 + hp, tb) + [(tb + 0.03, 17), (end, 17)]
        else:
            P.append((end, 17))
        if g > hn:
            N += [(a, -abs(b)) for a, b in fall(17, 243, t0 + hn, tb)] + [(tb + 0.03, -17), (end, -17)]
        else:
            N.append((end, -17))
    def fmt(pts):
        pts2 = []
        for t, v in sorted(pts, key=lambda x: x[0]):
            if pts2 and t <= pts2[-1][0]: t = pts2[-1][0] + 1e-7
            pts2.append((t, v))
        return ' '.join(f'{t:.7g} {v:.6g}' for t, v in pts2)
    return f'VBP vbp 0 PWL({fmt(P)})', f'VBN vbn 0 PWL({fmt(N)})'


GATE_CASES = [
    ('up: both rails in 50 ms', 'up', dict(), 4.0),
    ('up: slow 2 s ramp', 'up', dict(up=2.0), 6.0),
    ('up: -V 300 ms late', 'up', dict(dn=0.3), 4.0),
    ('up: +V 300 ms late', 'up', dict(dp=0.3), 4.0),
    ('mains-off, +V first (16 ms)', 'off+', dict(), 4.3),
    ('mains-off, -V first (16 ms)', 'off-', dict(), 4.3),
    ('-V crowbar (1 ms), +V stays', 'crow-', dict(), 4.3),
    ('+V crowbar (1 ms), -V stays', 'crow+', dict(), 4.3),
    ('-V lost (68 ms to +0.45 V)', 'lost-', dict(), 4.3),
    ('20 ms dip to +/-12 V', 'dip', dict(tend=8.0), 7.5),
    ('mains off 0.1 s, then on', 'gap', dict(gap=0.1, tend=8.0), 8.0),
    ('mains off 0.3 s, then on', 'gap', dict(gap=0.3, tend=8.0), 8.0),
    ('mains off 1 s, then on', 'gap', dict(gap=1.0, tend=9.0), 9.0)]

VPS = (1.0, 1.68, 2.06, 5.0)          # VGS(off) of the J112 range and of the F / L cards


def gate_deck(kind, kw, tstop, q=None, step=50e-6):
    q = dict(GDEF, **(q or {}))
    vbp, vbn = rails_pwl(kind, **kw)
    L = ['* om_inmute gate: mute control + gate drive', f'.include {JLIB}', MODELS_CTL, vbp, vbn] + ctl_lines(q)
    # the twelve JFET gates: drains through 2K2 + 2K2 to a grounded wiper, sources on GNDA
    for i in range(6):
        L += [f'RW{i} 0 w{i} 1k', f'RA{i} w{i} a{i} 2.2k', f'JA{i} a{i} mg 0 J112F', f'RBB{i} a{i} b{i} 2.2k', f'JB{i} b{i} mg 0 J112F']
    L += ['.options reltol=1e-4 abstol=1e-11 method=gear itl4=50',
          '.control', 'set noaskquit', 'set wr_singlescale',
          f'tran {step} {tstop} 0 {step*4} uic',
          'wrdata @OUT@ v(vbp) v(vbn) v(vlp) v(vln) v(rok) v(mt) v(go) v(mg) v(qeb) v(kcur) v(vref)', 'quit', '.endc', '.end']
    return '\n'.join(L)


GCOLS = ('t', 'vbp', 'vbn', 'vlp', 'vln', 'rok', 'mt', 'go', 'mg', 'qeb', 'kcur', 'vref')


def crossings(t, x, lvl, rising):
    s = x > lvl
    k = np.where(np.diff(s.astype(int)) == (1 if rising else -1))[0]
    return [float(t[i] + (lvl - x[i]) * (t[i + 1] - t[i]) / (x[i + 1] - x[i])) for i in k]


def gate_run(kind, kw, tstop, q=None):
    fn, out = ng(gate_deck(kind, kw, tstop, q), 'gate')
    if not os.path.exists(fn): raise RuntimeError(out[-2000:])
    d = load(fn, GCOLS); os.unlink(fn)
    if d['t'][-1] < tstop * 0.999: raise RuntimeError(f'gate {kind}: stopped at {d["t"][-1]}\n' + out[-1500:])
    return d


def gate():
    hdr('=== (4) Gate drive with the component-level mute control (sim/mute.cir models, master values) ===\n'
        f'Gate drive: MUTE_GO - Rd {GDEF["rd"]/1e3:g}K (Dd across) - GD (Cd {GDEF["cd"]*1e6:g}u to +VL) - BZT52C3V3 - Rb2 {GDEF["rb2"]/1e3:g}K - Qe base; Rbias {GDEF["rbias"]/1e3:g}K to -VL; Df + Rf {GDEF["rf"]/1e3:g}K to\n'
        f'RAIL_OK; Dbc; Qe MMBT3906 (2N3906 card); Reng {GDEF["reng"]:g}R, Cg {GDEF["cg"]*1e9:g} nF, Rrel {GDEF["rrel"]/1e3:g}K to -VL (tau {GDEF["rrel"]*GDEF["cg"]*1e3:.1f} ms), Dcl. Relays and Q1 in place\n'
        '(option 1; R-free removes them: the gate drive does not use them). Twelve J112 (Fairchild card) on MGATE.\n'
        '"JFETs off" = MGATE below -VGS(off) (pinched off: the output plays) for VGS(off) = -1 / -1.68 (F) / -2.06 (L) / -5 V;\n'
        'times from the event (power-up: from t = 0; the others from the first rail\'s threshold crossing); K1 operate at\n'
        '7.3 mA (80 % of rated), release 0.91 mA (10 %), coil current only (the G6K adds up to 3 ms each way).')
    out = []
    jobs = GATE_CASES

    def one(c):
        name, kind, kw, tstop = c
        return gate_run(kind, kw, tstop)
    res = pmap(one, jobs)
    for (name, kind, kw, tstop), d in zip(jobs, res):
        t = d['t']; mg = d['mg']
        ev = 0.0 if kind == 'up' else 4.0
        go_up = [x for x in crossings(t, d['go'], 3.0, True) if x > ev + 0.02]
        line = f'{name:30s}'
        if kind == 'up':
            g0 = go_up[0] if go_up else float('nan')
            k_on = [x for x in crossings(t, d['kcur'], 7.3, True) if x > 0.02]
            pre = (t > 0.0) & (t < g0)
            mgmin = float(np.min(mg[pre])) if pre.any() else float('nan')
            # the most negative gate before the release, and when; JFETs (VGS(off) -1 V) partly off below -0.5 V
            i = int(np.argmin(np.where(pre, mg, 0)))
            rel = [[x for x in crossings(t, -mg, vp, True) if x > g0 - 0.001] for vp in VPS]
            line += (f' MUTE_GO > 3 V at {g0:6.3f} s; K1 operate +{(k_on[0]-g0)*1e3 if k_on else float("nan"):4.1f} ms; '
                     f'MGATE before: min {mgmin:+6.3f} V (t {t[i]:.3f} s); JFETs off +' +
                     ' / '.join(f'{(r[0]-g0)*1e3:4.0f}' if r else ' -- ' for r in rel) + ' ms')
        else:
            rok_dn = [x for x in crossings(t, d['rok'], 0.0, False) if x > ev - 0.01]
            t0 = rok_dn[0] if rok_dn else float('nan')
            go_dn = [x for x in crossings(t, d['go'], 3.0, False) if x > ev - 0.01]
            ko = [x for x in crossings(t, d['kcur'], 0.91, False) if x > ev - 0.01]
            on1 = [x for x in crossings(t, mg, -0.5, True) if x > ev - 0.01]
            on5 = [x for x in crossings(t, mg, -1.0, True) if x > ev - 0.01]
            tq = on1[0] if on1 else tstop
            nxt = go_up[0] if go_up else tstop
            after = (t > tq) & (t < nxt)
            line += (f' RAIL_OK low +{(t0 - ev)*1e3:6.2f} ms, MUTE_GO < 3 V +{(go_dn[0]-ev)*1e3 if go_dn else float("nan"):6.2f}; '
                     f'MGATE > -1 V +{(on5[0]-ev)*1e3 if on5 else float("nan"):6.2f}, > -0.5 V +{(on1[0]-ev)*1e3 if on1 else float("nan"):6.2f}; '
                     f'K1 < 0.91 mA +{(ko[0]-ev)*1e3 if ko else float("nan"):6.2f} ms; MGATE then {float(np.min(mg[after])) if after.any() else float("nan"):+5.2f}..'
                     f'{float(np.max(mg[after])) if after.any() else float("nan"):+5.2f} V')
            if kind in ('dip', 'gap'):
                rel = [[x for x in crossings(t, -mg, vp, True) if x > nxt - 0.001] for vp in VPS]
                line += (f'; re-armed: MUTE_GO > 3 V {nxt - ev:6.3f} s after, JFETs off +' +
                         ' / '.join(f'{(r[0]-nxt)*1e3:4.0f}' if (r and go_up) else ' -- ' for r in rel) + ' ms')
        out.append(line)
    print('\n'.join(out))



# ---------------------------------------------------------------------------------------------------- release / engage with programme
import om_drv                                                  # noqa: E402  the behavioural op-amp (OA)
import om_shunt                                                # noqa: E402  the multitone programme


def prog_src(name, kind, lvl, f, node, rw, gain):
    """Programme source lines into `node` through rw; lvl in dBu at the stage OUTPUT (POST / CRO), so the wiper level is
    lvl - 20 log(gain). kind: 'sine' (f, phase 0) or 'pink' (om_shunt's 28-tone multitone, crest factor ~4). The
    programme starts at 30 ms, once the 20 ms rail ramp is over."""
    if kind == 'sine':
        return [f'V{name} {name}s 0 SIN(0 {vpk(lvl) / gain:.6g} {f} 0.03)', f'RW{name} {name}s {node} {rw + 0.01}']
    tones, cf, seed = om_shunt.multitone('pink', lvl)
    L, prev = [], '0'
    for i, (a, fq, ph) in enumerate(tones):
        nxt = f'{name}s' if i == len(tones) - 1 else f'{name}t{i}'
        L.append(f'V{name}{i} {nxt} {prev} SIN(0 {a / gain:.6g} {fq:.6g} 0.03 0 {ph:.4f})')
        prev = nxt
    return L + [f'RW{name} {name}s {node} {rw + 0.01}']


def click_deck(kind, lvl, f, lad='A', jm='F', node='pre', ib=60e-9, event='none', tev=0.6, tstop=1.0, step=10e-6,
               q=None, main_rw=2160.0, cr_rw=2450.0, ref=False):
    q = dict(GDEF, relays=0, ct=0.22e-6, **(q or {}))       # timer shortened to 0.28 s (2.2u: 2.80 s, section 4)
    g = 1 + 4.7 / 2.2
    # rails 0 -> +/-17 V in 20 ms at t = 0 (a uic start with the rails already up can stall ngspice), then the event
    if event == 'dip':
        vbp = f'VBP vbp 0 PWL(0 0 20m 17 {tev} 17 {tev + 1e-3} 12 {tev + 0.02} 12 {tev + 0.021} 17 10 17)'
        vbn = f'VBN vbn 0 PWL(0 0 20m -17 {tev} -17 {tev + 1e-3} -12 {tev + 0.02} -12 {tev + 0.021} -17 10 -17)'
    else:
        vbp, vbn = 'VBP vbp 0 PWL(0 0 20m 17 10 17)', 'VBN vbn 0 PWL(0 0 20m -17 10 -17)'
    L = [f'* om_inmute click: {kind} {lvl} dBu {f} Hz ladder {lad} {jm} node {node} event {event}', f'.include {JLIB}',
         MODELS_CTL, '.param vmin=0', om_drv.OA, vbp, vbn, 'RAP vbp vap 1', 'CAP vap 0 470u', 'RLAP vap 0 100', 'RAN vbn van 1',
         'CAN van 0 470u', 'RLAN van 0 100'] + ctl_lines(q)
    for tag, rw, gain, plus, cpin in (('m', main_rw, g, 'pm', 10e-12), ('c', cr_rw, 1.0, 'pc', 22e-12)):
        for ref in (('', 'r') if ref else ('',)):          # 'r': the as-built path without the ladder (optional)
            w = f'{tag}{ref}w'
            L += prog_src(f'{tag}{ref}', kind, lvl, f, w, rw, gain)
            if ref == '':
                L += ladder(f'{tag}', LADDERS[lad], w, plus, 'mg', jm, node, 2.2e-6, 100e3, cpin)
            else:
                L += [f'C{tag}rIN {w} {plus}r 2.2u', f'R{tag}rB {plus}r 0 100k', f'C{tag}rP {plus}r 0 {cpin}']
            p = plus + ref
            L.append(f'IB{tag}{ref} {p} 0 DC {ib}')                  # OPA1612 bias current into the + input
            if tag == 'm':
                L += [f'XA{tag}{ref} {p} n{tag}{ref} o{tag}{ref} vap van OA h=0.6 vos=0.1m',
                      f'RF{tag}{ref} o{tag}{ref} n{tag}{ref} 4.7k', f'CF{tag}{ref} o{tag}{ref} n{tag}{ref} 100p',
                      f'RG{tag}{ref} n{tag}{ref} 0 2.2k', f'RBO{tag}{ref} o{tag}{ref} b{tag}{ref} 47',
                      f'C34{tag}{ref} b{tag}{ref} post{ref} 100u', f'R35{tag}{ref} post{ref} 0 47k',
                      f'RDRV{tag}{ref} post{ref} 0 10k', f'RMONO{tag}{ref} post{ref} 0 10k']
            else:
                L += [f'XA{tag}{ref} {p} cro{ref} cro{ref} vap van OA h=0.6 vos=0.1m', f'RDRV{tag}{ref} cro{ref} 0 10k']
    L += ['.options reltol=1e-4 abstol=1e-11 method=gear itl4=50',
          '.control', 'set noaskquit', 'set wr_singlescale',
          f'tran {step} {tstop} 0 {step} uic',
          'wrdata @OUT@ v(post) ' + ('v(postr)' if ref else 'v(post)') + ' v(cro) ' + ('v(cror)' if ref else 'v(cro)') +
          ' v(mg)', 'quit', '.endc', '.end']
    return '\n'.join(L)


CCOLS = ('t', 'post', 'postr', 'cro', 'cror', 'mg')


def movavg(t, x, T):
    """Moving average over T (one programme period: removes the programme, keeps the thump), on a uniform grid."""
    dt = max(min(np.median(np.diff(t)), T / 50), T / 2000)
    tu = np.arange(t[0], t[-1], dt)
    xu = np.interp(tu, t, x)
    k = max(1, int(round(T / dt)))
    c = np.concatenate(([0.0], np.cumsum(xu)))
    return tu[k - 1:], (c[k:] - c[:-k]) / k


def click_run(kind, lvl, f, **kw):
    per = 0.1 if kind == 'pink' else 1.0 / f
    step = kw.pop('step', 4e-6 if kind == 'pink' else min(per / 100, 50e-6))      # pink: 16 points per 16 kHz period
    txt = click_deck(kind, lvl, f, step=step, **kw)
    fn, out = ng(txt, 'click')
    if not os.path.exists(fn): raise RuntimeError(out[-2000:])
    d = load(fn, CCOLS); os.unlink(fn)
    return d, per


def thump(t, x, xr, tt, per, on):
    """Period-average of the output around tt against an instant switch of the reference programme at tt.
    Returns (peak, duration over 20 % of the reference's peak, area) for the run and the reference."""
    m = (t > tt - 0.3) & (t < tt + 0.45)
    ta, xa = movavg(t[m], x[m], per)
    xs = np.where((t[m] >= tt) if on else (t[m] < tt), xr[m], 0.0)
    tb, xb = movavg(t[m], xs, per)
    # baselines in the muted state: 30-60 ms before the release, 100-200 ms after the engage (the output re-arms ~0.3 s
    # after the engage here); windows: the release to +0.35 s (the engage is 0.45 s later), the engage to +0.25 s
    sa = ((ta > tt - 0.06) & (ta < tt - 0.03)) if on else ((ta > tt + 0.1) & (ta < tt + 0.2))
    sb = ((tb > tt - 0.06) & (tb < tt - 0.03)) if on else ((tb > tt + 0.1) & (tb < tt + 0.2))
    base_a = float(np.mean(xa[sa])) if sa.any() else 0.0
    base_b = float(np.mean(xb[sb])) if sb.any() else 0.0
    end = 0.35 if on else 0.25
    wa = (ta > tt - 2 * per) & (ta < tt + end); wb = (tb > tt - 2 * per) & (tb < tt + end)
    ya, yb = np.abs(xa[wa] - base_a), np.abs(xb[wb] - base_b)
    ref = np.max(yb) if len(yb) else np.nan
    dta = np.median(np.diff(ta)) if len(ta) > 1 else 0
    dtb = np.median(np.diff(tb)) if len(tb) > 1 else 0
    return (float(np.max(ya)), float(np.sum(ya > 0.2 * ref) * dta), float(np.sum(ya) * dta),
            float(ref), float(np.sum(yb > 0.2 * ref) * dtb), float(np.sum(yb) * dtb))


def click():
    hdr('=== (5) Release and engage with programme present (R-free: no relays; rails steady except a 20 ms dip to +/-12 V)\n'
        'Main: wiper (2.16K source, the "0" mark) - ladder - 2.2u - U5A x3.14 (behavioural OPA1612, IB 60 nA into the + input) -\n'
        '47R - 100u - POST (47K || 10K DRV || 10K mono). C/Room: wiper (2.45K) - ladder - 2.2u - U23A follower - CRO (10K DRV).\n'
        'Gate drive and control as section 4 (v2), timer 0.22u (0.28 s; 2.2u gives 2.80 s). Levels at POST / CRO (the DRV135\n'
        'input; the connector is twice that, differential). Release (the JFETs at -1.68 V, the F card\'s VGS(off)):\n'
        '"dev pk" = peak deviation of POST / CRO from its own steady state (DC + the programme\'s tones fitted 0.15 s after\n'
        'the release up to the engage) 3 ms-0.3 s after the release, "dev LF" = its moving average (one period; 20 ms for\n'
        'pink): what is not programme; an ideal instant switch (the as-built relay switching a steady-state output) gives 0.\n'
        'Engage (the dip; the output should go to 0): "res pk" = peak |POST / CRO| 3 ms-0.25 s after the JFETs turn on,\n'
        '"res LF" = its moving average (windows after the engage). "prog pk" = the programme\'s own peak.')
    print(f'{"programme at POST/CRO":22s} {"drive":5s} {"J":3s} {"path":5s} | {"prog pk V":>9s} | {"release: dev pk mV":>18s} '
          f'{"dev LF mV":>9s} | {"engage: res pk mV":>17s} {"res LF mV":>9s}')
    jobs = []
    for kind, f in (('sine', 1000), ('sine', 50), ('pink', 0)):
        for lvl in (0, 10, 20):
            jobs.append((kind, f, lvl, 'F', 'v2'))
    for jm in ('P1', 'P5'):
        jobs.append(('sine', 50, 20, jm, 'v2'))
    for kind, f, lvl in (('sine', 1000, 0), ('sine', 50, 10), ('sine', 50, 20), ('pink', 0, 10)):
        jobs.append((kind, f, lvl, 'F', 'slow'))
    for kind, f, lvl in (('sine', 50, 20), ('pink', 0, 10)):
        jobs.append((kind, f, lvl, 'F', 'v2 B'))                  # the 1K + 1K ladder

    def one(j):
        kind, f, lvl, jm, gv = j
        return click_run(kind, lvl, f, lad=('B' if gv.endswith('B') else 'A'), jm=jm, node='pre', ib=60e-9,
                         event='dip', tev=0.75, tstop=1.25, q=(GSLOW if gv == 'slow' else None))
    res = pmap(safe(one), jobs)
    for (kind, f, lvl, jm, gv), r in zip(jobs, res):
        lab = f'{kind if kind == "pink" else f"{f} Hz"} {lvl:+d} dBu'
        if r is None:
            print(f'{lab:22s} {gv:5s} {jm:3s} no convergence'); continue
        d, per = r
        t = d['t']
        if kind == 'pink':
            freqs, per = [fq for a, fq, ph in om_shunt.multitone('pink', lvl)[0]], 0.02
        else:
            freqs = [f]
        trel = [x for x in crossings(t, -d['mg'], 1.68, True) if x > 0.2]
        teng = [x for x in crossings(t, d['mg'], -1.68, True) if x > 0.7]
        for path, x in (('main', d['post']), ('C/R', d['cro'])):
            if trel and teng:
                dpk, dlf, ppk = unmute_metrics(t, x, freqs, trel[0], per, teng[0] - 0.005, 3e-3)
            else:
                dpk = dlf = ppk = float('nan')
            if teng:
                w = (t >= teng[0] + 3e-3) & (t <= teng[0] + 0.25)
                rpk = pkw(x[w])
                mm = (t >= teng[0]) & (t <= teng[0] + 0.25 + per)
                ta, xa = movavg(t[mm], x[mm], per)
                rlf = pkw(xa[(ta - per >= teng[0]) & (ta <= teng[0] + 0.25)])
            else:
                rpk = rlf = float('nan')
            print(f'{lab:22s} {gv:5s} {jm:3s} {path:5s} | {ppk:9.2f} | {dpk*1e3:18.1f} {dlf*1e3:9.1f} | {rpk*1e3:17.1f} '
                  f'{rlf*1e3:9.1f}')
    print('slow = the first draft of the gate drive (no delay, release ramp Rrel 1M x Cg 330n = 0.33 s): a shunt JFET\n'
          'pinches off for positive node swings first and keeps shunting negative ones until the gate has moved a further\n'
          'peak amplitude A, so a slow release half-wave rectifies the programme for about tau x A / (VL - |VGS(off)|).\n'
          'v2 (24 ms delay, 2.2 ms ramp) cuts that to under a ms (main) / a few ms (C/R, +20 dBu): what is left is the\n'
          'couplers\' start-up (the programme switched on in front of the 2.2u / 100K and 100u / 4.5K high-passes: about\n'
          'A / (w tau), decaying with 0.2-0.45 s), which the as-built relay at the output does not have.')
    hdr('No programme: the + input bias current with the ladder before the coupler ("pre", proposed) and between the\n'
        'coupler and the + input ("post", the brief\'s reference node); IB = 60 nA (typ) / 250 nA (max, SBOS450C).\n'
        'POST / CRO deviation from its level just before the event, peak over 0.3 s, mV (the connector is twice that).')
    print(f'{"node":5s} {"IB nA":>6s} | {"main release":>12s} {"main engage":>11s} | {"C/R release":>11s} {"C/R engage":>10s}')
    jobs = [(node, ib) for node in ('pre', 'post') for ib in (60e-9, 250e-9)]

    def one2(j):
        node, ib = j
        return click_run('sine', -200, 1000, lad='A', jm='F', node=node, ib=ib, event='dip', tev=0.75, tstop=1.25,
                         step=20e-6)
    res = pmap(one2, jobs)
    for (node, ib), (d, per) in zip(jobs, res):
        t = d['t']
        trel = [x for x in crossings(t, -d['mg'], 1.68, True) if x > 0.2][0]
        teng = [x for x in crossings(t, d['mg'], -1.68, True) if x > 0.7][0]
        def dev(x, tt):
            b = np.mean(x[(t > tt - 0.01) & (t < tt - 0.001)])
            return pkw(x[(t > tt) & (t < tt + 0.3)] - b)
        print(f'{node:5s} {ib*1e9:6.0f} | {dev(d["post"], trel)*1e3:12.2f} {dev(d["post"], teng)*1e3:11.2f} | '
              f'{dev(d["cro"], trel)*1e3:11.2f} {dev(d["cro"], teng)*1e3:10.2f}')
    print('"post": the + input sits at Ron x IB while muted and at 100K x IB playing, so the engage steps U5A\'s output by\n'
          'IB x 100K x 3.14 at once (into POST through the 100u, 0.45 s; the C/Room follower into CRO directly) and the release\n'
          'ramps it back through 2.2u x 100K. "pre": the + input\'s DC never changes; the JFETs carry only the wiper\'s ~0 V.')



# ---------------------------------------------------------------------------------------------------- DRV135-level deck
import tipatch                                                  # noqa: E402

UPSTREAM = """* ---- upstream bias-current steps (the critic's reduced chain, scratchpad critic/op/upstream.cir, made supply-
* dependent): every strip's post-amp output steps by -18.3 mV (OPA1612 IB 60 nA x 100K x 3.14, TI model) as the bus rails
* come up, through 100u / 1.2K, the pan buffer (centre, 0.733), 100u / 47K, N strips coherent on the 4K7 bus; the master's
* 75R, 33u / 47K, U2A (its own -2.8 mV), 100u / (47K || 10K fader); the fader at the "0" mark (0.316) with its 2.16K
* source. s_bus / s_va: 0..1 as the bus / the master's VA rails pass +/-3 V (op-amps alive)
BSB sbus 0 V=0.25*(1+tanh((V(vbp)-3)/0.4))*(1+tanh((-V(vbn)-3)/0.4))
BSV sva 0 V=0.25*(1+tanh((V(vap)-3)/0.4))*(1+tanh((-V(van)-3)/0.4))
BSO uso 0 V=-18.3m*{upk}*V(sbus)
CU15 uso upost 100u
RUPOST upost 0 1.2k
EUPB upb 0 upost 0 0.733
CU16 upb upanl 100u
RUPANL upanl 0 47k
EUMIX umix 0 upanl 0 {upn}
RU75 umix umixo 75
CU33 umixo uu2ain 33u
RU47 uu2ain 0 47k
BUU2A uu2ao 0 V=V(uu2ain)-2.8m*{upk}*V(sva)
CU100 uu2ao uprel 100u
RUPRE uprel 0 8.2k
EUFAD ufw 0 uprel 0 0.316
"""


def drv_deck(model, cmap, rails, tstop, step, mute=True, upn=24, upk=1.0, tones=(), ib=60e-9, lad='A', jm='F',
             node='pre', q=None, p=None, vecs=None, tstart=0.0, opts='', tprog=None):
    q_in = q
    if tprog is None:                     # the programme starts once a ramped start has brought the rails up
        tprog = 0.03 if rails is RAMP20 else 0.0
    """One main output (main L) of the master from the bus rails to the jack, with the mute control at component level.
    model 'beh' (om_shunt.DRVB, vmin 0) / 'tip' (TI DRV134.LIB, clamps patched); cmap 'none' (R-free) / 'shunt'
    (option 1: COM on the line, NC to GNDA, NO unused) ; rails = (vbp line, vbn line); mute: the ladder + gate drive;
    tones [(V peak at POST, f, phase)] added at the wiper (behind the upstream chain); p: om_shunt.DEF overrides."""
    # relays (K1-K6 coils, Q1, R59, R60, D10, D11, R240) only with the shunt contacts: R-free ('none') removes them, so
    # MUTE_GO idles at ~+14 V (no Q1 base load) as in the R-free netlist; a caller may still force relays=1 in q
    q = dict(GDEF, **{'relays': 0 if cmap == 'none' else 1}); q.update(q_in or {})
    q['gate'] = 1 if mute else 0
    P = dict(om_shunt.DEF); P.update(p or {})
    g = 1 + 4.7 / 2.2
    if model == 'beh':
        drv = om_shunt.DRVB.replace('{esd}', om_shunt._esd(True))
    else:
        drv = om_shunt.DRVT.format(M=tipatch.models_dir())
    vbp, vbn = rails
    L = [f'* om_inmute drv: {model} {cmap} mute {mute} upstream N={upn} x{upk}', f'.include {JLIB}', MODELS_CTL,
         f'.param vmin={P["vmin"]} hdrv={P["hdrv"]} hdrvn={P["hdrvn"]} ilim={P["ilim"]} rcp={P["rcp"]} rcn={P["rcn"]} '
         f'cp={P["cp"]} cn={P["cn"]} rl={P["rl"]} ccab={P["ccab"]} rsp={P["rsp"]} rsn={P["rsn"]} rlink={P["rlink"]} '
         f'rgr={P["rgr"]} tcon={P["tcon"]} top=3m tcl=8.2m',
         '.model DESD D(IS=1e-14 N=1 RS=1)', '.model DBAV199 D(IS=2e-13 N=1.3 RS=0.8 CJO=2p M=0.4 TT=3u)',
         om_shunt.OAX, drv, vbp, vbn,
         '* ---- master audio branch 1R + 470u (+/-VA), 100R per rail (the rest of the branch); VPA = +VA branch current',
         'VPA vbp vbp2 0', 'RAP vbp2 vap 1', 'CAP vap 0 470u', 'RLAP vap 0 100', 'RAN vbn van 1', 'CAN van 0 470u',
         'RLAN van 0 100'] + ctl_lines(q)
    L.append(UPSTREAM.format(upk=upk, upn=upn))
    # programme in series with the fader's source (levels given at POST)
    prev = 'ufw'
    for i, (a, f, ph) in enumerate(tones):
        L.append(f'VT{i} uft{i} {prev} SIN(0 {a / g:.6g} {f:.6g} {tprog:g} 0 {ph:.4f})'); prev = f'uft{i}'
    L.append(f'RUFW {prev} w 2.16k')
    if mute:
        L += ladder('m', LADDERS[lad], 'w', 'pin', 'mg', jm, node, 2.2e-6, 100e3, 10e-12)
    else:
        L += ['CMIN w pin 2.2u', 'RMB pin 0 100k', 'CMP pin 0 10p']
        if not q['gate']: L.append('VMGX mg 0 0')                 # no gate drive: MGATE only for the output file
    L += [f'BIB pin 0 I={ib}*V(sva)',
          'XPA pin fn fo vap van OAX h=0.6 hn=0.6 vos=0.1m ilim=50m', 'RF1 fo fn 4.7k', 'CF1 fo fn 100p', 'RF2 fn 0 2.2k',
          'RBO fo fo2 47', 'CPOST fo2 post 100u', 'RPOST post 0 47k', 'RMONO post 0 10k',
          '* ---- DRV135 with probes, 22R + 10u per leg, Sense nodes op / on',
          'XD dvin dvop dvon dsp dsn dvp dvn DRVX', 'VPIN post dvin 0', 'VPOP dvop vop 0', 'VPON dvon von 0',
          'VPSP op dsp 0', 'VPSN on dsn 0', 'VPVP vap dvp 0', 'VPVN van dvn 0',
          'RXP vop vopr 22', 'CVP vopr op {cp}', 'RXN von vonr 22', 'CVN vonr on {cn}']
    if cmap == 'shunt':
        L += ['RWP op xp 1m', 'RWN on xn 1m', om_shunt._ct('NCP', 'xp', 'gr', 'ncc', 'rcp'),
              om_shunt._ct('NCN', 'xn', 'gr', 'ncc', 'rcn'), 'RGR gr 0 {rgr}',
              '* contacts from K1\'s coil current: NC opens 3 ms after it passes 4 mA rising (G6K operate), closes 8.2 ms after',
              '* it falls through 4 mA (release, ~9.5 ms after the drive as round 1)',
              'BEN en 0 V=0.5*(1+tanh((V(kcur)-4)/0.3))', 'REN1 en ta1 50', 'T1 ta1 0 tb1 0 Z0=50 TD={top}', 'RT1 tb1 0 50',
              'REN2 en ta2 50', 'T2 ta2 0 tb2 0 Z0=50 TD={tcl}', 'RT2 tb2 0 50',
              'BNC ncc 0 V=(1-2*V(tb1))*(1-2*V(tb2))',
              'BNCD nccd 0 V=u(V(ncc)-0.5)', 'RNCF nccd nccf 1k', 'CNCF nccf 0 {tcon*1e-3}', 'BNCX nccx 0 V=max(0,min(1,V(nccf)))']
    else:
        L += ['RWP op xp 1m', 'RWN on xn 1m', 'VNCP xp ncpm 0', 'RNCP ncpm 0 1e12', 'VNCN xn ncnm 0', 'RNCN ncnm 0 1e12',
              'BNCX nccx 0 V=0', 'BEN en 0 V=0']
    L += ['* ---- BAV199 at the link (CS4b), link, cable + receiver per leg, shorts at the jack',
          'DBP1 xp vap DBAV199', 'DBP2 van xp DBAV199', 'DBN1 xn vap DBAV199', 'DBN2 van xn DBAV199',
          'RLKP xp jp {rlink}', 'RLKN xn jn {rlink}', 'CCP jp 0 {ccab}', 'RRP jp 0 {rl}', 'CCN jn 0 {ccab}', 'RRN jn 0 {rl}',
          'RSP jp 0 {rsp}', 'RSN jn 0 {rsn}',
          'BPD pdie 0 V=V(dvp)*I(VPVP)+V(dvn)*I(VPVN)+V(dvin)*I(VPIN)+V(dsp)*I(VPSP)+V(dsn)*I(VPSN)-V(dvop)*I(VPOP)-V(dvon)*I(VPON)',
          f'.options reltol=1e-4 abstol=1e-10 method=gear itl4=60 {opts}',
          '.control', 'set noaskquit', 'set wr_singlescale',
          f'tran {step} {tstop} {tstart} {step} uic',
          'wrdata @OUT@ ' + ' '.join(VEC[c] for c in (vecs or DCOLS[1:])),
          'quit', '.endc', '.end']
    return '\n'.join(L)


DCOLS = ('t', 'vbp', 'vbn', 'vap', 'van', 'post', 'jp', 'jn', 'op', 'on', 'vop', 'von', 'mg', 'rok', 'go', 'kcur', 'ncc',
         'pdie', 'ipo', 'ino', 'w', 'pin', 'fo')
VEC = {c: (f'i(VPO{c[1].upper()})' if c in ('ipo', 'ino') else 'v(nccx)' if c == 'ncc' else f'v({c})') for c in DCOLS[1:]}
VEC.update(incp='i(VNCP)', incn='i(VNCN)', xp='v(xp)', xn='v(xn)')     # option 1's NC contact currents, the line nodes
# solver retries: .options, the contact's smoothing time (100 us instead of 10 us, as om_shunt.py's RETRIES: the contact
# element's step stalls the solver when an NC opens onto a charged coupler) and a smaller maximum step (the behavioural
# post-amp's hard clamp with the DRV135 at its current limit stalls at 10 us; 2 us with reltol 1e-3 passes)
RETRY = (('', None, 1), ('gmin=1e-9 reltol=1e-3 itl4=200', None, 5), ('method=trap reltol=1e-3 itl4=200', 1e-4, 5),
         ('gmin=1e-10', None, 1), ('method=trap', None, 1), ('', 1e-4, 1), ('reltol=3e-4 itl4=500', 1e-4, 10))
RETRIED = []
FAILED = []


def drv_run(*a, tag='drv', **kw):
    tstop = a[3]
    cols = ('t',) + tuple(kw.get('vecs') or DCOLS[1:])
    msg = ''
    for opt, tcon, div in RETRY:
        kw2 = dict(kw)
        if tcon:
            kw2['p'] = dict(kw.get('p') or {}, tcon=tcon)
        a2 = list(a)
        a2[4] = a[4] / div
        fn, out = ng(drv_deck(*a2, opts=opt, **kw2), tag)
        if os.path.exists(fn):
            try:
                d = load(fn, cols)
            except RuntimeError:
                d = None
            if d is not None and d['t'][-1] >= tstop * 0.999:
                os.unlink(fn)
                if opt or tcon or div > 1:
                    RETRIED.append(f'{tag}: {opt}' + (f' tcon={tcon:g}' if tcon else '') + (f' step/{div}' if div > 1 else ''))
                return d
            os.unlink(fn)
            msg = (f'stopped at {d["t"][-1]}: ' if d is not None else 'unreadable: ') + out[-600:]
        else:
            msg = out[-1500:]
    raise RuntimeError(f'{tag}: {msg}')


def safe(fn):
    """pmap helper: a run that no retry gets through returns None (reported as such) instead of stopping the section."""
    def w(j):
        try:
            return fn(j)
        except RuntimeError as e:
            FAILED.append(f'{j!r:.160s}: {str(e)[-300:]}')
            return None
    return w


RAMP20 = ('VBP vbp 0 PWL(0 0 20m 17)', 'VBN vbn 0 PWL(0 0 20m -17)')   # a uic start with the rails already at
# +/-17 V stalls ngspice in some runs (J112 / post-amp nodes at ~1.5-2 ms); a 20 ms ramp is also what a real start does


def rails_lines(kind, **kw):
    return rails_pwl(kind, **kw)


def pkw(x):
    return float(np.max(np.abs(x))) if len(x) else float('nan')



def models():
    return ['beh', 'tip'] if os.path.exists(os.path.join(tipatch.VENDOR, 'DRV134.LIB')) else ['beh']


UPC = [('both rails together', dict()), ('-V 10 ms late', dict(dn=0.010)), ('-V 30 ms late', dict(dn=0.030)),
       ('-V 100 ms late', dict(dn=0.100)), ('-V 300 ms late', dict(dn=0.300)), ('+V 100 ms late', dict(dp=0.100)),
       ('+V 300 ms late', dict(dp=0.300))]
DNC = [('mains-off, +V first (16 ms)', 'off+', dict()), ('mains-off, -V first (16 ms)', 'off-', dict()),
       ('-V unit stops (68 ms to +0.45 V)', 'lost-', dict()), ('-V crowbar (1 ms), +V stays', 'crow-', dict()),
       ('+V crowbar (1 ms), -V stays', 'crow+', dict())]


def conn(d, a, b):
    m = (d['t'] >= a) & (d['t'] <= b)
    dif = d['jp'][m] - d['jn'][m]; cm = (d['jp'][m] + d['jn'][m]) / 2
    return pkw(dif), pkw(cm)


def mvs(x):
    return f'{x * 1e3:8.1f}' if x < 0.9995 else f'{x * 1e3:8.0f}'


def drv():
    hdr('=== (6a) R-free part (i) alone: the input mute with the PSU as built and NO relays ("none" map), main L ===\n'
        'Peak at the connector (10K + 100 pF per leg), mV, diff / CM. Upstream: the critic\'s bias-current chain with 24 strips\n'
        'coherent (about 0.5 V at main L with the fader at "0") plus U5A\'s own IB (60 nA x 100K); rails 0.18 s ramps at\n'
        '+/-VBUS (the absent rail at its diode clamp); the master\'s VA branch 1R + 470u; control and gate drive at component\n'
        'level (section 4). "muted" = 0 to the release (JFETs off, ~2.8 s); "release" = the 0.4 s after it; power-down /\n'
        'faults from 0.01 s before the event for 0.4 s. without = the as-built path with no ladder (= "neither").')
    out = []
    for model in models():
        out.append(f'\n[{model}' + (' = TI DRV134 macro, clamps patched (tipatch.py)' if model == 'tip' else
                                     ' = om_shunt.py behavioural DRV135, vmin 0') + ']')
        out.append(f'{"case":34s} {"input mute":10s} {"muted diff":>10s} {"CM":>8s} | {"release diff":>12s} {"CM":>8s}')
        upc = [c for c in UPC if c[0] != '-V 30 ms late' and c[0] != '+V 300 ms late']
        dnc = DNC
        if model == 'tip':                  # the patched TI macro on the cases that matter most
            upc = [c for c in UPC if c[0] in ('both rails together', '-V 100 ms late')]
            dnc = [c for c in DNC if c[0] in ('mains-off, +V first (16 ms)', '-V crowbar (1 ms), +V stays')]
        jobs = [(n, 'up', kw, mu) for n, kw in upc for mu in (True, False)] + \
               [(n, k, kw, mu) for n, k, kw in dnc for mu in (True, False)]

        def one(j):
            name, kind, kw, mu = j
            if kind == 'up':
                rl = rails_pwl('up', up=0.18, tend=4.0, **kw)
                return drv_run(model, 'none', rl, 3.35 + max(kw.get('dn', 0), kw.get('dp', 0)), 50e-6, mute=mu, tag='drvup',
                               vecs=('vbp', 'vbn', 'jp', 'jn', 'mg'))
            rl = rails_pwl(kind, up=0.18, t0=3.2, tend=4.0, **kw)
            return drv_run(model, 'none', rl, 3.6, 50e-6, mute=mu, tag='drvdn', tstart=3.0,
                           vecs=('vbp', 'vbn', 'jp', 'jn', 'mg'))
        res = pmap(safe(one), jobs)
        for (name, kind, kw, mu), d in zip(jobs, res):
            if d is None:
                out.append(f'{name:34s} {"yes" if mu else "without":10s} no convergence (every retry)'); continue
            t = d['t']
            if kind == 'up':
                tr = [x for x in crossings(t, -d['mg'], 1.68, True) if x > 1.0]
                tr = tr[0] if tr else (2.8 + max(kw.get('dn', 0), kw.get('dp', 0)))
                a = conn(d, 0, tr); b = conn(d, tr, tr + 0.4)
                out.append(f'{name:34s} {"yes" if mu else "without":10s} {mvs(a[0])} {mvs(a[1])} | {mvs(b[0]):>12s} {mvs(b[1])}')
            else:
                a = conn(d, 3.19, 3.6)
                out.append(f'{name:34s} {"yes" if mu else "without":10s} {mvs(a[0])} {mvs(a[1])} |')
    print('\n'.join(out))
    print('The input mute removes what comes through VIN (the upstream steps, U5A\'s own power-up drift is not muted: it\n'
          'sits behind the ladder, see the text); the DRV135\'s own skew steps (its amplifiers against a dead rail with the\n'
          'outputs not held) are untouched by any input mute: that is what 2c or option 1 must cover.')


def opt1():
    hdr('=== (6b) Input mute + option 1 (shunt contacts K1: COM on the line, NC to GNDA), main L, both rails up from t = 0 ===')
    for model in models():
        print(f'\n[{model}]  (i) muted, programme at the wiper (levels at POST = VIN), contacts closed, rails +/-17 V: the\n'
              'DRV135\'s dissipation (power into its pins), the VO-pin current, each 10u\'s AC voltage; "input mute: no" =\n'
              'option 1 alone (round 1: om_shunt.py). Window 0.45-0.55 s (well inside the 2.8 s).')
        print(f'{"programme at POST":20s} {"input mute":10s} {"P die W":>8s} {"I pin pk mA":>11s} {"coupler pk V":>12s} '
              f'{"VIN rms mV":>10s} {"diff rms at jack mV":>19s}')
        sigs = [('1 kHz 0 dBu', [(vpk(0), 1000, 0)], 10e-6), ('1 kHz +10 dBu', [(vpk(10), 1000, 0)], 10e-6),
                ('1 kHz +20 dBu', [(vpk(20), 1000, 0)], 10e-6), ('50 Hz +20 dBu', [(vpk(20), 50, 0)], 50e-6),
                ('pink 0 dBu', om_shunt.multitone('pink', 0)[0], 3e-6), ('pink +10 dBu', om_shunt.multitone('pink', 10)[0], 3e-6)]
        jobs = [(s, mu, 'A') for s in sigs for mu in (True, False)] + [(s, True, 'B') for s in sigs if s[0] in
                                                                         ('1 kHz +20 dBu', 'pink +10 dBu')]

        def one(j):
            (nm, tones, st), mu, lad = j
            rl = RAMP20                                  # rails 0 -> +/-17 V in 20 ms at t = 0 (uic start)
            return drv_run(model, 'shunt', rl, 0.56, st, mute=mu, tones=tones, upn=0, tag='o1p', tstart=0.4, lad=lad,
                           vecs=('pdie', 'ipo', 'ino', 'vop', 'op', 'post', 'jp', 'jn'))
        res = pmap(safe(one), jobs)
        for ((nm, tones, st), mu, lad), d in zip(jobs, res):
            if d is None:
                print(f'{nm:20s} {"yes" if mu else "no":10s} no convergence (every retry): see om_shunt.out (round 1)'); continue
            m = (d['t'] >= 0.45) & (d['t'] <= 0.55)
            w = {k: v[m] for k, v in d.items()}
            P = float(np.trapezoid(w['pdie'], w['t']) / (w['t'][-1] - w['t'][0]))
            ipk = max(pkw(w['ipo']), pkw(w['ino']))
            cpk = pkw(w['vop'] - w['op'] - np.mean(w['vop'] - w['op']))
            vin = float(np.sqrt(np.mean((w['post'] - np.mean(w['post'])) ** 2)))
            dj = float(np.sqrt(np.mean((w['jp'] - w['jn']) ** 2)))
            lab = ('yes, ' + '+'.join(f'{v / 1e3:g}K' for v in LADDERS[lad])) if mu else 'no'
            print(f'{nm:20s} {lab:10s} {P:8.3f} {ipk*1e3:11.2f} {cpk:12.3f} {vin*1e3:10.3f} {dj*1e3:19.4f}')



def ssfit(t, x, freqs, a, b):
    """Least-squares steady state over [a, b]: DC + a sine / cosine pair per programme frequency; returns the fit
    evaluated on all of t."""
    m = (t >= a) & (t <= b)
    def cols(tt):
        c = [np.ones_like(tt)]
        for f in freqs:
            c += [np.sin(2 * np.pi * f * tt), np.cos(2 * np.pi * f * tt)]
        return np.vstack(c).T
    coef, *_ = np.linalg.lstsq(cols(t[m]), x[m], rcond=None)
    return cols(t) @ coef


def unmute_metrics(t, x, freqs, t0, per, tend, skip, split=False):
    """Deviation of x from its own steady state (fitted 0.15 s after t0 to the end) after the un-mute instant t0:
    pk = peak |e| over [t0 + skip, t0 + 0.3 s]; lf = peak of the moving average of e (window per, windows that start
    after t0) over the same span; prog = the steady state's peak (the programme itself). split: lf is returned as
    (onset, tail): windows starting in [t0, t0 + skip) (the release's own half-wave onset) and from t0 + skip on (the
    couplers' start-up tail)."""
    xs = ssfit(t, x, freqs, t0 + 0.15, tend)
    e = x - xs
    w = (t >= t0 + skip) & (t <= t0 + 0.3)
    pk = pkw(e[w])
    mm = (t >= t0) & (t <= t0 + 0.3 + per)
    ta, ea = movavg(t[mm], e[mm], per)                  # ta = window END times; start = ta - per
    ts = ta - per
    lf = pkw(ea[(ts >= t0) & (ta <= t0 + 0.3)])
    prog = pkw(xs[(t >= t0 + 0.15) & (t <= tend)])
    if split:
        on = pkw(ea[(ts >= t0) & (ts < t0 + skip)])
        tail = pkw(ea[(ts >= t0 + skip) & (ta <= t0 + 0.3)])
        return pk, on, tail, prog
    return pk, lf, prog


def opt1_unmute():
    hdr('=== (6b) (ii) Input mute + option 1: the un-mute with programme present (timer 0.22u = 0.28 s; contacts from K1\'s coil\n'
        'current, NC opens 3 ms after it passes 4 mA; the gate drive releases ~24 ms after MUTE_GO). Connector diff (TS: the\n'
        'hot leg to ground), V or mV as headed:\n'
        '  "contact step" = peak diff / CM change from the NC opening to the start of the gate release (MGATE at -0.3 V):\n'
        '      with the input mute VIN is still muted here, so this is the step option 1 adds;\n'
        '  "dev pk" = peak deviation from the output\'s own steady state (DC + the programme\'s tones, least-squares fitted\n'
        '      0.15 s after the un-mute to the end) over 3 ms to 0.3 s after the un-mute (the JFETs at -1.68 V with the\n'
        '      input mute, the NC opening without): what is not programme; an ideal instant switch gives 0;\n'
        '  "LF onset" / "LF tail" = the same deviation\'s moving average (one period; 20 ms for pink) over windows that start\n'
        '      in the first 3 ms (the release\'s own half-wave onset: the JFETs pass positive half-cycles first) / later\n'
        '      (the couplers\' start-up tail, about A / (w tau), tau ~0.1 s in the DRV135\'s coupler loop); without the\n'
        '      input mute both are the couplers\' charge step;\n'
        '  "prog pk" = the programme\'s own peak at the connector, the yardstick.\n'
        'input mute "no" = option 1 alone (round 1: 0.47-6.8 V from the couplers\' charge, om_shunt.py unmute()); there the\n'
        '"contact step" column holds the programme as well (it plays from the NC opening): read "dev pk". TS = the cold leg\n'
        'grounded at the jack (a TS / unbalanced receiver); at +20 dBu (and pink +10 dBu) the hot leg alone reaches the\n'
        'DRV135\'s swing limit and clips, so "dev pk" there is the clipping\'s harmonics: read the LF columns.')
    for model in models():
        print(f'\n[{model}' + (' = TI DRV134 macro, clamps patched (tipatch.py)' if model == 'tip' else
                                ' = om_shunt.py behavioural DRV135, vmin 0') + ']')
        print(f'{"programme at POST":20s} {"rx":3s} {"input mute":14s} {"NC open s":>9s} {"JFETs off s":>11s} '
              f'{"contact step mV":>15s} {"CM mV":>7s} {"dev pk mV":>9s} {"LF onset mV":>11s} {"LF tail mV":>10s} '
              f'{"prog pk V":>9s}')
        pk0, pk10 = om_shunt.multitone('pink', 0)[0], om_shunt.multitone('pink', 10)[0]
        pk20 = om_shunt.multitone('pink', 20)[0]
        sigs = [('1 kHz 0 dBu', [(vpk(0), 1000, 0)], 10e-6, 1e-3), ('1 kHz +10 dBu', [(vpk(10), 1000, 0)], 10e-6, 1e-3),
                ('1 kHz +20 dBu', [(vpk(20), 1000, 0)], 10e-6, 1e-3),
                ('50 Hz +10 dBu 0deg', [(vpk(10), 50, 0)], 50e-6, 0.02), ('50 Hz +10 dBu 90deg', [(vpk(10), 50, 90)], 50e-6, 0.02),
                ('50 Hz +20 dBu', [(vpk(20), 50, 0)], 50e-6, 0.02), ('pink 0 dBu', pk0, 3e-6, 0.02),
                ('pink +10 dBu', pk10, 3e-6, 0.02)]
        ts = [('50 Hz 0 dBu', [(vpk(0), 50, 0)], 50e-6, 0.02), ('50 Hz +10 dBu 0deg', [(vpk(10), 50, 0)], 50e-6, 0.02),
              ('50 Hz +20 dBu', [(vpk(20), 50, 0)], 50e-6, 0.02), ('pink 0 dBu', pk0, 3e-6, 0.02),
              ('pink +10 dBu', pk10, 3e-6, 0.02), ('pink +20 dBu (clips)', pk20, 3e-6, 0.02)]
        jobs = [(s, 'bal', True, 'A') for s in sigs] + [(s, 'bal', False, 'A') for s in sigs] + \
               [(s, 'TS', True, 'A') for s in ts] + [(ts[1], 'TS', False, 'A'), (ts[3], 'TS', False, 'A')] + \
               [(s, 'bal', True, 'B') for s in sigs if s[0] in ('1 kHz +10 dBu', '50 Hz +10 dBu 90deg', '50 Hz +20 dBu',
                                                                  'pink 0 dBu')] + \
               [(s, 'TS', True, 'B') for s in ts if s[0] in ('50 Hz +20 dBu',)]
        if model == 'tip':        # the TI macro on the balanced cases and the worst TS case
            jobs = [j for j in jobs if j[1] == 'bal' or j[0][0] in ('50 Hz +20 dBu', '50 Hz +10 dBu 0deg')]

        def one(j):
            (nm, tones, st, per), rx, mu, lad = j
            rl = RAMP20                                  # rails 0 -> +/-17 V in 20 ms at t = 0 (uic start)
            p = dict(rsn=0.02) if rx == 'TS' else None
            return drv_run(model, 'shunt', rl, 0.85 if len(tones) > 1 else 0.65, st, mute=mu, tones=tones, upn=0,
                           q=dict(ct=0.22e-6), p=p, tag='o1u', tstart=0.15, lad=lad, vecs=('ncc', 'mg', 'jp', 'jn'))
        res = pmap(safe(one), jobs)
        for ((nm, tones, st, per), rx, mu, lad), d in zip(jobs, res):
            lab = ('yes, ' + '+'.join(f'{v / 1e3:g}K' for v in LADDERS[lad])) if mu else 'no'
            if d is None:
                print(f'{nm:20s} {rx:3s} {lab:14s} no convergence (every retry)'); continue
            t = d['t']
            tc = [x for x in crossings(t, d['ncc'], 0.5, False) if x > 0.2]
            tc = tc[0] if tc else float('nan')
            tr = [x for x in crossings(t, -d['mg'], 0.3, True) if x > 0.2]
            tr = tr[0] if (tr and mu) else tc + 0.3
            tj = [x for x in crossings(t, -d['mg'], 1.68, True) if x > 0.2]
            tj = tj[0] if (tj and mu) else tc
            dif = d['jp'] - d['jn'] if rx == 'bal' else d['jp']
            cm = (d['jp'] + d['jn']) / 2
            pre = (t > tc - 3e-3) & (t < tc - 1e-4)
            m = (t > tc + 1e-4) & (t < min(tr, tc + 0.3))
            sd = pkw(dif[m] - np.mean(dif[pre])) if m.any() else float('nan')
            sc = pkw(cm[m] - np.mean(cm[pre])) if m.any() else float('nan')
            t0 = tj if mu else tc
            freqs = [f for a, f, ph in tones]
            dpk, don, dtl, ppk = unmute_metrics(t, dif, freqs, t0, per, t[-1], 3e-3, split=True)
            print(f'{nm:20s} {rx:3s} {lab:14s} {tc:9.4f} {(tj if mu else float("nan")):11.4f} {sd*1e3:15.2f} {sc*1e3:7.2f} '
                  f'{dpk*1e3:9.1f} {don*1e3:11.1f} {dtl*1e3:10.1f} {ppk:9.2f}')


def opt1_gap():
    hdr('=== (6b) (iii) Repeated releases: mains off for 0.1 / 0.3 / 1 s at 3.2 s, then on (LRS hold-up 87 / 103 ms by 1/P,\n'
        'both units back 0.5 s after the mains, 30 ms rise), real timer (2.2u), programme 50 Hz +10 dBu at POST running\n'
        'throughout (6.9 V peak diff at the connector); option 1 with and without the input mute. From 3.2 s to the end:\n'
        'the connector\'s diff / CM peaks and the DRV135\'s dissipation (0.1 s moving average, its peak); at the re-release\n'
        '(the JFETs at -1.68 V with the input mute, the NC opening without): "dev pk / LF" as section (6b) (ii) (deviation\n'
        'from the output\'s own steady state 3 ms-0.3 s after it; LF = its 20 ms moving average).')
    for model in ('beh',):
        print(f'\n[{model} = om_shunt.py behavioural DRV135, vmin 0]')
        print(f'{"gap":6s} {"input mute":10s} {"diff pk V":>9s} {"CM pk V":>8s} {"P die max W":>11s} {"re-release s":>12s} '
              f'{"dev pk mV":>9s} {"dev LF mV":>9s}')
        jobs = [(g, mu) for g in (0.1, 0.3, 1.0) for mu in (True, False)]

        def one(j):
            g, mu = j
            rl = rails_pwl('gap', up=0.18, t0=3.2, gap=g, tend=9.5)
            tstop = 3.2 + g + 0.53 + 2.85 + 0.6
            return drv_run(model, 'shunt', rl, tstop, 100e-6, mute=mu, tones=[(vpk(10), 50, 0)], upn=0, tag='o1g',
                           tstart=3.0, vecs=('jp', 'jn', 'pdie', 'mg', 'ncc')), tstop
        res = pmap(safe(one), jobs)
        for (g, mu), r in zip(jobs, res):
            if r is None:
                print(f'{g:5.1f}s {"yes" if mu else "no":10s} no convergence (every retry)'); continue
            d, tstop = r
            t = d['t']
            m = t > 3.2
            dif = d['jp'] - d['jn']; cm = (d['jp'] + d['jn']) / 2
            tp, pp = movavg(t, d['pdie'], 0.1)
            tr = [x for x in crossings(t, -d['mg'], 1.68, True) if x > 3.3] if mu else \
                 [x for x in crossings(t, d['ncc'], 0.5, False) if x > 3.3]
            tr = tr[0] if tr else float('nan')
            dpk, dlf = float('nan'), float('nan')
            if np.isfinite(tr) and t[-1] > tr + 0.3:
                dpk, dlf, _ = unmute_metrics(t, dif, [50], tr, 0.02, t[-1], 3e-3)
            print(f'{g:5.1f}s {"yes" if mu else "no":10s} {pkw(dif[m]):9.2f} {pkw(cm[m]):8.2f} {np.max(pp[tp > 3.2]):11.3f} '
                  f'{tr:12.3f} {dpk*1e3:9.1f} {dlf*1e3:9.1f}')


def opt1_make():
    hdr('=== (6b) (iv) Input mute + option 1: the NC contacts MAKING at a power-down with programme present (round 1, option 1\n'
        'alone: the NC made onto a live output, up to 14.2 V before the make and 87.7 mA through it, ti). Timer 0.22u, so\n'
        'the outputs play from ~0.3 s; the event at 0.6 s: mains-off (+V first, the -V unit 16 ms later) or a 20 ms dip to\n'
        '+/-12 V. "line before make" = peak |V| on either leg in the 2 ms before the NC closes; "I make" = peak NC current\n'
        'in the 20 ms after; "I rms 20 ms" = rms NC current over the first 20 ms (either leg, the larger).')
    for model in ('beh',):
        print(f'\n[{model} = om_shunt.py behavioural DRV135, vmin 0]')
        print(f'{"event":28s} {"programme at POST":18s} {"input mute":12s} {"JFETs on s":>10s} {"NC closes s":>11s} '
              f'{"line before make V":>18s} {"I make mA":>9s} {"I rms 20 ms mA":>14s}')
        sigs = [('1 kHz +10 dBu', [(vpk(10), 1000, 0)], 10e-6), ('50 Hz +10 dBu', [(vpk(10), 50, 0)], 50e-6),
                ('1 kHz +20 dBu', [(vpk(20), 1000, 0)], 10e-6)]
        evs = [('mains-off, +V first (16 ms)', 'off+'), ('20 ms dip to +/-12 V', 'dip')]
        jobs = [(e, s, mu) for e in evs for s in sigs for mu in (True, False)]

        def one(j):
            (en, ek), (nm, tones, st), mu = j
            rl = rails_pwl(ek, t0=0.6, up=0.02, tend=1.0)
            return drv_run(model, 'shunt', rl, 0.7, st, mute=mu, tones=tones, upn=0, q=dict(ct=0.22e-6), tag='o1m',
                           tstart=0.5, tprog=0.03, vecs=('ncc', 'mg', 'xp', 'xn', 'incp', 'incn'))
        res = pmap(safe(one), jobs)
        for ((en, ek), (nm, tones, st), mu), d in zip(jobs, res):
            if d is None:
                print(f'{en:28s} {nm:18s} {"yes" if mu else "no":12s} no convergence (every retry)'); continue
            t = d['t']
            tm = [x for x in crossings(t, d['ncc'], 0.5, True) if x > 0.6]
            tm = tm[0] if tm else float('nan')
            tg = [x for x in crossings(t, d['mg'], -1.68, True) if x > 0.59]
            tg = tg[0] if tg else float('nan')
            b = (t > tm - 2e-3) & (t < tm)
            vb = max(pkw(d['xp'][b]), pkw(d['xn'][b])) if b.any() else float('nan')
            a = (t >= tm) & (t < tm + 0.02)
            ipk = max(pkw(d['incp'][a]), pkw(d['incn'][a])) if a.any() else float('nan')
            irms = max(float(np.sqrt(np.mean(d['incp'][a] ** 2))), float(np.sqrt(np.mean(d['incn'][a] ** 2)))) \
                if a.any() else float('nan')
            lab = 'yes, 2.2K+2.2K' if mu else 'no'
            print(f'{en:28s} {nm:18s} {lab:12s} {tg:10.4f} {tm:11.4f} {vb:18.3f} {ipk*1e3:9.2f} {irms*1e3:14.2f}')


# ---------------------------------------------------------------------------------------------------- failure modes
FAILDECK = """* om_inmute fail: two outputs on one MGATE, fault on output 1. Playing: MGATE pulled to -VL by Rrel (Qe off);
* muted: Qe on, MGATE held at GNDA through Reng 470R (Rrel 47K to -VL still there)
.include {jlib}
VVL vln 0 DC -16.85
RREL mg vln 47k
CG mg 0 47n
RENG mg qe {reng}
VQE qe 0 DC 0
VS1 s1 0 DC 0 AC {a1}
VS2 s2 0 DC 0 AC {a2}
RW1 s1 w1 2160
RW2 s2 w2 2160
R11 w1 m11 2200
J11 {d11} {g11} {s11} {jm}
R12 m11 m12 2200
J12 {d12} {g12} {s12} {jm}
C1IN m12 p1 2.2u
R1B p1 0 100k
R21 w2 m21 2200
J21 m21 mg 0 {jm}
R22 m21 m22 2200
J22 m22 mg 0 {jm}
C2IN m22 p2 2.2u
R2B p2 0 100k
{extra}
.options gmin=1e-15
.control
set noaskquit
op
print v(mg) v(m11) v(m12)
ac dec 10 10 20k
let a1 = vm(p1)
let a2 = vm(p2)
meas ac out1 find a1 at=1000
meas ac out2 find a2 at=1000
quit
.endc
.end
"""


def fail():
    hdr('=== (7) Failure modes of the input mute (P5 card: VGS(off) -5 V, Ron 50 ohm; wiper source 2.16K; 2K2 + 2K2) ===\n'
        'Two outputs on one MGATE, the fault on output 1. AC gain at 1 kHz from each wiper to its + input, dB re the\n'
        'healthy ladder\'s own playing gain (the as-built path less the ladder\'s 0.37 dB): "playing" with Qe off (MGATE\n'
        'pulled to -VL by Rrel 47K), "muted" with Qe on (MGATE held at GNDA through Reng 470R); MGATE\'s DC operating point\n'
        'in each state. ngspice .op / .ac, Fairchild-based P5 corner.')
    cases = [('none (both outputs normal)', dict()),
             ('J1 (out 1) drain-source short', dict(extra='RSHORT m11 0 0.5')),
             ('J2 (out 1) drain-source short', dict(extra='RSHORT m12 0 0.5')),
             ('J1 (out 1) gate-source short', dict(extra='RSHORT mg 0 0.5')),
             ('J1 (out 1) gate-drain short', dict(extra='RSHORT mg m11 0.5')),
             ('J2 (out 1) gate-drain short', dict(extra='RSHORT mg m12 0.5')),
             ('J1 (out 1) open (all pins)', dict(d11='nd11', g11='ng11', s11='ns11',
                                                extra='RNC1 nd11 0 1e12\nRNC2 ng11 0 1e12\nRNC3 ns11 0 1e12')),
             ('J2 (out 1) open (all pins)', dict(d12='nd12', g12='ng12', s12='ns12',
                                                extra='RNC1 nd12 0 1e12\nRNC2 ng12 0 1e12\nRNC3 ns12 0 1e12')),
             ('J1 (out 1) gate pin open', dict(g11='ng11', extra='RNC2 ng11 0 1e12')),
             ('Ra (out 1, R11) open', dict(extra='RX11 w1 m11 1e12'))]
    print(f'{"fault":32s} | {"playing: MGATE V":>16s} {"out 1 dB":>9s} {"out 2 dB":>9s} | {"muted: MGATE V":>14s} '
          f'{"out 1 dB":>9s} {"out 2 dB":>9s}')
    ref = 20 * np.log10(100e3 / np.hypot(100e3 + 2160 + 4400, 1 / (2 * np.pi * 1000 * 2.2e-6)))
    for name, c in cases:
        res = {}
        for state, vl in (('play', -16.85), ('mute', None)):
            kw = dict(jlib=JLIB, jm='J112P5', d11='m11', g11='mg', s11='0', d12='m12', g12='mg', s12='0', extra='',
                      reng=470 if vl is None else 1e12)
            kw.update(c)
            if 'R11' in name:                       # Ra open: replace R11 by an open, keep the rest
                pass
            r = {}
            for a1, a2 in ((1, 0), (0, 1)):
                txt = FAILDECK.format(a1=a1, a2=a2, **kw)
                if 'R11' in name: txt = txt.replace('R11 w1 m11 2200', 'R11 w1 m11 1e12').replace('RX11 w1 m11 1e12', '')
                fn, out = ng(txt, 'fail')
                for l in out.splitlines():
                    ls = l.strip()
                    if ls.startswith('v(mg)'): r['mg'] = float(ls.split('=')[1])
                    if ls.startswith('out1') and a1: r['o1'] = float(ls.split('=')[1].split()[0])
                    if ls.startswith('out2') and a2: r['o2'] = float(ls.split('=')[1].split()[0])
            res[state] = r
        p, m = res['play'], res['mute']
        print(f'{name:32s} | {p.get("mg", np.nan):16.3f} {db(p.get("o1", 0)) - ref:9.1f} {db(p.get("o2", 0)) - ref:9.1f} | '
              f'{m.get("mg", np.nan):14.3f} {db(m.get("o1", 0)) - ref:9.1f} {db(m.get("o2", 0)) - ref:9.1f}')
    print("""Reading it: "out 1 / 2 dB" playing should be ~0; muted, it is the depth. A drain-source short mutes its own output
for good (silent: found at once); a gate-source or gate-drain short drags MGATE and with it ALL twelve JFETs (every
output muted or half-muted: found at once); one JFET open leaves one section (-38 / -42 dB instead of -71 dB:
latent, only a power event shows it; an upstream 0.5 V at main L then leaves ~6 mV at POST); a JFET whose gate pin
is open floats on (its output plays at -38 dB: found at once).
Gate drive (the shared part), by part (from the circuit; sections 4 and 6 for the numbers):
  Qe C-E short, Cg short, Rrel open (MGATE floats at ~0 V), Dz open, Rd open, Rb2 open, -VL missing:
      gates stay at 0 V: every output muted for good, silent at the first power-up (found at once); with option 1
      the DRV135s see VIN = 0 behind the shunted lines: idle, 0.18 W (section 6b), not the round-1 stress.
  Qe open (C, E or base), Reng open, Rbias open while MUTE_GO is high:
      gates stay at -VL: no input mute at any power event: R-free falls back to "without" in (6a); option 1 falls back to
      round 1 (DRV135 stress with programme while the contacts short the lines, the 0.5-6.8 V un-mute transient). It is
      silent in use and only shows at the next power event: a bench / production check (scope MGATE at power-up and
      at mains-off) is needed, as for the relays' NC contacts today.
  Dz short: the release threshold drops to ~0.7 V of MUTE_GO: the +V-absent power-up and the +V crowbar release the
      gates for 2-50 ms (section 4 found both with the threshold at 0.06 V). Latent.
  Df open: the engage waits for MUTE_GO (+1-2 ms, section 4) or +VL's sag (Cd to +VL). Dd open: Cd discharges through
      Rd (22 ms) when MUTE_GO falls; Df covers every RAIL_OK event. Dcl open: in a -V crowbar the gate can sit up to
      -VL's old level on Cg (47 nF, Rrel 47K: 2.2 ms) instead of tracking it. Cd open: no delay: the gates release
      ~0.1 ms after MUTE_GO, ~3 ms before the option-1 contacts open (a small un-mute step; R-free: no effect).
  With option 1, a failure in the RELAY path after MUTE_GO (Q1 open, R59 open, a coil open) is the one that brings the
  round-1 stress back: the contacts stay closed while the gates release on MUTE_GO, so that output's DRV135 drives
  programme into its shorted lines (0.84-2.6 W, ti, round 1) and the output is silent. Found at once (no sound), but
  the driver heats until the console is switched off.
  A ladder resistor open: that output silent. A JFET drain-source short: that output muted for good (silent).""")



# ---------------------------------------------------------------------------------------------------- option 1 alone: couplers, heat
def cap():
    hdr('=== (8) Option 1 WITHOUT the input mute: the 10u NP couplers and the DRV135s\' heat while muted with programme ===\n'
        'Coupler: Panasonic ECE-A1EN100U = SU (bi-polar) Type A, 10 uF 25 V, 5 x 11 mm, ripple 45 mA rms at 120 Hz / +85 C,\n'
        'D.F. 0.15 max at 120 Hz (ESR <= 0.15 / (2 pi 120 Hz 10 uF) = 19.9 ohm), 2000 h at 85 C (1000 h each polarity)\n'
        '(Panasonic SU datasheet pp. EE63 / EE69, two distributor copies read). The SU sheet gives NO frequency multipliers;\n'
        'the "f mult" column below is an ASSUMPTION (typical Panasonic small radial general-purpose values: 0.7 at 50 Hz, 1.3\n'
        'at 1 kHz), the "I / 45 mA" column uses the 120 Hz rating alone. Its general notes say a bi-polar type is "not for\n'
        'AC circuits". Coupler currents = the VO-pin currents of om_shunt.out (round 1, ti).')
    rows = [('1 kHz 0 dBu', 22.6, 1.3), ('1 kHz +10 dBu', 66.1, 1.3), ('1 kHz +20 dBu', 82.3, 1.3),
            ('50 Hz +10 dBu', 16.2, 0.7), ('50 Hz +20 dBu', 40.9, 0.7)]
    print(f'{"muted, VIN":16s} {"I rms mA":>8s} {"I / 45 mA":>9s} {"f mult":>6s} {"I / (45 mA x f)":>15s} {"heating (I/Ir)^2":>16s}')
    for n, i, k in rows:
        print(f'{n:16s} {i:8.1f} {i / 45:9.2f} {k:6.2f} {i / (45 * k):15.2f} {(i / (45 * k)) ** 2:16.2f}')
    print('Peak AC across each 10u: +/-14.6 V (ti) / +/-14.3 V (beh) at 30-50 Hz +20 dBu (round-1 checker), inside the 25 V\n'
          'rating either way (bi-polar). For the 2.8 s of a power-up the over-ripple is irrelevant (a 5 x 11 mm can takes\n'
          'minutes to heat); held muted (a failed drive) above ~+8 dBu at 1 kHz it runs over its ripple rating: shorter life,\n'
          'no immediate failure (ESTIMATE). With the input mute VIN ~ 0 and the couplers carry ~0 (section 6b (i)).')
    hdr('DRV135 junction, held muted with programme (a failed drive, steady state), 40 C ambient. ESTIMATES:\n'
        'P(Tj) = P_idle + (P_25C - P_idle) x I_SC(Tj) / I_SC(25 C) where the pin current is at the limit. I_SC(T) from SBOS094B\n'
        'fig. 16 as read from the plot (2026-11-13): +I_SC 90 / -I_SC 82 mA at 25 C, 55 / 48 mA at 125 C, both about\n'
        '-0.35 mA/C, linear, extrapolated past 125 C (mean of the two used, floor 30 mA). theta_JA 150 C/W (SBOS094B table,\n'
        'SO-8; its section 11.3 recommends the DIP or SOL-16 for extreme loads) or ~100 C/W (4-layer board, typical JEDEC\n'
        '2s2p SO-8: estimate); five drivers (U7 U8 U9 U24 U25) at the same P heat the board by ~2.4 C/W each (master 78.6 x\n'
        '331.5 mm, h ~8 W/m2K, both faces: estimate). P_25C from round 1 (ti, om_shunt.out).')
    cases = [('pink 0 dBu', 0.673, False), ('pink +4 dBu', 0.947, True), ('pink +10 dBu', 1.541, True),
             ('1 kHz 0 dBu', 0.840, False), ('1 kHz +10 dBu', 2.012, True), ('1 kHz +20 dBu', 2.567, True),
             ('50 Hz +20 dBu', 1.110, False)]
    pid = 0.176
    i25 = 86.0
    print(f'{"case":14s} {"P25 W":>6s} | {"theta 150, one":>15s} {"+ I_SC(T)":>10s} | {"theta 100, five":>16s} {"+ I_SC(T)":>10s}')
    for n, p25, lim in cases:
        out = []
        for th, nb in ((150, 1), (100, 5)):
            for relief in (False, True):
                T = 40.0
                for _ in range(200):
                    i = max(30.0, i25 - 0.35 * (T - 25))
                    P = pid + (p25 - pid) * ((i / i25) if (relief and lim) else 1.0)
                    Tn = 40 + th * P + (2.4 * nb * P if nb > 1 else 0)
                    T = 0.5 * T + 0.5 * Tn
                out.append(f'{T:5.0f} C ({P:4.2f} W)')
        print(f'{n:14s} {p25:6.3f} | {out[0]:>15s} {out[1]:>10s} | {out[2]:>16s} {out[3]:>10s}')
    print('Tj above 150 C (abs max, no thermal shutdown in SBOS094B) for pink above ~+1 dBu or a 1 kHz sine above ~-1 dBu on\n'
          'one isolated driver; the I_SC(T) fall helps only where the current is at its limit and the board heat adds\n'
          '10-30 C with all five muted. With the input mute the muted driver idles (0.18 W): Tj ~ 67 C (theta 150).')


# ---------------------------------------------------------------------------------------------------- loop stability
STAB_UNITS = ('U5A', 'U5B', 'U23A', 'U23B', 'U26A', 'U26B')
_deck_lock = threading.Lock()
STAB_NETS = (('C29', 'MW_L', 'L5'), ('C35', 'MW_R', 'R5'), ('C124', 'CRW_L', 'L23'), ('C128', 'CRW_R', 'R23'),
             ('C138', 'PHW_L', 'L26'), ('C147', 'PHW_R', 'R26'))


MASTERDIR = os.path.abspath(os.path.join(HERE, '..', 'master'))


def _configs():
    """sim/review/master/configs.py reads master_len.json from the cwd: import it from there (read-only)."""
    sys.path.insert(0, MASTERDIR)
    old = os.getcwd(); os.chdir(MASTERDIR)
    try:
        import configs
    finally:
        os.chdir(old)
    return configs


def stab_cfg(pos, with_ladder, loads=None, lad='B'):
    configs = _configs()
    cfg = dict(pos=configs.pots(pos))
    if loads: cfg['loads'] = loads
    if with_ladder:
        ra, rb = LADDERS[lad]
        pm, ex = {}, [('.include', JLIB, '', ''), ('VMGATE', 'MGATE', '0', 'DC -16.75 AC 0')]
        for cref, wnet, tg in STAB_NETS:
            m1, m2 = f'LAD_{tg}_M1', f'LAD_{tg}_M2'
            pm[(cref, '1')] = m2
            ex += [(f'RLA_{tg}', wnet, m1, f'{ra}'), (f'JLA_{tg}', m1, 'MGATE', '0 J112F'),
                   (f'RLB_{tg}', m1, m2, f'{rb}'), (f'JLB_{tg}', m2, 'MGATE', '0 J112F')]
        cfg['pinmove'] = pm; cfg['extra'] = ex
    return cfg


def stab_ctl(tag):
    import masterdeck
    L = ['.control', 'set noaskquit', 'set wr_singlescale', 'set wr_vecnames']
    for s in STAB_UNITS:
        o = masterdeck.outnet(s); f = os.path.join(RAW, f'om_inmute_stab_{tag}_{s}')
        L += [f'alter @VTI_{s}[acmag] = 1', 'ac dec 30 10000 1e9', f'wrdata {f}_v.txt v({s}_ox) v({o})',
              f'alter @VTI_{s}[acmag] = 0', 'destroy all', f'alter @ITI_{s}[acmag] = 1', 'ac dec 30 10000 1e9',
              f'wrdata {f}_i.txt i(VTI_{s})', f'alter @ITI_{s}[acmag] = 0', 'destroy all']
    return '\n'.join(L + ['quit', '.endc'])


def stab():
    configs = _configs()
    import masterdeck, tian                                    # noqa: E401  pure functions; files go to raw/ here
    hdr('=== (9) Loop stability of the six op-amps that get a ladder (TI OPA161x + LME49600 macro in the whole master deck,\n'
        'sim/review/master/masterdeck.py, Tian probe as mstab.py), as built against the 1K + 1K ladder (JFETs off,\n'
        'Fairchild card, gates at -16.75 V), pots at 0.75 with the placed-trace loads (configs.PLACED).\n'
        'The ladder sits on the + input side, outside each loop: the margins should not move.')
    runs = [(0.75, lad, 'placed') for lad in (False, True)]     # (pots at 1.0 without the trace loads: ~25 min a deck)
    # masterdeck.deck() works on module globals (pins): decks are built under a lock, one at a time
    decks = {}
    for p, lad, ld in runs:
        tag = f'p{int(p * 100):03d}_{"lad" if lad else "asb"}_{ld or "x"}_{os.getpid()}'
        decks[(p, lad, ld)] = (tag, masterdeck.deck(stab_cfg(p, lad, configs.PLACED if ld else None), stab_ctl(tag)))

    def one(r):
        # the operating point of the whole master deck needs its options per configuration (mstab.py retries the same
        # list); 'itl1=500' first: the as-built deck at 0.75 / placed did not converge with masterdeck's default
        tag, _ = decks[r]
        res = {}
        for o in ('.options itl1=500', '.options itl1=500 noopiter', '.options itl1=1000 gminsteps=100 srcsteps=100',
                  '.options itl1=500 noopiter gmin=1e-11'):
            p, lad, ld = r
            cfg = stab_cfg(p, lad, configs.PLACED if ld else None); cfg['opts'] = o
            with _deck_lock:
                txt = masterdeck.deck(cfg, stab_ctl(tag))
            fn, out = ng(txt, 'stab')
            for s in STAB_UNITS:
                fv = os.path.join(RAW, f'om_inmute_stab_{tag}_{s}_v.txt'); fi = os.path.join(RAW, f'om_inmute_stab_{tag}_{s}_i.txt')
                if os.path.exists(fv) and os.path.exists(fi):
                    f, T = tian.loopgain(fv, fi); res[s] = tian.margins(f, T, 1e6)
                    os.unlink(fv); os.unlink(fi)
            if all(res.get(s) for s in STAB_UNITS):
                break
        return res
    res = pmap(one, runs)
    print(f'{"pots":5s} {"loads":7s} {"input":9s} ' + ' '.join(f'{s:>14s}' for s in STAB_UNITS) + '   (phase margin deg / crossover MHz)')
    for (p, lad, ld), r in zip(runs, res):
        cells = []
        for s in STAB_UNITS:
            m = r.get(s)
            if not m or m.get('pm') is None: cells.append(f'{"--":>14s}'); continue
            cells.append(f'{m["pm"]:7.1f} / {m["fc"]:5.1f}' if 'fc' in m else f'{m["pm"]:14.1f}')
        print(f'{p:5.2f} {ld or "-":7s} {"ladder" if lad else "as built":9s} ' + ' '.join(cells))



# ---------------------------------------------------------------------------------------------------- parts, netlist
def parts():
    hdr("""=== (10) Parts and the netlist change (master; created last in tools/gen_master.py, placed by moves_only) ===
Per output (x6: main L / R, C/Room L / R, phones L / R), between each pot wiper and its 2.2u film coupler ("pre"):
  Ra, Rb   1K 0805 1 % thin film (as the master's audio resistors); 2K2 for R-free alone (more depth, more noise)
                                        MW_L - Ra - LADn_M1 - Rb - LADn_M2 - C29.1
  J1, J2   MMBFJ112 (onsemi, SOT-23; the strip's part)            D = LADn_M1 / LADn_M2, G = MGATE, S = GNDA
  the coupler's wiper-side pin moves to LADn_M2: C29.1 (MW_L), C35.1 (MW_R), C124.1 (CRW_L), C128.1 (CRW_R), C138.1
  (PHW_L), C147.1 (PHW_R); the pot wiper keeps its net name (MW_L = RV1.2 + Ra.1 only). Mono needs nothing (it
  follows POST_L / POST_R). The + inputs, R31 / R36 / R125 / R126 / R129 / R133 and C32 / C127 / C141 are unchanged.
  Level: the ladder in series with the wiper against the 100K costs -0.17 dB (1K + 1K) / -0.37 dB (2K2 + 2K2) on
  every path (section 1); main and phones can take it back in their x3.14 gain (R34 / R39 / R132 / R135 2K2 -> 2K15,
  +0.14 dB: net -0.03 dB); the C/Room follower keeps it.
Shared gate drive (x1), beside U11 / Q1:
  Qe       MMBT3906 (SOT-23)            E = GNDD, B = QE_B, C = QE_C
  Reng     470R 0805                    QE_C - MGATE
  Cg       47 nF X7R 50 V 0805          MGATE - GNDD   (with Rrel: the 2.2 ms release ramp)
  Rrel     47K 0805                     MGATE - -VL
  Dcl      1N4148 (or BAS16)            A = -VL, K = MGATE
  Rbias    100K 0805                    QE_B - -VL     (Qe on, outputs muted, whenever -VL exists and nothing else drives)
  Dbc      1N4148 (or BAS16)            A = QE_B, K = GNDD  (Qe's base-emitter reverse voltage <= 0.7 V; VEBO is 5 V)
  Df, Rf   1N4148 + 10K                 A = QE_B, K - Rf - RAIL_OK   (engage within 0.3 ms of a window trip)
  Rd       10K 0805                     MUTE_GO - MUTE_GD
  Dd       1N4148 (or BAS16)            A = MUTE_GD, K = MUTE_GO     (Cd emptied at once when MUTE_GO falls)
  Cd       2.2 uF film 63 V (as C57) or X7R 25 V 1206 (bias derating halves it: the delay then ~12 ms, still after K1)
                                        MUTE_GD - +VL  (returned to +VL: a collapsing +V drags the release node down)
  Dz       BZT52C3V3 (SOD-123, D7's family)   K = MUTE_GD, A = MUTE_GZ  (MUTE_GO must exceed ~+3 V to release)
  Rb2      2K2 0805                     MUTE_GZ - QE_B
Totals: 12 MMBFJ112, 12 + 7 resistors, 4 small diodes, 1 zener, 1 PNP, 2 capacitors = 38 parts, 89 pins; about
0.5 mA from -VL muted, 0.2 mA playing, and 0.3-0.8 mA from MUTE_GO (R58) playing.
JFET sources and the ladder on GNDA; the drive's emitter, Cg and Dbc on GNDD (the 36 mA, 22 us engage pulse stays off
GNDA; the gate-bias difference between the grounds is microvolts).
Option 1 + input mute: the relays stay, rewired as shunts (om_shunt.py's netlist change), the gate drive taps MUTE_GO
and RAIL_OK beside them; nothing in the relay drive changes (MUTE_GO high stays ~+8 V with Q1's base load).
R-free (relays removed): K1-K6, their flyback 1N4148 D4-D6 / D20-D22, the six 560R coil resistors, Q1, R59, R60, D10,
D11 and R240 go; U10, U11A, R49-R58, R238, R239, C57 and D7-D9 stay (RAIL_OK, the timer and MUTE_GO drive the
gates). MUTE_GO then idles at ~+13 V instead of +8 V (no Q1 base load): more release margin, same timing.
Option (not simulated, hand): a 470K series resistor per JFET gate (12 x 0805) confines a gate-source or gate-drain
short to its own output (MGATE then sits at -16.85 x 470K / 517K = -15.3 V for the others) and adds ~10 us (470K x
~20 pF) to the engage.""")


SECTIONS = dict(ac=ac, noise=noise, thd=thd, gate=gate, click=click, drv=drv, opt1=opt1, unmute=opt1_unmute, gap=opt1_gap, make=opt1_make, fail=fail, cap=cap, stab=stab, parts=parts)

if __name__ == '__main__':
    for s in sys.argv[1:] or list(SECTIONS):
        SECTIONS[s]()
    if RETRIED:
        print('\nRuns that needed a retry with another solver option: ' + '; '.join(RETRIED))
    if FAILED:
        print('\nRuns that no retry got through: ' + '\n  '.join(FAILED))
