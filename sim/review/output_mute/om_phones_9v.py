"""The phones amplifiers on +/-9 V (Ruslan's choice of 2027-01-01, proposal docs/proposals/phones_safety_proposal.md): design check before the
schematic is touched.

Run:  cd sim/review/output_mute && python3 om_phones_9v.py > om_phones_9v.out      (OM_JOBS processes, default 4)

Design: R3 / R4 2R2 + C3 / C4 1000u stay on the +/-17 V side; an LM317 and an LM337 after them (180R / 1K1 = 1.25 x 7.11 + I_ADJ x 1K1 = 8.94 V) make
+/-VP; 47u per output. 2K2 in series with each OPA1612 + input (its source, CRS, swings past the new rails). DC detector 590K / 147K -> 294K / 73K2
(same +/-2 V threshold, half the time). +/-VP window on the regulated rails: 68K -> 33K at +VP, 100K -> 73K2 at -VP (trips at +6.1 / -6.1 V, was 9.6 / 9.3).
  level   largest 1 kHz level before clipping (THD 1 %) with the supply as fitted and as proposed, both channels driven
  bass    10 Hz and 15 Hz at full level: the detector's false-trip margin at its fast corner, the rails' sag, heat in the regulators
  supply  the PSU v0.3 events of om_phones_safety.py
  cold    switch-on through the real timer, rails together and 300 ms apart
  stuck   an amplifier output stuck at a rail
  open    R3 / R4 open, a regulator's output dead, a regulator shorted input to output
Regulators: behavioural (dropout 2 V, 1.5 A limit, 20 mohm, reverse diode); amplifiers: behavioural (om_phones2). Every figure is a model estimate.
"""
import os, re, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); os.chdir(HERE)
import om_phones_safety as S, om_phones_only as O           # noqa: E402,F401
import om_phones2 as P2, om_phones3 as P3, om_ctrl as oc, om_design as D   # noqa: E402
VR, VDO, ILIM = 8.94, 2.0, 1.5
W317 = dict(kp=29.4 / 62.4, rpp=33e3 * 29.4e3 / 62.4e3, rn1=27e3, rn2=73.2e3)


def sub(t, a, b, n=1):
    assert t.count(a) == n, (a, t.count(a)); return t.replace(a, b)


def regs(t, bad=None, tbad=0.05):
    """+/-VP from two regulators behind the present 2R2 + 1000u; bad = 'deadp' / 'deadn' (output open) or 'shortp' / 'shortn' (in to out)"""
    for r, a, v, c in (('R3', r'\S+', 'vpp', 'C3'), ('R4', r'\S+', 'vpn', 'C4')):
        t, n = re.subn(rf'^(B?{r} {a}) {v}( |$)(.*)$', lambda m: m[0].replace(v, v + 'r'), t, flags=re.M); assert n == 1, (r, n)
        t, n = re.subn(rf'^{c} {v} ', f'{c} {v}r ', t, flags=re.M); assert n == 1, (c, n)
    on = lambda k: f'*0.5*(1-tanh((time-{tbad})/2e-6))' if bad == 'dead' + k else ''
    L = ['.model DREV D(IS=2e-9 N=1.8 RS=0.5)', 'DRP vpp vppr DREV', 'DRN vpnr vpn DREV', 'COP vpp 0 47u', 'CON vpn 0 47u', 'RLP vpp 0 1280', 'RLN vpn 0 1280',
         f'BRGP vppr vpp I={ILIM}*tanh(max(min({VR},V(vppr)-{VDO})-V(vpp),0)/(0.02*{ILIM})){on("p")}',
         f'BRGN vpn vpnr I={ILIM}*tanh(max(min({VR},-V(vpnr)-{VDO})+V(vpn),0)/(0.02*{ILIM})){on("n")}']
    for k, a, b in (('p', 'vppr', 'vpp'), ('n', 'vpnr', 'vpn')):
        if bad == 'short' + k: L.append(f'BSHT {a} {b} I=(V({a})-V({b}))/0.1*0.5*(1+tanh((time-{tbad})/2e-6))')
    for s in 'lr': t = sub(t, f'RX{s} ina{s} in{s} 1m', f'RX{s} ina{s} inx{s} 1m\nRSI{s} inx{s} in{s}p 2.2k'); t = sub(t, f'RIN{s} in{s} 0 100k', f'RIN{s} inx{s} 0 100k'); t = sub(t, f'C22{s} in{s} 0 22p', f'C22{s} inx{s} 0 22p'); t = sub(t, f'XOP{s} in{s} ', f'XOP{s} in{s}p ')
    return t + '\n' + '\n'.join(L) + '\n' if '\n.end\n' not in t else sub(t, '\n.end\n', '\n' + '\n'.join(L) + '\n.end\n')


