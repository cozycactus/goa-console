"""Stability of the phones composites of master v0.17 (+/-8.94 V, 2K2 into each + input, 22p at the pin), from the netlist as drawn.

Run:  cd sim/review/output_mute && python3 om_phones_9v_stab.py > om_phones_9v_stab.out     (TI's OPA161x model and the fitted LME49600 macro, the
former not in the repository; the macro is fitted to +/-15 V curves, the data sheet has none at +/-9 V, so the bench still has to confirm)
Second table: the 22p in front of the 2K2 instead (C141 / C148 on the 100K's node), why it may not be moved back: the + pin then floats at HF and follows the
- pin through the OPA1612's input capacitance. Master v0.16 (+/-17 V, no 2K2) had 75.8 deg worst, 0.52 dB, in the same cases.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); MD = os.path.join(HERE, '..', 'master'); sys.path.insert(0, MD); os.chdir(MD)
import om_phones_stab as S, masterdeck as M                 # noqa: E402
from mstab import run_config                                # noqa: E402
from concurrent.futures import ProcessPoolExecutor          # noqa: E402


def job(j):
    far, pot, ld = j; c = S.variant_cfg('A')
    if far: c['pinmove'].update({('C141', '1'): M.pins_fix[('R129', '1')], ('C148', '1'): M.pins_fix[('R133', '1')]})
    return run_config(f'p9s{far}{pot}{ld}'.replace('.', 'p'), dict(c, pos={'RV6': pot, 'RV5': .75}, phones=S.LOADS[ld]), ['U26A', 'U26B'])


if __name__ == '__main__':
    assert M.RAILS['+VP'] == 8.94 and M.pins_fix[('C141', '1')] == M.pins_fix[('U26', '3')] != M.pins_fix[('R129', '1')]
    J = [(0, p, l) for p in S.POTS for l in S.LOADS] + [(1, p, '32R_220p') for p in S.POTS]; W = {}
    with ProcessPoolExecutor(int(os.environ.get('OM_JOBS', '4'))) as ex:
        for (k, p, l), r in zip(J, ex.map(job, J)):
            for u in ('U26A', 'U26B'):
                x = r[u]; n = '22p before the 2K2' if k else 'as drawn          '
                if 'err' in x: print(f'{n} pot {p:4.2f} {l:10s} {u}: FAILED {x["err"]}', flush=True); continue
                print(f"{n} pot {p:4.2f} {l:10s} {u}: margin {x['pm']:5.1f} deg at {x['fc']:5.2f} MHz, closed-loop peak {x['clpk']:5.2f} dB", flush=True)
                if k not in W or x['pm'] < W[k][0]: W[k] = (x['pm'], f'{u} pot {p} {l}')
    print('worst:', {('22p before the 2K2' if k else 'as drawn'): v for k, v in W.items()})
