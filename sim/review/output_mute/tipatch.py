"""Patched copy of TI's DRV134.LIB for runs with less than about +/-2.8 V on a DRV135 ('tip' in the output-mute decks).

Why: in the vendor macro (DRV134.LIB, 08JUL2011) each output stage clamps with two fixed 2.8 V sources, VC (V+ - 2.8 V)
and VE (V- + 2.8 V). Below 5.6 V of total supply the two cross, their 1-ohm diodes conduct between them and the macro
drives current out of its V+ pin into its V- pin: +5.8 A at 0 V, +2.9 A at +/-1 V, +0.13 A at +/-2 V; normal (-4.9 mA)
from +/-2.5 V up (found by the round-1 checker of om_track.py, 2026-11-12). So any 'ti' figure taken with less than about
+/-2.8 V on the DRV135 (late-rail standby, the tail of a power-down, a crowbarred rail) is an artefact of the macro,
not the part. The patch replaces the two sources with
    BVC 3 14 V=min(2.8, max(0, (V(3)-V(4))/2-0.05))      BVE 15 4 V=min(2.8, max(0, (V(3)-V(4))/2-0.05))
so they cannot cross; above 5.7 V of total supply the macro is unchanged. The macro's internal bias sources still draw
about 4.8 mA at 0 V of supply (a real part draws nothing), and nothing about a real DRV135 below +/-4.5 V is known: this
only removes the gross artefact.

Licence: TI's models are not in the repository (sim/review/master/models/ is git-ignored). This file builds the patched
copy at run time under sim/review/output_mute/raw/models_tip/ (git-ignored) next to links to the other vendor models.

Use, before importing a deck that reads $TI_MODELS (om_drv.py, om_track.py, om_entry.py, om_shunt.py, om_phones.py):
    import tipatch; os.environ['TI_MODELS'] = tipatch.models_dir()
or from a shell:  TI_MODELS=$(python3 tipatch.py --dir) python3 om_track.py ...
python3 tipatch.py runs a .op supply-current check of both macros against a symmetric supply.
"""
import os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
VENDOR = os.environ.get('TI_MODELS_VENDOR', os.path.join(HERE, '..', 'master', 'models'))
OUT = os.path.join(HERE, 'raw', 'models_tip')
CLAMP = 'V=min(2.8, max(0, (V(3)-V(4))/2-0.05))'


def models_dir():
    """Build raw/models_tip (links to the vendor models, patched DRV134.LIB) and return its path. Safe to call from
    several processes at once (each file is written to a temporary name and renamed)."""
    src = os.path.join(VENDOR, 'DRV134.LIB')
    if not os.path.exists(src):
        raise FileNotFoundError(f"TI's DRV134.LIB not found in {VENDOR} (set TI_MODELS_VENDOR)")
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(VENDOR):
        if f == 'DRV134.LIB':
            continue
        dst = os.path.join(OUT, f)
        if not os.path.lexists(dst):
            try:
                os.symlink(os.path.abspath(os.path.join(VENDOR, f)), dst)
            except FileExistsError:
                pass
    t = open(src, 'rb').read().decode('latin-1')
    t, nc = re.subn(r'(?m)^VC\s+3\s+14\s+DC\s+2\.8\s*?(\r?)$',
                    lambda m: f'* tipatch: clamps may not cross below 5.6 V of supply{m.group(1)}\nBVC 3 14 {CLAMP}{m.group(1)}', t)
    t, ne = re.subn(r'(?m)^VE\s+15\s+4\s+DC\s+2\.8\s*?(\r?)$', lambda m: f'BVE 15 4 {CLAMP}{m.group(1)}', t)
    if (nc, ne) != (1, 1):
        raise RuntimeError(f'DRV134.LIB: expected one VC and one VE clamp source, found {nc} / {ne}: vendor file changed?')
    fd, tmp = tempfile.mkstemp(dir=OUT, prefix='.DRV134.')
    with os.fdopen(fd, 'wb') as f:
        f.write(t.encode('latin-1'))
    os.replace(tmp, os.path.join(OUT, 'DRV134.LIB'))
    return OUT


DECK = """* DRV134 macro: supply-pin currents vs a symmetric supply (inputs grounded, outputs as the master: 22R + 10u to Sense, 10K)
.include {lib}
.param vs=0
VP vp 0 {{vs}}
VN vn 0 {{-vs}}
VIN vin 0 0
X1 von sn 0 vin vn vp sp vop DRV134
RXP vop vopr 22
CVP vopr sp 10u
RXN von vonr 22
CVN vonr sn 10.2u
RRP sp 0 10k
RRN sn 0 10k
.control
set noaskquit
foreach v 0 0.5 1.0 1.5 2.0 2.5 3.0 4.5 17
  alterparam vs=$v
  reset
  op
  echo "VS $v IVP $&i(VP)"
end
quit
.endc
.end
"""


def selftest():
    rows = {}
    for name, lib in (('vendor', os.path.join(VENDOR, 'DRV134.LIB')), ('patched', os.path.join(models_dir(), 'DRV134.LIB'))):
        fd, cir = tempfile.mkstemp(dir=os.path.join(HERE, 'raw'), prefix=f'tipatch_{name}_', suffix='.cir')
        with os.fdopen(fd, 'w') as f:
            f.write(DECK.format(lib=lib))
        out = subprocess.run(['ngspice', '-b', cir], cwd=HERE, capture_output=True, text=True, timeout=120).stdout
        os.remove(cir)
        rows[name] = {float(a): float(b) for a, b in re.findall(r'VS (\S+) IVP (\S+)', out)}
    print('Current out of the DRV134 macro V+ pin (A; negative = normal supply current), inputs grounded:')
    print(f'{"+/-V":>6} {"vendor":>12} {"patched":>12}')
    for v in sorted(rows['vendor']):
        print(f'{v:6.2f} {rows["vendor"][v]:12.4g} {rows["patched"].get(v, float("nan")):12.4g}')


if __name__ == '__main__':
    if sys.argv[1:] == ['--dir']:
        print(models_dir())
    else:
        selftest()
