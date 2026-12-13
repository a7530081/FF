"""Checker for data/original-client/encounters/e28-arr-d4 (lane enc-arr-d4). Engineering checks only: nothing here ran in the client.

  python tools/e28/check_enc_arr_d4.py [--root ROOT] [--data DIR] [--selftest]

Re-reads the installed TC sheets (BNpcName, BNpcBase, Action), the BossMod/cactbot source text in the evidence-pack zip and the
duty files, and compares every recorded value. --selftest mutates in-memory copies and requires every mutation to be caught.
"""
from __future__ import annotations

import argparse
import copy
import json
import re
import sys
import zipfile
from importlib import import_module
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.stdout.reconfigure(encoding="utf-8")
import build_enc_arr_d4 as B  # noqa: E402  (shared parsers and constants)

ALLOWED_EVIDENCE = {B.E_MEAS, B.E_INF, B.E_WEB, B.E_OPEN, B.E_FALL}
EVIDENCE_PREFIX = tuple(sorted(ALLOWED_EVIDENCE)) + ("community merged",)
CFCS = sorted(B.CONFIG)


def patch_files(path: Path) -> dict:
    """Rebuild the text of the new files of a lane patch ('+' lines per file)."""
    files, cur = {}, None
    for line in path.read_text(encoding="utf-8").split("\n"):
        if line.startswith("+++ b/"):
            cur = line[6:]
            files[cur] = []
        elif line.startswith("diff --git"):
            cur = None
        elif cur is not None and line.startswith("+") and not line.startswith("+++"):
            files[cur].append(line[1:])
    return {k: "\n".join(v) for k, v in files.items()}


class Ctx:
    def __init__(self, root: Path):
        self.root = root
        sys.path.insert(0, str(root / "tools" / "story"))
        sys.path.insert(0, str(root / "tools" / "job_audit"))
        self.S = import_module("_msq_schema")
        le = import_module("local_excel")
        self.names = le.read_sheet(B.EXD, "BNpcName", source_columns={0})
        self.bases = le.read_sheet(B.EXD, "BNpcBase")
        self.sd = root / "state/test-work/story-schemas"
        self.zip = zipfile.ZipFile(root / B.ZIP)
        self._action = {}
        self.duty = {c: B.jload(root / ("data/original-client/duties/cfc-%d.json" % c)) for c in CFCS}

    def hp_seen(self, territory, max_hp):
        return B.hp_seen(self.root, territory, max_hp)

    def name(self, i):
        r = self.names.rows.get(i)
        return (r or {}).get("Column0") or None

    def base(self, b):
        r = self.bases.rows.get(b)
        return None if not r else dict(modelChara=r["Column3"], rank=r["Column10"])

    def action(self, ids):
        miss = {i for i in ids if i not in self._action}
        if miss:
            got = self.S.read(B.EXD, "Action", self.sd / "Action.yml", rows=miss,
                              want={"Name", "Cast100ms", "Recast100ms", "EffectRange", "CastType", "Omen", "ActionCategory", "XAxisModifier"})
            for i in miss:
                self._action[i] = got.get(i)
        return {i: self._action[i] for i in ids}

    def bindings(self):
        """Lane bindings that exist in this tree: (blk-duty-bosses, duty-1/2 patches). Missing sources are reported, not failed."""
        out = dict(blk={}, patches={}, missing=[])
        for c in CFCS:
            cands = [self.root / ("data/original-client/duties/blk-duty-bosses/boss-%d.json" % c),
                     self.root / ("work/e27/lanes/blk-duty-bosses/stage/data/original-client/duties/blk-duty-bosses/boss-%d.json" % c)]
            p = next((x for x in cands if x.exists()), None)
            if p:
                out["blk"][c] = B.jload(p)
            else:
                out["missing"].append("blk-duty-bosses boss-%d.json" % c)
        for lane in ("duty-1", "duty-2", "duty-3"):
            pp = self.root / ("work/e27/lanes/%s/FINAL/%s.patch" % (lane, lane))
            if not pp.exists():
                pp = self.root / ("work/e27/lanes/%s/%s.patch" % (lane, lane))
            if pp.exists():
                out["patches"][lane] = patch_files(pp)
            else:
                out["missing"].append(lane + " patch")
        return out