_deck2 = P2.deck2
NEW_DET = dict(P3.DESIGN, R1=294e3, R2=73.2e3)


def use(new, bad=None):
    P2.deck2 = (lambda *a: regs(_deck2(*a), bad)) if new else _deck2
    P3.DESIGN = NEW_DET if new else dict(NEW_DET, R1=590e3, R2=147e3)


def window(t):
    t = sub(t, 'RP1 vpp spv 68000.0', 'RP1 vpp spv 33k'); return sub(t, 'RN2 snv vpn 100000.0', 'RN2 snv vpn 73.2k')


def text(ev, rl, vs, cold=False, fail=None, bad=None, T=25.0, corner='typ'):
    use(True); return regs(window(S.text(ev, rl, vs, cold, fail, T, corner)), bad, 0.02).replace('v(vpl)=16.9 v(vnl)=-16.9', 'v(vpl)=8.94 v(vnl)=-8.94')


# ---- level
def job_level(j):
    new, rl = j; use(new); res = []
    def thd(crs):
        d = det('lv', dict(rl=rl), f'SIN(0 {crs} 1k)', .06, 2e-6); t = d['t']; u = np.linspace(.05, .06, 20001)[:-1]; x = np.interp(u, t, d['phjl']); F = np.abs(np.fft.rfft(x)) / 10000
        return F[10], (np.sum(F[20:200:10] ** 2)) ** .5 / F[10], np.abs(x).max()
    lo, hi = .5, 7.0
    for _ in range(9):
        m = (lo + hi) / 2; a, h, p = thd(m)
        if h < .01: lo = m; res = dict(a=a, p=p, m=m)
        else: hi = m
    return res


def det(tag, p, stim, tstop, step, cv=None, fac=(1., 1.), fail=None):
    DD = P3.DESIGN; L = P3.ladder(DD['vth'], DD['R1'], DD['R2'])
    cv = cv or P3.thresholds(DD['R1'], DD['R2'], *L, tol=0, vref_tol=0, vio=0, ib=0, detail=True)['hmin'][2]
    return P3.det_run(f'p9{tag}{os.getpid()}', cv, fac, dict(out='ssr', det=True, fail=fail), dict(P3.TLP, **p), tstop, stim=stim, tstep=step)


def job_bass(j):
    new, nm, f, n, rl = j; use(new); DD = P3.DESIGN; th = P3.thresholds(DD['R1'], DD['R2'], *P3.ladder(DD['vth'], DD['R1'], DD['R2']), detail=True); cv = th['hmin'][2]
    d = det('bs', dict(rl=rl), P3.pwl_burst_sq(9.57, f, n, .1) if n else P3.pwl_halfsq(9.57, .1, .5 / f), 1.6, 50e-6, cv, (.9 * .8 * .92, .9 * .9 * .92))
    a = cv['r2'] / (cv['r1'] + cv['r2']); t = d['t']; b = float(d['sdl'][(t > .05) & (t < .095)].mean())
    return dict(exc=float((d['sdl'] - b).max() / a), lvl=(cv['vh'] - b) / a, flt=float(d['flt'].max()), pk=float(np.abs(d['phjl']).max()), vpp=float(d['vpp'][t > .05].min()), vpn=float(d['vpn'][t > .05].max()))


