"""The phones-only mute (master v0.16, decision of 2026-12-31: no mute on main, mono and C/R): does option D still work when
Q1 drives nothing but the phones' LED string, and which timer value does it need?

Run:  cd sim/review/output_mute && python3 om_phones_only.py > om_phones_only.out      (OM_JOBS processes, default 4)

om_design.faults_text()'s deck (the phones amplifiers, string, shunt, detector, +/-VP window, latch and clamp on om_ctrl's
buses) less the line outputs' load on RLY_DRV: no relay coils, no PhotoMOS strings, no Q2 / Q7 / R246. Control: QG
(1M / 1M), Q1 = MMBT3904 or BC817-40, R55 as stated.
  events  the switch opening against the amplifier's first 10 mV and what the 32 ohm jack sees
  cold    power-up from zero through the real timer: rails together or one supply 100 / 300 ms late; the jack while muted, the
          close, the step at it, and the DC detector (it must be back inside its window when MUTE_GO rises, or it latches)
"""
import os, re, subprocess, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); os.chdir(HERE)
if 'OM_NET' not in os.environ:                              # om_ctrl checks its deck against the netlist the study was made on (master v0.14)
    os.environ['OM_NET'] = os.path.join(HERE, 'raw', 'master_v0.14.net')
    if not os.path.exists(os.environ['OM_NET']):
        open(os.environ['OM_NET'], 'wb').write(subprocess.check_output(['git', 'show', 'd0ae75a:boards/master/master.net'], cwd=HERE))
import om_opt1im                                            # noqa: E402,F401  (tipatch sets TI_MODELS)
import om_ctrl as oc                                        # noqa: E402
import om_design as D                                       # noqa: E402
import om_e2e as E                                          # noqa: E402

D.JOBS = int(os.environ.get('OM_JOBS', '4'))


def text(p, T, corner, event, cold=False):
    keep, D.c2_text = D.c2_text, lambda *a, **k: D.extra_models()
    try: txt = D.faults_text(p, T, corner, 'rail', event=None if event == 'together' else event)
    finally: D.c2_text = keep
    if event == 'together':
        txt = txt.replace('VBUSP vbusp 0 17', 'VBUSP vbusp 0 PWL(0 0 30m 16.72)').replace('VBUSN vbusn 0 -17', 'VBUSN vbusn 0 PWL(0 0 30m -16.72)')
    if cold: txt = re.sub(r'^\.nodeset .*$', '', txt, flags=re.M) + '.ic v(mute_t)=0\n'
    else: txt += '.ic v(flt_n)=16.4\n'               # the playing state: the latched one is an operating point too
    return txt


def par(j): return dict(D.FINAL, r55=j['r55'], q1=j['q1'], rph=1500.0, mon=False)


def job_event(j):
    D.calibrate(); z = oc.bus_event(j['ev']); tev = float(z['t_ev']) - float(z['t'][0])
    d = D.run_faults(text(par(j), j['T'], j['c'], j['ev']), re.sub(r'\W', '', f"po{j['ev']}{j['q1']}{j['c']}{j['T']:g}"),
                     min(float(z['t'][-1] - z['t'][0]), tev + 0.12), 10e-6)
    r = D.latch_summary(d, tev); t = d['t']; pre = (t > tev - 4e-3) & (t < tev); w = t >= tev
    pk = lambda ks: max(float(np.max(np.abs(d[k][w] - d[k][pre].mean()))) for k in ks)
    k = np.where((np.abs(d['phol'] - d['phol'][pre].mean()) > 10e-3) & w)[0]
    return dict(r, tev=tev, on=float(d['iled'][pre].mean()), jack=pk(('phjl', 'phjr')), amp=pk(('phol', 'phor')), move=float(t[k[0]] - tev) if len(k) else None)


