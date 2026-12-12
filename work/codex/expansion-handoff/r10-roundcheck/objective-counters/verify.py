"""Read native scripts as data; compare matched arms to archived R10 scenario outputs."""
import difflib
import gzip
import hashlib
import json
import os
from collections import Counter
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
CODEX = HERE.parents[2]
ROOT = CODEX.parents[1]
FIRST = CODEX / "expansion-handoff/objective-display"
R10 = ROOT.parent / "FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/modules/quests/data"
sys.path.insert(0, str(ROOT / "tools/story"))
from luab_decode import parse, iter_protos, decode_ins

GETTERS = {"GetQuestUI8" + a + b: a + b for a in "ABCDEF" for b in "LH"}


def constant(fn, operand):
    if 256 <= operand < 256 + len(fn.consts):
        return fn.consts[operand - 256]
    return None


def extract(fn):
    ops = [decode_ins(i) for i in fn.code]
    if len(ops) < 12 or fn.nparams != 3:
        return {}
    for pc, expected, field in ((0, ("SELF", 3, 0), "GetQuestId"),
                                (2, ("SELF", 4, 1), "GetQuestSequence"),
                                (5, ("GETTABLE", 5, 0), "SEQ_0")):
        if ops[pc][:3] != expected or constant(fn, ops[pc][3]) != field:
            return {}
    if (ops[1] != ("CALL", 3, 2, 2) or ops[3:5] != [("MOVE", 6, 3, 0), ("CALL", 4, 3, 2)]
            or ops[6:10] != [("EQ", 0, 4, 5), ("JMP", 0, 2, 0), ("LOADBOOL", 5, 0, 0), ("RETURN", 5, 2, 0)]):
        return {}
    arms = {}
    seen = set()
    pc = 10
    while pc + 2 < len(ops) and ops[pc][:3] == ("EQ", 0, 2) and ops[pc + 1][:2] == ("JMP", 0):
        index = constant(fn, ops[pc][3])
        target = pc + 2 + ops[pc + 1][2]
        if type(index) is not int or index in seen or not pc + 3 < target < len(ops):
            break
        seen.add(index)
        block = ops[pc + 2:target]
        if block[-1][0] == "JMP":
            block = block[:-1]
        if block == [("LOADBOOL", 5, 0, 0), ("RETURN", 5, 2, 0)]:
            arms[index] = (False, pc)
        elif (len(block) == 8 and block[0][:3] == ("SELF", 5, 1)
                and block[1:3] == [("MOVE", 7, 3, 0), ("CALL", 5, 3, 2)]
                and block[3][:2] == ("LE", 1) and block[3][3] == 5
                and block[4:] == [("JMP", 0, 1, 0), ("LOADBOOL", 5, 0, 1), ("LOADBOOL", 5, 1, 0), ("RETURN", 5, 2, 0)]):
            field = GETTERS.get(constant(fn, block[0][3]))
            minimum = constant(fn, block[3][2])
            if field and type(minimum) is int:
                arms[index] = ([field, minimum], pc)
        # The mismatching-index path jumps here without executing any instruction in the arm.
        pc = target
    return arms


def inspect_script(raw):
    functions = {fn.path: fn for fn in iter_protos(parse(raw))}
    matches = []
    for fn in functions.values():
        ops = [decode_ins(i) for i in fn.code]
        for inst, after in zip(ops, ops[1:]):
            if (inst[0] == "CLOSURE" and after[0] == "SETTABLE" and after[3] == inst[1]
                    and constant(fn, after[2]) == "IsTodoChecked"):
                matches.append(functions[f"{fn.path}.{inst[2]}"])
    if len(matches) == 1:
        return matches[0].path, extract(matches[0])
    return None, {}


