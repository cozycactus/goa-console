#!/usr/bin/env python3
"""Worst-phase search for the output-mute decks (2026-11-13; revised the same day after an independent review).

Many results depend on where in the programme's cycle an event lands: a dip, the un-mute, a crowbar, the mains
switch-on. A fixed sweep of N phases costs N runs and misses the worst case by up to half its grid spacing.
worst_phase() looks for the maximum of a periodic metric with a bracketed search instead:

  1. a coarse grid of `coarse` phases over one period (run `workers` at a time), plus any `known` points;
  2. around the best point seen, inside its bracket (its nearest good neighbours, at most one grid step away),
     Brent-style steps: the vertex of the parabola through the best point and its two neighbours, plus a
     golden-section step into the larger half (when the parabola is unusable, or as a second candidate when
     workers >= 2, so two runs proceed together);
  3. a refine stops when the bracket is narrower than `tol` degrees ("tol"), when the parabola predicts a gain below
     `rtol` x the span of the values seen ("rtol"), when its share of `max_evals` is spent ("budget"), or when no
     candidate is left ("blocked").

With second=True the best local maximum of the grid that is not the best point's cell or its neighbour is refined
as well; each refine gets half of the runs left, and the larger result wins. The result is never below the best value
already seen (grid, known points or refines).

metric(phase_deg) returns a number, larger = worse. None, NaN, +/-inf or an exception mark a failed run: it is logged,
never chosen, and the search brackets on the good points around it. A one-element array is accepted; any other
non-scalar raises TypeError. metric is called from worker threads when workers > 1, so it must be thread-safe (the
decks' run() functions are when each phase gets its own tag for its raw files).

Returns a dict: phase, value, runs (metric calls made here), curve (sorted (phase, value) of every point, known
included; NaN = failed), bracket (deg, of the winning refine), stop (its reason), converged (stop in tol / rtol).

How to use it:
  - period=180 for a metric that does not depend on the programme's sign (it halves the search and is much less
    sensitive to noise: 1 % noise on |cos| gave a 24 % worst case at period 360 and 1.9 % at period 180);
  - workers=1 is more accurate per run (one sequential Brent step instead of two parallel candidates); workers=2
    halves the wall time;
  - not for threshold-type metrics (zero over most of the cycle, e.g. "time above 10 mV"): when the coarse grid reads
    all zeros the search stays in one bracket and can miss the event; a fixed sweep is safer there.
Measured by the self-test (200 random peak positions per curve; error = 1 - found / true maximum, mean / worst; the
fixed sweeps use the same number of runs as the search, and twice as many):

  curve                           search (runs)            fixed, same runs     fixed, twice the runs
  |cos|                           0.002 / 0.008 % (8)      2.8 / 7.6 %          0.74 / 2.4 %
  |cos|, period 180, coarse 3     0.004 / 0.019 % (6.2)    1.1 / 4.9 %          0.29 / 1.2 %
  cos + offset                    0.003 / 0.013 % (8)      1.8 / 6.3 %          0.50 / 1.6 %
  half-wave + 2nd harmonic        0.39 / 1.4 % (8)         4.6 / 13.9 %         1.3 / 4.5 %
  asymmetric peak (30 / 80 deg)   0.84 / 3.1 % (8)         5.4 / 15.1 %         1.3 / 4.1 %
  narrow peak, 12 deg (*)         0.23 / 2.4 % (11.8)      35 / 93 %            12 / 37 %
  two peaks, 1.0 and 0.9 (*)      3.1 / 11 % (12)          10.6 / 30 %          3.0 / 8.5 %
  (*) coarse 6, max_evals 12, second=True.
So for smooth single peaks it matches a fixed sweep of far more than twice its runs; for two peaks it matches a fixed
sweep of about twice its runs. With 15 % of runs failing (|cos|, period 180) the mean error is 0.7 % but the worst
41 %: when runs fail, look at the returned curve. An independent review (2026-11-13) found and confirmed the fixes of
eleven defects of the first version (second-peak budget, failed runs as bracket ends, off-grid known points, the
converged flag, rtol against an offset, exceptions, non-scalar returns, duplicate known keys, key rounding, a
non-repeatable self-test, coarse validation); the self-test asserts each of them.

Self-test: python3 om_phase.py   (numpy only, no ngspice; deterministic).
"""
import math
import numbers
import concurrent.futures as cf