def check_doc(ctx: Ctx, cfc: int, doc: dict, binds: dict) -> list:
    iss = []

    def bad(msg):
        iss.append("%d: %s" % (cfc, msg))

    cfg = CONFIG_BOSSES = B.CONFIG[cfc]["bosses"]
    duty_file = ctx.duty[cfc]
    # A. inert
    if doc.get("registered") is not False:
        bad("registered must be false")
    if doc.get("enabled") is not False:
        bad("enabled must be false")
    if doc["clear"].get("trigger") != B.E_OPEN or doc["clear"].get("finalDeathBinding") is not None:
        bad("clear.trigger must stay OPEN and finalDeathBinding null")
    if doc["duty"]["cfc"] != cfc or doc["duty"]["tcName"] != duty_file["duty"]["tcName"]:
        bad("duty header differs from duties/cfc-%d.json" % cfc)
    if len(doc["bosses"]) != len(cfg):
        bad("boss count differs from the config")
    # evidence labels
    def labels(node, path=""):
        if isinstance(node, dict):
            for k, v in node.items():
                if k == "evidence" and isinstance(v, str) and not v.startswith(EVIDENCE_PREFIX):
                    bad("unknown evidence label %r at %s" % (v, path))
                labels(v, path + "/" + k)
        elif isinstance(node, list):
            for i, v in enumerate(node):
                labels(v, path + "[%d]" % i)
    labels(doc)

    all_ids = set()
    for b in doc["bosses"]:
        all_ids |= {a["actionId"] for a in b["abilities"]} | {e["actionId"] for e in b["timeline"] if "actionId" in e}
    act = ctx.action(all_ids)
    helper_bases = set()
    for b in doc["bosses"]:
        helper_bases |= {a["bnpcBase"] for a in b["actors"] if a["helper"]}
    for ci, (b, c) in enumerate(zip(doc["bosses"], cfg)):
        tag = "boss %s" % b["bnpcNameId"]
        if b["bnpcNameId"] != c["nameId"]:
            bad("%s: name id differs from the config" % tag)
        if b["tcName"] != ctx.name(b["bnpcNameId"]) or not b["tcName"]:
            bad("%s: tcName %r is not the BNpcName text %r" % (tag, b["tcName"], ctx.name(b["bnpcNameId"])))
        # C. credit
        if [x["bnpcBase"] for x in b["creditBases"]] != c["credit"]:
            bad("%s: creditBases differ from the config" % tag)
        for cb in b["creditBases"]:
            r = ctx.base(cb["bnpcBase"])
            if r is None:
                bad("%s: BNpcBase %s missing in the sheet" % (tag, cb["bnpcBase"]))
                continue
            if r["modelChara"] == B.HELPER_MODELCHARA or cb["bnpcBase"] in helper_bases or cb["bnpcBase"] == 9020:
                bad("%s: helper base %s used for death credit" % (tag, cb["bnpcBase"]))
            if cb["modelChara"] != r["modelChara"] or cb["rank"] != r["rank"]:
                bad("%s: recorded ModelChara/rank of base %s differ from the sheet" % (tag, cb["bnpcBase"]))
        # binding cross-check
        blk = binds["blk"].get(cfc)
        if blk:
            row = next((x for x in blk["bosses"] if x["bnpcNameId"] == b["bnpcNameId"]), None)
            if row is None:
                bad("%s: not in blk-duty-bosses boss-%d.json" % (tag, cfc))
            elif {x["bnpcBase"] for x in row["creditBases"]} != set(c["credit"]):
                bad("%s: creditBases %s differ from blk-duty-bosses %s" % (tag, c["credit"], sorted(x["bnpcBase"] for x in row["creditBases"])))
        if c["role"] == "final":
            lane = {15: ("duty-1", "e27-1/15.json"), 16: ("duty-2", "e27-2/cfc-16.json"),
                    27: ("duty-2", "e27-2/cfc-27.json"), 32: ("duty-2", "e27-2/cfc-32.json"), 77: ("duty-2", "e27-2/cfc-77.json"),
                    59: ("duty-3", "e27-3/cfc-59.json"), 60: ("duty-3", "e27-3/cfc-60.json"), 61: ("duty-3", "e27-3/cfc-61.json")}.get(cfc)
            if lane and lane[0] in binds["patches"]:
                txt = next((v for k, v in binds["patches"][lane[0]].items() if k.endswith(lane[1])), None)
                if txt is None or ('"bnpcBase": %d' % c["credit"][0]) not in txt:
                    bad("%s: credit base %d not found in %s %s" % (tag, c["credit"][0], lane[0], lane[1]))
        # D. abilities
        zsrc = {}
        for path in c["cs"]:
            src = B.zread(ctx.zip, B.BM_PREFIX + "BossMod.Modules/" + path)
            zsrc[Path(path).stem] = {(s, v): cm for s, v, cm, _ in B.enum_rows(src, "AID")}
        n_src = sum(len(v) for v in zsrc.values())
        if len(b["abilities"]) != n_src:
            bad("%s: %d abilities recorded, %d in the BossMod enum" % (tag, len(b["abilities"]), n_src))
        for a in b["abilities"]:
            key = (a["bossModSymbol"], a["actionId"])
            if key not in zsrc.get(a["module"], {}):
                bad("%s: ability %s/%s not in the BossMod enum of %s" % (tag, key[0], key[1], a["module"]))
            elif zsrc[a["module"]][key] != a["bossModComment"]:
                bad("%s: comment of %s differs from the BossMod source" % (tag, key[0]))
            row = act.get(a["actionId"])
            if not row:
                bad("%s: Action %s has no row in the TC sheet" % (tag, a["actionId"]))
                continue
            tc = a["tc"]
            if not tc.get("tcRow") or tc["tcName"] != (row["Name"] or None) or tc["castSec"] != row["Cast100ms"] / 10 or tc["recastSec"] != row["Recast100ms"] / 10 \
                    or tc["effectRange"] != row["EffectRange"] or tc["castType"] != row["CastType"] or tc["omen"] != row["Omen"] or tc["xAxisModifier"] != row["XAxisModifier"]:
                bad("%s: tc fields of Action %s differ from the sheet" % (tag, a["actionId"]))
            if a["castMatchesTc"] != (tc["castSec"] == a["castSecBossMod"]):
                bad("%s: castMatchesTc of %s is wrong" % (tag, a["bossModSymbol"]))
            if a["evidence"] != B.E_INF:
                bad("%s: ability %s must be labelled INFERRED" % (tag, a["bossModSymbol"]))
        # E. timeline
        if c.get("cactbot"):
            parsed = B.parse_cactbot(B.zread(ctx.zip, B.CB_PREFIX + c["cactbot"]))
            if len(parsed) != len(b["timeline"]):
                bad("%s: timeline has %d entries, the cactbot file parses to %d" % (tag, len(b["timeline"]), len(parsed)))
            text_rows = {t["id"]: t["text"] for t in duty_file["text"]["instanceContentTextData"]}
            for e, p in zip(b["timeline"], parsed):
                if (e["t"], e["line"], e.get("actionId")) != (p["t"], p["line"], p.get("actionId")):
                    bad("%s: timeline entry line %s differs from the cactbot file" % (tag, e["line"]))
                if e.get("evidence") != B.E_INF or "github.com/OverlayPlugin/cactbot/blob/" not in e.get("sourceUrl", ""):
                    bad("%s: timeline entry line %s lacks INFERRED evidence or a source url" % (tag, e["line"]))
                if "actionId" in e:
                    r = act.get(e["actionId"])
                    if not r or e["tc"]["tcName"] != (r["Name"] or None):
                        bad("%s: timeline action %s not in the sheet or name differs" % (tag, e["actionId"]))
                if "instanceContentTextId" in e and e.get("tcText") != text_rows.get(e["instanceContentTextId"]):
                    bad("%s: timeline text id %s differs from the duty text rows" % (tag, e["instanceContentTextId"]))
        elif b["timeline"]:
            bad("%s: timeline without a source file" % tag)
        elif b["timelineStatus"]["level"] != B.E_OPEN:
            bad("%s: no timeline source, the status must be OPEN" % tag)
        # F. phases
        for p in b["phases"]:
            if "symbols" in p or "abilities" in p:
                if p.get("evidence") != B.E_WEB or not p.get("sources"):
                    bad("%s: phase %s must be labelled web-sourced with sources" % (tag, p["id"]))
                for k in ("hpFromPercent", "hpToPercent", "hpTriggerPercent"):
                    v = p.get(k)
                    if v is not None and not (0 <= v <= 100):
                        bad("%s: phase %s %s out of range" % (tag, p["id"], k))
                ids = {a["bossModSymbol"]: a["actionId"] for a in b["abilities"]}
                for s in p["abilities"]:
                    if ids.get(s["bossModSymbol"]) != s["actionId"]:
                        bad("%s: phase %s ability %s not in the boss ability list" % (tag, p["id"], s["bossModSymbol"]))
        # G. fallback
        fb = b["fallback"]
        if not fb["label"].startswith("改編"):
            bad("%s: fallback must be labelled 改編" % tag)
        rows = {(a["module"], a["bossModSymbol"]): a for a in b["abilities"]}
        mods = [bd["module"] for bd in fb["bodies"]]
        if len(set(mods)) != len(mods) or set(mods) != {a["module"] for a in b["abilities"]}:
            bad("%s: fallback needs exactly one body per BossMod module (%s)" % (tag, mods))
        if cfc == 830 and len(fb["bodies"]) != 2:
            bad("%s: CFC 830 phase bodies must not be merged" % tag)
        COND = {"enrage", "wipe", "oneshot", "summon", "suicide"}
        for bd in fb["bodies"]:
            if not bd["autoAttackActionIds"]:
                bad("%s: body %s has no auto-attack action id" % (tag, bd["module"]))
            es = bd["entries"] + [x for p in bd["phaseEntries"] for x in p["entries"]]
            for e in es:
                r = rows.get((e["module"], e["bossModSymbol"]))
                if r is None or r["actionId"] != e["actionId"]:
                    bad("%s: fallback action %s not in the ability list" % (tag, e["actionId"]))
                    continue
                if e["module"] != bd["module"]:
                    bad("%s: fallback entry %s of module %s sits in body %s" % (tag, e["bossModSymbol"], e["module"], bd["module"]))
                if not r["casterIsBoss"]:
                    bad("%s: fallback entry %s is not cast by the boss (%s)" % (tag, e["bossModSymbol"], r["caster"]))
                if COND & set(r["flags"]):
                    bad("%s: enrage/wipe/summon row %s sits in the rotation" % (tag, e["bossModSymbol"]))
                for k in B.FALLBACK_LINKS.get(e["bossModSymbol"], []):
                    if (e["module"], k) in rows and k not in e["resolvesWith"]:
                        bad("%s: %s lost its helper link %s" % (tag, e["bossModSymbol"], k))
            for e in bd["conditionalEntries"]:
                if e["trigger"] != B.E_OPEN:
                    bad("%s: conditional entry %s needs trigger OPEN" % (tag, e["bossModSymbol"]))
            have = {e["bossModSymbol"] for e in es} | {e["bossModSymbol"] for e in bd["conditionalEntries"]}
            for r in b["abilities"]:
                if r["module"] == bd["module"] and (COND & set(r["flags"])) and r["use"] != "auto-attack" and r["bossModSymbol"] not in {e["bossModSymbol"] for e in bd["conditionalEntries"]}:
                    bad("%s: %s must be listed as conditional" % (tag, r["bossModSymbol"]))
        if b["hp"]["status"] != B.E_OPEN or b["hp"]["recordedMaxHp"] is not None:
            bad("%s: hp must stay OPEN with no recorded value" % tag)
        if c.get("hpLog"):
            ob = b["hp"].get("observedMaxHp") or {}
            if ob.get("value") != c["hpLog"]["maxHp"] or ob.get("evidence") != B.E_INF or not ctx.hp_seen(c["hpLog"]["territory"], c["hpLog"]["maxHp"]):
                bad("%s: observedMaxHp is not backed by the ACT log table as INFERRED" % tag)
        elif "observedMaxHp" in b["hp"]:
            bad("%s: observedMaxHp without a log reference" % tag)
        if b["winCondition"]["evidence"] != B.E_OPEN:
            bad("%s: winCondition must stay OPEN" % tag)
        # actors
        for a in b["actors"]:
            for n in a["bnpcNameIds"]:
                if n["tcName"] != ctx.name(n["id"]) or not n["tcName"]:
                    bad("%s: actor %s name %r differs from the sheet" % (tag, a["symbol"], n["tcName"]))
            if a["helper"] and a["bnpcNameIds"]:
                bad("%s: helper actor %s must not carry name ids" % (tag, a["symbol"]))
        # boss placements
        grp = [g for g in duty_file["monsterGroups"] if g["placement"]["bnpcNameId"] == b["bnpcNameId"]]
        if [p["groupKey"] for p in b["placements"]] != [g["groupKey"] for g in grp]:
            bad("%s: placements differ from the duty file groups" % tag)
        for pl, g in zip(b["placements"], grp):
            if [(p["instanceId"], p["position"]) for p in pl["points"]] != [(p["instanceId"], p["position"]) for p in g["placement"]["points"]]:
                bad("%s: placement points differ from the duty file" % tag)
    # H. trash / adds
    packs = doc["trashPacks"] + doc["addPlacements"]
    boss_ids = {c["nameId"] for c in cfg}
    src_groups = [g for g in duty_file["monsterGroups"] if g["placement"]["bnpcNameId"] not in boss_ids]
    if [p["groupKey"] for p in packs] != [g["groupKey"] for g in src_groups]:
        bad("trash/add packs differ from the duty file groups")
    is_trial = duty_file["duty"]["dutyClass"] == "trial"
    if (is_trial and doc["trashPacks"]) or (not is_trial and doc["addPlacements"]):
        bad("trial/dungeon split of trashPacks / addPlacements is wrong")
    for p, g in zip(packs, src_groups):
        if p["tcName"] != ctx.name(p["bnpcNameId"]) or not p["tcName"]:
            bad("pack %s: name %r differs from the sheet" % (p["groupKey"], p["tcName"]))
        if [(q["instanceId"], q["position"]) for q in p["points"]] != [(q["instanceId"], q["position"]) for q in g["placement"]["points"]]:
            bad("pack %s: points differ from the duty file" % p["groupKey"])
        if p["placeable"] != (not g["placement"]["status"].startswith("legacy-only")):
            bad("pack %s: placeable flag contradicts the status" % p["groupKey"])
        if p["count"] != g["placement"]["count"]:
            bad("pack %s: count differs" % p["groupKey"])
    for o in doc["observedOnly"]:
        if o["tcName"] != ctx.name(o["bnpcNameId"]) or not o["tcName"]:
            bad("observedOnly %s: name differs from the sheet" % o["bnpcNameId"])
    for o in doc["excludedActors"]:
        if ctx.name(o["bnpcNameId"]) not in (None, "木人"):
            bad("excluded actor %s has a usable name" % o["bnpcNameId"])
    # I. coffers
    if doc["coffers"]["markers"] != duty_file["coffers"]["markers"]:
        bad("coffer markers differ from the duty file")
    if doc["coffers"]["pools"] != B.E_OPEN:
        bad("coffer pools must stay OPEN")
    # K. counts
    k = doc["counts"]
    if (k["bosses"], k["abilities"], k["timelineEntries"], k["trashPacks"], k["addPlacements"]) != (
            len(doc["bosses"]), sum(len(x["abilities"]) for x in doc["bosses"]), sum(len(x["timeline"]) for x in doc["bosses"]), len(doc["trashPacks"]), len(doc["addPlacements"])):
        bad("counts do not match the data")
    return iss


