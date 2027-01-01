"""What can reach the headphones before the phones mute opens, with PSU v0.3 (boards/psu as drawn) and master v0.16.

Run:  cd sim/review/output_mute && python3 om_phones_safety.py > om_phones_safety.out      (OM_JOBS processes, default 4)

  bus     the master's +/-VBUS for every supply event, from ../psu_linear/psu_board.py's deck (the PSU part by part, 2 m cable, console load)
  supply  these buses into om_phones_only.py's deck (phones amplifiers, PhotoMOS, string, guard, latch), 16 / 32 / 300 ohm, in silence and
          with 0 dBu at CRS and PHONES at the top (2.4 V rms)
  cold    switch-on from zero volts through the real timer
  stuck   an amplifier output stuck at a rail (a fault in the console, not in the PSU): peak, time, energy; nominal and slowest guard
  coil    lower-bound heating of a voice coil by that energy, from wire resistance and length (arithmetic, no simulation)
Behavioural amplifiers (om_phones2); every figure is a model estimate.
"""
import os, re, subprocess, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); BUS = os.path.join(HERE, 'raw', 'om_ctrl_bus')
T0, PRE = 1.4, 5e-3
EV = [('p3_up', 'switch-on, both together', {}, 1.6), ('p3_up_b', 'switch-on, -V unit 300 ms late', dict(tb=.31), 1.6), ('p3_up_a', 'switch-on, +V unit 300 ms late', dict(ta=.31), 1.6),
      ('p3_off_a', 'switch-off, +V unit first by 16 ms', dict(toffa=T0, toffb=T0 + .016), 1.9), ('p3_off_b', 'switch-off, -V unit first by 16 ms', dict(toffa=T0 + .016, toffb=T0), 1.9),
      ('p3_lrs_a', 'LRS #1 dies', dict(toffa=T0), 1.9), ('p3_lrs_b', 'LRS #2 dies', dict(toffb=T0), 1.9),
      ('p3_sh_a', '+V shorted at the PSU, 0.05 ohm', dict(rshort=.05, tshort=T0), 1.9), ('p3_sh_b', '-V shorted at the PSU, 0.05 ohm', dict(tshb=T0), 1.9),
      ('p3_ps_a', '+V MOSFET shorts', dict(tpsa=T0), 1.9), ('p3_ps_b', '-V MOSFET shorts', dict(tpsb=T0), 1.9),
      ('p3_co_a', '+V conductor opens at the master', dict(tcoa=T0), 1.9), ('p3_co_b', '-V conductor opens at the master', dict(tcob=T0), 1.9)]
WHAT = {e[0]: e[1] for e in EV}


def buses():
    sys.path.insert(0, os.path.join(HERE, '..', 'psu_linear')); import psu_board as B
    os.makedirs(BUS, exist_ok=True)
    B.P.measure = lambda d, a, tags: {k: d[k] for k in ('t', 'cbp', 'cbn', 'vp', 'vn')}
    for name, q, d, err in B.P.table([(n, p, ts, 0, ()) for n, _, p, ts in EV if not os.path.exists(os.path.join(BUS, n + '.npz'))]):
        assert not err, (name, err)
        t_ev = 0.0 if name.startswith('p3_up') else T0; k = d['t'] >= t_ev - PRE
        np.savez_compressed(os.path.join(BUS, name + '.npz'), t=d['t'][k], cbp=d['cbp'][k], cbn=d['cbn'][k], t_ev=t_ev)
    for n, w, _, _ in EV:
        z = np.load(os.path.join(BUS, n + '.npz'))
        print(f"    {w:38s} bus peak {z['cbp'].max():6.2f} / {z['cbn'].min():7.2f} V, largest |sum| {np.abs(z['cbp'] + z['cbn']).max():5.2f} V, end {z['cbp'][-1]:6.2f} / {z['cbn'][-1]:6.2f} V")


if __name__ == '__main__' and sys.argv[1:] == ['bus']: buses(); sys.exit()
sys.path.insert(0, HERE); os.chdir(HERE)
import om_phones_only as O, om_phones3 as P3                # noqa: E402
import om_ctrl as oc, om_design as D                        # noqa: E402


