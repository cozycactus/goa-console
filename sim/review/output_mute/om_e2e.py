"""Output mute without relays in the signal path (docs/proposals/output_mute_proposal.md), the end-to-end run of
section 17: the signed-off design (option 4-c2 on K1-K5, phones option D, QG, R55 4M7) with the details om_design.py
settled, at jack level, all outputs on ONE control.

Run:  cd sim/review/output_mute && python3 om_e2e.py [SECTION ...] > om_e2e.out
      SECTION = lines (power events, silent), prog (dips with programme), unmute (release with programme, open coil),
      power (cold power-up through the real 7 s timer), phones; none = all. OM_E2E_JOBS processes (default 2).
      Every run is checked as om_ctrl.run() does (no abort / failed operating point, time vector complete).

THE DECK (lines / prog / unmute / power), nothing imported is edited:
  bus       om_ctrl's cached full PSU + cable + console events; plus, made here:
            pass_p / pass_n  the LM1084's pass element shorts: sim/psu.cir's rail (SMPS 8 A limit, LC, SCR crowbar,
                             cable, console R-C) on the faulted side, the other rail steady (proposal 16, finding 5);
            *_ret            the same event with a common 0 V return of 17 mohm (half of the 2 m cable's 34 mohm
                             round trip): both rails shift by i_ret x R against the console's ground, and the
                             receiver's ground (earthed at the PSU end) shifts with them (finding 6). i_ret = the
                             console's capacitor currents (strips 0.42R + 6.45 mF, groups 2.5R + 1.08 mF, master
                             1R + 1.59 mF per rail).
  control   om_design.ctrl_text(FINAL): the as-built control at component level + QG, BC817-40, R55 4M7, the latch
  drive     om_design.c2_text(): K1-K5 as shunts (om_design.g6k_mon, contact bounce 1 ms unless stated), Q2's
            break-before-make, the A strings on +VBUS; OM_E2E_DRIVE = plain (default: R_s 390R, no coil monitor: the
            drive that was drawn) or mon (R_s 280R with om_design's coil monitor and bus qualifier) - here with om_ctrl.photomos() elements
            in place of every string LED: main L and C/R L at the 'max' (slow) corner, main R and C/R R at 'min' (fast),
            mono 'typ', so each run holds both extremes; the phones string as LEDs (the phones run below switches it)
  outputs   five DRV135s on +/-VA, from the post-amps on (om_opt1im's OAX chains, no J112 ladder): main L / R (x3.14, 47R, 100u,
            POST), mono (POST_L + POST_R through the two inverters), C/R L / R (follower, DC-coupled); 22R + 10u / 10.2u
            Sense loop; AQW212S per leg; G6K NC to GNDA; BAV199 to +/-VA on the line side; 100 pF + 10K per leg at the
            receiver, returned to the receiver's ground
  models    beh0 (om_shunt.DRVB, vmin 0: the pessimistic block model) and tip (TI's macro patched by tipatch.py)
  phones    om_design.faults_text(): the om_phones3 fault deck with the same final control, latch and clamp, on the same
            buses (the line monitor left out: it touches neither RLY_DRV nor the phones string, and it stops that
            deck's operating point)

LTspice's cards (BC817-40, BAV199, BAT54) are read from $LTSPICE_LIB as in om_design.py. The run of 2026-12-31 (cloud,
ngspice 44.2) had no LTspice library: estimated cards stood in (BC817-40 scaled to hFE 250 minimum at 100 mA as om_design
does for 'bc817m'; the BAT54 / BAV199 only clamp the latch and the +/-VP rails).

FIGURES (mV at the receiver, against the mean of the 4 ms before the event): diff, CM, leg = the largest of either leg;
A open / NC = ms after the event; overlap = ms with a leg's switch and that output's NC both conducting; pin = DRV135
output current peak (mA).
"""
import os, re, sys, math, time, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.chdir(HERE)
import om_opt1im as im                                      # noqa: E402  (tipatch sets TI_MODELS)
import om_ctrl as oc                                        # noqa: E402
import om_design as D                                       # noqa: E402

D.JOBS = int(os.environ.get('OM_E2E_JOBS', '2'))
OUT = {'ml': (1, 'main', 0), 'mr': (2, 'main', 2), 'mo': (3, 'mono', 0), 'cl': (4, 'cr', 0), 'cr': (5, 'cr', 2)}
CORNER = {'ml': 'max', 'mr': 'min', 'mo': 'typ', 'cl': 'max', 'cr': 'min'}
NAME = {'ml': 'main L', 'mr': 'main R', 'mo': 'mono', 'cl': 'C/R L', 'cr': 'C/R R'}
R_RET = 17e-3