GOLD = (3.0 - math.sqrt(5.0)) / 2.0   # 0.381966: golden-section fraction
NAN = float('nan')


def _vertex(x1, f1, x2, f2, x3, f3):
    """Abscissa of the vertex of the parabola through three points (x1 < x2 < x3), or None if degenerate."""
    d = (x2 - x1) * (f2 - f3) - (x2 - x3) * (f2 - f1)
    if d == 0 or not math.isfinite(d):
        return None
    n = (x2 - x1) ** 2 * (f2 - f3) - (x2 - x3) ** 2 * (f2 - f1)
    x = x2 - 0.5 * n / d
    return x if math.isfinite(x) else None


def _parab(x, x1, f1, x2, f2, x3, f3):
    """The Lagrange parabola through the three points, evaluated at x."""
    return (f1 * (x - x2) * (x - x3) / ((x1 - x2) * (x1 - x3)) +
            f2 * (x - x1) * (x - x3) / ((x2 - x1) * (x2 - x3)) +
            f3 * (x - x1) * (x - x2) / ((x3 - x1) * (x3 - x2)))


class _Evaluator:
    """Runs the metric at wrapped phases, caches every value (NaN = failed run), counts the runs made here."""

    def __init__(self, metric, period, workers, log, known=None):
        self.metric, self.period, self.workers, self.log = metric, float(period), max(1, int(workers)), log
        self.p6 = round(self.period, 6)
        self.cache = {}
        self.runs = 0
        for ph, v in (known or []):
            k, v = self.key(ph), self.clean(v, ph)
            old = self.cache.get(k)
            if old is None or (math.isfinite(v) and (not math.isfinite(old) or v > old)):
                self.cache[k] = v           # duplicates keep the largest good value

    def key(self, ph):
        k = round(ph % self.period, 6)
        return 0.0 if k >= self.p6 else k

    def clean(self, v, ph):
        if v is None:
            return NAN
        if isinstance(v, bool) or not isinstance(v, numbers.Real):
            try:
                import numpy as np
                a = np.asarray(v, dtype=float)
            except (TypeError, ValueError):
                raise TypeError(f'metric returned {type(v).__name__} at phase {ph}: not a number') from None
            if a.size != 1:
                raise TypeError(f'metric returned {a.size} values at phase {ph}: expected one number')
            v = a.reshape(-1)[0]
        v = float(v)
        if math.isinf(v) and self.log:
            self.log(f'  phase {ph:8.3f} deg: {v} (counted as a failed run)')
        return v if math.isfinite(v) else NAN

    def _call(self, k):
        try:
            return self.metric(k), None
        except Exception as e:      # a failed run, not the end of the search
            return None, e

    def get(self, phases):
        todo, seen = [], set()
        for ph in phases:
            k = self.key(ph)
            if k not in self.cache and k not in seen:
                seen.add(k)
                todo.append(k)
        if todo:
            if self.workers > 1 and len(todo) > 1:
                with cf.ThreadPoolExecutor(max_workers=min(self.workers, len(todo))) as ex:
                    res = list(ex.map(self._call, todo))
            else:
                res = [self._call(k) for k in todo]
            for k, (v, err) in zip(todo, res):
                self.runs += 1
                if err is not None:
                    self.cache[k] = NAN
                    if self.log:
                        self.log(f'  phase {k:8.3f} deg: failed: {err!r}')
                    continue
                self.cache[k] = v = self.clean(v, k)
                if self.log:
                    self.log(f'  phase {k:8.3f} deg: {v:.6g}')
        return [self.cache[self.key(ph)] for ph in phases]


