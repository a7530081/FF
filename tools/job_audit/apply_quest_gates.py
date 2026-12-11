"""Set requiredQuestId on implemented abilities that the TC sheet gates behind a class/job quest.

Source: data/jobs/reference/acquisition-audit.json (Action.UnlockLink; the sheet wins over the official guide page).
Only the 10 implemented jobs; every gate quest must exist in data/jobs/job-quests.json (build_job_quests.py adds them),
otherwise the skill would be locked for ever. Edits the catalog files in place without reformatting them.
"""
import json, re, sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
IMPLEMENTED = {"GLA","PLD","MRD","WAR","ARC","BRD","CNJ","WHM","THM","BLM"}


def main():
    audit = json.loads((PROJECT/"data/jobs/reference/acquisition-audit.json").read_text(encoding="utf-8"))
    quests = {q["questId"] for q in json.loads((PROJECT/"data/jobs/job-quests.json").read_text(encoding="utf-8"))["jobQuests"]}
    gates = {}
    for entity in audit["entities"].values():
        for row in entity["rows"]:
            if not row.get("gated") or row["section"] != "action" or not row.get("boundQuest"): continue
            for ability in row["ourData"]["abilities"]:
                if set(ability["jobIds"]) & IMPLEMENTED:
                    gates[(ability["file"], ability["abilityId"])] = row["boundQuest"]["id"]
    missing = sorted({q for q in gates.values() if q not in quests})
    if missing: sys.exit(f"gate quests not in job-quests.json: {missing}")
    changed = []
    for (file, ability), quest in sorted(gates.items()):
        path = PROJECT/"data/jobs"/file
        text = path.read_text(encoding="utf-8")
        pretty = re.search(r'(\n(\s*)"id": "' + re.escape(ability) + r'",\n)', text)
        compact = re.search(r'(\{"id":(\s?)"' + re.escape(ability) + r'",(\s?))', text)
        match = pretty or compact
        if not match: sys.exit(f"{ability}: definition not found in {file}")
        start = match.end()
        end = text.index("}", start) if compact and not pretty else text.index("\n" + match.group(2) + "}" if pretty else "}", start)
        body = text[start:end]
        existing = re.search(r'"requiredQuestId":\s*(\d+)', body)
        if existing:
            if int(existing.group(1)) == quest: continue
            if int(existing.group(1)) != 0: sys.exit(f"{ability}: requiredQuestId {existing.group(1)} differs from the sheet {quest}")
            body = body[:existing.start()] + body[existing.start():existing.end()].replace(existing.group(1), str(quest)) + body[existing.end():]
            text = text[:start] + body + text[end:]
        else:
            insert = (match.group(2) + f'"requiredQuestId": {quest},\n') if pretty else f'"requiredQuestId":{match.group(2)}{quest},{match.group(3)}'
            text = text[:start] + insert + text[start:]
        path.write_text(text, encoding="utf-8", newline="")
        changed.append({"file": file, "abilityId": ability, "requiredQuestId": quest})
    # Quest-gated traits (TC Trait.Quest). TraitDefinition.requiredQuestId honours them; set it where our kits carry the trait.
    kit_traits = {}
    for kit in sorted((PROJECT/"data/jobs/curated").glob("*.kit.json")):
        for trait in json.loads(kit.read_text(encoding="utf-8")).get("traits", []):
            kit_traits.setdefault(trait.get("traitId"), []).append({"kit": kit.name, "requiredQuestId": trait.get("requiredQuestId", 0)})
    traits = {}
    for abbr, entity in audit["entities"].items():
        for row in entity["rows"]:
            if row["section"] != "trait" or not row.get("gated") or not row.get("boundQuest"): continue
            key = row.get("sheetTraitId")
            traits[key] = {"traitId": key, "name": row["name"], "owner": row.get("ownerClass") or abbr, "sheetLevel": row.get("sheetLevel"),
                "questId": row["boundQuest"]["id"], "questName": row["boundQuest"].get("name"), "implementedJob": (row.get("ownerClass") or abbr) in IMPLEMENTED,
                "questInChain": row["boundQuest"]["id"] in quests, "inOurKits": kit_traits.get(key, [])}
    unapplied = [t for t in traits.values() for k in t["inOurKits"] if k["requiredQuestId"] != t["questId"]]
    if unapplied: sys.exit(f"gated traits present in kits need requiredQuestId: {[t['traitId'] for t in unapplied]}")
    out = PROJECT/"evidence/jobs/quest-gates-applied.json"
    out.write_text(json.dumps({"source": "data/jobs/reference/acquisition-audit.json (TC Action.UnlockLink)",
        "gates": [{"file": f, "abilityId": a, "requiredQuestId": q} for (f, a), q in sorted(gates.items())],
        "changedThisRun": changed,
        "questGatedTraits": {"count": len(traits), "sheetCountField": sum(e["counts"].get("questGatedTraits", 0) for e in audit["entities"].values()),
            "note": "None of these traits is in our kits yet, so none is applied; TraitDefinition.requiredQuestId gates a trait when a kit adds it.",
            "traits": sorted(traits.values(), key=lambda t: (t["owner"], t["sheetLevel"] or 0))}}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(gates)} gates, {len(changed)} changed")


if __name__ == "__main__":
    main()