# =============================================================================================== the added bus events
def _psu_short():
    """sim/psu.cir's rail with the pass element shorted at 0.5 s: (t re the fault, V at the console)"""
    txt = open(os.path.join(oc.REPO, 'sim', 'psu.cir')).read()
    head = txt[:txt.index('.control')]
    head = head.replace('.param tf=10', '.param tf=0.5')
    out = os.path.join(oc.RAW, f'om_e2e_psu_{os.getpid()}.txt')
    cir = out.replace('.txt', '.cir')
    open(cir, 'w').write(head + f'.control\nset noaskquit\nset wr_singlescale\nset numdgt=9\ntran 2u 0.56 0.49 2u\n'
                         f'wrdata {out} v(con) v(out)\nquit\n.endc\n.end\n')
    r = subprocess.run(['ngspice', '-b', cir], capture_output=True, text=True, timeout=300)
    assert not any(b in (r.stdout + r.stderr).lower() for b in oc.BAD), r.stdout[-500:]
    d = np.loadtxt(out, ndmin=2)
    os.unlink(out); os.unlink(cir)
    assert d[-1, 0] >= 0.56 * (1 - 1e-6)
    return d[:, 0] - 0.5, d[:, 1], float(d[:, 2].max())


def _save(name, z, bp, bn, t, rg=None, t_ev=None):
    keep = oc._decimate(t, [bp, bn] + ([rg] if rg is not None else []), 1e-3)
    q = {k: z[k] for k in z}
    q.update(t=t[keep], cbp=bp[keep], cbn=bn[keep])
    if t_ev is not None:
        q['t_ev'] = t_ev
    if rg is not None:
        q['rg'] = rg[keep]
    np.savez_compressed(oc._cache_path(name), **q)


def _iret(t, v):
    """the capacitor current the console returns on one rail (A)"""
    i = np.zeros_like(v)
    for r, c in ((0.42, 6.45e-3), (2.5, 1.08e-3), (1.0, 1.59e-3)):
        vc = np.empty_like(v); vc[0] = v[0]
        for k in range(1, len(v)):
            a = math.exp(-(t[k] - t[k - 1]) / (r * c))
            vc[k] = v[k] + (vc[k - 1] - v[k]) * a
        i += (v - vc) / r
    return i


def make_buses():
    note = []
    base = oc.bus_event('crow_p')
    vp, vn = float(base['cbp'][0]), float(base['cbn'][0])
    if not (os.path.exists(oc._cache_path('pass_p')) and os.path.exists(oc._cache_path('pass_n'))):
        t, v, vo = _psu_short()
        v = v * 1.0
        off = float(v[t < 0].mean())
        note.append(f'psu.cir pass-element short: PSU output peak {vo:.2f} V, console peak {v.max():.2f} V')
        k = (t >= -oc.PRE) & (t <= 0.06)
        t, v = t[k] + oc.PRE, v[k]
        # the psu.cir console sits at 'off'; the console's own play level at the master is vp / vn
        s = np.where(v > 2, v + (vp - off), v)
        _save('pass_p', base, s, np.full_like(s, vn), t, t_ev=oc.PRE)
        s = np.where(v > 2, v + (-vn - off), v)
        _save('pass_n', base, np.full_like(s, vp), -s, t, t_ev=oc.PRE)
    for ev in ('crow_p', 'crow_n', 'pass_p', 'pass_n'):
        z = oc.bus_event(ev)
        t0, t1 = float(z['t'][0]), float(z['t'][-1])
        t = np.union1d(np.arange(t0, t1, 5e-6), z['t'])
        bp, bn = np.interp(t, z['t'], z['cbp']), np.interp(t, z['t'], z['cbn'])
        i = _iret(t, bp) + _iret(t, bn)
        sh = i * R_RET                        # the console ground against the PSU's 0 V: -i R (i into the console)
        note.append(f'{ev}_ret: return current {i.min():+.1f} / {i.max():+.1f} A, ground shift {sh.min():+.2f} / {sh.max():+.2f} V')
        _save(ev + '_ret', z, bp - sh, bn - sh, t, rg=-sh)
    return note


def bus_text(ev, hold=None):
    z = oc.bus_event(ev)
    t = oc.bus_pwl(ev)
    if 'rg' in z:
        tt = z['t'] - z['t'][0]
        t += 'VRG rg 0 PWL(' + ' '.join(f'{a:.9g} {b:.6g}' for a, b in zip(tt, z['rg'])) + ')\n'
    else:
        t += 'VRG rg 0 0\n'
    return t, float(z['t_ev']) - float(z['t'][0]), float(z['t'][-1] - z['t'][0])


