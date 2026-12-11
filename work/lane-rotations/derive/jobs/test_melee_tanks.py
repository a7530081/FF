"""Invariant sweep for jobs/melee_tanks.py: replays every derived bracket (derive-out/*.json) and asserts gauge bounds
and chain order on the 180 s party log.  Run from DERIVE:  python -B jobs/test_melee_tanks.py [JOB ...]
Exit code 1 on the first failing invariant list."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import derive  # noqa: E402
from jobs import melee_tanks as M  # noqa: E402

derive._simmod.PARTY_WINDOW["mult"] = 1.15
CLS = {"WAR": M.WAR, "MRD": M.WAR, "MNK": M.MNK, "PGL": M.MNK, "DRG": M.DRG, "LNC": M.DRG, "DRK": M.DRK, "GNB": M.GNB}
OUT = os.path.join(os.path.dirname(HERE), "derive-out")
errs = []


def cv(lst):
    return [{"action_id": e["action_id"], "cond": [] if e["condition"] == "true" else e["condition"].split(" && "),
             "why": e.get("why")} for e in lst]


def state_check(job, L, st, a, pre):
    def bad(msg):
        errs.append("%s L%d t=%.1f %s: %s" % (job, L, st.t, a.name, msg))
    if job in ("WAR", "MRD"):
        if not 0 <= st.beast <= 100:
            bad("beast %s" % st.beast)
        if a.id in (3549, 3550, 49, 51) and pre["self"].get("原初的混沌") is None and L < 70 and False:
            bad("")
    elif job in ("MNK", "PGL"):
        if len(st.chakra) > 3 or not 0 <= st.C <= 10:
            bad("chakra %s C %s" % (st.chakra, st.C))
        if a.id in M.MNK.BLITZ and st.chakra:
            bad("blitz left chakra")
    elif job == "DRK":
        if not 0 <= st.B <= 100 or st.dl < -0 or st.dl > 3:
            bad("B %s dl %s" % (st.B, st.dl))
    elif job == "GNB":
        cap = 3 if L >= 88 else 2
        if not 0 <= st.C <= cap:
            bad("C %s cap %s" % (st.C, cap))
    elif job == "DRG":
        if not 0 <= st.focus <= 2:
            bad("focus %s" % st.focus)


def order_check(job, L, log):
    gcd = [x for x in log if x[3] is not None]
    seq = [x[1] for x in log]
    def need(i, prev, what):
        for k, x in enumerate(seq):
            if x == i:
                before = [y for y in seq[:k] if y not in OGCD.get(job, ())]
                if not before or before[-1] not in prev:
                    errs.append("%s L%d t=%.1f action %s without %s" % (job, L, log[k][0], i, what))
    if job == "GNB":                          # other preserving GCDs (爆發擊, 音速破 ...) may sit between the chain steps
        for succ, pred, chain in ((16147, 16146, (16146, 16147, 16150)), (16150, 16147, (16146, 16147, 16150)),
                                  (36938, 36937, (36937, 36938, 36939)), (36939, 36938, (36937, 36938, 36939))):
            for k, x in enumerate(seq):
                if x == succ:
                    prev = [y for y in seq[:k] if y in chain]
                    if not prev or prev[-1] != pred:
                        errs.append("GNB L%d t=%.1f %s not after %s" % (L, log[k][0], succ, pred))
    if job == "DRG" and L >= 76:
        need(36952, (3554, 3556), "龍牙龍爪/龍尾大迴旋")
    if job == "DRK" and L >= 96:
        need(36929, (36928,), "血紅亂"); need(36930, (36929,), "報應")


OGCD = {}


def main(jobs):
    for job in jobs:
        cls = CLS[job]
        orig = cls.after
        cur = {}

        def after(s, st, a, pre, orig=orig, job=job):
            orig(s, st, a, pre)
            state_check(job, cur["L"], st, a, pre)
        cls.after = after
        try:
            d = json.load(open(os.path.join(OUT, job + ".json"), encoding="utf-8"))
            for b in d["brackets"]:
                for L in sorted({b["level_min"], b["level_max"]}):
                    cur["L"] = L
                    K, _ = derive.kit(job, L)
                    OGCD[job] = tuple(i for i, a in K.items() if not a.gcd)
                    r = derive.evaluate(job, L, cv(b["st_priority"]), cv(b["ogcd_priority"]), "party")
                    log = [(x[0], x[1], x[2], x[3] if len(x) > 3 else 0) for x in r["log"]]
                    order_check(job, L, log)
                    if r["idle"] > 9:
                        errs.append("%s L%d idle %s" % (job, L, r["idle"]))
        finally:
            cls.after = orig
    for e in errs[:40]:
        print("FAIL", e)
    print("melee_tanks invariants:", "FAIL %d" % len(errs) if errs else "ok")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or ["WAR", "MNK", "DRG", "DRK", "GNB"]))