def _refine(ev, m, h, tol, rtol, end, span):
    """Maximise around m inside [m - h, m + h] (unwrapped phases) until ev.runs reaches `end`.
    Returns (phase, value, bracket width, stop reason)."""
    pts = {}
    for k, v in ev.cache.items():                     # seed with every point already known inside the bracket
        for x in (k - ev.period, k, k + ev.period):
            if m - h - 1e-9 <= x <= m + h + 1e-9:
                pts[x] = v

    def look(xs):
        for x, v in zip(xs, ev.get(xs)):
            pts[x] = v

    lo, hi = m - h, m + h
    look([lo, m, hi])
    while True:
        allx = sorted(x for x in pts if lo - 1e-9 <= x <= hi + 1e-9)
        good = [x for x in allx if math.isfinite(pts[x])]
        if not good:
            return None, NAN, hi - lo, 'blocked'
        xm = max(good, key=lambda x: pts[x])
        k = good.index(xm)
        xa = good[k - 1] if k > 0 else lo           # brackets end at good points, or at the old bracket end
        xb = good[k + 1] if k < len(good) - 1 else hi
        lo, hi = xa, xb
        width = hi - lo
        if width <= tol:
            return xm, pts[xm], width, 'tol'
        fa, fb = pts.get(xa, NAN), pts.get(xb, NAN)
        xv = None
        if math.isfinite(fa) and math.isfinite(fb) and xa < xm < xb:
            xv = _vertex(xa, fa, xm, pts[xm], xb, fb)
            if xv is not None and not xa < xv < xb:
                xv = None
            if xv is not None and width <= 8 * tol and \
                    _parab(xv, xa, fa, xm, pts[xm], xb, fb) - pts[xm] <= rtol * span:
                return xm, pts[xm], width, 'rtol'        # the parabola predicts nothing worth a run
        if ev.runs >= end:
            return xm, pts[xm], width, 'budget'

        def place(x, others):
            """x if it is clear of every point; a candidate blocked only by a failed point moves half-way from that
            point towards xm."""
            if min(abs(x - y) for y in others) > tol / 4:
                return x
            blk = min(others, key=lambda y: abs(x - y))
            if not math.isfinite(pts.get(blk, 0.0)):
                x2 = 0.5 * (blk + xm)
                if xa < x2 < xb and min(abs(x2 - y) for y in others) > tol / 4:
                    return x2
            return None

        cands = []
        if xv is not None:
            xv = place(xv, allx)
            if xv is not None:
                cands.append(xv)
        xg = xm - GOLD * (xm - xa) if (xm - xa) >= (xb - xm) else xm + GOLD * (xb - xm)
        if not cands or ev.workers >= 2:
            xg = place(xg, allx + cands)
            if xg is not None:
                cands.append(xg)
        if not cands:
            return xm, pts[xm], width, 'blocked'
        look(cands[:max(1, min(ev.workers, end - ev.runs))])


def worst_phase(metric, period=360.0, coarse=4, tol=3.0, rtol=0.003, max_evals=8, workers=2, known=None,
                second=False, second_frac=0.0, log=None):
    """Find the phase (deg) that maximises metric over one period (see the module docstring)."""
    if not 2 <= int(coarse) <= int(max_evals):
        raise ValueError(f'need 2 <= coarse <= max_evals (got coarse={coarse}, max_evals={max_evals})')
    ev = _Evaluator(metric, period, workers, log, known)
    h = ev.period / coarse
    grid = [i * h for i in range(coarse)]
    gv = ev.get(grid)

    def failed(stop):
        return dict(phase=None, value=NAN, runs=ev.runs, curve=sorted(ev.cache.items()), bracket=ev.period,
                    stop=stop, converged=False)

    fin = {k: v for k, v in ev.cache.items() if math.isfinite(v)}
    if not fin and ev.runs + coarse <= max_evals:     # the whole grid failed: try it once shifted by half a step
        grid = [g + h / 2 for g in grid]
        gv = ev.get(grid)
        fin = {k: v for k, v in ev.cache.items() if math.isfinite(v)}
    if not fin:
        return failed('blocked')
    vmax, vmin = max(fin.values()), min(fin.values())
    span = vmax - vmin if vmax > vmin else max(abs(vmax), 1e-30)
    kbest = max(fin, key=fin.get)                     # the best of grid and known points
    starts = [kbest]
    if second:
        neg = float('-inf')
        g = [v if math.isfinite(v) else neg for v in gv]
        ib = int(round((kbest - grid[0]) / h)) % coarse
        loc = [(g[i], i) for i in range(coarse)
               if (i - ib) % coarse not in (0, 1, coarse - 1) and g[i] > neg
               and g[i] >= g[(i - 1) % coarse] and g[i] >= g[(i + 1) % coarse]
               and g[i] - vmin >= second_frac * (vmax - vmin)]
        if loc:
            starts.append(grid[max(loc)[1]])
    res = []
    for j, s in enumerate(starts):
        end = ev.runs + (max_evals - ev.runs) // (len(starts) - j)
        r = _refine(ev, s, h, tol, rtol, end, span)
        if r[0] is not None:
            res.append(r)
    if not res:
        return failed('blocked')
    x, v, w, why = max(res, key=lambda r: r[1])
    fin = {k: v2 for k, v2 in ev.cache.items() if math.isfinite(v2)}
    kb = max(fin, key=fin.get)
    if fin[kb] > v:                                   # never below the best value already seen
        x, v = kb, fin[kb]
    return dict(phase=ev.key(x), value=v, runs=ev.runs, curve=sorted(ev.cache.items()), bracket=w, stop=why,
                converged=why in ('tol', 'rtol'))