# ============================================================================================================ the deck
def output(tag, vin, model):
    """DRV135 from vin to the receiver: Sense nodes <tag>op / on, line nodes <tag>xp / xn (the switches between them are
    in the strings), K<n>'s NC to GNDA (0.05 ohm + 10 mohm, the state through 10 us), BAV199 on the line"""
    t, n = tag, OUT[tag][0]
    return (f'X{t}D {vin} {t}vod {t}vou {t}op {t}on vap van DRVX\nV{t}POP {t}vod {t}vop 0\nV{t}PON {t}vou {t}von 0\n'
            f'R{t}XP {t}vop {t}vopr 22\nC{t}VP {t}vopr {t}op 10u\nR{t}XN {t}von {t}vonr 22\nC{t}VN {t}vonr {t}on 10.2u\n'
            f'D{t}B1 {t}xp vap DBAV199L\nD{t}B2 van {t}xp DBAV199L\nD{t}B3 {t}xn vap DBAV199L\nD{t}B4 van {t}xn DBAV199L\n'
            f'C{t}CP {t}xp rg 100p\nR{t}RP {t}xp rg 10k\nC{t}CN {t}xn rg 100p\nR{t}RN {t}xn rg 10k\n'
            f'B{t}SN {t}ncr 0 V=max(0,min(1,V(k{n}_snc)))\nR{t}SN {t}ncr {t}ncf 1k\nC{t}SN {t}ncf 0 {{tcon}}\n'
            f'B{t}CA {t}xp 0 I=V({t}xp)*(1e-9+V({t}ncf)*V({t}ncf)*V({t}ncf)/0.06)\n'
            f'B{t}CB {t}xn 0 I=V({t}xn)*(1e-9+V({t}ncf)*V({t}ncf)*V({t}ncf)/0.06)\n')


def main_chain(t, src):
    return (f'R{t}W {src} {t}m2 2160\nC{t}29 {t}m2 {t}pin 2.2u\nR{t}31 {t}pin 0 100k\nI{t}B {t}pin 0 60n\n'
            f'X{t}PA {t}pin {t}fn {t}fo vap van OAX h=0.6 hn=0.6 vos=0.1m ilim=50m\nR{t}F1 {t}fo {t}fn 4.7k\n'
            f'C{t}F1 {t}fo {t}fn 100p\nR{t}F2 {t}fn 0 2.2k\nR{t}BO {t}fo {t}fo2 47\nC{t}34 {t}fo2 {t}post 100u\n'
            f'R{t}35 {t}post 0 47k\nR{t}41 {t}post mosj 10k\n')


def cr_chain(t, src):
    return (f'R{t}W {src} {t}m2 2450\nC{t}124 {t}m2 {t}pin 2.2u\nR{t}125 {t}pin 0 100k\nC{t}127 {t}pin 0 22p\nI{t}B {t}pin 0 60n\n'
            f'X{t}PA {t}pin {t}cro {t}cro vap van OAX h=0.6 hn=0.6 vos=0.1m ilim=50m\n')


MONO = ('RMO43 mominv mosj 10k\nCMO39 mominv mosj 100p\nXMOU4B 0 mosj mominv vap van OAX h=0.6 hn=0.6 ilim=50m\n'
        'RMO44 mominv mosj2 10k\nRMO45 mosj2 momono 10k\nCMO40 momono mosj2 22p\nXMOU6A 0 mosj2 momono vap van OAX h=0.6 hn=0.6 ilim=50m\n')


def prog(tone, tr=6e-3):
    """programme nodes pm (main; x3.14 to POST, each side the level at the DRV135 input; mono then gets twice) and pc (C/R)"""
    if not tone:
        return 'VPM pm 0 0\nVPC pc 0 0\n'
    dbu, f, ph = tone
    a = 0.7746 * 10 ** (dbu / 20) * 2 ** 0.5 / 2          # V pk at the DRV135 input (it doubles, differential)
    env = f'0.5*(1-cos(3.14159265*min(time,{tr})/{tr}))'
    s = f'sin(6.283185307*{f}*time+{math.radians(ph):.5f})'
    return f'BPM pm 0 V={a / im.GAIN_MAIN:.6g}*{env}*{s}\nBPC pc 0 V={a:.6g}*{env}*{s}\n'


