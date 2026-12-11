"""Write summary.md and README.md from out/summary-numbers.json, blockers.json and out/check-result.json. Run after build_msq.py, analyze.py, check_msq.py."""
import sys
sys.path.insert(0, "D:/Download/remake/work/lane-msq")
import collections  # noqa: E402
from common import *  # noqa: E402,F403

sys.stdout.reconfigure(encoding="utf-8")
N = jload(OUT / "summary-numbers.json")
B = jload(LANE / "blockers.json")
C = jload(OUT / "check-result.json")
P = jload(OUT / "msq-2.0-plan.json")
QS = [q for q in P["quests"] if q["scope"].startswith("2.0")]
CITY = P["cityNames"]
pct = lambda a, b: "%.1f%%" % (100.0 * a / b) if b else "-"  # noqa: E731
tot = N["steps"]
st = N["status"]
L = ["# lane-msq summary: A Realm Reborn main scenario 2.0 playable plan", "",
     "Built 2026-12-07. Engineering data only: nothing was run in a client or server. Reads the installed TC 7.3 sheets and data already extracted by earlier lanes; no extraction or scan was repeated.", "",
     "## Scope and the 66060 / 70058 question", "",
     "- The task named quest 66060 as the 2.0 finale. The catalogue (`data/original-client/catalogue/msq.json`, ScenarioTree) does **not** contain 66060; it ends patch 2.0 with **70058** 「超越幻想，究極武器」 (order 218). Both Quest rows carry the same TC name. 66060 (Lv50, previous 69409, issuer ENpc 1034221, INSTANCEDUNGEON0 = InstanceContent 16 = CFC 16 最終決戰天幕魔導城, staff-roll cutscenes) is the original finale; 70058 (also previous 69409, INSTANCEDUNGEON0 = 86, INSTANCEDUNGEON1 = 20082 = CFC 830 究極武器破壞作戰, QUESTBATTLE0 5061) lists 66060 as `QST_ACCEPT_CHECK_01`. Reading: 66060 = the legacy 2.0 finale kept as a twin, 70058 = the ScenarioTree entry that follows it (INFERRED from the parameters).",
     "- The plan therefore contains **219 quests**: the 218 patch-2.0 ScenarioTree quests plus 66060 (inserted before 70058 in every city route, scope tag `2.0-finale-legacy-twin`). The 80 later ARR quests (patch keys 2.1 to 2.5, data already in msq-arr.json) are also built and carried with scope `post-2.0 (2.1-2.5) extra`; they are excluded from every count below.",
     "- The three openings share one catalogue list with identical keys. `cityRoutes` in the plan gives each city's ordered route (from msq-arr.json `routes`, filtered to patch 2.0, each check: prerequisites precede the quest).", "",
     "## Counts", "", "| | Ul'dah | Gridania | Limsa Lominsa |", "|---|---:|---:|---:|",
     "| quests on the route | %d | %d | %d |" % tuple(N["perCity"][c]["quests"] for c in ("uldah", "gridania", "limsa")),
     "| steps on the route | %d | %d | %d |" % tuple(N["perCity"][c]["steps"] for c in ("uldah", "gridania", "limsa")),
     "| quests only on this route (outside the common tail) | %d | %d | %d |" % tuple(N["uniquePerCity"][c] for c in ("uldah", "gridania", "limsa")), "",
     "Quests shared by all three routes: %d. Distinct quests: %d. Distinct steps: %d (accept and report count as steps)." % (N["common"], N["quests"], tot), "",
     "### Step kinds (primary kind of each step)", "", "| Kind | All 219 | Ul'dah | Gridania | Limsa |", "|---|---:|---:|---:|---:|"]
kinds = sorted(N["kinds"], key=lambda k: -N["kinds"][k])
for k in kinds:
    L.append("| %s | %d | %d | %d | %d |" % (k, N["kinds"][k], N["perCity"]["uldah"]["kinds"].get(k, 0), N["perCity"]["gridania"]["kinds"].get(k, 0), N["perCity"]["limsa"]["kinds"].get(k, 0)))
L += ["", "Notes: `talk` = NPC conversation, `accept`/`report` = issuer offer / turn-in (the report step carries the reward scene), `hand-over` = the sheet-typed deliver-item step, `kill` = BNpc listener step (some are search/collect steps whose ToDo text is not a kill), `duty-entry` = instance-entry step (5010000 listener), `quest-battle` = QuestBattle prompt step. `alsoKinds` (secondary type hints from the generator): %s." % ", ".join("%s %d" % kv for kv in sorted(N["alsoKinds"].items(), key=lambda x: -x[1])), "",
      "### Kinds derived from scenes, rewards and variants (step or quest occurrences)", "", "| Derived kind | Occurrences |", "|---|---:|"]
