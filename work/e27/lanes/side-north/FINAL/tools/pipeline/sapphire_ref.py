"""Reference-only (Sapphire emulator, Global 3.3 scripts; evidence tier: reference, NOT TC 7.3, NOT client).
Parses the pack's normalized method index into (actor define, seq) -> scene triggers and scene->scene chain edges.
Used only to cross-check the client-derived scene mapping. Run with python -I -B."""
# E27 lane side-north: vendored copy of work/lane-scenes/sapphire_ref.py (repo working tree); only the marked lines differ (see PIPELINE-DIFF.txt). Paths come from E27SN_REPO / E27SN_OUT.
import json, os, re, collections
from pathlib import Path
NORM = Path(os.environ["E27SN_REPO"]) / "work/world-evidence-pack/v2/research_completion/rewards_scripts/normalized"

def load_methods():
    by = collections.defaultdict(dict)
    for l in open(NORM / "sapphire_quest_methods_all.jsonl", encoding="utf8"):
        d = json.loads(l)
        by[d["quest_id"]][d["method_name"]] = d["method_source_exact"]
    return by

SCENE = re.compile(r"\bScene(\d{5})\s*\(")
SEQ = re.compile(r"getSeq\(\s*\)\s*==\s*(Seq\w+)")
CASE = re.compile(r"case\s+(\w+)\s*:|if\s*\(\s*actorId\s*==\s*(\w+)\s*\)")
def seqnum(s):
    if s == "SeqFinish": return 255
    m = re.match(r"Seq(\d+)$", s)
    return int(m.group(1)) if m else None

def parse_trigger(src, kind):
    """returns list of (actorDefine|None, seq|None, scene int)"""
    out = []
    actor = None; seq = None
    for line in src.splitlines():
        m = CASE.search(line)
        if m:
            actor = m.group(1) or m.group(2); seq = None
        m = SEQ.search(line)
        if m: seq = seqnum(m.group(1))
        for sm in SCENE.finditer(line):
            out.append((actor, seq, int(sm.group(1))))
    return out

def parse_quest(ms):
    trig = []
    for k in ("onTalk", "onEventItem", "onEmote", "onWithinRange", "onEnterTerritory", "onBNpcKill", "onEObjHit", "onSay"):
        if k in ms:
            for a, s, sc in parse_trigger(ms[k], k):
                trig.append({"hook": k, "actor": a, "seq": s, "scene": sc})
    chain = {}
    for k, v in ms.items():
        m = re.match(r"Scene(\d{5})Return$", k)
        if m:
            nxt = sorted({int(x.group(1)) for x in SCENE.finditer(v)})
            if nxt: chain[int(m.group(1))] = nxt
    return trig, chain