def deck(p, T, model, src, lit, relay, q2c='typ', tone=None, corners=None, open_k=None, bounce=1.0, c57=None, bus0=16.72, state='play'):
    corners = corners or CORNER
    txt = D.ctrl_text(p, T, q2c) + D.c2_text(p, T, 'typ', q2c, 'G6K', 1.0, relay=dict(relay, bounce=bounce), open_k=open_k, q2c=q2c)
    if c57:
        txt = D.sub1(txt, f"C57 mute_t 0 {p['c57']:.6g}", f'C57 mute_t 0 {c57}')
    subs = []
    for t, (n, s, k0) in OUT.items():
        for j, leg in enumerate('pn'):
            k = k0 + j
            m = re.search(rf'^D_S_{s}_{k} (\S+) (\S+) (\S+)$', txt, re.M)
            nm = f'{t}{leg}'.upper()
            sub = oc.photomos(nm, 'AQW212S', corners[t], T, IF=10.7e-3, dc=1 if lit else 0).replace('DLEDPM', m.group(3))
            subs.append(sub)
            txt = txt.replace(m.group(0), f'XA{nm} {m.group(1)} {m.group(2)} {t}o{leg} {t}x{leg} PM_{nm}')
    txt += D.mon_nodeset(p, bus0, state, T)
    a = main_chain('ml', 'pm') + main_chain('mr', 'pm') + MONO + cr_chain('cl', 'pc') + cr_chain('cr', 'pc')
    a += ''.join(output(t, {'ml': 'mlpost', 'mr': 'mrpost', 'mo': 'momono', 'cl': 'clcro', 'cr': 'crcro'}[t], model) for t in OUT)
    a += '.model DBAV199L D(IS=2e-13 N=1.3 RS=0.8 CJO=2p M=0.4 TT=3u)\n.param tcon=10n\n'
    return '\n'.join(subs) + im.drv_model(model) + im.DUT_MODELS + src + prog(tone) + txt + a


VEC = ['rail_ok', 'mute_go', 'rly_drv', 'mon_en'] + [f'{t}{x}' for t in OUT for x in ('xp', 'xn', 'op', 'on')] + ['rg'] + \
      [f'i(V{t}{x})' for t in OUT for x in ('POP', 'PON')] + [f'k{k}_snc' for k in range(1, 6)] + \
      [f'xa{t}{leg}.x' for t in OUT for leg in 'pn']
TRIES = (('10u', ''), ('5u', 'gmin=1e-11'), ('2u', 'gmin=1e-10'), ('5u', 'gmin=1e-10 reltol=5e-4'))


def run(txt, tag, tstop, ic, T, tstep=None):
    err = None
    for tmax, opt in TRIES:
        try:
            return oc.run(txt, f'e2e_{tag}', tstop, VEC, tstep=tstep or tmax, tmax=tstep or tmax, ic=ic, options=f'temp={T} ' + opt, timeout=1500)
        except oc.SimError as e:
            err = e
    raise err


def metrics(d, tev, a=None, b=None, ref=None):
    """per output, over [a, b] after the event"""
    t = d['t']
    w = (t >= (tev if a is None else a)) & (t <= (t[-1] if b is None else b))
    pre = (t > tev - 4e-3) & (t < tev)
    r = {}
    dt = np.append(np.diff(t), 0)
    for o, (n, _, _) in OUT.items():
        p, q = d[o + 'xp'] - d['rg'], d[o + 'xn'] - d['rg']
        if ref is None:
            p, q = p - p[pre].mean(), q - q[pre].mean()
        # conducting = its on-conductance above 1 mS (om_opt4dyn._bstate)
        lg = math.log((1 / 0.83) / 1e-9)
        x = np.maximum(d[f'xa{o}p.x'], d[f'xa{o}n.x'])
        on = x > 1 + math.log(1e-3 * 0.83) / lg
        nc = d[f'k{n}_snc'] > 0.5
        ko = np.where(~on & (t >= tev))[0]; kn = np.where(nc & (t >= tev))[0]
        kb = np.where(on & (t > (t[ko[0]] if len(ko) else 1e9)))[0]
        kr = np.where(np.diff(nc.astype(int)) == -1)[0]
        r[o] = dict(diff=float(np.max(np.abs(p - q)[w])), cm=float(np.max(np.abs(p + q)[w]) / 2),
                    leg=float(max(np.max(np.abs(p[w])), np.max(np.abs(q[w])))),
                    a=float(t[ko[0]] - tev) if len(ko) else None, nc=float(t[kn[0]] - tev) if len(kn) else None,
                    back=float(t[kb[0]] - tev) if len(kb) else None, ncr=float(t[kr[-1] + 1] - tev) if len(kr) else None,
                    ov=float(np.sum(dt[on & nc & (t >= tev)])),
                    pin=float(np.max(np.maximum(np.abs(d[f'i(V{o}POP)']), np.abs(d[f'i(V{o}PON)']))[t >= tev])))
    return r


