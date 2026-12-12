from collections import Counter
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
PACK = HERE.parents[1]
sys.path.insert(0, str(ROOT / "work/codex/sb-base/tools"))
from routes import EXD, scan


def write_patch():
    lines = (HERE / "type_rules.py").read_text(encoding="utf-8-sig").splitlines()
    name = "triple_triad_types.py"
    header = (f"diff --git a/{name} b/{name}\nnew file mode 100644\n"
              f"--- /dev/null\n+++ b/{name}\n@@ -0,0 +1,{len(lines)} @@\n")
    patch = HERE / "types.patch"
    patch.write_text(header + "".join("+" + s + "\n" for s in lines), encoding="utf8", newline="\n")
    return patch


def git(*args, cwd=ROOT):
    return subprocess.check_output(["git", *map(str, args)], cwd=cwd)


def main():
    base = git("rev-parse", "origin/main").decode().strip()
    names = dict(scan("TripleTriadCard", [0]))
    usable = {i: row for i, row in scan("TripleTriadCardResident", [1, 2, 3, 4, 6])
              if i and names[i][0] and all(1 <= n <= 10 for n in row[:4])}
    sides = {i: r[:4] for i, r in usable.items()}
    kinds = {i: r[4] for i, r in usable.items()}
    kind_names = dict(scan("TripleTriadCardType", [0]))
    assert set(kinds.values()) == set(kind_names) == set(range(5))
    rules = dict(scan("TripleTriadRule", [0, 1, 2]))
    assert rules[12][2] == 13 and rules[13][2] == 12
    guide_name = "custom/002/CmnGscTripleTriadGuide_00238"
    guide = dict(scan(guide_name, [1]))
    for row, phrase in [(76, "有幾張在場"), (77, "王牌殺手"), (79, "有幾張在場"), (80, "削弱到1")]:
        assert phrase in guide[row][0]

    series = []
    disputed = {}
    with tempfile.TemporaryDirectory(dir=HERE) as td:
        tree = Path(td) / "copy"
        git("clone", "--quiet", "--local", "--shared", "--no-checkout", ROOT, tree)
        git("read-tree", base, cwd=tree)
        for patch in [PACK / "rules.patch", HERE.parent / "cards-tickets.patch", write_patch()]:
            git("apply", "--cached", "--check", patch, cwd=tree)
            git("apply", "--cached", patch, cwd=tree)
        for name in ["saucer.py", "cards_tickets.py", "triple_triad_types.py"]:
            (tree / name).write_bytes(git("show", ":" + name, cwd=tree))
        sys.path.insert(0, str(tree))
        from triple_triad_types import TypeMatch, OpenTiming
        typed = [card for card, kind in kinds.items() if kind]
        plain = [card for card, kind in kinds.items() if not kind]
        decks = [typed[:4] + plain[:1], typed[4:8] + plain[1:2]]
        for rule in (12, 13):
            for extra in ([], [10], [11], [10, 11]):
                for starter in (0, 1):
                    match = TypeMatch(sides, kinds, decks, starter, [rule] + extra, enabled=True)
                    plays = 0
                    while match.turn is not None:
                        actor = match.turn
                        for i in range(len(match.hands[actor])):
                            for cell, piece in enumerate(match.board):
                                if piece:
                                    continue
                                snapshot = (list(match.board), [h[:] for h in match.hands], match.turn)
                                try:
                                    match.play(actor, i, cell)
                                except OpenTiming:
                                    assert snapshot == (match.board, match.hands, match.turn)
                                    continue
                                break
                            else:
                                continue
                            break
                        else:
                            raise AssertionError("fixture has no proven move")
                        plays += 1
                        counts = Counter(kinds[p[1]] for p in match.board if p)
                        for deck in decks:
                            for c in deck:
                                delta = counts[kinds[c]] if kinds[c] else 0
                                sign = 1 if rule == 12 else -1
                                assert match.effective_sides(c) == tuple(max(1, min(10, s + delta * sign)) for s in sides[c])
                    assert plays == 9 and sum(match.result()[0]) == 10
                    series.append({"rule": rule, "also": extra, "starter": starter, "score": match.result()[0]})

            # Locate a native two-card witness where pre/post placement yields different flips.
            for a in typed:
                delta = 1 if rule == 12 else -1
                b = next((b for b in plain if (sides[a][2] > sides[b][3]) !=
                          (max(1, min(10, sides[a][2] + delta)) > sides[b][3])), None)
                if b is not None:
                    break
            match = TypeMatch(sides, kinds, [[b] + plain[:4], [a] + typed[:4]], 0, [rule], enabled=True)
            match.play(0, 0, 0)
            try:
                match.play(1, 0, 1)
            except OpenTiming:
                assert match.turn == 1 and len(match.hands[1]) == 5 and match.board[1] is None
                disputed[rule] = {"played": a, "defender": b, "left": sides[a][2], "right": sides[b][3]}
            else:
                raise AssertionError("ambiguous witness accepted")

        for bad, enabled in [([12], False), ([12, 13], True), ([6, 13], True)]:
            try:
                TypeMatch(sides, kinds, decks, 0, bad, enabled=enabled)
            except ValueError:
                continue
            raise AssertionError("invalid configuration accepted")
    result = dict(base=base, rules=[12, 13], usableCards=len(usable), types=Counter(kinds.values()),
                  guideRows=list(range(75, 81)), fullGames=series, unresolvedTimingWitness=disputed,
                  headers={n: hashlib.sha256((EXD / (n + ".exh")).read_bytes()).hexdigest()
                           for n in (guide_name, "TripleTriadRule", "TripleTriadCard", "TripleTriadCardType", "TripleTriadCardResident")})
    (HERE / "verified.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print(base, len(usable), len(series), disputed)


if __name__ == "__main__":
    main()
