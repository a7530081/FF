"""Read-only chapter totals from the original-client catalog and isolated host receipts."""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "msq-triage"))
from locate import BASE, RESULTS, ROOT, TABLE, check, directory, read, sha

DATA = Path("data/original-client")
TERRAIN = Path("work/codex/integration/terrain-runtime")
ERAS = ("ffxiv", "ex1", "ex2", "ex3", "ex4", "ex5")


def wild_stages(qid, st, progress):
    """One receipt per life, with the counters projected for that exact phase."""
    objectives = {a["baseId"]: a for a in st["objectives"]}
    check(not st["sites"] and not st["block"] and len(objectives) == len(st["objectives"]) > 0,
          f"{qid}: mixed wild target")
    left = Counter({key: a["quantity"] for key, a in objectives.items()})
    seen = set()
    def stage(a):
        site = dict(territory=a["zone"], instance=a["baseId"], actor=a["baseId"], kind="enemy", scenes=[])
        return dict(st, sites=[site])
    for hit in progress:
        if not +left:
            break
        key, proof = hit["instance"], hit.get("kill")
        check(left[key] > 0 and proof and proof.get("wild"), f"{qid}: unowned wild credit")
        obj = objectives[key]
        w = proof["wild"]
        life = proof["monster"], proof["generation"]
        left[key] -= 1
        check(life not in seen and life[1] >= 0 and w["placement"] > 0
              and life[0] == f'm{obj["zone"]}.{w["placement"]}' and w["playerDamage"] > 0
              and proof["base"] == key and proof["nameId"] == obj["nameId"] and w["level"] in obj["levels"]
              and 0 < proof["deathTick"] <= proof["updateTick"] <= proof["deathTick"] + 1
              and w["count"] == obj["quantity"] - left[key] and w["item"] == obj["item"]
              and proof["counter"] == obj["counter"] and w["reportCounter"] == obj["reportCounter"],
              f"{qid}: incompatible wild receipt")
        seen.add(life)
        phase = "counter" if +left else "reportCounter"
        expected = [0] * 6
        for base, a in objectives.items():
            flag = a[phase]
            if flag:
                check(re.fullmatch(r"UI8[A-F][LH]", flag), f"{qid}: wild counter")
                expected[ord(flag[3])-65] |= (a["quantity"] - left[base]) << (4 if flag[4] == "H" else 0)
        check(proof["vars"] == expected and not proof["batchSeen"], f"{qid}: incorrect wild counters")
        yield stage(obj)
    for key in left.elements():
        yield stage(objectives[key])


def indexed(rows):
    by_id = {r["id"]: r for r in rows}
    check(len(by_id) == len(rows), "duplicate quest id")
    return by_id


def check_retry(receipt, changes):
    """A failed run cannot be a baseline. Only its verified paid outcomes may be reused."""
    key = receipt.get("retrySource")
    carried, ran = receipt.get("carried", []), receipt.get("executed", sorted(changes))
    check(sorted(carried + ran) == sorted(changes), "inconsistent retry coverage")
    if key is None:
        check(not carried, "missing retry source")
        return
    check(re.fullmatch(r"msq-host-[0-9a-f]{32}:[0-9a-f]{64}", key), "invalid retry source")
    source, digest = key.split(":")
    data = read(directory(source) / "delta.json")
    check(sha(data) == digest, "prior attempt digest mismatch")
    attempt = json.loads(data)
    check(all(receipt[k] == attempt[k] for k in ("schema", "mode", "stage", "release", "modules",
              "profileHash", "catalogHash", "baseline", "baselineHash", "syntheticScenes",
              "assistedPlacement", "liveClient")), "retry from different inputs")
    original = indexed(attempt["changes"])
    check(original.keys() == changes.keys() and any(c["now"]["fault"] for c in original.values()),
          "unexpected retry scope")
    for qid in carried:
        row = changes[qid]["now"]
        check(row["paid"] and row["claimReplayRejected"] and not row["fault"]
              and changes[qid] == original[qid], f"{qid}: invalid reused receipt")