PLAY_IC = lambda p: f'v(mute_t)={D.MT_DEFAULT["b"]:.5f} v(g2)={p["vz"] - 0.05:.3f} ' + ' '.join(oc.g6k_ic(f'K{k}', True) for k in range(1, 6)) + D.latch_ic(p)
# the drive: 'plain' = the signed-off drive with om_design's Q1 / QG / latch / clamp values and R_s 390R (pull-in guaranteed
# from 14.8 V cold / 15.1 V warm at 85 C, om_design (coil); 560R needs 15.9 / 16.3 V, over the lowest normal bus); 'mon' = with
# om_design's coil monitor and bus qualifier and R_s 280R
DRIVE = os.environ.get('OM_E2E_DRIVE', 'plain')
FIN = dict(D.FINAL, rph=1500.0) if DRIVE == 'mon' else dict(D.FINAL, rph=1500.0, mon=False, rser=390.0)
if DRIVE != 'mon':
    VEC.remove('mon_en')
RELF, SLOW = D.RELAYS['relF'], dict(L=3.0, mech='max', corner='mean')


def _line_job(j):
    D.calibrate()
    p, T = j.get('p', FIN), j['T']
    src, tev, span = bus_text(j['ev'])
    tstop = min(span, j.get('span', 0.1))
    if j.get('q1') == 'min':
        p = dict(p, q1='bc817m')
    d = run(deck(p, T, j['model'], src, True, j['relay'], j.get('q2c', 'typ')), re.sub(r'\W', '', str(j['ev'] + j['model'] + f'{T:g}' + j['rn'])), tstop, PLAY_IC(p), T)
    return dict(j=j, m=metrics(d, tev))


def show(m):
    f = lambda x: '   -  ' if x is None else f'{x * 1e3:6.2f}'
    return '\n'.join(f"        {NAME[o]:6s} diff {r['diff'] * 1e3:8.3f}  CM {r['cm'] * 1e3:8.3f}  leg {r['leg'] * 1e3:8.3f} | A open {f(r['a'])}  "
                     f"NC {f(r['nc'])}  NC re-open {f(r['ncr'])}  A back {f(r['back'])} | overlap {r['ov'] * 1e3:.2f} | pin {r['pin'] * 1e3:5.1f}" for o, r in m.items())


def rows(jobs, fn):
    res = D.pool(fn, jobs)
    bad = 0
    for j, r in zip(jobs, res):
        if not D.ok(r):
            bad += 1
            print(f'    {j}: RUN FAILED {r[1][:300]}'); continue
        yield r
    print(f'    {len(jobs)} runs, {bad} failed; rejected attempts (retried with other solver settings): {len(D.REJ)}')
    del D.REJ[:]


LINE_EV = ['crow_n', 'crow_p', 'pass_p', 'pass_n', 'crow_n_ret', 'crow_p_ret', 'pass_p_ret', 'pass_n_ret', 'off_pfirst', 'off_nfirst',
           'lrs_a', 'lrs_b', 'open_p_10', 'open_n_10']


def t_lines():
    print('=== (lines) POWER EVENTS, NO PROGRAMME: all five line outputs at the receiver')
    for n in make_buses():
        print('    ' + n)
    jobs = [dict(ev=e, model='beh0', T=T, relay=rl, rn=rn, q1=q1) for e in LINE_EV
            for T, rl, rn, q1 in ((25.0, D.RELAYS['nom'], 'nom', 'typ'),)]
    jobs += [dict(ev=e, model='beh0', T=T, relay=rl, rn=rn, q1='min', q2c=q2) for e in ('crow_n', 'crow_p', 'pass_p', 'pass_n', 'open_p_10')
             for T, rl, rn, q2 in ((0.0, SLOW, 'L3max', 'max'), (85.0, RELF, 'relF', 'min'))]
    jobs += [dict(ev=e, model='tip', T=25.0, relay=D.RELAYS['nom'], rn='nom') for e in ('crow_n', 'crow_p', 'pass_p', 'pass_n', 'off_pfirst', 'lrs_b')]
    worst = {}
    for r in rows(jobs, _line_job):
        j = r['j']
        print(f"    {j['ev']:11s} {j['model']:4s} {j['T']:3.0f} C relay {j['rn']:5s} Q1 hFE {j.get('q1', 'typ')}")
        print(show(r['m']))
        for o, x in r['m'].items():
            for k in ('diff', 'cm', 'leg', 'ov', 'pin'):
                if x[k] > worst.get(k, (-1,))[0]:
                    worst[k] = (x[k], j['ev'], j['model'], NAME[o])
    for k, v in worst.items():
        print(f'    worst {k}: {v[0] * 1e3:.3f} ({v[1]}, {v[2]}, {v[3]})')
    print()


# =============================================================================================== dips with programme
def _uni(d, o, tu):
    t = d['t']
    return np.interp(tu, t, d[o + 'xp'] - d['rg']) - np.interp(tu, t, d[o + 'xn'] - d['rg'])


T_DIP = 20e-3