def job_stuck(j):
    fk, rl, slow = j; use(True); DD = P3.DESIGN; L = P3.ladder(DD['vth'], DD['R1'], DD['R2'])
    if slow: cv = P3.thresholds(DD['R1'], DD['R2'], *L, detail=True)['hmax' if fk[3] == 'p' else 'lmax'][2]; fac, part = (1.122, 1.122), P3.TLPMAX
    else: cv = None; fac, part = (1., 1.), P3.TLP
    d = det('sk', dict(part, rl=rl, tfail=.05), None, .5, 50e-6, cv, fac, fk); t = d['t']; to = P3.first_t(t, d['ssf'] < 1e-4); m = (t >= .05) & (t <= to)
    return dict(pk=float(np.abs(d['phjl'][m]).max()), dc=float(np.abs(d['phjl'][m]).mean()), open=to - .05, e=float(np.trapezoid(d['phjl'][m] ** 2, t[m]) / rl))


def job_supply(j):
    ev, rl, vs, T, c = j; keep = S.text
    S.text = lambda ev, rl, vs, T=25.0, corner='typ': text9(ev, rl, vs, T, corner)
    try: return S.job_supply(j)
    finally: S.text = keep


_stext = S.text
def text9(ev, rl, vs, T, corner):
    k, S.text = S.text, _stext
    try: return text(ev, rl, vs, T=T, corner=corner)
    finally: S.text = k


def job_cold(j):
    D.calibrate(); ev, fail = j; d = D.run_faults(text(ev, 32, 0.0, True, fail), f'p9c{ev}{fail}', 4.2, 50e-6); t = d['t']; x = np.maximum(d['xl'], d['xr']); k = np.where((x > .5) & (t > .05))[0]
    jk = np.maximum(np.abs(d['phjl']), np.abs(d['phjr'])); on = float(t[k[0]]) if len(k) else None
    return dict(on=on, muted=float(jk[t < (on or 9)].max()), pk=float(jk.max()), vp=(float(d['vpp'][-1]), float(d['vpn'][-1])))


def job_open(j):
    D.calibrate(); what, rl, vs = j; r = what in ('r3', 'r4')
    d = D.run_faults(text(None, rl, vs, fail=what if r else None, bad=None if r else what).replace('tfail=0.0', 'tfail=0.02'), f'p9o{what}{rl}{vs > 0}', 1.2, 50e-6)
    t = d['t']; q = D.latch_summary(d, .02); w = t >= .02; to = q['t_open']; pre = (t > .01) & (t < .0199); g = np.maximum(np.abs(d['phjl']), np.abs(d['phjr']))
    return dict(open=to and to - .02, pre=float(g[pre].max()), pk=float(g[w].max()), vp=(float(d['vpp'][-1]), float(d['vpn'][-1])), re=q['reclosed'])


