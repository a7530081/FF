# E19 data fix (owner brief): quest 66060 「超越幻想，究極武器」. TC 7.3 Quest sheet (work/e19/quest-tools/quest_issuer.py, read-only):
#   66060 Column1470 (issuer column, read by build_quest_steps.py) = 1034221, an ENpcResident row with an EMPTY name, IssuerLocation 0;
#   66060 Column1/2 (script ACTOR0) = 1006657 勞班; the live variant 70058 has issuer column 1006657 勞班 at Level row 4270118
#   (Level: territory 147, (-294.79, 88.0, -225.148), Object 1006657).
# 66060 looks like a superseded row (70058 replaces it); the player meets its issuer as 勞班. Only the 66060 issuer/accept actor is changed,
# labelled INFERRED, the sheet value is kept next to it (issuerSheetValue). The other quests whose issuer column is 1034221 are not touched.
# Text-level edit so the generated files keep their formatting. Idempotent.
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
Q = ROOT / "data/original-client/quests"
NOTE = ("E19: Quest.Column1470 (issuer) of 66060 is 1034221 (ENpcResident without a name, no Level row); the script ACTOR0 (Column2) "
        "and the issuer of the live variant 70058 (Level 4270118, territory 147) are 1006657 勞班. Issuer read as 勞班 (INFERRED); sheet value kept.")

def fix_block(text, start_marker, indent):
    old = (f'{indent}"id": 1034221,\n{indent}"kind": "ENpcResident",\n{indent}"name": "",\n{indent}"title": null,\n'
           f'{indent}"nameLabel": "client-sheet",\n{indent}"placementLabel": "unknown"\n')
    new = (f'{indent}"id": 1006657,\n{indent}"kind": "ENpcResident",\n{indent}"name": "勞班",\n{indent}"title": null,\n'
           f'{indent}"nameLabel": "INFERRED",\n{indent}"placementLabel": "INFERRED",\n{indent}"territoryId": 147,\n{indent}"levelId": 4270118,\n'
           f'{indent}"position": [-294.79, 88.0, -225.148],\n{indent}"issuerSheetValue": 1034221,\n{indent}"issuerNote": {json.dumps(NOTE, ensure_ascii=False)}\n')
    i = text.index(start_marker)
    j = text.index(old, i)
    return text[:j] + new + text[j + len(old):]

u = (Q / "unlocks.json").read_text(encoding="utf8")
if '"issuerSheetValue": 1034221' not in u:
    start = u.index('\n   "questId": 66060,')
    nxt = u.index('\n   "questId": ', start + 10)
    seg = u[start:nxt]
    seg = fix_block(seg, '"issuer": {', "    ")
    seg = fix_block(seg, '"role": "issuer"', "       ")
    u = u[:start] + seg + u[nxt:]
    json.loads(u)
    (Q / "unlocks.json").write_text(u, encoding="utf8")
s = json.loads((Q / "scenes/66060.json").read_text(encoding="utf8"))
for m in s["interactions"]:
    if m["sequence"] == 0 and m["actor"]["id"] == 1034221:
        m["actor"].update(id=1006657, name="勞班", nameLabel="INFERRED", sheetValue=1034221, note=NOTE)
(Q / "scenes/66060.json").write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf8")
print("66060 issuer ->", [m["actor"] for m in s["interactions"] if m["sequence"] == 0])
