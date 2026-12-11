"""Build a private local TC milestone campaign from known Quest rows and their references."""
import argparse
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import struct
import sys
import zlib

from campaign_recipe import CHAPTERS, CITIES, ROUTES, PATCH_LOG, PATCH_SOURCES

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "work"))
from export_sqpack import entries, extract

LAYOUT = json.loads(Path(__file__).with_name("tc-layout.json").read_text("utf-8"))
FORMATS = {1: "?", 2: "b", 3: "B", 4: "h", 5: "H", 6: "i", 7: "I", 9: "f"}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def string(body, start):
    """Read bounded SeString content. Stop at the string terminator outside payloads."""
    result = []
    index = start
    while index < len(body):
        if body[index] == 0:
            return "".join(result).strip()
        if body[index] != 2:
            end = index + 1
            while end < len(body) and body[end] not in (0, 2):
                end += 1
            result.append(body[index:end].decode("utf-8"))
            index = end
            continue
        macro, integer = body[index + 1:index + 3]
        index += 3
        if integer < 0xD0:
            count = integer - 1
        elif integer >= 0xF0:
            count = 0
            for bit in (8, 4, 2, 1):
                count <<= 8
                if (integer + 1) & bit:
                    count += body[index]
                    index += 1
        else:
            raise ValueError("Invalid SeString payload length")
        end = index + count
        if count < 0 or end >= len(body) or body[end] != 3:
            raise ValueError("Invalid SeString payload terminator")
        # Dynamic player names and game-state expressions remain unresolved.
        if macro == 0x10:
            result.append("\n")
        elif macro not in (0x13, 0x14, 0x19, 0x1A, 0x1B, 0x1C, 0x48, 0x49):
            result.append("〔…〕")
        index = end + 1
    raise ValueError("Missing SeString terminator")


def value(body, fixed, definition, offset=0):
    kind, position = definition
    position += offset
    if kind == 0:
        return string(body, fixed + struct.unpack_from(">I", body, position)[0])
    if kind >= 25:
        return bool(body[position] & (1 << (kind - 25)))
    return struct.unpack_from(">" + FORMATS[kind], body, position)[0]


class Tables:
    def __init__(self, root):
        self.root = root

    @lru_cache(maxsize=None)
    def header(self, name):
        raw = (self.root / (name + ".exh")).read_bytes()
        schema = LAYOUT["sheets"].get(name)
        if raw[:4] != b"EXHF" or schema and digest(raw) != schema["headerSha256"]:
            raise ValueError(f"{name} differs from the verified TC schema")
        fixed, field_count, page_count = struct.unpack_from(">HHH", raw, 6)
        offset = 32 + field_count * 4
        pages = [struct.unpack_from(">I", raw, offset + i * 8)[0] for i in range(page_count)]
        return fixed, pages

    def bodies(self, name, selected=None):
        fixed, pages = self.header(name)
        for j, start in enumerate(pages):
            if selected is not None and not any(start <= k and (j + 1 == len(pages) or k < pages[j+1]) for k in selected):
                continue
            file = self.root / f"{name}_{start}_tc.exd"
            if not file.is_file():
                file = self.root / f"{name}_{start}.exd"
            data = file.read_bytes()
            if data[:4] != b"EXDF":
                raise ValueError(file)
            for key, at in struct.iter_unpack(">II", data[32:32+struct.unpack_from(">I", data, 8)[0]]):
                if selected is not None and key not in selected:
                    continue
                size, subrows = struct.unpack_from(">IH", data, at)
                body = data[at+6:at+6+size]
                if subrows != 1 or len(body) != size or size < fixed:
                    raise ValueError(f"Invalid {name}/{key}")
                yield key, body, fixed

    def sheet(self, name, selected=None):
        fields = LAYOUT["sheets"][name]["fields"]
        return {key: {k: value(body, fixed, field) for k, field in fields.items()}
                for key, body, fixed in self.bodies(name, selected)}

    def journal(self, native):
        _, serial = native.rsplit("_", 1)
        name = f"quest/{int(serial)//100:03}/{native}"
        result = []
        for key, body, fixed in self.bodies(name):
            if fixed != 8:
                raise ValueError(f"Unexpected text sheet layout {name}")
            text = value(body, fixed, (0, 4))
            if text and text not in ("無", "空"):
                result.append({"rowId": key, "sourceKey": value(body, fixed, (0, 0)), "text": text})
        return name, result


