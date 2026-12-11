"""Verify and summarize completed quarry HTTP captures, including separately run seed cohorts."""

import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import mean, median


PROJECT = Path(__file__).resolve().parents[1]
EVIDENCE = PROJECT / "evidence/combat"
CATALOG = json.loads((PROJECT / "data/jobs/blackmage-v31.json").read_text("utf-8"))
PROFILES = {entry["id"]: entry for entry in CATALOG["builds"] if entry["id"].startswith("blm.")}
SKILL_NAMES = {entry["id"]: entry["name"] for entry in CATALOG["abilities"]}
REQUIRED_BOSSES = {"quarry-forewatch", "quarry-ridgeback"}
ENCOUNTERS = ["windcut.forecourt", "windcut.ridge"]


def add_counts(mappings):
    total = Counter()
    for mapping in mappings:
        total.update(mapping)
    return dict(total.most_common())


def validate_capture(rows):
    pairs = {}
    for row in rows:
        group = pairs.setdefault(row["seed"], {})
        assert row["build"] not in group, ("duplicate seed and build", row["seed"], row["build"])
        group[row["build"]] = row["runId"]
        settlement = row["settlement"]
        assert settlement["runId"] == row["runId"]
        assert settlement["dungeonId"] == "windcut.quarry" and settlement["jobId"] == "BLM"
        assert settlement["cleared"] == (row["phase"] == "completed")
        assert len(row["choices"]) == settlement["choicesMade"]
        assert all(card["choice"] in card["options"] for card in row["choices"])
        events = row["events"]
        assert all(e["sequence"] == index for index, e in enumerate(events, start=1)), row["runId"]
        assert all(e["tick"] <= f["tick"] for e, f in zip(events, events[1:]))
        assert sum(e["kind"] == "enemy-hit" and e["targetId"] == settlement["characterId"] for e in events) == row["hitCount"]
        if settlement["cleared"]:
            kills = {e["targetId"] for e in events if e["kind"] == "enemy-defeated"}
            assert REQUIRED_BOSSES <= kills and set(row["bosses"]) == REQUIRED_BOSSES
            assert [stage["id"] for stage in row["encounters"]] == ENCOUNTERS
            assert row["intermission"]["status"] == "safe"
            assert settlement["careerExperienceAwarded"] > 0 and settlement["loot"]
    for seed, group in pairs.items():
        assert set(group) == set(PROFILES) and len(set(group.values())) == 1, ("unpaired", seed, group)
    return pairs


def summarize(rows):
    summary = {}
    for build in PROFILES:
        cohort = [row for row in rows if row["build"] == build]
        wins = [row for row in cohort if row["settlement"]["cleared"]]
        times = [row["combatSeconds"] for row in wins]
        utilities = Counter()
        selected = Counter()
        incoming = Counter()
        for row in cohort:
            selected.update(card["choice"] for card in row["choices"])
            utilities.update(e["abilityId"] for e in row["events"] if e["kind"] == "utility-used"
                             and e["actorId"] == row["settlement"]["characterId"])
            incoming.update(e["abilityId"] for e in row["events"] if e["kind"] == "enemy-hit"
                            and e["targetId"] == row["settlement"]["characterId"])
        summary[build] = {
            "runs": len(cohort), "clears": len(wins),
            "medianClearSeconds": round(median(times), 3) if times else None,
            "minClearSeconds": min(times, default=None), "maxClearSeconds": max(times, default=None),
            "meanHits": mean(row["hitCount"] for row in cohort),
            "meanIncomingDamage": mean(row["incomingDamage"] for row in cohort),
            "hitsPerCombatMinute": round(60 * sum(row["hitCount"] for row in cohort) /
                                          sum(row["combatSeconds"] for row in cohort), 3),
            "meanCastsWhileMoving": mean(row["castingWhileMoving"] for row in cohort),
            "medianSecondsByEncounter": {
                "windcut.forecourt": round(median((r["encounters"][1]["atTick"] - r["startTick"]) / 60 for r in wins), 3),
                "windcut.ridge": round(median((r["finalTick"] - r["encounters"][1]["atTick"]) / 60 for r in wins), 3),
            } if wins else {},
            "completedCasts": add_counts(row["casts"] for row in cohort),
            "damageBySkill": add_counts(row["damage"] for row in cohort),
            "utilityUses": dict(utilities.most_common()), "incomingHitsByAction": dict(incoming.most_common()),
            "cardsSelected": dict(selected.most_common()),
        }
    return summary


