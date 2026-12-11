"""Mechanic checks for jobs/healers.py.  python -B jobs/test_healers.py  (nothing runs at import)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))


def _run(job, L, G, O, horizon=180.0):
    import jobmod
    import sim as S
    S.PARTY_WINDOW["mult"] = 1.15
    s = S.Sim(job, L, mode="party", n=1, horizon=horizon, module=jobmod.module_for(job))
    st = s.run(S.Policy(G, O))
    from collections import Counter
    return s, st, Counter(x[2] for x in st.log)


def e(i, *c):
    return {"action_id": i, "cond": list(c)}


def check_whm():
    s, st, c = _run("WHM", 100, [e(16535, "gauge:血百合>=3"), e(16534), e(37009), e(16532, "status.target:無屬性持續傷害 remaining<=3"), e(25859)],
                    [e(136), e(7430)])
    assert c["苦難之心"] >= 1, c
    assert c["苦難之心"] * 3 <= c["狂喜之心"] + c["安慰之心"], c          # 3 blood lilies per Misery, +1 per lily heal (Trait 309)
    assert c["狂喜之心"] + c["安慰之心"] <= 9, c                          # lily +1 / 20 s from t=0, max 3 stored (Trait 196)
    assert c["閃颯"] == 3 * c["神速詠唱"], c                              # each 神速詠唱 grants 3 stacks (Trait 623)
    return dict(c)


def check_ast():
    s, st, c = _run("AST", 100, [e(25871)], [e(37017), e(37018), e(37023), e(37026), e(7444), e(7445), e(7439), e(8324, "gauge:ES>=2")])
    assert c["星極抽卡"] + c["靈極抽卡"] <= 4, c                              # 55 s shared cooldown
    assert c["星極抽卡"] == c["靈極抽卡"] or c["星極抽卡"] == c["靈極抽卡"] + 1, c
    assert c["王冠之領主"] <= c["星極抽卡"], c
    assert c["地星"] <= 3, c
    return dict(c)


def check_sge():
    G = [e(24316, "gauge:蛇刺>=1"), e(37034, "status.self:均衡 present", "gauge:SHIELD<1"), e(24290, "status.self:均衡 absent", "gauge:蛇刺<3", "gauge:SHIELD<1"), e(24312)]
    s, st, c = _run("SGE", 100, G, [e(24309, "gauge:蛇膽<=1")])
    assert c["箭毒II"] >= 1, c
    assert c["箭毒II"] <= c["均衡預後II"], c                                  # one 蛇刺 per absorbed shield (Trait 373)
    return dict(c)


def run_all():
    return {"WHM": check_whm(), "AST": check_ast(), "SGE": check_sge()}


if __name__ == "__main__":
    for k, v in run_all().items():
        print(k, v)