class Cutscenes:
    def __init__(self, sqpack):
        self.sqpack = sqpack

    @lru_cache(maxsize=None)
    def index(self, repo):
        expansion = int(repo[2:]) if repo.startswith("ex") else 0
        base = self.sqpack / repo / f"03{expansion:02x}00.win32"
        return base, dict(entries(Path(str(base) + ".index2")))

    @lru_cache(maxsize=None)
    def reference(self, row, path):
        internal = "cut/" + path + ".cutb"
        bank, index = self.index(path.split("/")[0])
        packed = index.get(zlib.crc32(internal.encode("ascii")) ^ 0xffffffff)
        if packed is None or packed & 1:
            raise ValueError(f"Unresolved {internal}")
        with Path(str(bank) + f".dat{(packed & 14)>>1}").open("rb") as source:
            data, kind = extract(source, (packed & ~15)*8)
        if kind != 2 or data[:4] != b"CUTB":
            raise ValueError(f"Invalid {internal}")
        return {"id": row, "kind": "cutb", "path": internal, "sha256": digest(data), "bytes": len(data)}


def array_rows(body, fixed, key):
    layout = LAYOUT["sheets"]["Quest"][key]
    for i in range(layout["count"]):
        yield {k: value(body, fixed, field, i*layout["stride"]) for k, field in layout["fields"].items()}


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    temp.replace(path)