def write_markdown(path, report):
    title = "# 風切採石場黑魔三流派實戰比較"
    lines = [title, "", f"權威伺服器完成 {len(report['runs'])} 場單人採石場。每組配對使用相同角色、初始武器、局內抽卡種子及戰鬥亂數，"
             f"共 {report['seedCount']} 組。每場從局內等級 1 開始，黑魔法師的永久等級以隔離存檔設為 100。",
             "", "| 流派 | 通關 | 通關中位秒數（最短–最長） | 平均受擊次數 | 平均承傷 | 每分鐘受擊 | 平均移動詠唱數 |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for job, stats in report["summary"].items():
        duration = "—" if not stats["clears"] else (
            f"{stats['medianClearSeconds']:.2f}（{stats['minClearSeconds']:.2f}–{stats['maxClearSeconds']:.2f}）")
        lines.append(f"| {PROFILES[job]['name']} | {stats['clears']}/{stats['runs']} | {duration} | "
                     f"{stats['meanHits']:.2f} | {stats['meanIncomingDamage']:.1f} | "
                     f"{stats['hitsPerCombatMinute']:.2f} | {stats['meanCastsWhileMoving']:.1f} |")
    lines += ["", "### 技能與路線", "",
              "技能數採權威回報的施放完成次數。每個流派列出最常完成的三招，同一發範圍技能只計一次。兩段秒數各自取中位數，前庭含中途補給時間。", "",
              "| 流派 | 前庭秒數 | 稜線秒數 | 施放最多的三招 |", "|---|---:|---:|---|"]
    for job, stats in report["summary"].items():
        stages = stats["medianSecondsByEncounter"]
        spells = "、".join(f"{SKILL_NAMES.get(key, key)} {count} 次" for key, count in list(stats["completedCasts"].items())[:3])
        durations = " | ".join(f"{stages[key]:.2f}" if key in stages else "—" for key in ENCOUNTERS)
        lines.append(f"| {PROFILES[job]['name']} | {durations} | {spells} |")
    paired = {}
    for row in report["runs"]:
        if row["phase"] == "completed":
            paired.setdefault(row["seed"], {})[row["build"]] = row["combatSeconds"]
    quickest = Counter()
    slowest = Counter()
    tied_fastest = 0
    for times in paired.values():
        if len(times) != len(PROFILES):
            continue
        winners = [job for job in times if times[job] == min(times.values())]
        if len(winners) == 1:
            quickest.update(winners)
        else:
            tied_fastest += 1
        slowest.update(job for job, elapsed in times.items() if elapsed == max(times.values()))
    if quickest:
        ranking = "、".join(f"{PROFILES[job]['name']} {count} 組" for job, count in quickest.most_common())
        job, count = slowest.most_common(1)[0]
        ties = f"。另有 {tied_fastest} 組並列最快" if tied_fastest else ""
        lines += ["", f"依配對種子逐組比較，最快的是{ranking}{ties}。{PROFILES[job]['name']}在 {count} 組耗時最長。"]
    card_count = sum(len(row["choices"]) for row in report["runs"])
    event_count = sum(len(row["events"]) for row in report["runs"])
    lines += ["", "### 如何讀取結果", "",
              "三個流派都使用自動戰鬥。每次升級從伺服器實際提供的卡中依流派偏好選一張，全程未使用重抽。中途一律選安全補給。"
              "角色站入實際預警範圍才開始移動，以同一套規則尋找鄰近安全點。通關時間按伺服器每秒 60 格計算。",
              "", "受擊次數計算敵方攻擊實際命中的事件，平均承傷計算這些命中的傷害總和。移動詠唱計算移動輸入期間觀測到角色位移的不同詠唱，"
              f"可能包含中斷的詠唱。共核對 {card_count} 次選卡與 {event_count:,} 筆連續事件。"
              "兩場首領均須有擊殺事件與結算認定，每次通關也核對經驗及掉落。",
              "", "結果適用於本作這條雙首領單人路線與此套走位、選卡規則。"
              "逐場的抽卡選項、施放與命中對象、技能傷害、機制時間點和結算都保存在同名 JSON。", "",
              f"戰鬥程式 SHA-256 為 `{report['combatDllSha256']}`。", ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def write_capture(report, path, include_markdown=False):
    pairs = validate_capture(report["runs"])
    report["seedCount"] = len(pairs)
    report["summary"] = summarize(report["runs"])
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if include_markdown:
        write_markdown(path.with_suffix(".md"), report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("captures", type=Path, nargs="+")
    parser.add_argument("--output", type=Path, default=EVIDENCE / "build-comparison.json")
    args = parser.parse_args()
    sources = [json.loads(p.read_text("utf-8")) for p in args.captures]
    keys = ("route", "level", "serverSha256", "combatDllSha256", "method")
    metadata = {key: sources[0][key] for key in keys}
    for key in ("routeSha256", "jobCatalogSha256", "runsDllSha256"):
        if any(key in source for source in sources):
            metadata[key] = sources[0].get(key)
    for source in sources:
        assert all(source.get(key) == value for key,value in metadata.items()), "Captures require the same version and conditions."
    runs = sorted((row for source in sources for row in source["runs"]), key=lambda r: (r["build"], r["seed"]))
    write_capture({**metadata, "runs": runs}, args.output, include_markdown=True)


if __name__ == "__main__":
    main()
