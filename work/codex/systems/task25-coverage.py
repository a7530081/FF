"""Check that every row of the original 47-system inventory has an auditable offline proposal."""
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
CATALOG=json.loads((HERE/"systems.json").read_bytes())
ALIAS={"triad":"gold-saucer/cards-tickets","lottery":"gold-saucer/cards-tickets","jumbo":"gold-saucer/cards-tickets",
       "housing":"housing/estate-services","npc":"solo-round3/npc","market":"solo-round3/market","mail":"solo-round3/mail"}
ACTIVITIES={"arcade":"arcade basket botany gilgamesh mining moogle tower","gates":"gates airforce courier dance leap slice survivor",
            "fashion":"fashion","mahjong":"mahjong","racing":"racing","minions":"verminion"}
for folder, names in ACTIVITIES.items():
    for name in names.split(): ALIAS[name]="gold-saucer/activities/"+folder
def locate(slug):
    if slug in ALIAS:
        return HERE/ALIAS[slug]
    candidates=[d for d in (HERE/slug,HERE/"solo-round1"/slug,HERE/"solo-round2"/slug) if d.is_dir()]
    if len(candidates)!=1: raise ValueError((slug,candidates))
    return candidates[0]
def main():
    rows=[]
    seen=set()
    for s in CATALOG:
        slug=s["slug"]
        assert slug not in seen
        seen.add(slug)
        directory=locate(slug)
        guide=directory/"README.md"
        patches=sorted(directory.glob("*.patch"))
        if slug in {"mounts", "shops", "teleport"}:
            guide = HERE / "handoff/default-off/README.md"
            patches = [guide.parent / f"{slug}.patch"]
        if slug == "mahjong":
            patches.append(directory / "solo-hand/rules.patch")
            guide = directory / "solo-hand/README.md"
        if slug == 'racing':
            patches.append(directory / 'solo-tutorial/rules.patch')
            guide = directory / 'solo-tutorial/README.md'
        if slug == 'triad':
            patches.append(directory / 'deck-editor/editor.patch')
            patches.append(directory / 'deal-rules/deal.patch')
            patches.append(directory / 'type-rules/types.patch')
            patches.append(directory / 'rematch-combo/rules.patch')
        if slug == 'housing':
            patches.append(HERE / 'housing/storage-evidence/storage-rule.patch')
            patches.append(HERE / 'housing/lottery/lottery.patch')
            patches.append(HERE / 'housing/staff-shops/staff-shops.patch')
            patches.append(HERE / 'housing/combined-estate/combined.patch')
        if slug == 'jumbo':
            patches.append(directory / 'weekly-claims/counter.patch')
        if slug == 'airforce':
            patches.append(directory / 'airforce/airforce.patch')
            guide = directory / 'airforce/README.md'
        if slug == 'verminion':
            patches.append(directory / 'solo-tutorial/tutorial.patch')
            guide = directory / 'solo-tutorial/README.md'
        assert guide.is_file() and patches and all(p.is_file() for p in patches), (slug, directory)
        rows.append((s["priority"],s["system"].replace("金蝶","金碟"),slug,guide.relative_to(HERE).as_posix(),
                     [p.relative_to(HERE).as_posix() for p in patches]))
    assert len(rows)==47
    lines=["# 單人系統逐項交付索引","","47 個原始盤點列按原順序對照提案。同一套規則涵蓋多個原生子活動時，各列指向同一包。每項的正反例、未證行為與待實機條件以各包說明為準。","",
           "|優先|系統|規則與驗收|","|---|---|---|"]
    for priority,name,slug,guide,patches in rows:
        links="、".join(f"[{Path(p).name}]({p})" for p in patches)
        lines.append(f"|{priority}|{name}|[驗收]({guide})，{links}|")
    (HERE/"task25-coverage.md").write_text("\n".join(lines)+"\n",encoding="utf8")
    print(len(rows),"systems;",len({p for *_,patches in rows for p in patches}),"distinct selected patches")
if __name__=="__main__": main()