def job_cold(j):
    D.calibrate()
    d = D.run_faults(text(par(j), j['T'], j['c'], j['ev'], True), re.sub(r'\W', '', f"pc{j['ev']}{j['r55']:g}{j['q1']}{j['T']:g}"), j['span'], 50e-6)
    t = d['t']; x = np.maximum(d['xl'], d['xr']); up = lambda c, a=0.0: next((float(t[k]) for k in np.where(c & (t > a))[0][:1]), None)
    go, on = up(d['go'] > 8.0, 0.05), up(x > 0.5, 0.05); jack = np.maximum(np.abs(d['phjl']), np.abs(d['phjr'])); amp = np.maximum(np.abs(d['phol']), np.abs(d['phor']))
    out = (np.maximum(d['sdl'], d['sdr']) > d['vh']) | (np.minimum(d['sdl'], d['sdr']) < d['vl']); live = (t > 0.05) & (d['vlp'] > 10)
    k = np.where(out & live)[0]
    r = dict(go=go, on=on, amp=float(amp.max()), det=float(t[k[-1]]) if len(k) else None, end=float(d['phol'][-1]), latched=bool(d['drvh'][-1] > 2))
    m = t < (on if on else t[-1]); r['muted'] = float(jack[m].max())
    if on: r['step'] = float(jack[~m].max()); r['still'] = float(max(abs(d['phol'][np.searchsorted(t, on)] - d['phol'][-1]), abs(d['phor'][np.searchsorted(t, on)] - d['phor'][-1])))
    return r


if __name__ == '__main__':
    sys.stdout.reconfigure(line_buffering=True); D.calibrate(); E.make_buses(); t0 = time.time()
    print(f'om_phones_only.py, ngspice checked runs, {time.strftime("%Y-%m-%d")}')
    f = lambda x, o=0.0: '   -   ' if x is None else f'{(x - o) * 1e3:7.2f}'
    print('=== (events) Q1 drives the phones string alone; 32 ohm, no programme')
    J = [dict(ev=e, q1='3904', c='typ', T=25.0, r55=2.2e6) for e in E.LINE_EV]
    J += [dict(ev=e, q1='3904', c='max', T=T, r55=2.2e6) for e in ('crow_n', 'crow_p', 'pass_p', 'pass_n') for T in (0.0, 85.0)]
    J += [dict(ev='crow_n', q1='bc817', c='typ', T=25.0, r55=4.7e6)]
    bad = 0
    for j, r in zip(J, D.pool(job_event, J)):
        if not D.ok(r): bad += 1; print(f'    {j}: RUN FAILED {r[1][-160:]}'); continue
        print(f"    {j['ev']:11s} Q1 {j['q1']:5s} {j['c']:3s} {j['T']:3.0f} C: LED {r['on'] * 1e3:5.2f} mA | opens {f(r['t_open'], r['tev'])} ms, amplifier moves {f(r['move'])} ms | "
              f"jack {r['jack'] * 1e3:6.2f} mV, amplifier {r['amp'] * 1e3:7.1f} mV | reclosed {'YES' if r['reclosed'] else 'no'}")
    print('=== (cold) from zero volts through the real timer; "still" = what the amplifier has left to settle when the switch closes')
    K = [dict(ev=e, q1='3904', c='typ', T=25.0, r55=r, span=s) for r, s in ((2.2e6, 6.0), (4.7e6, 11.0)) for e in ('together', 'late_p_100', 'late_p_300', 'late_n_100', 'late_n_300')]
    K += [dict(ev='late_n_300', q1='3904', c='max', T=T, r55=2.2e6, span=6.0) for T in (0.0, 85.0)]
    for j, r in zip(K, D.pool(job_cold, K)):
        if not D.ok(r): bad += 1; print(f'    {j}: RUN FAILED {r[1][-160:]}'); continue
        s = lambda x: '  -   ' if x is None else f'{x:6.3f}'
        print(f"    R55 {j['r55'] / 1e6:.1f}M {j['ev']:10s} {j['c']} {j['T']:2.0f} C: MUTE_GO {s(r['go'])} s, closes {s(r['on'])} s | muted: jack {r['muted'] * 1e3:6.3f} mV, amplifier {r['amp']:6.3f} V | detector last out of its window "
              f"{s(r['det'])} s, latched {'YES' if r['latched'] else 'no'} | at the close: jack {r.get('step', 0) * 1e3:6.2f} mV, still {r.get('still', 0) * 1e3:5.2f} mV, standing {r['end'] * 1e3:+6.2f} mV")
    print(f'    {len(J) + len(K)} runs, {bad} failed; wall {time.time() - t0:.0f} s')
