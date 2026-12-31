"""Footprint-symbol links: every symbol in a board's schematic netlist has a footprint with its reference whose path names
it: its sheet's tstamps + the uuid of one of its units, the rule KiCad's Update PCB pairs a footprint with its symbol by
(board_netlist_updater.cpp; the same as NETLIST::GetComponentByPath). A path that names no unit of the symbol on its sheet
is a broken link: Update PCB, pairing by path (its default), would add a second footprint for the symbol and clear the old
one's path, or delete the old one with 'Delete footprints with no symbols' ticked; its tracks stay either way. Parity DRC
doesn't catch it (it pairs footprints with symbols by reference only), so run this after any placement. A path naming
another unit than the one KiCad lists first is linked and printed apart ('first unit moved'): Update PCB writes the
first-listed unit, and KiCad lists a part once, from the first page that holds one of its units, in an order set by the
order that page's R-tree yields them (the larger uuid of the first two first, the smallest last), so a drawing edit on that
page can change it for a part listed with three or more units; re-placing an unrouted board or Update PCB takes the new
one, and KiCad's editor may list another than kicad-cli, depending on the pages it has shown (docs/decisions.md,
2026-11-13). Run with KiCad's Python:
  $KPY tools/check_links.py channel_strip jack_board group group_jack_board master master_jack_board psu jig_master_stub jig_load_board
Each name is a project folder boards/<name>/: <name>.net (exported from <name>.kicad_sch) against <name>.kicad_pcb. Exits non-zero on a break."""
import os, sys
import pcbnew
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verify import sexp, field

ok = True
for name in sys.argv[1:]:
    tree = sexp(open(os.path.join(ROOT, 'boards', name, name + '.net')).read())
    comps = next(c for c in tree[1:] if isinstance(c, list) and c[0] == 'components')
    want = {}                                       # ref -> every unit's full path, the one KiCad lists first first
    for c in comps[1:]:
        ts = next((x for x in c[1:] if isinstance(x, list) and x[0] == 'tstamps'), None)
        sp = next((x for x in c[1:] if isinstance(x, list) and x[0] == 'sheetpath'), None)
        want[field(c, 'ref')] = [(field(sp, 'tstamps') if sp else '/') + t for t in ts[1:]]
    have = {f.GetReference(): f.GetPath().AsString() for f in pcbnew.LoadBoard(os.path.join(ROOT, 'boards', name, name + '.kicad_pcb')).GetFootprints()}
    bad = [r for r in want if have.get(r) not in want[r]]
    moved = sorted(r for r in want if r not in bad and have[r] != want[r][0])
    print(f'{name:18s} {len(want) - len(bad):4d} / {len(want)} symbols linked; board-only: {sorted(r for r in have if r not in want)}'
          + (f'; UNLINKED {bad[:8]}' if bad else '') + (f'; first unit moved (Update PCB re-points): {moved}' if moved else ''))
    ok &= not bad
sys.exit(0 if ok else 1)