def _prog_job(j):
    D.calibrate()
    p, T = dict(FIN, q1=j.get('q1', 'bc817')), j['T']
    tstop = T_DIP + j['ms'] * 1e-3 + 0.09
    lev = 12.0 if j['rail'] == 'p' else -12.0
    res = []
    for ms in (j['ms'], None):
        src = (oc.dip_src(j['rail'], lev, ms, t0=T_DIP, edge=2e-6) if ms else 'VBUSP vbusp 0 17\nVBUSN vbusn 0 -17\n') + 'VRG rg 0 0\n'
        d = run(deck(p, T, j['model'], src, True, j['relay'], j.get('q2c', 'typ'), tone=j['tone'], bus0=17.0),
                re.sub(r'\W', '', f"pr{j['rail']}{j['ms']}{ms}{j['tone']}{T:g}{j['rn']}{j['model']}"), tstop, PLAY_IC(p), T)
        res.append(d)
    d, ref = res
    m, mr = metrics(d, T_DIP, ref=ref), metrics(ref, T_DIP, ref=ref)
    tu = np.arange(0, tstop, 20e-6)
    for o, r in m.items():
        e = _uni(d, o, tu) - _uni(ref, o, tu)
        k = int(round(5e-3 / 20e-6))
        lf = np.convolve(e, np.ones(k) / k, 'same')
        a = (r['back'] if r['back'] is not None else 0) + T_DIP
        w = (tu > a + 0.2e-3) & (tu < tstop - 3e-3); wl = (tu > a + 5.2e-3) & (tu < tstop - 3e-3)
        r.update(pinref=mr[o]['pin'], after=float(np.max(np.abs(e[w]))) if r['a'] is not None else 0.0, lf=float(np.max(np.abs(lf[wl]))) if r['a'] is not None else 0.0)
    return dict(j=j, m=m)


def show_prog(m):
    f = lambda x: '   -  ' if x is None else f'{x * 1e3:6.2f}'
    return '\n'.join(f"        {NAME[o]:6s} A open {f(r['a'])}  NC {f(r['nc'])}  NC re-open {f(r['ncr'])}  A back {f(r['back'])} | overlap {r['ov'] * 1e3:.2f} | "
                     f"pin {r['pin'] * 1e3:5.1f} (playing {r['pinref'] * 1e3:4.1f}) | after the reconnection: dev pk {r['after'] * 1e3:7.1f}  5 ms mean {r['lf'] * 1e3:7.1f}" for o, r in m.items())


def t_prog():
    print('=== (prog) RAIL_OK DIPS WITH PROGRAMME (17 V, one rail to 12 V for ms; 60 s timer state). Deviation = the receiver\'s\n'
          '    differential voltage against the same run without the dip; mono carries twice the level (L = R).')
    t20, t1k = (20, 50.0, 0), (20, 1000.0, 0)
    jobs = [dict(rail=r, ms=ms, tone=tn, model='beh0', T=25.0, relay=D.RELAYS['nom'], rn='nom') for r, ms, tn in
            (('p', 0.3, t20), ('p', 1.0, t1k), ('p', 4.0, t20), ('n', 1.0, t20), ('n', 4.0, t1k))]
    jobs += [dict(rail='p', ms=ms, tone=t1k, model='beh0', T=T, relay=rl, rn=rn, q1='bc817m', q2c=q2) for ms in (0.5, 2.0)
             for T, rl, rn, q2 in ((0.0, D.RELAYS['opS04'], 'opS04', 'min'), (85.0, D.RELAYS['relF'], 'relF', 'min'))]
    for r in rows(jobs, _prog_job):
        j = r['j']
        print(f"    {'+V' if j['rail'] == 'p' else '-V'} {j['ms']:4.1f} ms, {j['tone'][1]:g} Hz +{j['tone'][0]} dBu, {j['model']}, {j['T']:.0f} C, relay {j['rn']}")
        print(show_prog(r['m']))
    print()