def archive_checks(table, sources, checked):
    results = {}
    ordinary = {}
    diffs = Counter()
    difference = None
    for suffix in ("", "_seq_zero_candidate", "_asymmetric"):
        source = R10 / ("arr_predicate_cases" + suffix + ".jsonl.gz")
        counts = Counter()
        observed_fields = Counter()
        covered = set()
        sample = None
        with gzip.open(source, "rt", encoding="utf8") as stream:
            for line, text in enumerate(stream, 1):
                row = json.loads(text)
                if row["callback"] != "IsTodoChecked":
                    continue
                counts["checkRows"] += 1
                q = row["quest_id"]
                data = row["input"]
                index, = data["args"]
                arm = table.get(str(q), {}).get(str(index))
                if arm is None:
                    continue
                assert sources[q] == row["raw_sha256"] and row["engine_reads_are_scenario_inputs"] is True
                assert data["quest_id"] == q
                seq = data["sequence"]
                override = row.get("field_overrides", {})
                if "SEQ_0" in override:
                    guard = override["SEQ_0"]
                    assert guard == 0 and "not_native" in row["field_profile_evidence"]
                else:
                    assert "SEQ_0" in row["missing_fields_read"] and row["missing_field_policy"] == "explicit nil"
                    # A number and nil cannot be equal. Pick a distinct value only to select that branch.
                    guard = (seq + 1) % 256
                state = {field: data.get("counters", {}).get(method, data["counter_default"])
                         for method, field in GETTERS.items()}
                expected = checked(q, seq, index, state, seq_zero=guard, enabled=True)
                assert type(expected) is bool and row["original_return_values"] == [expected]
                trace = row["original_engine_trace"]
                assert [(item["method"], item["returned"]) for item in trace[:2]] == [("GetQuestId", q), ("GetQuestSequence", seq)]
                if arm is not False and guard != seq:
                    field = arm[0]
                    assert [(item["method"], item["returned"]) for item in trace[2:]] == [("GetQuestUI8" + field, state[field])]
                    observed_fields[field] += 1
                else:
                    assert len(trace) == 2
                counts["matches"] += 1
                counts["true" if expected else "false"] += 1
                covered.add(q)
                if seq == 0 and suffix != "_asymmetric":
                    key = json.dumps(data, sort_keys=True)
                    if not suffix:
                        ordinary[key] = (expected, line)
                    elif key in ordinary:
                        original, original_line = ordinary[key]
                        diffs["sameInputs"] += 1
                        if expected != original:
                            diffs["differentResult"] += 1
                            if difference is None:
                                difference = dict(quest=q, objective=index, counter=data["counter_default"],
                                                  baselineLine=original_line, candidateLine=line,
                                                  baseline=original, candidate=expected)
                if sample is None and arm is not False:
                    sample = dict(line=line, quest=q, objective=index, seq=seq, counter=state[arm[0]], result=expected)
        assert counts["matches"] and covered
        results[source.name] = dict(counts=counts, quests=len(covered), fields=observed_fields, sample=sample,
                                    sha256=hashlib.sha256(source.read_bytes()).hexdigest())
    assert diffs["differentResult"] and difference is not None
    return dict(suites=results, equalInputComparisons=diffs, difference=difference)


def main():
    scopes = []
    for tag in ("arr", "hw", "sb", "shb", "ew", "dt"):
        rows = json.loads((CODEX / f"{tag}-base/quest-status.json").read_bytes())
        scopes.extend(r["id"] for r in rows if tag == "arr" or r["group"] == "main")
    assert len(set(scopes)) == len(scopes) == 1258
    sources = {}
    table = {}
    locations = {}
    with TemporaryDirectory(dir=HERE) as temp:
        dest = Path(temp)
        env = os.environ | {"GIT_CEILING_DIRECTORIES": str(HERE)}
        def apply(path):
            subprocess.run(["git", "apply", "--no-index", str(path)], cwd=dest, env=env, check=True)
        apply(FIRST / "objectives.patch")
        model = dest / "tools/quest-objective-display"
        data_file = model / "checks.json"
        before = data_file.read_text(encoding="utf8")
        old = json.loads(before)
        for q in scopes:
            source = json.loads((ROOT / f"data/story/scenes/{q}.json").read_bytes())["source"]["raw"]
            raw = (ROOT.parent / "nj4h96" / source).read_bytes()
            sources[q] = hashlib.sha256(raw).hexdigest()
            function, arms = inspect_script(raw)
            if arms:
                table[str(q)] = {str(i): rule for i, (rule, pc) in arms.items()}
            added = {i: pc for i, (_, pc) in arms.items() if str(i) not in old.get(str(q), {})}
            if added:
                locations[q] = dict(raw=source, sha256=sources[q], function=function, added=added)
        for q, arms in old.items():
            assert all(table[q][i] == rule for i, rule in arms.items())
        # Retain established quest ordering so the patch has small, reviewable hunks.
        ordered = {q: table[q] for q in old}
        ordered.update({q: table[q] for q in table if q not in old})
        after = json.dumps(ordered, ensure_ascii=False, indent=1) + "\n"
        target = "tools/quest-objective-display/checks.json"
        delta = difflib.unified_diff(before.splitlines(True), after.splitlines(True), "a/" + target, "b/" + target)
        patch = HERE / "additional-checks.patch"
        patch.write_text(f"diff --git a/{target} b/{target}\n" + "".join(delta), encoding="utf8", newline="\n")
        apply(patch)
        assert json.loads(data_file.read_bytes()) == table
        sys.path.insert(0, str(model))
        from objective_checks import checked
        counts = Counter()
        for q, arms in table.items():
            for idx, rule in arms.items():
                qid, i = int(q), int(idx)
                counts[rule[0] if rule else "false"] += 1
                assert checked(qid, 1, i, {}) is None and checked(qid, 1, i, {}, enabled=True) is None
                assert checked(qid, 1, i, {}, seq_zero=1, enabled=True) is False
                if rule:
                    field, threshold = rule
                    for val in range(16):
                        state = {name: 15 - val for name in GETTERS.values()}
                        state[field] = val
                        assert checked(qid, 1, i, state, seq_zero=0, enabled=True) is (val >= threshold)
        archive = archive_checks(table, sources, checked)
    summary = dict(quests=len(table), arms=sum(counts.values()), byField=counts,
                   addedQuests=len(table) - len(old), addedArms=sum(len(x["added"]) for x in locations.values()),
                   archive=archive, newLocations=locations)
    (HERE / "verification.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n",
                                           encoding="utf8", newline="\n")
    print(json.dumps({k: v for k, v in summary.items() if k != "newLocations"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
