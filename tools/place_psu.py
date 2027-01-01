"""Component placement for the PSU regulator board (psu_spec.md v0.3). Placement only: no copper.
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 tools/place_psu.py
+V rail on the left half, -V rail on the right; MOSFETs and SCRs in a row on the top edge with their tabs
1.68 mm proud of the edge (through the PSU case's front panel onto the heatsink) (insulating pads: the tabs sit at the raw supplies, +V and 0 V); DC inputs, earth and the
7-way output on the bottom edge with their wire openings outwards. Engine: placer.py."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from placer import place, PROJ

W, H = 120.0, 60.0
# TO-220 vertical: tab side 3.44 mm behind pin 1 in KiCad's outline (2.0-2.8 on the real parts: the leads are pre-bent about 1 mm). The tabs stand 1.68 mm proud of the board edge (docs/proposals/psu_case_proposal.md,
# 2026-10-26): with the edge 0.3 mm inside the 1.63 mm front panel, they reach the heatsink through a 0.25 mm pad
OVERHANG = 1.68
TOP = 3.44 - OVERHANG
BOT = H - 0.8 - 5.2                   # MKDS at 0: the wire openings are on the side 4.6 mm from the pins (the other is 5.2); pin 1 on the left
fix = {'Q1': (12, TOP, 0, 'F'), 'Q4': (36, TOP, 0, 'F'),          # +V MOSFET, +V crowbar SCR
       'Q5': (72, TOP, 0, 'F'), 'Q8': (96, TOP, 0, 'F'),          # -V MOSFET, -V crowbar SCR
       'J1': (11.92, BOT, 0, 'F'), 'J4': (29.92, BOT, 0, 'F'),      # SMPS #1 in (left), earth stud
       'J3': (44.76, BOT, 0, 'F'),                              # console out (7-way), centred between the rails
       'J2': (97.92, BOT, 0, 'F')}                                # SMPS #2 in (right)
# The starting layout, by function (`moves` below holds the final spots). One small zone per function, in signal order. +V rail on the left: L1 over J1, C1 under the MOSFET, then the gate and the
# sense resistor, the crowbar beside its SCR, the output parts over J3. -V rail the same on the right. The control circuits sit
# between the two chokes: ramp and +V amplifier, supervisor, -V amplifier with the lag and apart detectors.
T, M, E = 5.2, 22.3, 46.2                  # top tier from T to M, lower tier from M to E
zones = [('L1', (1, M, 25, E), ['L1'], 'F'), ('L2', (95, M, 119, E), ['L2'], 'F'),
         ('C1', (8.5, T - 0.4, 26, M), ['C1'], 'F'), ('C6', (65.5, T - 0.4, 83, M), ['C6'], 'F'),
         ('+V gate', (26.2, T, 40, M), ['R1', 'Q2', 'R2', 'D1', 'R4', 'R3', 'C2'], 'F'),
         ('+V crowbar', (40.3, T, 54, M), ['U1', 'R6', 'R7', 'C5', 'R9', 'Q3', 'R8', 'R10', 'R11'], 'F'),
         ('+V output', (54.3, T - 0.4, 65.3, M + 1), ['C3', 'D2'], 'F'),
         ('-V gate', (83.3, T, 97.5, M), ['R12', 'Q6', 'R13', 'D4', 'R15', 'R14', 'C7'], 'F'),
         ('-V crowbar', (97.8, T, 112, M), ['U2', 'R17', 'R18', 'C10', 'R20', 'Q7', 'R19', 'R21', 'R22', 'R53'], 'F'), ('-V LED', (98, 16.5, 112, M), ['D6', 'R16'], 'F'),
         ('ramp, +V amplifier', (25.3, M, 41, E), ['U4', 'C12', 'C13', 'R26', 'R27', 'R28', 'U3', 'R23', 'R24', 'Q9', 'R25', 'C11', 'R48'], 'F'),
         ('-V output, LEDs', (41.3, M, 51.6, E), ['D5', 'C8', 'C9', 'C4', 'D3', 'R5'], 'F'),
         ('supervisor', (51.9, M + 1.2, 73.5, E), ['U6', 'U7', 'R34', 'R33', 'R35', 'R36', 'U8', 'C20', 'R37', 'R38', 'C18', 'R39', 'R40',
                                            'R41', 'R42', 'C19', 'R43', 'R44'], 'F'),
         ('-V amplifier, rails apart', (73.8, M, 94.8, E), ['U5', 'C16', 'C15', 'R31', 'R29', 'R30', 'C14', 'D7', 'C17', 'R32', 'R45', 'R46',
                                            'Q10', 'R47', 'Q11', 'Q12', 'R51', 'R52', 'C21', 'R49', 'R50'], 'F')]
near = {}
for ic, refs in {'R1': ('Q2', 'R2', 'D1', 'R4', 'R3', 'C2'), 'R12': ('Q6', 'R13', 'D4', 'R15', 'R14', 'C7'), 'U1': ('R6', 'R7', 'C5', 'R9'),
                 'U2': ('R17', 'R18', 'C10', 'R20'), 'Q3': ('R8', 'R10', 'R11'), 'Q7': ('R19', 'R21', 'R22', 'R53'),
                 'U4': ('C12', 'C13', 'R26', 'R27', 'R28'), 'U3': ('R23', 'R24'), 'Q9': ('R25', 'C11', 'R48'),
                 'U6': ('U7', 'R34', 'R33', 'R37'), 'U7': ('R35', 'R36'), 'U8': ('C20', 'R38', 'C18', 'R39', 'R40', 'R41', 'R42', 'C19', 'R43', 'R44'),
                 'U5': ('C16', 'C15', 'R31', 'R29', 'R30', 'C14', 'R45', 'R46', 'R47'), 'D7': ('C17', 'R32'), 'Q11': ('Q12', 'R51', 'R52', 'C21'), 'R51': ('R49', 'R50'), 'D3': ('R5',), 'D6': ('R16',)}.items():
    near.update({r: ic for r in refs})
labels = [(x, 47.6, t, 1.0) for x, t in ((6.5, 'SMPS1'), (11.92, '+'), (17, '-'), (32.46, 'EARTH'), (92.5, 'SMPS2'), (97.92, '+'), (103, '-'),
          *((44.76 + 5.08 * i, t) for i, t in enumerate(('E', '+V', '+V', '0V', '0V', '-V', '-V'))))]      # each over its own pin
labels += [(56, 2.2, 'HEATSINK EDGE: INSULATE TABS', 1.0)]
# The final spots (2027-01-01): the packed layout above is only the start. A simulated annealing moved every free part for short
# 4 A paths, gate, feedback, bypass and sense links and few crossings, with the sensitive parts off the chokes and the sense
# resistors and the electrolytics off the MOSFET edge (docs/decisions.md). The fixed parts stay.
moves = {
    'C1': (23, 14.25, 0, 'F'), 'C2': (16, 5, 0, 'F'), 'C3': (52.5, 30, 0, 'F'), 'C4': (57.75, 45.25, 0, 'F'),
    'C5': (83.75, 34.25, 0, 'F'), 'C6': (86.5, 12, 270, 'F'), 'C7': (76.5, 5.75, 270, 'F'),
    'C8': (58, 39.25, 0, 'F'), 'C9': (67.25, 45.25, 0, 'F'), 'C10': (92, 29.75, 0, 'F'),
    'C11': (35.25, 27.75, 180, 'F'), 'C12': (25.75, 25.5, 270, 'F'), 'C13': (30, 32.5, 0, 'F'),
    'C14': (48.5, 6, 180, 'F'), 'C15': (60.5, 9.25, 180, 'F'), 'C16': (53.25, 13, 0, 'F'),
    'C17': (51.5, 16.75, 270, 'F'), 'C18': (77, 32.5, 0, 'F'), 'C19': (74.5, 39, 0, 'F'),
    'C20': (67.5, 41.25, 0, 'F'), 'C21': (104.25, 17.25, 0, 'F'), 'D1': (11.75, 6, 270, 'F'), 'D2': (50, 43, 0, 'F'),
    'D3': (5.5, 19.75, 0, 'F'), 'D4': (73, 5.75, 180, 'F'), 'D5': (72.5, 27.5, 0, 'F'), 'D6': (68, 18.75, 0, 'F'),
    'D7': (57.5, 18, 180, 'F'), 'L1': (13, 44.25, 90, 'F'), 'L2': (106.5, 44.25, 90, 'F'), 'Q2': (11.5, 15, 90, 'F'),
    'Q3': (44.5, 8.5, 90, 'F'), 'Q6': (70, 14.25, 180, 'F'), 'Q7': (99, 9.25, 90, 'F'), 'Q9': (46, 33, 180, 'F'),
    'Q10': (40.75, 21.75, 270, 'F'), 'Q11': (97.5, 16.5, 180, 'F'), 'Q12': (105, 11, 90, 'F'),
    'R1': (15.75, 17, 270, 'F'), 'R2': (14.5, 11.5, 180, 'F'), 'R3': (15.75, 7.75, 180, 'F'),
    'R4': (11, 10.5, 270, 'F'), 'R5': (11.5, 18.5, 180, 'F'), 'R6': (80.25, 32.25, 90, 'F'),
    'R7': (79.5, 28.25, 90, 'F'), 'R8': (63.75, 21.5, 90, 'F'), 'R9': (83, 26.75, 0, 'F'),
    'R10': (43.5, 5, 180, 'F'), 'R11': (40.25, 5.75, 270, 'F'), 'R12': (74.5, 12.25, 270, 'F'),
    'R13': (71, 10.25, 270, 'F'), 'R14': (68.75, 5, 0, 'F'), 'R15': (67.75, 11, 180, 'F'),
    'R16': (74, 17.75, 180, 'F'), 'R17': (88, 29.75, 0, 'F'), 'R18': (90.75, 26.5, 90, 'F'),
    'R19': (98.75, 12.75, 180, 'F'), 'R20': (98.5, 20.75, 270, 'F'), 'R21': (99.25, 5, 0, 'F'),
    'R22': (102.5, 5.75, 270, 'F'), 'R23': (45.25, 25.5, 90, 'F'), 'R24': (41.75, 32, 0, 'F'),
    'R25': (41.5, 29.5, 180, 'F'), 'R26': (36.5, 35.5, 180, 'F'), 'R27': (33.25, 33.75, 270, 'F'),
    'R28': (36.5, 33, 180, 'F'), 'R29': (56.5, 13.5, 90, 'F'), 'R30': (59, 13.75, 270, 'F'),
    'R31': (61.5, 12.5, 90, 'F'), 'R32': (48.25, 25, 90, 'F'), 'R33': (92.25, 41, 270, 'F'),
    'R34': (88.5, 42.25, 90, 'F'), 'R35': (92.5, 37, 180, 'F'), 'R36': (89, 34.25, 90, 'F'),
    'R37': (73.75, 35.75, 90, 'F'), 'R38': (73, 32.5, 180, 'F'), 'R39': (63.25, 30, 0, 'F'),
    'R40': (65, 32.5, 180, 'F'), 'R41': (72.25, 44.25, 0, 'F'), 'R42': (72.25, 41.75, 180, 'F'),
    'R43': (61, 32.5, 180, 'F'), 'R44': (51.5, 36, 180, 'F'), 'R45': (49.25, 12, 90, 'F'),
    'R46': (48.5, 8.75, 180, 'F'), 'R47': (46, 14.5, 270, 'F'), 'R48': (39, 26.25, 90, 'F'),
    'R49': (108.5, 15, 90, 'F'), 'R50': (108.25, 11, 90, 'F'), 'R51': (105.25, 14.5, 180, 'F'),
    'R52': (101, 16.25, 90, 'F'), 'R53': (105, 6.75, 90, 'F'), 'U1': (83.75, 30.75, 0, 'F'),
    'U2': (92.5, 33.25, 270, 'F'), 'U3': (45.5, 18.75, 180, 'F'), 'U4': (30.25, 27, 90, 'F'),
    'U5': (54.5, 8.5, 180, 'F'), 'U6': (80.75, 43.5, 180, 'F'), 'U7': (88.25, 38.25, 180, 'F'),
    'U8': (68.5, 36.75, 180, 'F'),
}
# A screwdriver must reach the tab screws (18.4 mm above the board) from behind: C1 and C6 (25 mm tall, 16 wide) stand between their axes
for r in ('C1', 'C6'):
    x, _, a, _ = moves[r]; cx = x + {0: 3.75, 90: 0, 180: -3.75, 270: 0}[a]
    assert all(abs(cx - fix[q][0] - 2.54) > 8 + 3.5 for q in ('Q1', 'Q4', 'Q5', 'Q8')), f'{r} in front of a tab screw'
place(os.path.join(PROJ, 'boards', 'psu', 'psu.net'), os.path.join(PROJ, 'boards', 'psu', 'psu.kicad_pcb'),
      dict(board=(0, 0, W, H), fix=fix, holes=[(4, 4), (W - 4, 4), (4, H - 4), (W - 4, H - 4)],
           hole_value='M3 standoff', zones=zones, near=near, moves=moves, grounds=(), labels=labels,
           notes=((10, 'PSU REGULATOR BOARD'), (20, 'top edge: heatsink bar'), (30, 'bottom edge: wiring'))))