# =============================================================================================== release, relay failures
def _unmute_job(j):
    D.calibrate()
    p, T = dict(FIN, q1=j.get('q1', 'bc817')), j['T']
    src = f"VBUSP vbusp 0 {j.get('bus', 16.72)}\nVBUSN vbusn 0 -16.72\nVRG rg 0 0\n"
    ic = f'v(mute_t)={p["vz"] - 0.15:.4f} v(g2)=0 ' + ' '.join(oc.g6k_ic(f'K{k}', False) for k in range(1, 6)) + D.latch_ic(p)
    d = run(deck(p, T, j['model'], src, False, j['relay'], j.get('q2c', 'typ'), tone=j['tone'], open_k=j.get('open_k'), c57='22n',
                 bus0=j.get('bus', 16.72), state='muted'), re.sub(r'\W', '', f"um{j['tone']}{T:g}{j['rn']}{j.get('open_k')}{j['model']}{j.get('bus')}"), 0.2, ic, T)
    t = d['t']
    go = oc.cross(t, d['mute_go'], 0, rising=True) or 0.0
    lg = math.log((1 / 0.83) / 1e-9)
    m = {}
    dt = np.append(np.diff(t), 0)
    for o, (n, _, _) in OUT.items():
        x = np.maximum(d[f'xa{o}p.x'], d[f'xa{o}n.x']); on = x > 1 + math.log(1e-3 * 0.83) / lg
        nc = d[f'k{n}_snc'] > 0.5
        k = np.where(on)[0]; kn = np.where(nc)[0]
        dif = d[o + 'xp'] - d[o + 'xn']
        ta = float(t[k[0]]) if len(k) else None
        mu = t < (ta - 1e-3 if ta else t[-1])
        r = dict(a=None if ta is None else ta - go, nc=None if nc[-1] else float(t[min(kn[-1] + 1, len(t) - 1)]) - go,
                 ov=float(np.sum(dt[on & nc])), muted=float(np.max(np.abs(dif[mu]))), pin=float(np.max(np.maximum(np.abs(d[f'i(V{o}POP)']), np.abs(d[f'i(V{o}PON)'])))))
        r['lf'] = None
        if ta is not None:
            f0 = j['tone'][1] if j['tone'] else 50.0
            tu = np.arange(ta, t[-1], 20e-6); y = np.interp(tu, t, dif); n1 = int(round(1 / f0 / 20e-6))
            lf = np.convolve(y, np.ones(n1) / n1, 'valid'); r['lf'] = float(np.max(np.abs(lf)))
        m[o] = r
    return dict(j=j, m=m)


def t_unmute():
    print('=== (unmute) RELEASE FROM THE MUTED STATE (MUTE_GO rises ~1.5 ms in; times after it) with programme, and an open coil.\n'
          '    LF = the largest one-period mean of the differential voltage after A closes (mV); muted = peak while muted.')
    t50, t1k = (20, 50.0, 90), (20, 1000.0, 90)
    N = dict(relay=D.RELAYS['nom'], rn='nom', model='beh0', T=25.0)
    jobs = [dict(N, tone=None), dict(N, tone=t50), dict(N, tone=(20, 50.0, 0)), dict(N, tone=t1k),
            dict(N, tone=t1k, relay=SLOW, rn='L3max', T=0.0, q1='bc817m', q2c='min'), dict(N, tone=t1k, relay=D.RELAYS['relF'], rn='relF', T=85.0, q1='bc817m', q2c='min'),
            dict(N, tone=t1k, open_k=1), dict(N, tone=t1k, open_k=4), dict(N, tone=t1k, bus=12.6, q1='bc817m', T=70.0)]
    for r in rows(jobs, _unmute_job):
        j = r['j']
        print(f"    tone {j['tone']}, {j['T']:.0f} C, relay {j['rn']}, bus {j.get('bus', 16.72)} V" + (f", K{j['open_k']}'s COIL OPEN" if j.get('open_k') else ''))
        f = lambda x: '   -  ' if x is None else f'{x * 1e3:6.2f}'
        for o, x in r['m'].items():
            print(f"        {NAME[o]:6s} NC opens {f(x['nc'])}  A closes {f(x['a'])} | overlap {x['ov'] * 1e3:.2f} | muted {x['muted'] * 1e3:7.4f} | LF {f(x['lf'])} | pin {x['pin'] * 1e3:5.1f}")
    print()


# =============================================================================================== cold power-up
def _power_job(j):
    D.calibrate()
    p = FIN
    if j['ev'] == 'together':
        src = 'VBUSP vbusp 0 PWL(0 0 30m 16.72)\nVBUSN vbusn 0 PWL(0 0 30m -16.72)\nVRG rg 0 0\n'
    else:
        src = bus_text(j['ev'])[0]
    ic = 'v(mute_t)=0 v(g2)=0 ' + ' '.join(oc.g6k_ic(f'K{k}', False) for k in range(1, 6)) + D.latch_ic(p)
    txt = deck(p, 25.0, j['model'], src, False, D.RELAYS['nom'], state='muted', bus0=0.0)
    txt = re.sub(r'^\.nodeset .*$', '', txt, flags=re.M)
    d = run(txt, re.sub(r'\W', '', f"pu{j['ev']}{j['model']}"), 9.0, ic, 25.0, tstep='100u')
    t = d['t']
    lg = math.log((1 / 0.83) / 1e-9)
    m = {}
    for o, (n, _, _) in OUT.items():
        on = np.maximum(d[f'xa{o}p.x'], d[f'xa{o}n.x']) > 1 + math.log(1e-3 * 0.83) / lg
        k = np.where(on)[0]
        dif, cm = d[o + 'xp'] - d[o + 'xn'], (d[o + 'xp'] + d[o + 'xn']) / 2
        ta = float(t[k[0]]) if len(k) else None
        mu = t < (ta - 2e-3 if ta else t[-1])
        r = dict(ta=ta, mdiff=float(np.max(np.abs(dif[mu]))), mcm=float(np.max(np.abs(cm[mu]))), sdiff=float(np.max(np.abs((d[o + 'op'] - d[o + 'on'])[mu]))))
        if ta:
            af = t > ta
            r.update(step=float(np.max(np.abs(dif[af]))), stepcm=float(np.max(np.abs(cm[af]))), end=float(dif[-1]))
        m[o] = r
    return dict(j=j, m=m)


