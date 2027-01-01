"""Stability of the phones composites on +/-9 V with 2K2 in series with each + input, against the board as drawn (master v0.16, +/-17 V).

Run:  cd sim/review/output_mute && python3 om_phones_9v_stab.py > om_phones_9v_stab.out     (TI's OPA161x model and the fitted LME49600 macro, neither
in the repository; the macro is fitted to +/-15 V curves, the data sheet has none at +/-9 V, so the bench still has to confirm)
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); MD = os.path.join(HERE, '..', 'master'); sys.path.insert(0, MD); os.chdir(MD)
import om_phones_stab as S, masterdeck as M                 # noqa: E402
from mstab import run_config                                # noqa: E402
from concurrent.futures import ProcessPoolExecutor          # noqa: E402


def job(j):
    new, pot, ld = j; c = S.variant_cfg('A'); M.RAILS.update({'+VP': 8.94, '-VP': -8.94} if new else {'+VP': 16.8, '-VP': -16.8})
    if new:
        for s, pin in (('L', '3'), ('R', '5')):
            n = M.pins_fix[('U26', pin)]; c['pinmove'][('U26', pin)] = f'PHX_{s}'; c['extra'] = c['extra'] + [(f'RSI_{s}', n, f'PHX_{s}', '2.2k')]
    return run_config(f'p9s{new}{pot}{ld}'.replace('.', 'p'), dict(c, pos={'RV6': pot, 'RV5': .75}, phones=S.LOADS[ld]), ['U26A', 'U26B'])


if __name__ == '__main__':
    J = [(k, p, l) for p in S.POTS for l in S.LOADS for k in (0, 1)]; W = {}
    with ProcessPoolExecutor(int(os.environ.get('OM_JOBS', '4'))) as ex:
        for (k, p, l), r in zip(J, ex.map(job, J)):
            for u in ('U26A', 'U26B'):
                x = r[u]; n = '+/-8.94 V, 2K2' if k else '+/-17 V       '
                if 'err' in x: print(f'{n} pot {p:4.2f} {l:10s} {u}: FAILED {x["err"]}', flush=True); continue
                print(f"{n} pot {p:4.2f} {l:10s} {u}: margin {x['pm']:5.1f} deg at {x['fc']:5.2f} MHz, closed-loop peak {x['clpk']:5.2f} dB", flush=True)
                if k not in W or x['pm'] < W[k][0]: W[k] = (x['pm'], f'{u} pot {p} {l}')
    print('worst:', {('+/-8.94 V' if k else '+/-17 V'): v for k, v in W.items()})