for k, v in sorted(N["derived"].items(), key=lambda x: -x[1]):
    L.append("| %s | %d |" % (k, v))
L += ["", "Zone moves between territories are not a separate step: each step lists its territories and the scene map flags FadeOut-only scenes (`zone move scene`). Guild join = the 8 class-variant 冒險者入門 quests (ClassJobUnlock / startClassVariant).", "",
      "## Coverage (steps fully resolved)", "",
      "A step is **resolved** when every field it needs is tagged sheet / script / client-layout (names verbatim from the TC sheets, position from the Level sheet or the client layout dataset, scene mapping at structure/join/reference/order-exact, kill target name from the sheet). **partial** = something is only inferred or evidence-pack (order-dp scene mapping, kill name via a 3.x spawn capture, position from Level rows by Object id). **unresolved** = a field is missing (kill count, BNpcName, EObj placement, duty id, scene map).", "",
      "| | Steps | Share |", "|---|---:|---:|", "| resolved | %d | %s |" % (st.get("resolved", 0), pct(st.get("resolved", 0), tot)), "| partial | %d | %s |" % (st.get("partial", 0), pct(st.get("partial", 0), tot)),
      "| unresolved | %d | %s |" % (st.get("unresolved", 0), pct(st.get("unresolved", 0), tot)), "", "Quests with every step resolved: %d of %d (%s)." % (N["questsFullyResolved"], N["quests"], pct(N["questsFullyResolved"], N["quests"])), "",
      "| Kind | resolved | partial | unresolved |", "|---|---:|---:|---:|"]
for k in kinds:
    d = N["byKindStatus"].get(k, {})
    L.append("| %s | %d | %d | %d |" % (k, d.get("resolved", 0), d.get("partial", 0), d.get("unresolved", 0)))
L += ["", "### Evidence tags", "",
      "- NPC/EObj/aetheryte target positions (issuer, target, area-target roles): %s." % ", ".join("%s %d" % kv for kv in sorted(N["positionTags"].items(), key=lambda x: -x[1])),
      "- Kill target names (BNpcName): %s. ('sheet' = BNpcName macro inside the TC ToDo text SeString; 'evidence-pack' = bound through a 3.x spawn capture matched by Level row; 'inferred' = listener ConditionType 1 value read as BNpcName row.)" % ", ".join("%s %d" % kv for kv in sorted(N["killNameTags"].items(), key=lambda x: -x[1])),
      "- Kill/collect counts: %s ('sheet' = ToDoQty, 'script' = Lua GetTodoArgs maximum, 'missing' = both zero)." % ", ".join("%s %d" % kv for kv in sorted(N["killCountTags"].items(), key=lambda x: -x[1])),
      "- Scene mapping confidence of NPC interactions: %s (order-dp is never counted as resolved)." % ", ".join("%s %d" % kv for kv in sorted(N["sceneConfidence"].items(), key=lambda x: -x[1])),
      "- Quest EXP amount: %s (only `expFactor` is a sheet value; the amount is the pack's community equation and is labelled evidence-pack)." % ", ".join("%s %d" % kv for kv in N["expTags"].items()),
      "- Names: every quest, ENpcResident, BNpcName, EObjName, EventItem, Item, Emote, CFC and aetheryte name in the plan is re-read from the sheets by the checker (below). Blank-name ENpcResident / EObjName rows are carried as null.", "",
      "### Missing fields (count of step-level misses)", ""]
for k, v in sorted(N["missingCategories"].items(), key=lambda x: -x[1]):
    L.append("- %s: %d" % (k, v))
unres = [(q["questId"], q["name"], s["seq"], s["kind"], "; ".join(s["missing"][:3])) for q in QS for s in q["steps"] if s["status"] == "unresolved"]
L += ["", "### Gaps worth fixing first (unresolved steps by quest)", "", "| Quest | Name | Seq | Kind | Missing |", "|---:|---|---:|---|---|"]
seenq = collections.Counter()
for u in unres:
    seenq[u[0]] += 1
    if seenq[u[0]] <= 2:
        L.append("| %d | %s | %s | %s | %s |" % u)