# ----------------------------------------------------------------------------------------------- self-test


def _selftest():
    import numpy as np
    rng = np.random.default_rng(20261113)

    def w180(d):
        return (d + 180.0) % 360.0 - 180.0

    def c(d):
        return math.cos(math.radians(d))

    curves = {
        '|cos| (coupler tail, contact onto a sine)': (lambda p, p0: abs(c(p - p0)), dict()),
        '|cos|, period 180': (lambda p, p0: abs(c(p - p0)), dict(period=180.0, coarse=3)),
        'cos + offset (one smooth peak)': (lambda p, p0: 0.3 + c(p - p0), dict()),
        'half-wave onset + 2nd harmonic': (lambda p, p0: max(0.0, c(p - p0)) ** 1.5 +
                                           0.2 * max(0.0, math.cos(math.radians(2 * (p - p0)) + 0.7)), dict()),
        'asymmetric peak (30 / 80 deg)': (lambda p, p0: math.exp(-(w180(p - p0) / (30.0 if w180(p - p0) > 0
                                                                                   else 80.0)) ** 2), dict()),
        'narrow peak (12 deg)': (lambda p, p0: math.exp(-(w180(p - p0) / 12.0) ** 2),
                                 dict(coarse=6, max_evals=12, second=True)),
        'two peaks, 1.0 and 0.9': (lambda p, p0: math.exp(-(w180(p - p0) / 25.0) ** 2) +
                                   0.9 * math.exp(-(w180(p - p0 - 150.0) / 25.0) ** 2),
                                   dict(coarse=6, max_evals=12, second=True)),
    }
    dense = np.arange(0.0, 360.0, 0.05)
    n = 200
    print('worst_phase self-test: 200 random peak positions per curve; error = 1 - found / true maximum')
    print(f"{'curve':42s} | {'search: mean / worst error, runs':36s} | fixed sweep, same runs | twice the runs")
    for name, (fn, kw) in curves.items():
        errs, runs, ef, e2 = [], [], [], []
        per = kw.get('period', 360.0)
        for _ in range(n):
            p0 = float(rng.uniform(0, 360))
            true = max(fn(float(p), p0) for p in dense)
            r = worst_phase(lambda p: fn(p, p0), **kw)
            errs.append(1 - r['value'] / true)
            runs.append(r['runs'])
            ef.append(1 - max(fn(p, p0) for p in np.linspace(0, per, r['runs'], endpoint=False)) / true)
            e2.append(1 - max(fn(p, p0) for p in np.linspace(0, per, 2 * r['runs'], endpoint=False)) / true)
        print(f'{name:42s} | {np.mean(errs) * 100:6.3f} / {np.max(errs) * 100:6.3f} %, {np.mean(runs):4.1f} runs    '
              f'| {np.mean(ef) * 100:5.2f} / {np.max(ef) * 100:5.2f} %        | '
              f'{np.mean(e2) * 100:5.2f} / {np.max(e2) * 100:5.2f} %')

    # failed runs: 15 % of phases fail, decided by a hash of the phase (deterministic with any number of workers)
    def fails(p, p0):
        return (hash((round(p, 3), round(p0, 3))) % 1000003) / 1000003.0 < 0.15
    errs, none = [], 0
    for _ in range(n):
        p0 = float(rng.uniform(0, 360))
        r = worst_phase(lambda p: None if fails(p, p0) else abs(c(p - p0)), period=180.0, coarse=3)
        if r['phase'] is None:
            none += 1
        else:
            errs.append(1 - r['value'])
    print(f'|cos| (period 180) with 15 % failed runs: no result in {none} / {n}; error mean '
          f'{np.mean(errs) * 100 if errs else float("nan"):.3f} %, worst {np.max(errs) * 100 if errs else float("nan"):.3f} %')

    # refining a finished 6-point sweep without re-running it
    p0 = 77.0
    known = [(p, abs(c(p - p0))) for p in range(0, 360, 60)]
    r = worst_phase(lambda p: abs(c(p - p0)), known=known, coarse=6)
    print(f'refine a known 6-point sweep (peak at 77 / 257 deg): found {r["phase"]:.2f} deg, value {r["value"]:.5f}, '
          f'{r["runs"]} new runs (the sweep alone read {max(v for _, v in known):.5f}); stop {r["stop"]}')

    # regressions from the review (2026-11-13), each must hold
    r = worst_phase(lambda p: 0.3 + c(p - 123.4), workers=1)
    assert abs(r['phase'] - 123.4) < 2.0 and r['value'] > 1.2995, r
    r = worst_phase(lambda p: abs(c(p - 33.0)), period=180.0, coarse=3)
    assert abs(r['phase'] - 33.0) < 2.0 and r['value'] > 0.9995, r
    two = lambda p: math.exp(-(w180(p - 100) / 25) ** 2) + 0.9 * math.exp(-(w180(p - 250) / 25) ** 2)
    r = worst_phase(two, coarse=6, max_evals=12, second=True)
    assert r['value'] > 0.98, ('B1 second peak', r['phase'], r['value'])
    r = worst_phase(lambda p: None if 62 < p < 66 else c(p - 60), workers=1, max_evals=10)
    assert r['value'] > 0.999, ('B2 failed band', r['phase'], r['value'])
    r = worst_phase(lambda p: c(p - 45), known=[(45.0, 1.0)], max_evals=4)
    assert r['value'] == 1.0 and r['phase'] == 45.0, ('B3 known off-grid', r)
    r = worst_phase(lambda p: abs(c(p)), period=180, known=[(0, 0.5), (180, NAN)])
    assert dict(r['curve'])[0.0] == 0.5, ('B8 duplicate known', r['curve'])
    calls = []

    def boom(p):
        calls.append(p)
        if 40 < p < 100 and abs(p - 90) > 1e-9:
            raise RuntimeError('ngspice failed')
        return c(p - 70)
    r = worst_phase(boom)
    assert r['phase'] is not None and r['runs'] == len(calls), ('B6 exception', r)
    r = worst_phase(lambda p: np.array([c(p - 100)]))
    assert r['value'] > 0.999, ('B7 one-element array', r)
    try:
        worst_phase(lambda p: [1.0, 2.0])
        raise AssertionError('B7: a list of two values must raise TypeError')
    except TypeError:
        pass
    n2 = []
    worst_phase(lambda p: (n2.append(p), math.cos(p - 5.3))[1], period=2 * math.pi, coarse=6, max_evals=6, tol=0.05)
    assert len(n2) <= 6, ('B9 period 2 pi', len(n2))
    for bad in (dict(coarse=1), dict(coarse=0), dict(coarse=10, max_evals=8)):
        try:
            worst_phase(lambda p: c(p), **bad)
            raise AssertionError(f'B11: {bad} must raise ValueError')
        except ValueError:
            pass
    r = worst_phase(lambda p: 17.0 + 0.1 * math.exp(-(w180(p - 97.3) / 12) ** 2), coarse=6, max_evals=12, second=True)
    assert (r['value'] - 17.0) / 0.1 > 0.95, ('B5 offset', r['phase'], r['value'])
    r = worst_phase(lambda p: c(p - 90))
    assert r['value'] == 1.0 and r['converged'], ('B4 converged flag on an exact grid peak', r['stop'], r['bracket'])
    print('regression assertions passed (B1-B9, B11)')


if __name__ == '__main__':
    _selftest()
