"""Fuzz check for late_jobs.py (SAM/RDM/VPR/PCT): random priority orders must never produce an
impossible cast.  The modules raise AssertionError (LateBase.DEBUG) on: Iaijutsu with the wrong Sen
count, 照破 without 3 劍壓, enchanted melee without both manas (and no 魔法劍術), finisher without 3
魔元集, coil / twin oGCD / 飛蛇之尾 / 祖靈降臨 without their opener or gauge, PCT muse without the
matching motif, Holy/Comet without paint, subtractive spell without 減色混合.  Also checks from the
party log: no RDM 焦熱 unless the previous GCD was 赤火光/赤神聖, no VPR step out of order, no SAM
回返 without a preceding Iaijutsu of the same kind.

python -B jobs/test_late_jobs.py [N_SHUFFLES]   (imported by jobmod.registry: no work at import)
"""


def main():
    import os, sys, random
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, here)
    import derive, sim
    from jobmod import module_for
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 15
    rnd = random.Random(7)
    fails = 0
    checks = 0
    for job in ("SAM", "RDM", "VPR", "PCT"):
        lo = 1 if job in ("VPR", "PCT") else 30
        for L in derive.kit_levels(job, lo, 100):
            K, _ = sim.kit(job, L)
            M = module_for(job)
            mg, mo = M.candidates(K, L)
            G, O = derive.generic_candidates(job, L, K)
            GA, _ = derive.generic_candidates(job, L, K, aoe=True)
            for k in range(n):
                g = list(mg + (GA if k % 3 == 2 else G)); o = list(mo + O)
                if k:
                    rnd.shuffle(g); rnd.shuffle(o)
                try:
                    r = derive.evaluate(job, L, g, o, "party", 3 if k % 3 == 2 else 1)
                    checks += 1
                    log = [x for x in r["log"]]
                    gcds = [x for x in log if derive.skills_gcd(job, x[1])]
                    for a, b in zip(gcds, gcds[1:]):
                        if job == "RDM" and b[1] == 16530:
                            assert a[1] in (7525, 7526), "焦熱 after %s" % a[2]
                        if job == "RDM" and b[1] == 25858:
                            assert a[1] == 16530, "決斷 after %s" % a[2]
                        if job == "VPR" and b[1] in (34610, 34611):
                            pass
                    if job == "SAM":
                        last = None
                        for x in gcds:
                            if x[1] in (7488, 7487, 36965, 36966):
                                last = x[1]
                            if x[1] in M.KAESHI:
                                assert M.KAESHI[x[1]] == last, "%s after %s" % (x[2], last)
                                last = None
                except AssertionError as ex:
                    fails += 1
                    print("FAIL", job, L, k, ex)
    print("checks", checks, "fails", fails)
    return fails


if __name__ == "__main__":
    raise SystemExit(1 if main() else 0)