def evidence(name, expected=None, seen=()):
    """Read each delta once and verify every inherited row before using its progress."""
    check(name not in seen and len(seen) < 64, "invalid receipt chain")
    raw = read(directory(name) / "baseline.json")
    check(expected is None or sha(raw) == expected, "parent baseline digest mismatch")
    doc = json.loads(raw)
    facts = indexed(doc["rows"])
    check(doc["schema"] == 1 and len(facts) == 723 and 66726 not in facts
          and doc["served"] == sorted(set(doc["served"])), "invalid baseline")
    check(re.fullmatch(r"v2-[a-z0-9_-]{6,40}", doc["stage"]), "bad package name")
    pkg = json.loads(read(RESULTS.parent / doc["stage"] / "package/manifest.json"))
    check(pkg["release"] == doc["release"] and len(doc["modules"]) == 5 and
          all(pkg["sha256"][k] == v for k, v in doc["modules"].items()), "package mismatch")
    file = directory(BASE[name]) / "summary.json" if name in BASE else directory(name) / "delta.json"
    raw = read(file)
    check(sha(raw) == doc["evidenceHash"], "receipt digest mismatch")
    ev = json.loads(raw)
    check(ev["schema"] == 1 and ev["profile"] == "chapters-batch" and all(
        doc[k] == ev[k] for k in ("stage", "release", "modules", "profileHash", "catalogHash")),
        "receipt identity mismatch")
    if name in BASE:
        check(ev["mode"] in ("combined", "all") and ev["verification"]["liveClient"] is False,
              "not an isolated summary")
        rows = indexed(ev["rows"])
        sources = dict.fromkeys(rows, doc["release"])
    else:
        check(ev["mode"] == "delta" and ev["liveClient"] is False and ev["assistedPlacement"] is True
              and ev["syntheticScenes"] is True, "not an isolated delta")
        prior, old, rows, sources = evidence(ev["baseline"], ev["baselineHash"], (*seen, name))
        check(prior["evidenceHash"] == ev["priorEvidenceHash"] and prior["release"] == ev["priorRelease"],
              "prior receipt mismatch")
        current, previous = set(doc["served"]), set(prior["served"])
        check(ev["addedMaps"] == sorted(current - previous) and ev["lostMaps"] == sorted(previous - current)
              and ev["removedRows"] == sorted(old.keys() - facts.keys()), "inconsistent delta inventory")
        changes = indexed(ev["changes"])
        check_retry(ev, changes)
        check(changes.keys() == indexed(ev["scope"]).keys() and changes.keys() <= facts.keys()
              and len(changes) + ev["skipped"] == len(facts), "delta scope mismatch")
        for qid in facts.keys() - changes.keys():
            check(old[qid] == facts[qid], f"{qid}: changed without a receipt")
        for qid, change in changes.items():
            check(change["before"] == old.get(qid), f"{qid}: wrong previous result")
            rows[qid], sources[qid] = change["now"], doc["release"]
        for qid in old.keys() - facts.keys():
            del rows[qid], sources[qid]
    check(facts.keys() == rows.keys(), "incomplete receipts")
    for qid, r in rows.items():
        f = facts[qid]
        check(qid == r["id"] and r["registered"] and r["fault"] is None
              and r["claimReplayRejected"] == r["paid"] and r["stoppedAt"] == f["stop"]
              and r["stoppedZone"] == f["zone"] and all(r[k] == f[k] for k in ("blocker", "accepted", "paid")),
              f"{qid}: receipt disagrees with baseline")
    return doc, facts, rows, sources