if __name__ == '__main__':
    sys.stdout.reconfigure(line_buffering=True); t0 = time.time(); what = sys.argv[1:] or ['level', 'bass', 'supply', 'cold', 'stuck', 'open']; n = bad = 0; D.calibrate()
    ms = lambda x: '   never' if x is None else f'{x * 1e3:8.2f}'; DB = 0.7746
    def run(fn, J):
        global n, bad
        for j, r in zip(J, D.pool(fn, J)):
            n += 1
            if not D.ok(r): bad += 1; print(f'    {j}: RUN FAILED {r[1][-200:]}'); continue
            yield j, r
    print(f'om_phones_9v.py, {time.strftime("%Y-%m-%d")}')
    if 'level' in what:
        print('=== (level) 1 kHz, PHONES at the top, both channels, THD 1 %, buses +/-17 V'); R = {}
        for (new, rl), r in run(job_level, [(k, rl) for rl in (16, 32, 64, 300) for k in (0, 1)]):
            a, p, m = r['a'], r['p'], r['m']; R[new, rl] = a; print(f"    {rl:3d} ohm {'+/-8.94 V' if new else '+/-17 V  '}: {a / 2 ** .5:5.2f} V rms, peak {p:5.2f} V, {a * a / 2 / rl * 1e3:6.0f} mW, CRS {20 * np.log10(m / 2 ** .5 / DB):+5.1f} dBu" + (f", change {20 * np.log10(a / R[0, rl]):+5.1f} dB" if new else ''))
    if 'bass' in what:
        print('=== (bass) square bursts, 2x overdriven, detector at its fast corner (excursion must stay under the trip level)')
        for (new, nm, f, k, rl), r in run(job_bass, [(w, *c) for c in (('10 Hz half cycle', 10, 0, 300), ('10 Hz half cycle', 10, 0, 32), ('15 Hz x 20.5', 15, 20, 300), ('15 Hz x 20.5', 15, 20, 32), ('15 Hz x 20.5', 15, 20, 16)) for w in (0, 1)]):
            print(f"    {'+/-8.94 V' if new else '+/-17 V  '} {nm:16s} {rl:3d} ohm: jack {r['pk']:5.2f} V, excursion {r['exc']:5.2f} of {r['lvl']:5.2f} V ({r['exc'] / r['lvl'] * 100:3.0f} %), false trip {'YES' if r['flt'] > .1 else 'no'}, rails down to {r['vpp']:5.2f} / {r['vpn']:6.2f} V")
    if 'supply' in what:
        print('=== (supply) PSU v0.3 events')
        J = [(e[0], rl, vs, 25., 'typ') for e in S.EV if 'up' not in e[0] for rl in (32, 300) for vs in (0., .7746 * 2 ** .5)] + [(e, 32, 0., T, 'max') for e in ('p3_sh_a', 'p3_sh_b') for T in (0., 84.)]
        if 'half0' in what or 'half1' in what: J = J['half1' in what::2]
        for j, r in run(job_supply, J):
            print(f"    {S.WHAT[j[0]]:36s} {j[1]:3d} ohm {'0 dBu' if j[2] else 'quiet'} {j[4]} {j[3]:2.0f} C: opens {ms(r['open'])} ms, amplifier moves {ms(r['move']) if not j[2] else '    -   '} ms | jack {r['pk'] * 1e3:7.1f} mV (before {r['before'] * 1e3:7.1f}), after {ms(r['after'])} mV | reclosed {'YES' if r['re'] else 'no'}")
    if 'cold' in what:
        print('=== (cold) switch-on, 32 ohm')
        for j, r in run(job_cold, [('p3_up', None), ('p3_up_a', None), ('p3_up_b', None), ('p3_up', 'u27p_l'), ('p3_up', 'u27n_l')]):
            print(f"    {S.WHAT[j[0]]:36s} {j[1] or 'healthy':8s}: closes {'never' if r['on'] is None else '%.2f s' % r['on']}, jack while muted {r['muted'] * 1e3:6.2f} mV, peak {r['pk'] * 1e3:7.2f} mV, rails {r['vp'][0]:5.2f} / {r['vp'][1]:6.2f} V")
    if 'stuck' in what:
        print('=== (stuck) an amplifier output goes to a rail')
        for j, r in run(job_stuck, [(k, rl, s) for k in ('u27p_l', 'u27n_l', 'u26p_l', 'u26n_l') for rl in (16, 32, 64, 300) for s in (0, 1)]):
            print(f"    {j[0][:3].upper()} to {'+' if j[0][3] == 'p' else '-'}VP {j[1]:3d} ohm {'slowest' if j[2] else 'nominal'}: peak {r['pk']:5.2f} V, mean {r['dc']:5.2f} V = {r['dc'] ** 2 / j[1]:5.2f} W for {r['open'] * 1e3:5.1f} ms, E {r['e']:5.3f} J")
    if 'open' in what:
        print('=== (open) a failed part in the phones supply')
        for j, r in run(job_open, [(w, rl, vs) for w in ('r3', 'r4', 'deadp', 'deadn', 'shortp', 'shortn') for rl, vs in ((32, 0.), (32, 1.095), (300, 0.))]):
            print(f"    {j[0]:7s} {j[1]:3d} ohm {'0 dBu' if j[2] else 'quiet'}: opens {ms(r['open'])} ms, jack {r['pk'] * 1e3:7.1f} mV (before {r['pre'] * 1e3:7.1f}), rails at the end {r['vp'][0]:5.2f} / {r['vp'][1]:6.2f} V, reclosed {'YES' if r['re'] else 'no'}")
    print(f'    {n} runs, {bad} failed; wall {time.time() - t0:.0f} s')