def text(ev, rl, vs, cold=False, fail=None, T=25.0, corner='typ'):
    keep, D.c2_text = D.c2_text, lambda *a, **k: D.extra_models()
    try: t = D.faults_text(dict(D.FINAL, r55=2.2e6, q1='3904', rph=1500.0, mon=False), T, corner, 'rail', event=ev, rl=rl, vsig=vs, fail=fail, tfail=0.0 if fail else 0.02)
    finally: D.c2_text = keep
    return re.sub(r'^\.nodeset .*$', '', t, flags=re.M) + '.ic v(mute_t)=0\n' if cold else t + '.ic v(flt_n)=16.4\n'


def job_supply(j):
    D.calibrate(); ev, rl, vs, T, c = j; z = oc.bus_event(ev); tev = float(z['t_ev'] - z['t'][0])
    d = D.run_faults(text(ev, rl, vs, T=T, corner=c), f'ps{ev}{rl}{vs > 0}{c}{T:g}', min(float(z['t'][-1] - z['t'][0]), tev + 0.45), 10e-6)
    t = d['t']; r = D.latch_summary(d, tev); w = t >= tev; pre = ~w & (t > tev - 4e-3); g = lambda k: np.maximum(np.abs(d[k + 'l']), np.abs(d[k + 'r']))
    amp = np.maximum(np.abs(d['phol'] - d['phol'][pre].mean()), np.abs(d['phor'] - d['phor'][pre].mean())); k = np.where(w & (amp > 10e-3))[0]
    op = r['t_open']; m = w & (t <= (op or t[-1])); a = t > (op or t[-1]) + 1e-3
    return dict(open=op and op - tev, pk=float(g('phj')[w].max()), before=float(g('phj')[pre].max()), amp=float(g('pho')[w].max()), move=float(t[k[0]] - tev) if len(k) else None,
                e=float(np.trapezoid(d['phjl'][m] ** 2, t[m]) / rl), after=float(g('phj')[a].max()) if a.any() else None, re=r['reclosed'])


def job_cold(j):
    D.calibrate(); ev, rl, fail = j
    d = D.run_faults(text(ev, rl, 0.0, True, fail), f'pq{ev}{rl}{fail}', 4.2, 50e-6); t = d['t']; x = np.maximum(d['xl'], d['xr']); k = np.where((x > .5) & (t > .05))[0]
    jk = np.maximum(np.abs(d['phjl']), np.abs(d['phjr'])); on = float(t[k[0]]) if len(k) else None
    return dict(on=on, muted=float(jk[t < (on or 9)].max()), pk=float(jk.max()), amp=float(max(np.abs(d['phol']).max(), np.abs(d['phor']).max())))


def job_stuck(j):
    fk, rl, slow, vp = j; DD = P3.DESIGN; Ra, Rb, Rc = P3.ladder(DD['vth'], DD['R1'], DD['R2'])
    if slow: cv = P3.thresholds(DD['R1'], DD['R2'], Ra, Rb, Rc, detail=True)['hmax' if fk[3] == 'p' else 'lmax'][2]; fac = (1.1 * 1.02,) * 2; part = P3.TLPMAX
    else: cv = P3.thresholds(DD['R1'], DD['R2'], Ra, Rb, Rc, tol=0, vref_tol=0, vio=0, ib=0, detail=True)['hmin'][2]; fac = (1.0, 1.0); part = P3.TLP
    if vp:                                                  # variant: +/-VP from small regulators at vp volts, the guard's capacitors halved (half the swing to ignore)
        import om_phones2 as P2
        raw, fac = P2.deck2, tuple(x / 2 for x in fac)
        def low(*a):
            t = raw(*a); assert 'R3 vbps vpp 2.2' in t and 'R4 vbns vpn 2.2' in t
            return t.replace('R3 vbps vpp 2.2', f'VLP vlow 0 {vp}\nR3 vlow vpp 2.2').replace('R4 vbns vpn 2.2', f'VLN vlon 0 -{vp}\nR4 vlon vpn 2.2')
        P2.deck2 = low
    try: d = P3.det_run(f'psk{fk}{rl}{slow}{vp}', cv, fac, dict(out='ssr', det=True, fail=fk), dict(part, rl=rl, tfail=0.05), 0.5)
    finally:
        if vp: P2.deck2 = raw
    t = d['t']; to = P3.first_t(t, d['ssf'] < 1e-4); m = (t >= .05) & (t <= to)
    return dict(pk=float(np.abs(d['phjl'][m]).max()), dc=float(np.abs(d['phjl'][m]).mean()), open=to - .05, e=float(np.trapezoid(d['phjl'][m] ** 2, t[m]) / rl))