def volumes(folder, doc, facts):
    path = Path(folder).relative_to(ROOT) if Path(folder).is_absolute() else Path(folder)
    check(path == TABLE or re.fullmatch(r"work/codex/cache/backup-[a-z0-9-]+/project/" + TABLE.as_posix(),
                                        path.as_posix()), "expected project msq-batch or its local backup")
    raw = read(path / "index.json").replace(b"\r\n", b"\n")
    check(sha(raw) == doc["catalogHash"], "catalog differs from the selected baseline")
    index = json.loads(raw)
    check(index["schema"] == 1 and index["count"] == 724 and
          [p["version"] for p in index["versions"]] == [f"{i}x" for i in range(2, 8)], "bad index")
    quests = {}
    for page in index["versions"]:
        version = page["version"]
        raw = read(path / (version + ".json")).replace(b"\r\n", b"\n")
        check(sha(raw) == page["sha256"], "volume digest mismatch")
        volume = json.loads(raw)
        check(volume["version"] == version and len(volume["quests"]) == page["count"], "bad volume")
        for q in volume["quests"]:
            qid = q["id"]
            check(qid not in quests, "duplicate catalog row")
            quests[qid] = q
            if qid != 66726:
                text = json.dumps(q, ensure_ascii=False, separators=(",", ":"))
                check(sha((version + "\n" + text).encode()) == facts[qid]["hash"], f"{qid}: row digest mismatch")
    del quests[66726]
    check(facts.keys() == quests.keys(), "catalog coverage mismatch")
    return quests


def maps(served):
    """Only the baseline's TerritoryCatalog.AllMaps entries count as hosted."""
    by_zone = {v["territoryId"]: v["bgPath"] for v in
               json.loads(read(Path("data/territories/served-index.json")))["territories"].values() if v["served"]}
    loader = read(Path("src/Reimagined.Server/Territories.Expansion.cs")).decode("utf-8-sig")
    for key, filename in (("Expansion", "packs.json"), ("Msq", "msq-packs.json")):
        raw = read(TERRAIN / filename).replace(b"\r\n", b"\n")
        check(f'{key}Hash = "{sha(raw)}"' in loader, "unverified terrain catalog")
        for p in json.loads(raw)["packs"]:
            if p["kind"] != "instance":
                check(p["territoryId"] not in by_zone, "duplicate terrain")
                by_zone[p["territoryId"]] = p["bgPath"]
    return {z: ERAS.index(by_zone[z].removeprefix("bg/").split("/")[0]) + 2 for z in served}


def placements(zones, counts):
    stock = {s["shop"] for s in json.loads(read(DATA / "items/shops.json"))["shops"] if s["items"]}
    positions = {}
    for z, era in zones.items():
        doc = json.loads(read(DATA / f"npcs/{z}.json"))
        check(doc["territory"] == z, "NPC territory mismatch")
        counts[era]["maps"] += 1
        for n in doc["npcs"]:
            key = z, n["enpcBaseId"], n["instanceId"]
            pos = n["position"]
            check(key not in positions and key[2] > 0 and len(pos) == 3 and all(map(math.isfinite, pos)),
                  f"{z}: invalid NPC placement")
            positions[key] = pos
            counts[era]["positions"] += 1
            handlers = n["handlers"]
            counts[era]["talk"] += any(h["kind"] in ("DefaultTalk", "SwitchTalk") for h in handlers)
            counts[era]["shops"] += any(h["kind"] == "GilShop" and h["handlerId"] in stock for h in handlers)
    return positions