def check_all(ctx: Ctx, data: Path, docs=None):
    binds = ctx.bindings()
    iss = []
    index = B.jload(data / "index.json")
    if index.get("registered") is not False or index.get("enabled") is not False:
        iss.append("index: must be registered=false enabled=false")
    if [e["cfc"] for e in index["encounters"]] != CFCS:
        iss.append("index: encounter list differs from the config")
    for c in CFCS:
        doc = (docs or {}).get(c) or B.jload(data / ("%d.json" % c))
        iss += check_doc(ctx, c, doc, binds)
    return iss, binds


def mutations(docs):
    """name, function(doc dict by cfc) that breaks one invariant in place."""
    def reg(d): d[15]["registered"] = True
    def bossname(d): d[16]["bosses"][2]["tcName"] = "蓋烏斯"
    def hpfake(d): d[60]["bosses"][0]["hp"]["observedMaxHp"]["value"] = 1
    def helper(d): d[15]["bosses"][2]["creditBases"][0]["bnpcBase"] = 9020
    def bogus(d): d[60]["bosses"][0]["abilities"][1]["actionId"] = 999999
    def tl(d): d[60]["bosses"][0]["timeline"][5].pop("evidence")
    def fbl(d): d[15]["bosses"][2]["fallback"]["label"] = "adapted"
    def pos(d): d[15]["trashPacks"][0]["points"][0]["position"][0] += 1.0
    def web(d): d[16]["bosses"][2]["phases"][1]["evidence"] = "MEASURED"
    def clear(d): d[830]["clear"]["trigger"] = "death"
    def hp(d): d[16]["bosses"][0]["hp"]["recordedMaxHp"] = 12345
    def tcname(d): d[60]["bosses"][0]["abilities"][2]["tc"]["tcName"] = "XXX"
    def txt(d): d[60]["bosses"][0]["timeline"][20]["bogus"] = 1; d[60]["bosses"][0]["timeline"][20]["t"] += 1.0
    def enr(d):
        bd = d[830]["bosses"][0]["fallback"]["bodies"][1]; bd["entries"].append(bd["conditionalEntries"].pop(0))
    def merge(d):
        fb = d[830]["bosses"][0]["fallback"]; fb["bodies"][0]["entries"] += fb["bodies"].pop()["entries"]
    def link(d):
        e = next(x for x in d[16]["bosses"][0]["fallback"]["bodies"][0]["entries"] if x["bossModSymbol"] == "PrototypeLaserAlpha"); e["resolvesWith"] = []
    def notboss(d):
        bd = d[16]["bosses"][2]["fallback"]["bodies"][0]; bd["entries"].append(dict(bd["entries"][0], bossModSymbol="Heirsbane", actionId=28498))
    return [("registered true", reg), ("boss name changed", bossname), ("helper base credited", helper), ("bogus action id", bogus),
            ("timeline evidence removed", tl), ("fallback label", fbl), ("trash position moved", pos), ("web phase mislabelled", web),
            ("clear trigger set", clear), ("hp recorded", hp), ("tc name changed", tcname), ("log hp value changed", hpfake),
            ("enrage row in rotation", enr), ("830 bodies merged", merge), ("helper link dropped", link), ("non-boss cast in rotation", notboss)]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    ap.add_argument("--data", type=Path, default=None)
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    root = args.root.resolve()
    data = (args.data or root / "data/original-client/encounters/e28-arr-d4").resolve()
    ctx = Ctx(root)
    iss, binds = check_all(ctx, data)
    for i in iss:
        print("ISSUE", i)
    print("encounters %d, issues %d; bindings present: blk %s, patches %s; absent %s" % (len(CFCS), len(iss), sorted(binds["blk"]), sorted(binds["patches"]), binds["missing"] or "none"))
    rc = 1 if iss else 0
    if args.selftest:
        docs = {c: B.jload(data / ("%d.json" % c)) for c in CFCS}
        miss = 0
        for name, fn in mutations(docs):
            d2 = copy.deepcopy(docs)
            fn(d2)
            got, _ = check_all(ctx, data, d2)
            ok = bool(got)
            miss += (not ok)
            print("selftest %-28s %s" % (name, "caught" if ok else "NOT CAUGHT"))
        rc = rc or (1 if miss else 0)
        print("selftest mutations %d, not caught %d" % (len(mutations(docs)), miss))
    return rc


if __name__ == "__main__":
    sys.exit(main())
