"""Render work/lane-duty/bosses.md from the duty JSON (names verbatim from the data)."""
import json, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
D = Path("D:/Download/remake/work/lane-duty/changed/data/original-client/duties")
out = ["# Boss mechanic tables (lane-duty)", "",
       "Engineering only. Columns: mechanic = BossMod action symbol (community, Global, commit 6e74941cb3, NOT a TW or official script); TC name/cast/range = installed TC Action sheet row (client_sheet, read);",
       "source classes: **local** = the TC Action sheet row exists (name, cast, recast, range, omen); **observation** = BossMod source says who uses it and the shape (community, unverified for TW); **none** = timing, phase order, targeting weights, enrage, add counts (no source exists).",
       "A boss without a BossMod module has no mechanic table at all: every row would be **none**.", ""]
for f in ("cfc-4", "cfc-2", "cfc-3", "cfc-56", "cfc-66"):
    d = json.load(open(D / (f + ".json"), encoding="utf8"))
    out.append("## %s (CFC %d, territory %d)" % (d["duty"]["tcName"], d["duty"]["cfc"], d["duty"]["territoryType"]))
    for b in d["bosses"]:
        bm = b.get("bossMod")
        title = "%s (BNpcName %s)" % (b.get("tcName") or "(trial adds and king, names from observation)", b.get("bnpcNameId") or "see observed names")
        out.append("")
        out.append("### %s - %s" % (title, b.get("role")))
        if b.get("placementBaseCandidates") is not None:
            out.append("BNpcBase candidates by tier: legacy layout %s; observed %s." % (b["placementBaseCandidates"], b.get("observedBases")))
        if b.get("observedNames"):
            out.append("Observed BattleNpc names (territory 1067, AkuTrack observation tier): " + ", ".join("%s [%s/base %s]" % (o["tcName"], o["bnpcNameId"], o["bnpcBase"]) for o in b["observedNames"]))
        if not bm:
            out.append("")
            out.append("No mechanic source: no BossMod module and no local AI data (boss-pack candidate by layer name only).")
            continue
        out.append("")
        out.append("| mechanic (BossMod) | TC name | cast s | recast s | range | caster (base) | source: existence/name/cast | source: shape/user | source: timing/AI |")
        out.append("|---|---|---|---|---|---|---|---|---|")
        for m in bm["mechanics"]:
            a = m["tcAction"]
            out.append("| %s (%s) | %s | %s | %s | %s | %s (%s) | local | observation | none |" % (m["mechanic"], a["actionId"], a.get("tcName") or "-", a.get("castSec", "-"), a.get("recastSec", "-"), a.get("effectRange", "-"), m["caster"], m["casterBaseCandidate"]))
        if bm["components"]:
            out.append("")
            out.append("Components (BossMod source lines): " + "; ".join("%s%s" % (c["component"] or c["shape"], " " + (c["base"] or "")[:60] if c.get("base") else "") for c in bm["components"]))
        if b.get("adaptedScript"):
            s = b["adaptedScript"]
            out.append("")
            out.append("**改編 minimal script (proposal, not the original)**: %d entries, inputs: %s." % (len(s["entries"]), "; ".join(s["inputs"])))
    out.append("")
(Path("D:/Download/remake/work/lane-duty/bosses.md")).write_text("\n".join(out), encoding="utf8")
print("ok", len(out))