def report(name, folder):
    doc, facts, rows, sources = evidence(name)
    quests = volumes(folder, doc, facts)
    zones = maps(doc["served"])
    counts, distinct = defaultdict(Counter), defaultdict(set)
    positions = placements(zones, counts)
    for qid, q in quests.items():
        row = rows[qid]
        progress = row["progress"]
        # Count every distinct target once, in the recorded order. Each partial
        # answer must keep the same sequence until the last target is visited.
        steps = []
        for st in q["steps"]:
            if "departure" in st:
                gate = st["departure"]
                to = st["sites"][0]
                gap = gate["scenes"][0] - to["scenes"][0]
                fade_return = (qid == 67774 and st["op"] == "talk" and to["fade"] and not to["clips"]
                               and to["scenes"] == [4] and to["actor"] == 1013183 and to["instance"] == 5861241
                               and to["territory"] == 428 and to.get("move", {}).get("pop") == 5827491
                               and gate["actor"] == 1011223 and gate["instance"] == 5820725
                               and gate["territory"] == 418 and gate["move"]["pop"] == 5821838)
                check(st["op"] in ("arrival", "talk", "complete") and len(st["sites"]) == 1 and
                      gate["kind"] == "npc" and len(gate["scenes"]) == 1 and not gate["clips"] and
                      gate["move"]["territory"] == st["sites"][0]["territory"] != gate["territory"] and
                      (st["op"] == "arrival" or
                       st["op"] == "talk" and to["fade"] and gap == 2 and len(to["scenes"]) == 2
                       and to["scenes"][1] == gate["scenes"][0]-1 and to["clips"] == to["scenes"][1:]
                       and to.get("move", {}).get("territory") == gate["territory"] or
                       st["op"] == "complete" and len(to["scenes"]) == 3 and gate["scenes"][0] > to["scenes"][-1]
                       and to["clips"] == to["scenes"][:1] and to["move"]["territory"] == gate["territory"]
                       or st["op"] == "complete" and gap > 1 and "move" not in to and not to["fade"]
                       and len(to["scenes"]) == 2 and to["clips"] == to["scenes"][-1:]
                       and to.get("rewardScene") == to["scenes"][1]
                       or len(to["scenes"]) == 1 and gap > 0 and
                       ("move" not in to and (gate["fade"] or gap >= 2 and
                        (st["op"] == "talk" or st["op"] == "complete" and not to["fade"] and not to["clips"]))
                        or gap == 1 and (to["clips"] == to["scenes"] or fade_return) and
                        (st["op"] == "complete" and "move" not in to or st["op"] == "talk" and
                         to.get("move", {}).get("territory") == gate["territory"]))), f"{qid}: invalid departure")
                steps.append(dict(seq=st["seq"],op="depart",sites=[gate],block=""))
            if st["op"] == "wild":
                steps.extend(wild_stages(qid, st, progress[len(steps):]))
                continue
            if st["op"] == "kill":
                available = {s["instance"]: s for s in st["sites"]}
                check(len(available) == len(st["sites"]) > 0 and not st["block"], f"{qid}: invalid encounter")
                triggers = {s["instance"]: s for s in st.get("triggers", [])}
                groups = {s["enemy"]["range"] for s in st["sites"]}
                empty = {i for i, t in triggers.items() if t.get("searchOnly")}
                check(not triggers or (set(triggers) - empty == groups and not triggers.keys() & available.keys()
                      and all(triggers[i].get("searchCounter") in ("UI8AL","UI8BH") for i in empty)
                      and len(triggers) == len(st["triggers"]) and st.get("huntGroupCounter") ==
                      ("UI8AH" if len(triggers) > 1 else None)), f"{qid}: invalid trigger groups")
                seen = []
                subdues = [s["enemy"] for s in st["sites"]
                           if "subdueItem" in s["enemy"] or "subdueCounter" in s["enemy"]]
                if subdues:
                    check(all(type(e.get("subdueItem")) is int and 2_000_000 <= e["subdueItem"] < 3_000_000
                              and e["counter"] == "" and e.get("subdueCounter") in ("UI8BL", "UI8CH")
                              for e in subdues)
                          and len({e["subdueItem"] for e in subdues}) == 1
                          and len({e["subdueCounter"] for e in subdues}) == len(subdues),
                          f"{qid}: invalid subdue binding")
                # The held-item flag persists across all groups, including ordinary kills.
                meters = Counter(UI8CL=int(bool(subdues)))
                uses = 0
                while len(steps) < len(progress) and (available or triggers):
                    hit = progress[len(steps)]
                    if hit["op"] in ("interact", "talk"):
                        trigger = triggers.pop(hit["instance"], None)
                        check(trigger and "kill" not in hit and trigger["kind"] == ("eobj" if hit["op"]=="interact" else "npc")
                              and (hit["next"] == st["seq"]) == bool(available or triggers),
                              f"{qid}: repeated or unknown trigger")
                        if trigger.get("searchOnly"):
                            meters[trigger["searchCounter"]] = 1
                        seen.append(trigger["instance"])
                        steps.append(dict(seq=st["seq"], op="talk" if trigger["kind"]=="npc" else "interact", sites=[trigger], block=""))
                        continue
                    proof = hit.get("kill")
                    site = available.pop(hit["instance"], None)
                    check(site and site["kind"] == "enemy" and proof, f"{qid}: missing field proof")
                    enemy = site["enemy"]
                    check(enemy["range"] not in triggers and
                          all(proof[k] == enemy[k] for k in ("nameId", "range", "wave", "counter"))
                          and proof["base"] == site["actor"] and proof["generation"] >= 0
                          and 0 < proof["deathTick"] <= proof["updateTick"] <= proof["deathTick"] + 1
                          and proof["monster"].startswith(f'qq{qid}.{st["seq"]}.{site["instance"]}.')
                          and all(other["enemy"]["wave"] >= enemy["wave"] for other in available.values()
                                  if other["enemy"]["range"] == enemy["range"]),
                          f"{qid}: wrong monster, encounter order or tick")
                    seen.append(site["instance"])
                    item = proof.get("subdueItem", 0)
                    check(type(item) is int and item == enemy.get("subdueItem", 0),
                          f"{qid}: wrong subdue item for {site['instance']}")
                    if item:
                        uses += 1
                        meters[enemy["subdueCounter"]] += 1
                    elif enemy["counter"]:
                        meters[enemy["counter"]] += 1
                    if st.get("huntGroupCounter"):
                        meters["UI8AH"] = (len(groups - {s["enemy"]["range"] for s in available.values()})
                                           + len(empty - triggers.keys()))
                    pending = bool(available or triggers)
                    expected = [meters["UI8AL"] | meters["UI8AH"] << 4,
                                meters["UI8BL"] | meters["UI8BH"] << 4,
                                meters["UI8CL"] | meters["UI8CH"] << 4, 0, 0, 0] if pending else [0]*6
                    check(proof["vars"] == expected and proof["batchSeen"] == (sorted(seen) if pending else []),
                          f"{qid}: inconsistent kill progress")
                    steps.append(dict(st, sites=[site]))
                if uses:
                    tests = ("wrong-subdue-item", "repeat-subdue")
                    denied = Counter((r["test"], r["reason"]) for r in row.get("refusals", [])
                                     if r["seq"] == st["seq"] and r["test"] in tests)
                    check(denied == {(test, "batch-subdue-denied"): uses for test in tests},
                          f"{qid}: missing or invalid subdue refusals")
                steps.extend(dict(seq=st["seq"], op="talk" if trigger["kind"]=="npc" else "interact", sites=[trigger], block="") for trigger in triggers.values())
                steps.extend(dict(st, sites=[site]) for site in available.values())
                continue
            if len(st["sites"]) <= 1:
                steps.append(st)
                continue
            sites = {s["instance"]: s for s in st["sites"]}
            check(len(sites) == len(st["sites"]) and (st.get("counter") in ("UI8AL", "UI8AH")
                  or st.get("counter") == "" and all(s.get("flag") for s in st["sites"]))
                  and st["op"] in ("talk", "interact", "deliver", "wait", "mixed", "say") and not st["block"], f"{qid}: ambiguous counter")
            if st["op"] == "mixed":
                check((st["counter"] == "UI8AH" and {s["kind"] for s in sites.values()} == {"npc", "eobj"}
                      and len({s["flag"] for s in sites.values()} - {"UI8AH"}) == len(sites)
                      and all(("eventAction" in s) == (s["kind"] == "eobj") for s in sites.values()))
                          or st["counter"] == "" and len(sites) == 4 and
                          sum(s["kind"]=="npc" and s["flag"]=="UI8AL" and "eventAction" not in s
                              for s in sites.values()) == 2 and
                          sum(s["kind"]=="eobj" and s["flag"]=="UI8BH" and s.get("eventAction") in (7,54)
                              for s in sites.values()) == 2
                          or st["counter"] == "" and all(s["kind"]=="npc" for s in sites.values())
                          and {s.get("eventAction") for s in sites.values()} == {None,26}
                          and len({s["flag"] for s in sites.values()})>1,
                      f"{qid}: invalid mixed objective")
            def contact(s):
                action = st["op"]
                if action == "mixed":
                    action = "wait" if "eventAction" in s else "talk"
                return dict(st, op=action, sites=[s])
            while len(steps) < len(progress) and sites:
                hit = progress[len(steps)]
                check(hit["instance"] in sites and hit["seq"] == st["seq"], f"{qid}: repeated contact")
                steps.append(contact(sites.pop(hit["instance"])))
            steps.extend(contact(site) for site in sites.values())
        done = len(progress)
        check(done <= len(steps) and row["accepted"] == bool(done) and row["paid"] == (done == len(steps))
              and (row["paid"] or row["stoppedAt"] == steps[done]["seq"]), f"{qid}: non-linear result")
        for i, st in enumerate(steps):
            if st["block"]:
                check(i >= done and not st["sites"], f"{qid}: credited blocked step")
                continue
            site, = st["sites"]
            z, instance = site["territory"], site["instance"]
            key = z, site["actor"], instance
            if i < done:
                hit = progress[i]
                check(("kill" in hit) == (st["op"] in ("kill", "wild")), f"{qid}: misplaced field proof")
                check((hit["seq"], hit["op"], hit["zone"], hit["instance"], hit["scenes"]) ==
                      (st["seq"], st["op"], z, instance, site["scenes"]) and
                      hit["next"] == (steps[i+1]["seq"] if i+1 < len(steps) else None),
                      f"{qid}: mismatched interaction")
            check(z in zones, f"{qid}: site outside served terrain {z}")
            era = zones[z]
            distinct[era, "boundMaps"].add(z)
            if site["kind"] == "npc":
                check(math.dist(positions[key], site["position"]) < .02, f"{qid}: NPC position mismatch")
                distinct[era, "bound"].add(key)
                if i < done:
                    distinct[era, "passedMaps"].add(z)
                    distinct[era, "passed"].add(key)

    print(name, doc["release"], "任務", len(rows), "接取", sum(r["accepted"] for r in rows.values()),
          "領獎", sum(r["paid"] for r in rows.values()))
    print("各版沿用及新增驗收筆數", dict(Counter(sources.values())))
    print("依地圖資源章節分組。隔離主機以輔助定位與模擬場景回覆驗收，未驗證原版畫面。")
    fields = "maps boundMaps passedMaps positions bound passed talk shops".split()
    print("| 地圖章節 | 公開圖 | 已綁任務站點的圖 | NPC 互動成功的圖 | NPC 位置 | 已綁任務位置 | 互動成功位置 | 一般對話 | 有商品的金幣商店 |")
    print("|---|" + "---:|" * len(fields))
    for era in range(2, 8):
        for k in ("boundMaps", "passedMaps", "bound", "passed"):
            counts[era][k] = len(distinct[era, k])
    total = sum(counts.values(), Counter())
    for label, c in [(f"{i}.x", counts[i]) for i in range(2, 8)] + [("合計", total)]:
        print("|", label, "|", " | ".join(str(c[k]) for k in fields), "|")
    print("NPC 按領地、角色與實例去重。成功互動含接取、推進及交件。對話和商店僅核對目前資料表，兩欄可重疊。")
    for r in rows.values():
        if r["stoppedZone"] is not None:
            print("受阻任務", r["id"], "階段", r["stoppedAt"], "領地", r["stoppedZone"], r["blocker"])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result", help="msq-host-<32 lowercase hex digits>")
    parser.add_argument("--table", default=str(TABLE), help="project msq-batch directory or local backup")
    args = parser.parse_args()
    try:
        report(args.result, args.table)
    except (KeyError, ValueError, IndexError, OSError, TypeError) as exc:
        parser.error(str(exc))