def build(install, output):
    sheets = Tables(install / "素材提取/named_tables/exd")
    cuts = Cutscenes(install / "game/sqpack")
    selected = {i for _, _, _, quests in CHAPTERS for i, _, _ in quests}
    raw, all_titles = {}, {}
    fields = LAYOUT["sheets"]["Quest"]["fields"]
    for key, body, fixed in sheets.bodies("Quest"):
        all_titles[key] = value(body, fixed, fields["Name"])
        if key not in selected:
            continue
        row = {k: value(body, fixed, field) for k, field in fields.items()}
        args = [(r["ScriptInstruction"], r["ScriptArg"]) for r in array_rows(body, fixed, "QuestParams")]
        todos = [(r["ToDoCompleteSeq"], [r[f"ToDoLocation.{j}"] for j in range(8) if r[f"ToDoLocation.{j}"]])
                 for r in array_rows(body, fixed, "TodoParams")]
        raw[key] = row, [(k,v) for k,v in args if k], [(s,loc) for s,loc in todos if loc]
    if set(raw) != selected:
        raise ValueError("Selected native quests missing")
    location_ids = {i for row, _, todos in raw.values() for i in
                    [row["IssuerLocation"]] + [loc for _, locs in todos for loc in locs] if i}
    levels = sheets.sheet("Level", location_ids)
    territories = sheets.sheet("TerritoryType", {r["Territory"] for r in levels.values()})
    places = sheets.sheet("PlaceName")
    genres = sheets.sheet("JournalGenre")
    expansions = sheets.sheet("ExVersion")
    cut_rows = sheets.sheet("Cutscene")
    actor_ids = {v for row, args, _ in raw.values() for v in
                 [row["IssuerStart"], row["TargetEnd"]] + [v for k,v in args if re.fullmatch(r"ACTOR\d+",k)]}
    actors = sheets.sheet("ENpcResident", actor_ids)

    def contact(actor, loc_id):
        result = {"baseId": actor, "name": actors.get(actor, {}).get("Singular", "")}
        if loc_id and loc_id in levels:
            loc = levels[loc_id]
            place = territories[loc["Territory"]]["PlaceName"]
            result.update(locationLevelId=loc_id, territoryId=loc["Territory"], territoryName=places[place]["Name"],
                          nativePosition=[loc["X"],loc["Y"],loc["Z"]], locationObjectId=loc["Object"])
        return result

    chapters = []
    for ch_id, patch_range, title, selection in CHAPTERS:
        quests = []
        for key, patch, summary in selection:
            row, args, todos = raw[key]
            journal, texts = sheets.journal(row["Id"])
            final_locations = [loc for seq, locs in todos if seq==255 for loc in locs]
            exact = next((i for i in final_locations if i in levels and levels[i]["Object"]==row["TargetEnd"]), None)
            target_loc = exact or (final_locations[0] if len(final_locations)==1 else None)
            giver = contact(row["IssuerStart"], row["IssuerLocation"])
            target = contact(row["TargetEnd"], target_loc)
            scenes = []
            for instruction, number in args:
                if not re.match(r"^(?:NCUT_|CUT_|CUTSCENE(?:_|\d))", instruction) or not number:
                    continue
                path = cut_rows.get(number, {}).get("Path")
                if path:
                    scenes.append({**cuts.reference(number,path), "instruction":instruction,
                                   "source": f"Quest/{key}.QuestParams → Cutscene/{number}.Path"})
            def category(item):
                return item["sourceKey"][len("TEXT_" + row["Id"] + "_"):]
            journal_rows = [x for x in texts if category(x).startswith("SEQ_")]
            journal_proof = [journal_rows[0],journal_rows[-1]] if len(journal_rows)>1 else journal_rows
            objective_rows = [x for x in texts if category(x).startswith("TODO_")]
            spoken = [x for x in texts if re.fullmatch(r"[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)*_\d{3}_\d+", category(x))
                      and not category(x).startswith(("SYSTEM","POP","QST","CHOICE","DIALOG","VOICEMAN"))
                      and "〔…〕" not in x["text"]]
            chosen = spoken[:3] + ([spoken[-1]] if len(spoken)>3 else [])
            before = [row[f"PreviousQuest.{j}"] for j in range(3) if row[f"PreviousQuest.{j}"]]
            objective = objective_rows[-1]["text"] if objective_rows else ""
            if not objective or "〔…〕" in objective:
                objective = "向" + target["name"] + "回報。" if target["name"] else "與任務指定的交付對象會合。"
            item = {"id":key,"nativeId":row["Id"],"title":row["Name"],"patch":patch,"summary":summary,
                    "objectiveText":ROUTES.get(key,(None,objective))[1],"requiredLevel":row["ClassJobLevel.0"],
                    "prerequisiteQuestIds":before,"nativePrerequisites":[{"id":v,"title":all_titles[v]} for v in before],
                    "previousQuestJoin":row["PreviousQuestJoin"],"issuer":giver,"target":target,
                    "journalGenreId":row["JournalGenre"],"journalGenre":genres[row["JournalGenre"]]["Name"],
                    "expansionId":row["Expansion"],"expansionName":expansions[row["Expansion"]]["Name"],
                    "dialogue":[{**line,"speakerKey":category(line).split("_")[0]} for line in chosen],
                    "journalEvidence":journal_proof,"nativeObjectives":objective_rows,"cutscenes":scenes,
                    "nativeBattleReferences":[{"instruction":k,"kind":"QuestBattle" if k.startswith("QUESTBATTLE") else "InstanceContent","id":v}
                        for k,v in args if re.fullmatch(r"(?:QUESTBATTLE|INSTANCEDUNGEON)_?\d+",k) and v],
                    "scriptActors":[{"instruction":k,**contact(v,None)} for k,v in args if re.fullmatch(r"ACTOR\d+",k) and v in actors],
                    "sources":[f"Quest/{key}", journal, f"JournalGenre/{row['JournalGenre']}", PATCH_SOURCES.get(patch,PATCH_LOG)]}
            if row["QuestClassJobSupply"]:
                item["nativeClassJobSupply"] = row["QuestClassJobSupply"]
            if key in CITIES:
                item["cityId"] = CITIES[key]
            if key in ROUTES:
                item["requiredRouteId"] = ROUTES[key][0]
            quests.append(item)
        chapters.append({"id":ch_id,"patch":patch_range,"title":title,"quests":quests})
    finish = [i for i,v in all_titles.items() if v == "迎向明日的路標"]
    if finish != [70909]:
        raise ValueError("TC endpoint changed")
    data = {"schemaVersion":1,"installedBuild":(install/"game/ffxivgame.ver").read_text().strip(),
            "coverage":{"lastVerifiedMainScenarioPatch":"7.3","lastVerifiedQuestId":70909,
                        "localScope":"台服精選主線。原版前置、任務地點與劇情事件按台服資料保存。章節推進、兩個新生副本及六場後續主線戰鬥依本作小隊玩法改編。",
                        "officialSource":"https://www.ffxiv.com.tw/web/special/dawntrail/patch_7_3/",
                        "cutsceneScope":"CUTB 已驗證路徑、標頭與雜湊。能否在此客戶端播放，另由場景轉換清單決定。"},
            "chapters":chapters}
    write(output, data)
    print(f"{len(chapters)} chapters; {len(selected)} quests; {sum(len(q['cutscenes']) for c in chapters for q in c['quests'])} source cut references")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", type=Path, default=Path("D:/Download/FINAL FANTASY XIV TC"))
    parser.add_argument("--output", type=Path, default=PROJECT/"config/story/campaign.json")
    arguments = parser.parse_args()
    build(arguments.install, arguments.output)