if __name__ == '__main__':
    sys.stdout.reconfigure(line_buffering=True); t0 = time.time(); bad = n = 0
    print(f'om_phones_safety.py, {time.strftime("%Y-%m-%d")}\n=== (bus) the master\'s buses with PSU v0.3')
    print(subprocess.run([sys.executable, __file__, 'bus'], capture_output=True, text=True, check=True, cwd=HERE).stdout, end='')
    D.calibrate(); f = lambda x: '    -  ' if x is None else f'{x * 1e3:7.2f}'
    print('=== (supply) the mute playing when the event comes; jack = largest |V| from the event on, E = energy into the load until the switch is open')
    J = [(e[0], rl, vs, 25.0, 'typ') for e in EV if 'up' not in e[0] for rl in (16, 32, 300) for vs in (0.0, 0.7746 * 2 ** .5)]
    J += [(e, 32, 0.0, T, 'max') for e in ('p3_sh_a', 'p3_sh_b', 'p3_ps_a', 'p3_ps_b') for T in (0.0, 85.0)]
    for j, r in zip(J, D.pool(job_supply, J)):
        n += 1
        if not D.ok(r): bad += 1; print(f'    {j}: RUN FAILED {r[1][-160:]}'); continue
        print(f"    {WHAT[j[0]]:36s} {j[1]:3d} ohm {'0 dBu' if j[2] else 'quiet'} {j[4]} {j[3]:2.0f} C: opens {f(r['open'])} ms, amplifier moves {f(r['move']) if not j[2] else '    -  '} ms | jack {r['pk'] * 1e3:8.1f} mV "
              f"(before {r['before'] * 1e3:7.1f}), after opening {f(r['after'])} mV, E {r['e'] * 1e3:7.3f} mJ | amplifier {r['amp']:5.2f} V | reclosed {'YES' if r['re'] else 'no'}")
    print('=== (cold) switch-on through the real timer; the last two with an amplifier output already stuck')
    J = [(e, 32, None) for e in ('p3_up', 'p3_up_b', 'p3_up_a')] + [('p3_up', 32, 'u27p_l'), ('p3_up', 32, 'u27n_l')]
    for j, r in zip(J, D.pool(job_cold, J)):
        n += 1
        if not D.ok(r): bad += 1; print(f'    {j}: RUN FAILED {r[1][-160:]}'); continue
        print(f"    {WHAT[j[0]]:36s} {j[2] or 'healthy':8s}: closes {'never' if r['on'] is None else '%.2f s' % r['on']}, jack while muted {r['muted'] * 1e3:7.2f} mV, jack peak {r['pk'] * 1e3:8.2f} mV, amplifier {r['amp']:5.2f} V")
    print('=== (stuck) an amplifier output goes to a rail while playing, buses +/-17 V')
    J = [(k, rl, s, 0) for k in ('u27p_l', 'u27n_l', 'u26p_l', 'u26n_l') for rl in (16, 32, 64, 300) for s in (0, 1)]; W = []
    J += [(k, rl, 1, 9) for k in ('u27p_l', 'u27n_l') for rl in (16, 32, 64, 300)]
    for j, r in zip(J, D.pool(job_stuck, J)):
        n += 1
        if not D.ok(r): bad += 1; print(f'    {j}: RUN FAILED {r[1][-160:]}'); continue
        if not j[3]: W.append((r['e'], j[1]))
        print(f"    {'variant +/-9 V: ' if j[3] else ''}{j[0][:3].upper()} to {'+' if j[0][3] == 'p' else '-'}VP {j[1]:3d} ohm {'slowest' if j[2] else 'nominal'}: peak {r['pk']:5.2f} V, mean {r['dc']:5.2f} V = {r['dc'] ** 2 / j[1]:5.2f} W for {r['open'] * 1e3:5.1f} ms, E {r['e']:5.3f} J")
    print('=== (coil) adiabatic heating by the largest E of each load; copper: m c = (rho d c) L^2 / R')
    for rl in (16, 32, 64, 300):
        e = max(x for x, l in W if l == rl); print(f'    {rl:3d} ohm, {e:5.3f} J: ' + ', '.join(f'{L} m of wire {e * rl / (1.72e-8 * 8960 * 385 * L * L):5.0f} K' for L in (2, 3, 5, 10)))
    print(f'    {n} runs, {bad} failed; wall {time.time() - t0:.0f} s')
