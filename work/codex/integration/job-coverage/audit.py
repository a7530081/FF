"""Compare existing local sheets, production loaders and disposable combat runs."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from collections import Counter
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
J = ROOT / "data/jobs"
Q = ROOT / "data/original-client/quests"
PROFILES = ("default", "role", "four", "combined")
LEVELS = (30, 50, 60, 70, 80, 90, 100)


class Mismatch(ValueError):
    pass


def require(ok: bool, why: str) -> None:
    if not ok:
        raise Mismatch(why)


def read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def keyed(rows, key: str, label: str) -> dict:
    out = {}
    for row in rows:
        value = row[key]
        require(value not in out, f"{label} duplicate {key} {value}")
        out[value] = row
    return out


def merge_row(mapping: dict, key, value, label: str) -> None:
    require(mapping.setdefault(key, value) == value, f"Conflicting {label} for {key}")


def table(rows) -> str:
    s = io.StringIO()
    w = csv.DictWriter(s, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return s.getvalue()


def digest(value) -> str:
    payload = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def candidates(path: Path) -> set[int]:
    ids = set()
    for f in sorted(path.glob("*.json")):
        if not f.stem.isdigit():
            continue
        doc = read(f)
        record = doc.get("definition", doc)
        code = record.get("questId", record.get("id"))
        require(code == int(f.stem), f"Quest filename and ID differ {path.name}/{f.name}")
        ids.add(code)
    return ids


def local_data():
    loaded = {}
    files = read(J / "catalog-manifest.json")["files"]
    require(len(set(files)) == len(files), "Duplicate manifest file")
    for name in files:
        require(name == Path(name).name and name.endswith(".json"), "Unexpected manifest path")
        for j in read(J / name).get("jobs", []):
            require(j["id"] not in loaded, "Duplicate manifest job " + j["id"])
            loaded[j["id"]] = j
    jobs, raw, links, traits, versions = {}, {}, {}, {}, set()
    for path in sorted((J / "generated").glob("*/actions.json")):
        doc, ts = read(path), read(path.with_name("traits.json"))
        job = doc["job"]
        abbr = job["abbr"]
        require(abbr not in jobs and path.parent.name.upper() == abbr == ts["job"]["abbr"], f"Job path {abbr}")
        versions.update([doc["sourceClientVersion"], ts["sourceClientVersion"]])
        actions = keyed(doc["actions"], "id", abbr)
        job_traits = keyed(ts["traits"], "id", abbr + " traits")
        jobs[abbr] = dict(job, actions=actions, traits=job_traits)
        for aid, action in actions.items():
            sheet, flags = action["sheet"], action["flags"]
            level, qid = sheet["unlockLevel"], sheet["unlockLink"] or 0
            merge_row(raw, aid, (level, qid, flags["limitBreakTier"]), "action")
            if not flags["limitedJob"] and qid:
                merge_row(links, aid, qid, "action lock")
        for tid, trait in job_traits.items():
            source = trait["sheet"].get("quest")
            if source:
                merge_row(traits, tid, source["id"], "trait lock")
    require(len(versions) == 1, "Missing or mixed generated client stamps")
    require(len({j["id"] for j in jobs.values()}) == len(jobs), "Duplicate class/job ID")
    quest_file = read(J / "job-quests.json")
    legacy = keyed(quest_file["jobQuests"], "questId", "job quest")
    index = keyed(quest_file["jobQuestIndex"], "jobId", "job index")
    promo = keyed((q for q in legacy.values() if q["kind"] == "promotion"), "targetJobId", "promotion")
    items = keyed(read(Q.parent / "items/items.json")["rows"], "id", "item")
    require(set(promo) == set(index) == {k for k, j in jobs.items() if not j["isBaseClass"]}, "Promotion job list")
    for k, row in promo.items():
        j, ref = jobs[k], index[k]
        require(j["id"] == ref["classJobId"] and j["startingLevel"] == ref["startingLevel"], f"{k} index")
        require(row["questId"] == j["unlockQuestId"] == ref["questId"], f"{k} unlock quest")
        require(row["requiredLevel"] == ref["requiredLevel"], f"{k} acquisition level")
        require((row["baseJobId"] or None) == j["parentAbbr"], f"{k} promotion base")
        soul = row["soulCrystalItemId"]
        require(soul == j["soulCrystalItemId"] and soul in items and 13 in items[soul].get("slots", []),
                f"{k} soul crystal identity or slot")
    playable = keyed(read(Q / "playable.json")["quests"], "questId", "playable")
    family = {r["questId"] for f in Q.glob("class-*.json") for r in read(f)["quests"]}
    proposals = {d.name: candidates(d) for pattern in ("e27-job-*", "e27-*-jobs") for d in sorted(Q.glob(pattern))}
    kits = {p.name for p in (J / "e28-kits").iterdir() if p.is_dir() and any(p.glob("*.json"))}
    patches = {p.parent.name[4:] for p in (ROOT / "work/e27/lanes").glob("kit-*/*.patch")}
    hw = {}
    for abbr in ("DRK", "MCH", "AST"):
        records = [read(p) for p in sorted((J / "e28-kits" / abbr).glob("*.json"))]
        sheet, = [row for row in records if isinstance(row, dict) and "jobs" in row]
        job, = sheet["jobs"]
        require(job["id"] == abbr and job["sourceClassJobId"] == jobs[abbr]["id"], f"{abbr} candidate ID")
        require(f'jobquest.{promo[abbr]["questId"]}' in job["requiredUnlocks"], f"{abbr} candidate quest")
        hw[abbr] = (len(sheet["abilities"]), job["promotionLevel"], promo[abbr]["requiredLevel"])
    return dict(jobs=jobs, loaded=loaded, files=files, version=versions.pop(), raw=raw, links=links, traits=traits,
                legacy=legacy, index=index, promo=promo, playable=playable, family=family, proposals=proposals,
                kits=kits, patches=patches, hw=hw)


def check_ability(row, raw, links):
    code = row["Id"]
    level = row["MinPermanentLevel"]
    require(1 <= level <= 100, f"{code} level {level}")
    if row["SourceActionIds"]:
        first = row["SourceActionIds"][0]
        require(row["RequiredQuestId"] == links.get(first, 0), f"{code} primary UnlockLink differs")
        if first in raw:
            origin, _, limit = raw[first]
            require(level == origin or (limit and origin == 0), f"{code} level {level} differs from {origin}")


def check_sample(sample, eligible, abilities, label):
    level = sample["level"]
    owned = set(sample["owned"])
    require(len(owned) == len(sample["owned"]), f"{label} duplicate owned ability")
    require(owned <= eligible, f"{label} ineligible ability")
    require(set(sample["decisions"]) <= owned and set(sample["landed"]) <= owned, f"{label} unowned action")
    if sample["gate"] == "full":
        require(bool(sample["landed"]), f"{label} no owned hit")
    for code in owned:
        a = abilities[code]
        require(a["MinPermanentLevel"] <= level, f"{label} unsynced {code}")
        require(not a["RequiredQuestId"] or a["RequiredQuestId"] in sample["gates"], f"{label} locked {code}")
    return {code for code in owned if abilities[code]["SourceActionIds"]}


def audit_profile(profile, data, reachable):
    key = profile["key"]
    jobs = keyed(profile["details"], "Id", key)
    abilities = keyed(profile["ability"], "Id", key)
    require(set(jobs) == set(data["loaded"]), f"{key} loader differs from manifest")
    require(sorted(data["legacy"]) == profile["jobQuests"] and sorted(data["index"]) == profile["jobIndex"],
            f"{key} legacy quest loads differ")
    require(profile["roles"] == (key in ("role", "combined")) and profile["extended"] == (key in ("four", "combined")),
            f"{key} switch mismatch")
    for row in abilities.values():
        check_ability(row, data["raw"], data["links"])
    gates = {a["RequiredQuestId"] for a in abilities.values() if a["RequiredQuestId"]} | set(profile["traits"])
    require(sorted(gates - reachable) == profile["interim"], f"{key} interim and reachability differ")
    used, advanced, chosen, missing = set(), set(), set(), set()
    rows = {}
    for ident, item in jobs.items():
        source, manifest = data["jobs"][ident], data["loaded"][ident]
        require(item["SourceClassJobId"] == source["id"] == manifest["sourceClassJobId"], f"{ident} sheet ID")
        require(item["BaseJobId"] == source["parentAbbr"] == manifest.get("baseJobId"), f"{ident} parent")
        require(item["starter"] == bool(manifest.get("startingTownId")), f"{ident} starting town")
        if item["BaseJobId"]:
            promo = data["promo"][ident]
            require(item["PromotionLevel"] == promo["requiredLevel"] and
                    f'jobquest.{promo["questId"]}' in item["RequiredUnlocks"], f"{ident} promotion rule")
        eligible = set(item["eligible"])
        expected = [("strict", 100), ("interim", 100)] + [("full", n) for n in LEVELS]
        require([(s["gate"], s["level"]) for s in item["samples"]] == expected, f"{ident} incomplete matrix")
        matrix = []
        for s in item["samples"]:
            label = f"{key}/{ident}/{s['gate']}/{s['level']}"
            owned = check_sample(s, eligible, abilities, label)
            if s["gate"] == "full":
                require(set(item["required"]) <= set(s["gates"]), f"{label} missing synthetic gates")
            matrix.append(owned)
        strict, interim, full = matrix[0], matrix[1], matrix[-1]
        if not gates & reachable:
            require(interim == full, f"{key}/{ident} missing provisional grants")
        strict_flags = {int(flag.split(".")[1]) for flag in item["RequiredUnlocks"] if flag.startswith("jobquest.")}
        require(set(item["samples"][0]["gates"]) <= strict_flags, f"{ident} unexpected strict flags")
        used.update(full)
        high = {code for code in full if abilities[code]["MinPermanentLevel"] >= 60}
        picks = high & set(item["samples"][-1]["decisions"])
        advanced.update(high)
        chosen.update(picks)
        rows[ident] = dict(strict=len(strict), provisional=len(interim), fully_qualified=len(full),
                           eligibility=sum(bool(abilities[x]["SourceActionIds"]) for x in eligible),
                           max_required=max((abilities[x]["MinPermanentLevel"] for x in full), default=0),
                           advanced=len(high), advanced_picked=len(picks), gates=len(item["required"]),
                           **{f"level_{n}": len(active) for n, active in zip(LEVELS[:-1], matrix[2:-1])})
    primary = {a["SourceActionIds"][0] for a in abilities.values() if a["SourceActionIds"]}
    all_ids = {name for a in abilities.values() for name in a["SourceActionIds"]}
    for a in abilities.values():
        missing.update((a["Id"], code) for code in a["SourceActionIds"] if code not in data["raw"])
    return dict(rows=rows, gates=gates, primary=primary, all_ids=all_ids, missing=missing,
                abilities=len(abilities), attached=sum(bool(a["SourceActionIds"]) for a in abilities.values()),
                used=used, advanced=advanced, chosen=chosen, trait_gates=set(profile["traits"]),
                strict_missing=sum(len(set(j["samples"][-1]["owned"]) - set(j["samples"][0]["owned"])) for j in jobs.values()),
                tests=len(jobs)*len(LEVELS), digest=digest(profile))


def analyze(data, runtime):
    profiles = keyed(runtime["profiles"], "key", "profile")
    require(tuple(profiles) == PROFILES, "Profiles missing or out of order")
    links = data["links"]
    require(links == {int(k): v for k, v in runtime["links"].items()}, "Loader and generated action locks differ")
    play, reachable = set(data["playable"]), set(runtime["reachable"])
    require(sorted(play) == runtime["quests"] and reachable <= play, "Loaded playable IDs differ")
    classes = {job for entry in data["promo"].values() if entry["baseJobId"]
               for job in (entry["baseJobId"], entry["targetJobId"])}
    categories = runtime["categoryJobs"]
    combat = {qid for qid, q in data["playable"].items()
              if classes.intersection(categories.get(q["requirements"]["categoryName"], []))}
    require(sorted(combat) == runtime["combatQuests"], "Combat categories and loaded class pairs differ")
    legacy = data["legacy"]
    old = {k for k, row in legacy.items() if row["kind"] in ("promotion", "class", "job")}
    progress = combat | (old & play)
    promotions = {q["questId"] for q in data["promo"].values()}
    summary = {k: audit_profile(p, data, reachable) for k, p in profiles.items()}
    default, full = summary["default"], summary["combined"]
    for a, b in (("default", "role"), ("default", "four"), ("role", "combined"), ("four", "combined")):
        require(summary[a]["all_ids"] <= summary[b]["all_ids"], f"Removed source IDs between {a} and {b}")
    for a, b in (("default", "role"), ("default", "four")):
        require(summary[b]["attached"] > summary[a]["attached"], f"{b} produced no additions")
    family, props = data["family"], data["proposals"]
    available = family.union(*props.values())
    qlinks, trait_ids = set(links.values()), set(data["traits"].values())
    require(qlinks | trait_ids <= available, "Some skill/trait gates lack a local quest reference")
    require(default["gates"] <= qlinks | trait_ids and full["gates"] <= qlinks | trait_ids, "Unknown runtime quest gate")
    cross = []
    for qid in sorted(qlinks | trait_ids | promotions):
        cross.append(dict(quest_id=qid, action_count=sum(v == qid for v in links.values()),
                          trait_count=sum(v == qid for v in data["traits"].values()),
                          promotion=next((j for j, q in data["promo"].items() if q["questId"] == qid), ""),
                          default_gate=int(qid in default["gates"]), combined_gate=int(qid in full["gates"]),
                          legacy_rule=int(qid in legacy), family=int(qid in family),
                          candidate_directories=" ".join(d for d, ids in props.items() if qid in ids),
                          formally_loaded=int(qid in play), reachable=int(qid in reachable)))
    rows = []
    for ident, source in sorted(data["jobs"].items(), key=lambda pair: pair[1]["id"]):
        skills = source["actions"]
        raw = [r["sheet"]["unlockLevel"] for r in skills.values()]
        kind = "class" if source["isBaseClass"] else "limited" if source["isLimitedJob"] else "job"
        row = dict(job=ident, kind=kind, parent=source["parentAbbr"] or "", starting_level=source["startingLevel"],
                   acquisition_level=data["promo"].get(ident, {}).get("requiredLevel", ""),
                   promotion_quest=source["unlockQuestId"] or "", raw_rows=len(skills),
                   raw_60plus=sum(level >= 60 for level in raw), raw_max=max(raw),
                   raw_linked=sum(bool(r["sheet"]["unlockLink"]) for r in skills.values()),
                   raw_traits=len(source["traits"]), e28_data=int(ident in data["kits"]),
                   e27_patch=int(ident in data["patches"]), manifest=int(ident in data["loaded"]))
        for prefix, info in (("default", default), ("combined", full)):
            for field in next(iter(info["rows"].values())):
                row[f"{prefix}_{field}"] = info["rows"].get(ident, {}).get(field, "")
        rows.append(row)

    def groups(ids):
        return f"{len(ids)} | {len(ids & play)} | {len(ids & reachable)}"

    text = [
        "# 戰鬥職、特職與技能載入核對",
        "",
        f"本地資料戳 `{data['version']}`。7.3 是目標範圍，資料戳本身無法證實版本完整度。下列結果只涵蓋本機離線規則，未連接遊戲。",
        "",
        f"正式清單 {len(data['files'])} 檔載入 {len(data['loaded'])} 職，其中有起始城 {sum(bool(j.get('startingTownId')) for j in data['loaded'].values())} 職、"
        f"基礎職 {sum(not j.get('baseJobId') for j in data['loaded'].values())} 職、配對轉職 {sum(bool(j.get('baseJobId')) for j in data['loaded'].values())} 職。"
        f"原表共 {len(data['jobs'])} 職，未列入正式清單的有 {'、'.join(sorted(set(data['jobs']) - set(data['loaded'])))}。"
        f"可找到 {len(data['kits'])} 份職業資料夾、{len(data['patches'])} 份提案目錄，目錄存在無法證實可載入。",
        "",
        "## 技能",
        "",
        f"生成表含 {sum(len(j['actions']) for j in data['jobs'].values())} 筆職業動作列，合併共用編號後 {len(data['raw'])} 個，"
        f"含角色職能、條件動作、極限技與限定職。非限定職帶任務鎖的動作去重後 {len(links)} 個。"
        f"角色等級可達 100。所有 {sum(r['tests'] for r in summary.values())} 場滿足條件的合成戰鬥均在 30 秒內至少一次由持有能力造成傷害。",
        "",
        "| 設定 | 能力定義 | 有來源 | 來源編號去重 | 100 級實授 | 其中 60+ | 60+ 策略選過 | 任務鎖 | 預設放行 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for k, b in summary.items():
        text.append(f"| {k} | {b['abilities']} | {b['attached']} | {len(b['all_ids'])} | {len(b['used'])} | "
                    f"{len(b['advanced'])} | {len(b['chosen'])} | {len(b['gates'])} | {len(b['gates'] - reachable)} |")
    text += [
        "",
        "實授與策略統計只計帶來源的能力，跨職業按能力代碼去重。60+ 指能力本身要求等級至少 60。等級同步、替換鏈及共用技能會影響筆數。"
        "策略未選用的動作仍可能需要治療、多人、敵方詠唱等觸發條件。",
        "",
        "| 職業 | 原始列 | 預設嚴格／臨時／全解 | 預設最高門檻 | 合併全解 | 合併最高門檻 | 合併 60+ 實授／選過 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        k = r["job"]
        if k not in default["rows"]:
            continue
        b, c = default["rows"][k], full["rows"][k]
        text.append(f"| {k} | {r['raw_rows']} | {b['strict']}／{b['provisional']}／{b['fully_qualified']} | {b['max_required']} | "
                    f"{c['fully_qualified']} | {c['max_required']} | {c['advanced']}／{c['advanced_picked']} |")
    text += [
        "",
        "## 任務來源與實際載入",
        "",
        "| 集合，互有重疊 | 去重 ID | 正式列入 | 預設可達 |",
        "|---|---:|---:|---:|",
        f"| 舊規則表 | {groups(set(legacy))} |",
        f"| 其中轉職 | {groups(promotions)} |",
        f"| 2.0 職系檔 | {groups(family)} |",
        f"| 戰鬥職限定分類 | {groups(combat)} |",
        f"| 進度程式另含舊規則中的 class、job、promotion | {groups(progress)} |",
        f"| 原表技能鎖 | {groups(qlinks)} |",
        f"| 原表特性鎖 | {groups(trait_ids)} |",
        f"| 正式技能組任務鎖 | {groups(default['gates'])} |",
        f"| 合併技能組任務鎖 | {groups(full['gates'])} |",
    ]
    for suffix in ("hw", "sb", "shb", "ew", "dt"):
        name = f"e27-{suffix}-jobs"
        text.append(f"| {name} 數字檔 | {groups(props[name])} |")
    text += [
        "",
        f"舊表分類 {'、'.join(f'{k} {n}' for k, n in sorted(Counter(q['kind'] for q in legacy.values()).items()))}。"
        f"戰鬥職限定分類中有 {len(combat - set(legacy))} 個 ID 不在舊規則表。"
        f"轉職識別、取得等級、父職業和 {len(promotions)} 顆職業之證的物品欄位均可核對。"
        f"正式列入的轉職任務為 {'、'.join(map(str, sorted(promotions & play))) or '無'}，"
        f"預設可達的有 {len(promotions & reachable)} 個。",
        "",
        "## 建議優先處理",
        "",
        f"1. [任務對照](gates.csv) 能定位所有 {len(qlinks)} 個技能與 {len(trait_ids)} 個特性任務鎖。"
        f"合併組有 {len(full['gates'] & family)} 個可回查 2.0 職系、"
        f"{len(full['gates'] & props['e27-hw-jobs'])} 個可回查 3.0、"
        f"{len(full['gates'] & props['e27-sb-jobs'])} 個可回查 4.0。先補可達前置、任務步驟及轉職獎勵，保留嚴格模式作負測。",
        f"2. 合併組有 {len(full['trait_gates'])} 個特性鎖進入執行期。原始特性列未必有對應的實作，應先核對特性繫結。",
        "3. 3.0 候選資料的能力列／包內等級／取得門檻分別為 " +
        "、".join(f"{k} {'／'.join(map(str, values))}" for k, values in data["hw"].items()) +
        "。應區分角色取得資格與就職起始等級。",
        f"4. 有 {len(full['missing'])} 筆來源 ID 缺少對應的生成動作列，詳見 [檢查說明](README.md)。"
        "另見 [逐職矩陣](jobs.csv) 核對可用上限。仍需實機驗證自然取得職業之證、換職後技能欄、降級及還原。",
        "",
    ]
    checks = {k: v["digest"] for k, v in summary.items()}
    checks["sources"] = digest(sorted(data["raw"].items()))
    checks["missing"] = sorted(full["missing"])
    checks["traitLinks"] = digest(sorted(data["traits"].items()))
    checks["questPaths"] = digest([runtime["quests"], runtime["reachable"], runtime["combatQuests"]])
    return {"RESULTS.md": "\n".join(text), "jobs.csv": table(rows), "gates.csv": table(cross),
            "checks.json": json.dumps(checks, indent=2, ensure_ascii=False) + "\n"}


def negative_checks():
    """Exercise the error paths with tiny in-memory examples. Do not edit real data."""
    ability = {"Id": "a", "MinPermanentLevel": 60, "SourceActionIds": [10], "RequiredQuestId": 7}
    raw, links = {10: (60, 7, None)}, {10: 7}
    sample = {"level": 60, "owned": ["a"], "decisions": ["a"], "landed": ["a"], "gates": [7], "gate": "full"}
    check_ability(ability, raw, links)

    def test_sample(**changes):
        return check_sample(dict(sample, **changes), {"a"}, {"a": ability}, "synthetic")

    require(test_sample() == {"a"}, "Invalid positive control")
    cases = [
        lambda: keyed([ability, ability], "Id", "synthetic"),
        lambda: merge_row({10: 7}, 10, 8, "synthetic"),
        lambda: check_ability(dict(ability, MinPermanentLevel=61), raw, links),
        lambda: check_ability(dict(ability, RequiredQuestId=8), raw, links),
        lambda: test_sample(level=59),
        lambda: test_sample(gates=[]),
        lambda: test_sample(landed=[]),
        lambda: test_sample(decisions=["b"]),
        lambda: test_sample(owned=["a", "b"]),
    ]
    for i, case in enumerate(cases, 1):
        try:
            case()
        except Mismatch:
            continue
        raise Mismatch(f"Fault injection {i} did not trigger a rejection")
    print(f"PASS {len(cases)} negative controls")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    negative_checks()
    runtime = read(HERE / ".artifacts/runtime.json")
    output = analyze(local_data(), runtime)
    for name, payload in output.items():
        path = HERE / name
        if args.refresh:
            require(not path.is_symlink(), f"Refusing symlink {name}")
            path.write_text(payload, encoding="utf-8", newline="\n")
        else:
            require(path.read_text(encoding="utf-8") == payload, f"{name} changed, review inputs before refresh")
    print("PASS source rows, promotion pairs, crystal slots, job locks, quest paths and profile baselines")


if __name__ == "__main__":
    main()
