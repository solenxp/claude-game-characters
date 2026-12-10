import re, sys
def sub_once(path, old, new):
    s = open(path, encoding='utf-8').read()
    assert s.count(old) == 1, (path, old[:40], s.count(old))
    open(path, 'w', encoding='utf-8').write(s.replace(old, new))

# ---------- ronin: walk inside autorig.motions ----------
RONIN_WALK = '''
    # walk (web game): 4 cycles of 32 frames; the export keeps the last cycle so the scarf has settled
    def legs(x, y):  # x = leg forward at contact
        return dict(**{f'thigh_{x}': D(0.42, 0.12, -1), f'shin_{x}': D(0.30, 0.1, -1),
                       f'thigh_{y}': D(-0.32, 0.12, -1), f'shin_{y}': D(-0.55, 0.1, -1),
                       f'upper_arm_{x}': D(-0.30, 0.28, -1), f'forearm_{x}': D(-0.15, 0.14, -1),
                       f'upper_arm_{y}': D(0.32, 0.28, -1), f'forearm_{y}': D(0.55, 0.12, -1)})

    def passing(x, y):  # x = support leg
        return dict(**{f'thigh_{x}': D(0.0, 0.12, -1), f'shin_{x}': D(-0.03, 0.1, -1),
                       f'thigh_{y}': D(0.30, 0.12, -1), f'shin_{y}': D(-0.28, 0.1, -1)})
    cyc = [(1, P(chest=R(3, 4), head=R(-3, -3), **legs('L', 'R'))), (9, P(chest=R(3, 0), head=R(-3), **passing('L', 'R'))),
           (17, P(chest=R(3, -4), head=R(-3, 3), **legs('R', 'L'))), (25, P(chest=R(3, 0), head=R(-3), **passing('R', 'L')))]
    clip('walk', [(f + 32 * r, sp) for r in range(4) for f, sp in cyc] + [(129, cyc[0][1])], (1, 129))
    return out'''
s = open('ronin/autorig.py', encoding='utf-8').read()
i = s.rstrip().rfind('    return out')
s = s[:i] + RONIN_WALK.lstrip('\n') + '\n'
open('ronin/autorig.py', 'w', encoding='utf-8').write(s)

# ---------- alchemist: walk inside autorig.motions, lantern held, heavy chain down ----------
ALC_WALK = '''
    # walk (web game): lantern held up front, heavy chain trails; 4 cycles of 32 frames, export keeps the last one
    def legs(x, y):
        return {f'thigh_{x}': D(0.40, 0.18, -1), f'shin_{x}': D(0.28, 0.1, -1),
                f'thigh_{y}': D(-0.30, 0.15, -1), f'shin_{y}': D(-0.52, 0.1, -1)}

    def passing(x, y):
        return {f'thigh_{x}': D(0.0, 0.18, -1), f'shin_{x}': D(-0.03, 0.1, -1),
                f'thigh_{y}': D(0.28, 0.16, -1), f'shin_{y}': D(-0.28, 0.1, -1)}
    cyc = [(1, P(LAN_HOLD, CHN_DOWN, chest=R(3, 3 * tw), head=R(-3), **legs('X', 'Y'))),
           (9, P(LAN_HOLD2, CHN_DOWN, chest=R(3, 0), head=R(-3), **passing('X', 'Y'))),
           (17, P(LAN_HOLD, CHN_DOWN2, chest=R(3, -3 * tw), head=R(-3), **legs('Y', 'X'))),
           (25, P(LAN_HOLD2, CHN_DOWN, chest=R(3, 0), head=R(-3), **passing('Y', 'X')))]
    clip('walk', [(f + 32 * r, sp) for r in range(4) for f, sp in cyc] + [(129, cyc[0][1])], (1, 129))
    return out'''
s = open('alchemist/autorig.py', encoding='utf-8').read()
i = s.rstrip().rfind('    return out')
s = s[:i] + ALC_WALK.lstrip('\n') + '\n'
open('alchemist/autorig.py', 'w', encoding='utf-8').write(s)

# ---------- knight: walk clip after the swing ----------
KN_WALK = '''
# walk (web game): low guard, blade forward and down on the sword side; 4 cycles of 32 frames
def wlegs(x, y):
    sx = ss if x == 'SW' else -ss
    sy = ss if y == 'SW' else -ss
    return {f'thigh_{x}': V((0.42, sx * 0.12, -1)), f'shin_{x}': V((0.30, sx * 0.08, -1)),
            f'thigh_{y}': V((-0.32, sy * 0.12, -1)), f'shin_{y}': V((-0.55, sy * 0.08, -1))}


def wpass(x, y):
    sx = ss if x == 'SW' else -ss
    sy = ss if y == 'SW' else -ss
    return {f'thigh_{x}': V((0.0, sx * 0.12, -1)), f'shin_{x}': V((-0.03, sx * 0.08, -1)),
            f'thigh_{y}': V((0.30, sy * 0.12, -1)), f'shin_{y}': V((-0.28, sy * 0.08, -1))}


GUARD = dict(upper_arm_SW=V((0.25, ss * 0.32, -0.9)), forearm_SW=V((0.62, ss * 0.12, -0.55)), hand_SW=V((0.62, ss * 0.12, -0.55)),
             sword=V((0.85, ss * 0.18, -0.5)))
FREE_F = dict(upper_arm_FR=V((0.30, -ss * 0.30, -0.94)), forearm_FR=V((0.55, -ss * 0.18, -0.8)), hand_FR=V((0.55, -ss * 0.12, -0.8)))
FREE_B = dict(upper_arm_FR=V((-0.28, -ss * 0.30, -0.94)), forearm_FR=V((-0.18, -ss * 0.18, -0.95)), hand_FR=V((-0.18, -ss * 0.12, -0.95)))
FREE_M = dict(upper_arm_FR=V((0.02, -ss * 0.30, -0.94)), forearm_FR=V((0.15, -ss * 0.18, -0.94)), hand_FR=V((0.15, -ss * 0.12, -0.94)))
bob = (0, 0, -0.012 * Hh)
wcyc = [(1, pose(chest=chest_frame(4, 5 * ss), head=chest_frame(-2, -4 * ss), **GUARD, **FREE_F, **wlegs('SW', 'FR')), bob),
        (9, pose(chest=chest_frame(4, 0), head=chest_frame(-2, 0), **GUARD, **FREE_M, **wpass('SW', 'FR')), (0, 0, 0)),
        (17, pose(chest=chest_frame(4, -5 * ss), head=chest_frame(-2, 4 * ss), **GUARD, **FREE_B, **wlegs('FR', 'SW')), bob),
        (25, pose(chest=chest_frame(4, 0), head=chest_frame(-2, 0), **GUARD, **FREE_M, **wpass('FR', 'SW')), (0, 0, 0))]
clip('walk', [(f + 32 * r, sp, hl) for r in range(4) for f, sp, hl in wcyc] + [(129, wcyc[0][1], bob)], (1, 129))
print('MOTIONS','''
sub_once('knight/build.py', "print('MOTIONS',", KN_WALK.lstrip('\n'))
print('patched')