L += ["", "Known data gaps (also in `blockers.md`): three steps typed `unknown` (66280 蠻神拉姆 seq 1, 66282 從森林歸來 seq 2, 66053 陰雲籠罩 seq 2) have a content-result listener (5010000 / 5020000) but no duty or QuestBattle parameter, so the duty they enter is missing (catalogue gap 1); kill steps whose ToDoQty is 0 and whose Lua counter maximum is lost (count missing); kill targets without a BNpcName; EObj placements for steps that only have a ToDo area Level row; issuer ENpc rows with blank names (e.g. 66060 issuer 1034221); `expAmount` only from the evidence pack; most NPC interactions carry order-dp scene confidence (see the confidence tally), so their Lua scene numbers are alignment guesses until measured in the client.", "",
      "## Capability summary", "", "- Quests with no hard blocker today: %d of %d; with no capability need at all: %d." % (N["freeNow"], N["quests"], N["noCaps"]),
      "- Top capabilities by quests needing them (see `blockers.md` for the full ranking, per-city earliest quests and evidence):", "", "| # | Capability | Cat | Quests | Sole hard blocker |", "|---|---|---|---:|---:|"]
for i, r in enumerate(B["ranking"][:10], 1):
    L.append("| %d | %s | %s | %d | %d |" % (i, r["capability"], r["category"], r["questsNeeding"], r["soleHardBlocker"]))
L += ["", "Territories visited: %d; not served by the server today: %d (%s). See `territories.md`." % (N["territoriesVisited"], len(N["unservedTerritories"]), ", ".join(str(x) for x in N["unservedTerritories"])), "",
      "## Checker", "", "`check_msq.py` (re-runnable): failures=%d warnings=%d. It re-reads Quest, ENpcResident, BNpcName, EObjName, EventItem, Item, Emote, ContentFinderCondition, Aetheryte/PlaceName and TerritoryType through `tools/job_audit/local_excel.read_sheet(row_ids=...)` (a different reader than the builder's `tools/story/_msq_schema.py`), re-reads %d Level rows (territory and position within 0.01) and the Quest sheet level of all %d quests, checks QuestBattle rows, prerequisite closure, route order and step structure. Counts: %s. Warnings: QuestBattle row 13 has an odd Quest column in the exported sheet; QuestBattle 5060/5061/5063 are `ContentFinderCondition.Content` values, not rows of the exported QuestBattle sheet." % (C["failures"], C["warnings"], C["counts"].get("level-checked", 0), C["counts"].get("level-sheet-checked", 0), ", ".join("%s %d" % kv for kv in sorted(C["counts"].items()) if kv[0].startswith("id-checked"))), "",
      "## Files", "", "- `out/msq-2.0-plan.json`: the plan (schema `original-client-msq-plan/1`, 299 quests, per-field tags); `out/msq-2.0-playable-subset.json`: id lists (no hard blocker / only unmeasured engine / already in playable.json); `out/territory-info.json`, `out/summary-numbers.json`, `out/check-result.json`.",
      "- `blockers.json`, `blockers.md`, `territories.md`, `summary.md`, `README.md`; scripts `build_msq.py`, `analyze.py`, `check_msq.py`, `make_summary.py`, `common.py`. Rebuild: build_msq.py, analyze.py, check_msq.py, make_summary.py (python -I -B).", ""]
(LANE / "summary.md").write_text("\n".join(L), encoding="utf-8", newline="\n")
R = ["# lane-msq", "", "Offline data lane (2026-12-07): playable-plan data for the whole A Realm Reborn 2.0 main scenario from the three starting cities. Engineering data only; nothing was launched or played.", "",
     "Read `summary.md` first, then `blockers.md` and `territories.md`. The plan `out/msq-2.0-plan.json` is **not** a drop-in `playable.json`: it carries every quest with `capabilities`/`blockedBy`, whereas `event_flow._available` offers whatever a playable.json lists. Use `out/msq-2.0-playable-subset.json` ids to select a gated subset.", "",
     "Per-step tags: sheet, script, client-layout, evidence-pack(path), inferred, missing. Evidence sources are read-only: installed TC sheets, data/original-client/*, work/quest-data/cache/records.json, data/story (text sheet names), and world-evidence-pack tables (untrusted, read as data, labelled).", ""]
(LANE / "README.md").write_text("\n".join(R), encoding="utf-8", newline="\n")
print("summary written")