def t_power():
    print('=== (power) COLD POWER-UP TO THE RELEASE THROUGH THE REAL TIMER (R55 4M7). The master from the faders on (the 24 strips\'\n'
          '    own settling is om_upstream_skew.py). Muted peaks and the release step at the receiver (mV); "Sense" = behind A.')
    jobs = [dict(ev=e, model='beh0') for e in ('together', 'late_p_300', 'late_n_300', 'late_p_100')]
    for r in rows(jobs, _power_job):
        print(f"    {r['j']['ev']}, {r['j']['model']}")
        for o, x in r['m'].items():
            print(f"        {NAME[o]:6s} muted: diff {x['mdiff'] * 1e3:7.4f} CM {x['mcm'] * 1e3:7.4f} (Sense diff {x['sdiff'] * 1e3:7.1f}) | " +
                  (f"A closes at {x['ta']:6.3f} s: diff {x['step'] * 1e3:6.3f} CM {x['stepcm'] * 1e3:6.3f}, standing diff {x['end'] * 1e3:+6.3f}" if x['ta'] else 'STAYS MUTED'))
    print()


# =============================================================================================== phones
def _ph_job(j):
    D.calibrate()
    z = oc.bus_event(j['ev'])
    tev = float(z['t_ev']) - float(z['t'][0])
    d = D.run_faults(D.faults_text(FIN, j['T'], j['c'], 'rail', None, '', event=j['ev']), re.sub(r'\W', '', f"e2eph{j['ev']}{j['c']}{j['T']:g}"),
                     min(float(z['t'][-1] - z['t'][0]), tev + 0.12), 10e-6)
    r = D.latch_summary(d, tev)
    t = d['t']; pre = (t > tev - 4e-3) & (t < tev); w = t >= tev
    r['j'] = j
    r['jack'] = max(float(np.max(np.abs(d[k][w] - d[k][pre].mean()))) for k in ('phjl', 'phjr'))
    r['amp'] = max(float(np.max(np.abs(d[k][w] - d[k][pre].mean()))) for k in ('phol', 'phor'))
    kk = np.where((np.abs(d['phol'] - d['phol'][pre].mean()) > 10e-3) & w)[0]
    r['move'] = float(t[kk[0]] - tev) if len(kk) else None
    r['tev'] = tev
    return r


def t_phones():
    print('=== (phones) OPTION D ON THE SAME BUSES (32 ohm): the switch opening against the amplifier\'s first 10 mV, the jack\'s\n'
          '    largest change (it holds the standing offset, which the opening removes) and the amplifier\'s behind the switch')
    make_buses()
    jobs = [dict(ev=e, c='typ', T=25.0) for e in LINE_EV] + [dict(ev=e, c='max', T=T) for e in ('crow_n', 'crow_p', 'pass_p', 'pass_n') for T in (0.0, 85.0)]
    for r in rows(jobs, _ph_job):
        j = r['j']; f = lambda x, o=0.0: '    -  ' if x is None else f'{(x - o) * 1e3:7.2f}'
        print(f"    {j['ev']:11s} {j['c']:3s} {j['T']:3.0f} C: opens {f(r['t_open'], r['tev'])} ms, amplifier moves {f(r['move'])} ms | jack {r['jack'] * 1e3:7.2f} mV, "
              f"amplifier {r['amp'] * 1e3:8.1f} mV | reclosed {'YES' if r['reclosed'] else 'no'}")
    print()


SECTIONS = {'lines': t_lines, 'prog': t_prog, 'unmute': t_unmute, 'power': t_power, 'phones': t_phones}

if __name__ == '__main__':
    sys.stdout.reconfigure(line_buffering=True)
    D.calibrate()
    make_buses()
    want = sys.argv[1:] or list(SECTIONS)
    print(f'om_e2e.py, ngspice checked runs, {time.strftime("%Y-%m-%d")}, drive {DRIVE}')
    for s in want:
        t0 = time.time(); SECTIONS[s](); print(f'    ({s}) wall {time.time() - t0:.0f} s\n', flush=True)
