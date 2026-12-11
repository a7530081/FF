"""E24 scene-hold gate (coordinator, owner report e24-dsas6 batch 7): while the single player watches a cutscene nobody acts.
Usage: python -B scene_hold_gate.py <rules.log> [...]
Pairs the rules lines `SCENE hold on ... (tick N)` / `SCENE hold off ... (tick M)` (Program 'scene on/off', sent by bridge_front
_scene_hold) and counts the TIMELINE lines in between that mean someone acted: intent, cast-started, cast-completed, damage, heal,
utility-used, auto, death. Gate: zero. Prints each window with its length in ticks (the gap that timing audits must allow for).
A log without any scene window passes with a note. Exit 1 on a violation."""
import re, sys

ON = re.compile(r'SCENE hold on.*\(tick (\d+)\)')
OFF = re.compile(r'SCENE hold off.*\(tick (\d+)\)')
ACT = re.compile(r'TIMELINE (intent|cast-started|cast-completed|damage|heal|utility-used|auto|death)\b')


def scan(path):
    windows, cur, bad = [], None, 0
    with open(path, encoding='utf-8', errors='replace') as f:
        for ln in f:
            m = ON.search(ln)
            if m:
                cur = dict(start=int(m.group(1)), acts=[]); continue
            m = OFF.search(ln)
            if m and cur is not None:
                cur['end'] = int(m.group(1)); windows.append(cur); cur = None; continue
            if cur is not None and ACT.search(ln):
                cur['acts'].append(ln.strip()[:140])
    if cur is not None:
        cur['end'] = None; windows.append(cur)
    for w in windows:
        bad += len(w['acts'])
    return windows, bad


def main():
    fail = 0
    for p in sys.argv[1:]:
        ws, bad = scan(p)
        if not ws:
            print('%s: no scene window (pass, nothing to check)' % p); continue
        for w in ws:
            span = (w['end'] - w['start']) if w['end'] is not None else None
            print('%s: scene ticks %s..%s (%s ticks) actions inside: %d' % (p, w['start'], w['end'], span, len(w['acts'])))
            for a in w['acts'][:5]:
                print('    ' + a)
        fail |= bad > 0
    print('SCENE HOLD GATE %s' % ('FAIL' if fail else 'PASS'))
    sys.exit(1 if fail else 0)


if __name__ == '__main__':
    main()
