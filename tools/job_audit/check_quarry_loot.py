"""Verify the two quarry reward tables against the Lodestone boss coffers and TC items."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from build_job_trials import PROJECT, TABLES, fields, save
from local_excel import read_sheet


DUTY = "https://na.finalfantasyxiv.com/lodestone/playguide/db/duty/619923ac984/"
REWARDS = {
    4206: ("Kottos", "Plundered Ear Cuffs", "quarry-forewatch", 500),
    3786: ("Gyges The Great", "Foestriker's Boots", "quarry-ridgeback", 1000),
    3787: ("Gyges The Great", "Acolyte's Thighboots", "quarry-ridgeback", 1000),
    31424: ("Gyges The Great", "Plundered Shortbow", "quarry-ridgeback", 350),
}


def verify(official_html):
    catalog = json.loads((PROJECT/"data/jobs/quest-rewards.json").read_text("utf-8"))
    route = json.loads((PROJECT/"config/dungeons/windcut-quarry.json").read_text("utf-8"))["adventure"]
    items = read_sheet(TABLES, "Item", row_ids=set(REWARDS))
    html = official_html.decode("utf-8").split('>Other Rewards</h3>', 1)[0]
    sections = re.split(r'<h3 class="db-view__data__title--(?:silver|gold)">Boss</h3>', html)[1:]
    bosses = {re.search(r'<strong>([^<]+)</strong>', s).group(1): s for s in sections}
    assert len(bosses) == 3
    recorded = []
    for row, (boss, english_name, enemy, chance) in REWARDS.items():
        key = f"item.{row}"
        drop, = [d for d in route["drops"] if d["loot"]["itemId"] == key]
        assert drop["enemyId"] == enemy and drop.get("chancePerThousand", 1000) == chance
        assert row in route["nativeEquipment"]
        official_path = re.escape(urlsplit(drop["sourceUrl"]).path)
        item_link = rf'<a href="{official_path}"[^>]*>{re.escape(english_name)}</a>'
        assert re.search(item_link, bosses[boss]), (row, boss, english_name)
        local, = [i for i in catalog["nativeItems"] if i["id"] == key]
        source = fields(items, row)
        assert (local["name"], local["iconId"], local["itemLevel"], local["requiredLevel"]) == (
            source[9], source[10], source[11], source[40])
        recorded.append(dict(row=row, name=source[9], englishName=english_name,
            sourceIcon=source[10], sourceItemLevel=source[11], sourceEquipLevel=source[40],
            sourceClassJobCategory=source[43], nativeSlot=local["slot"], localModelMain=local["modelMain"],
            playableJobs=sorted(set(local["allowedJobs"]) & {"THM","BLM","MRD","WAR","ARC","BRD","CNJ","WHM"}),
            originalBossCoffer=boss, adaptedEnemy=enemy, adaptedChancePerThousand=chance, officialItem=drop["sourceUrl"]))
    assert not any(d["loot"]["itemId"] in {"field.quarry-guardcoat", "field.ironridge-band"} for d in route["drops"])
    save(PROJECT/"evidence/jobs/quarry-loot-source.json", dict(
        officialDuty=DUTY, officialHtmlSha256=hashlib.sha256(official_html).hexdigest(), tcSheet=items.sources,
        englishCrosscheck="https://github.com/xivapi/ffxiv-datamining/blob/master/csv/en/Item.csv",
        scope="The official Copperbell Mines boss coffers identify the original source. Encounter actors, route unlock level and personal drop chances belong to the Windcut Quarry adaptation.",
        items=recorded))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--official-html", type=Path)
    args = parser.parse_args()
    if args.official_html:
        content = args.official_html.read_bytes()
    else:
        with urlopen(Request(DUTY, headers={"User-Agent":"Mozilla/5.0"}), timeout=20) as response:
            content = response.read()
    verify(content)
