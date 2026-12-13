#!/usr/bin/env python3
"""能力放行模擬（只讀，標準庫）。

讀 2.0 任務狀態表（work/e27/lanes/arr-quest-status-v2.json）與 playable.json，回答一個問題：
「如果某一種伺服器能力開放了，哪些任務的能力條件就齊了，三座城的主線可以連續走到第幾站？」

它不啟動遊戲、不改任何檔案、不判定實機行為。所有數字都是狀態表分類的推算（INFERRED-static），
用途是決定下一場實機先驗哪一種能力，以及整合時先接哪一種。

用法（在主樹根目錄）：
  python tools/claude/unlock_sim.py --md out.md --json out.json
  python tools/claude/unlock_sim.py --root D:/path/to/tree --status work/e27/lanes/arr-quest-status-v2.json

名詞：
  能力齊備  = 狀態是 playable-*，或狀態是 waiting-capability 而且缺的能力代號都在這個情境的開放集合裡。
  寬鬆      = 另外把 definition-ready-pending-integration 與 needs-live-measurement 也算能力齊備。
  可自然到達 = 能力齊備，且前置任務依 all／any 規則都可自然到達（521 筆以外的前置視為不可到達，與狀態表同一條規則）。
  連續站數  = 某座城主線從第 1 站起，連續幾個站號的任務都能力齊備（全部＝同站號每一條都要齊；任一＝同站號有一條齊即可）。
"""
from __future__ import annotations

import argparse
import collections
import itertools
import json
import os
import sys

CITIES = ("uldah", "gridania", "limsa")
WIDE_STATES = ("definition-ready-pending-integration", "needs-live-measurement")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def tokens_of(q):
    return frozenset(q.get("closedTokens") or [])


ASSUME = frozenset()   # --assume 指定的任務編號：不看狀態，一律當作走得通（假設升格）


def passable(q, opened, wide):
    if q["id"] in ASSUME:
        return True
    s = q["state"]
    if s.startswith("playable-"):
        return True
    if s.startswith("waiting-capability"):
        return tokens_of(q) <= opened
    return wide and s in WIDE_STATES


def reachable_set(quests, opened, wide):
    by = {q["id"]: q for q in quests}
    ok = {q["id"] for q in quests if passable(q, opened, wide)}
    reach = set()
    changed = True
    while changed:
        changed = False
        for qid in ok - reach:
            q = by[qid]
            pre = q.get("prerequisites") or []
            if not pre:
                good = True
            elif q.get("prerequisiteJoin") == "any":
                good = any(p in reach for p in pre)
            else:
                good = all(p in reach for p in pre)
            if good:
                reach.add(qid)
                changed = True
    return ok, reach


def city_line(quests, city):
    st = collections.defaultdict(list)
    for q in quests:
        if q["kind"] == "main" and (q.get("cities") or {}).get(city) is not None:
            st[q["cities"][city]].append(q)
    return [(i, sorted(st[i], key=lambda q: q["id"])) for i in sorted(st)]


def prefix(line, ok, mode):
    n = 0
    for idx, qs in line:
        hit = [q["id"] in ok for q in qs]
        good = all(hit) if mode == "all" else any(hit)
        if not good:
            blockers = [q for q, h in zip(qs, hit) if not h]
            return n, idx, blockers
        n += 1
    return n, None, []


def scenario(quests, lines, opened, wide):
    ok, reach = reachable_set(quests, opened, wide)
    waiting = [q for q in quests if q["state"].startswith("waiting-capability")]
    freed = [q for q in waiting if tokens_of(q) <= opened]
    out = {
        "opened": sorted(opened),
        "capabilityComplete": len(ok),
        "freedWaiting": len(freed),
        "freedWaitingByKind": dict(collections.Counter(q["kind"] for q in freed)),
        "naturallyReachable": len(reach),
        "naturallyReachableMain": sum(1 for q in quests if q["id"] in reach and q["kind"] == "main"),
        "cities": {},
    }
    for c in CITIES:
        row = {}
        for mode in ("all", "any"):
            n, idx, bl = prefix(lines[c], ok, mode)
            row[mode] = {
                "stations": n,
                "of": len(lines[c]),
                "firstBlockedStation": idx,
                "blockers": [{"id": q["id"], "name": q["name"], "level": q["level"], "state": q["state"]} for q in bl],
            }
        out["cities"][c] = row
    return out


def score(sc):
    return (sum(sc["cities"][c]["all"]["stations"] for c in CITIES), sc["naturallyReachable"], sc["freedWaiting"])


def greedy(quests, lines, all_tokens, wide, start=frozenset()):
    opened = frozenset(start)
    steps = []
    left = set(all_tokens) - opened
    while left:
        best = max(sorted(left), key=lambda t: score(scenario(quests, lines, opened | {t}, wide)))
        opened = opened | {best}
        left.discard(best)
        steps.append((best, scenario(quests, lines, opened, wide)))
    return steps


def first_uses(lines, quests_by_token_only=False):
    """每座城主線上，各能力代號第一次出現的站。"""
    out = {}
    for c in CITIES:
        seen = {}
        for idx, qs in lines[c]:
            for q in qs:
                if not q["state"].startswith("waiting-capability"):
                    continue
                for t in sorted(tokens_of(q)):
                    seen.setdefault(t, {"station": idx, "id": q["id"], "name": q["name"], "level": q["level"],
                                        "tokens": sorted(tokens_of(q)), "definitionFile": q.get("definitionFile")})
        out[c] = seen
    return out


def earliest_single(quests, token, root):
    """只缺這一種能力、前置都已在可玩清單或實機走過的任務，等級由低到高。"""
    by = {q["id"]: q for q in quests}
    rows = []
    for q in quests:
        if q["state"] != "waiting-capability:" + token:
            continue
        pre = q.get("prerequisites") or []
        pre_ok = all(p in by and by[p]["state"].startswith("playable-") for p in pre)
        f = q.get("definitionFile")
        rows.append({"id": q["id"], "name": q["name"], "kind": q["kind"], "level": q["level"], "prerequisites": pre,
                     "prerequisitesPlayable": pre_ok, "definitionFile": f,
                     "definitionFileOnTree": bool(f) and os.path.exists(os.path.join(root, f)),
                     "inPlayableJson": q.get("inPlayableJson")})
    rows.sort(key=lambda r: (not r["prerequisitesPlayable"], r["level"] or 0, r["id"]))
    return rows


def tree_overlay(quests, root, served):
    """狀態表比主樹舊時的補正：missing-data 的任務若主樹上已有 e27-*/<id>.json 定義檔且 gates 為空，
    改視為 waiting-capability（缺的是定義檔 capabilities 扣掉已服務清單）；gates 不空則改視為 needs-live-measurement。
    回傳（新的任務列表、改動紀錄）。原列表不動。"""
    import glob
    found = collections.defaultdict(list)
    for path in sorted(glob.glob(os.path.join(root, "data/original-client/quests/e27-*/*.json"))):
        stem = os.path.basename(path)[:-5]
        if stem.isdigit():
            found[int(stem)].append(path)
    out, changes = [], []
    for q in quests:
        if q["state"] != "missing-data" or q["id"] not in found:
            out.append(q)
            continue
        path = found[q["id"]][0]
        try:
            d = load(path)
        except (OSError, ValueError):
            out.append(q)
            continue
        closed = sorted(set(d.get("capabilities") or []) - set(served))
        gates = d.get("gates") or []
        n = dict(q)
        n["definitionFile"] = os.path.relpath(path, root).replace(os.sep, "/")
        n["level"] = q.get("level") or d.get("level")
        if gates:
            n["state"] = "needs-live-measurement"
        elif closed:
            n["state"] = "waiting-capability:" + ",".join(closed)
            n["closedTokens"] = closed
        else:
            n["state"] = "definition-ready-pending-integration"
        changes.append({"id": q["id"], "name": q["name"], "from": q["state"], "to": n["state"], "file": n["definitionFile"], "gates": len(gates)})
        out.append(n)
    return out, changes


def install_view(quests, lines, root, playable_ids, n):
    """每座城主線前 n 站：現在能不能裝起來走（正式清單、試玩檔、e27 定義檔、基準定義表）。"""
    import glob
    trial = {int(os.path.basename(p)[:-5]) for p in glob.glob(os.path.join(root, "data/original-client/quests/trial/*.json"))
             if os.path.basename(p)[:-5].isdigit()}
    e27 = collections.defaultdict(list)
    for p in sorted(glob.glob(os.path.join(root, "data/original-client/quests/e27-*/*.json"))):
        stem = os.path.basename(p)[:-5]
        if stem.isdigit():
            e27[int(stem)].append(os.path.basename(os.path.dirname(p)))
    base_defs = set()
    bp = os.path.join(root, "data/original-client/quests/definitions-e25d.json")
    if os.path.exists(bp):
        try:
            base_defs = {x["questId"] for x in load(bp).get("quests", []) if isinstance(x, dict) and "questId" in x}
        except (OSError, ValueError):
            base_defs = set()
    out = {}
    for c in CITIES:
        rows = []
        for idx, qs in lines[c][:n]:
            for q in qs:
                rows.append({"station": idx, "id": q["id"], "name": q["name"], "level": q["level"], "state": q["state"],
                             "listed": q["id"] in playable_ids, "trialFile": q["id"] in trial, "e27": e27.get(q["id"], []),
                             "baseDefinition": q["id"] in base_defs})
        out[c] = rows
    return out


def fmt_city(sc, c, mode="all"):
    r = sc["cities"][c][mode]
    if r["firstBlockedStation"] is None:
        return "%d／%d（全通）" % (r["stations"], r["of"])
    b = "、".join("%d %s〔%s〕" % (x["id"], x["name"], x["state"].replace("waiting-capability:", "缺 ")) for x in r["blockers"][:3])
    return "%d／%d，停在第 %d 站：%s" % (r["stations"], r["of"], r["firstBlockedStation"], b)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".")
    ap.add_argument("--status", default="work/e27/lanes/arr-quest-status-v2.json")
    ap.add_argument("--playable", default="data/original-client/quests/playable.json")
    ap.add_argument("--tree-overlay", action="store_true",
                    help="狀態表列 missing-data 但主樹已有 e27-* 定義檔的任務，依定義檔重新歸類後再算")
    ap.add_argument("--stations", type=int, default=25, help="每座城主線列出前幾站的安裝現況（預設 25）")
    ap.add_argument("--assume", default="", help="逗號分隔的任務編號，假設這些任務已升格為可玩再算一次（只影響計算，不改任何檔案）")
    ap.add_argument("--md")
    ap.add_argument("--json")
    a = ap.parse_args(argv)

    root = a.root
    table = load(os.path.join(root, a.status))
    quests = table["quests"]
    overlay = []
    if a.tree_overlay:
        quests, overlay = tree_overlay(quests, root, table.get("servedCapabilities") or [])
    by = {q["id"]: q for q in quests}
    lines = {c: city_line(quests, c) for c in CITIES}
    all_tokens = sorted({t for q in quests if q["state"].startswith("waiting-capability") for t in tokens_of(q)})
    token_count = collections.Counter(t for q in quests if q["state"].startswith("waiting-capability") for t in tokens_of(q))

    res = {"schema": "claude-unlock-sim/1", "status": "INFERRED-static：由狀態表分類推算，沒有啟動遊戲",
           "statusTable": a.status, "statusTableDate": table.get("date"), "total": len(quests),
           "countsByState": dict(collections.Counter(q["state"].split(":")[0] for q in quests)),
           "tokens": dict(token_count), "treeOverlay": overlay}

    # 與現在的 playable.json 對照（狀態表可能比主樹舊）
    drift = {}
    pids = set()
    pp = os.path.join(root, a.playable)
    if os.path.exists(pp):
        pj = load(pp)
        pids = {x["questId"] for x in pj["quests"]}
        drift = {"playableNow": len(pids),
                 "tableSaysListed": sum(1 for q in quests if q.get("inPlayableJson")),
                 "listedNowButNotInTable": sorted(i for i in pids if i in by and not by[i].get("inPlayableJson")),
                 "listedNowOutside521": sorted(pids - set(by)),
                 "inTableButNotListedNow": sorted(q["id"] for q in quests if q.get("inPlayableJson") and q["id"] not in pids)}
    res["playableDrift"] = drift

    global ASSUME
    assumed = sorted({int(x) for x in a.assume.replace(" ", "").split(",") if x})
    unknown = [i for i in assumed if i not in by]
    if unknown:
        ap.error("--assume 有不在狀態表的任務編號：%s" % unknown)
    ASSUME = frozenset(assumed)
    res["assumed"] = [{"id": i, "name": by[i]["name"], "state": by[i]["state"]} for i in assumed]

    res["scenarios"] = {}
    for wide in (False, True):
        key = "wide" if wide else "strict"
        block = {"base": scenario(quests, lines, frozenset(), wide), "single": {}, "greedy": []}
        for t in all_tokens:
            block["single"][t] = scenario(quests, lines, frozenset([t]), wide)
        for t, sc in greedy(quests, lines, all_tokens, wide):
            block["greedy"].append({"add": t, **sc})
        big4 = frozenset(["eobj-interact", "event-enemies", "quest-battle", "instance-duty"])
        block["pairs"] = {"+".join(sorted(p)): scenario(quests, lines, frozenset(p), wide)
                          for p in itertools.combinations(sorted(big4 | {"hand-over-multi"}), 2)}
        block["big4"] = scenario(quests, lines, big4, wide)
        block["all"] = scenario(quests, lines, frozenset(all_tokens), wide)
        res["scenarios"][key] = block
    res["firstUseOnMainLine"] = first_uses(lines)
    res["firstStations"] = install_view(quests, lines, root, pids, a.stations)
    res["earliestSingleTokenQuests"] = {t: earliest_single(quests, t, root)[:12] for t in all_tokens}

    if a.json:
        with open(a.json, "w", encoding="utf-8", newline="\n") as f:
            json.dump(res, f, ensure_ascii=False, indent=1)
            f.write("\n")

    L = []
    w = L.append
    w("# 能力放行模擬")
    if res["assumed"]:
        w("")
        w("**假設已升格（--assume）**：%s。以下每個數字都建立在這個假設上。" % "、".join("%d %s（表上 %s）" % (x["id"], x["name"], x["state"]) for x in res["assumed"]))
    w("")
    w("來源：`%s`（表上日期 %s，%d 筆）。全部是由狀態表分類推算的 INFERRED-static，沒有啟動遊戲。" % (a.status, table.get("date"), len(quests)))
    w("")
    if drift:
        w("主樹現在的 playable.json 有 %d 筆，狀態表當時記 %d 筆；表做完後才進清單的：%s。" % (
            drift["playableNow"], drift["tableSaysListed"], "、".join(map(str, drift["listedNowButNotInTable"])) or "無"))
        w("")
    if a.tree_overlay:
        w("已套用主樹補正（--tree-overlay）：%d 筆 missing-data 依主樹上的 e27 定義檔重新歸類。" % len(overlay))
        for ch in overlay:
            w("- %d %s：%s → %s（%s）" % (ch["id"], ch["name"], ch["from"], ch["to"], ch["file"]))
        w("")
    w("## 各能力代號卡住的任務數（一個任務可同時缺多種）")
    w("")
    w("| 能力代號 | 任務數 |")
    w("| --- | --- |")
    for t, n in token_count.most_common():
        w("| %s | %d |" % (t, n))
    for wide in (False, True):
        key = "wide" if wide else "strict"
        b = res["scenarios"][key]
        w("")
        w("## %s" % ("寬鬆算法（待整合與需量測也算能力齊備）" if wide else "嚴格算法（只有 playable-* 與缺的能力都開放的任務算能力齊備）"))
        w("")
        w("現況：能力齊備 %d，可自然到達 %d（主線 %d）。" % (b["base"]["capabilityComplete"], b["base"]["naturallyReachable"], b["base"]["naturallyReachableMain"]))
        for c in CITIES:
            w("- %s：%s" % (c, fmt_city(b["base"], c)))
        w("")
        w("### 只開一種能力")
        w("")
        w("| 開放 | 放行的等待任務 | 可自然到達 | 烏爾達哈 | 格里達尼亞 | 利姆薩 |")
        w("| --- | --- | --- | --- | --- | --- |")
        for t in sorted(b["single"], key=lambda t: score(b["single"][t]), reverse=True):
            sc = b["single"][t]
            w("| %s | %d | %d | %d | %d | %d |" % (t, sc["freedWaiting"], sc["naturallyReachable"],
                                                 sc["cities"]["uldah"]["all"]["stations"], sc["cities"]["gridania"]["all"]["stations"], sc["cities"]["limsa"]["all"]["stations"]))
        w("")
        w("### 依序累加（每一步挑讓三城連續站數合計最大的那一種）")
        w("")
        w("| 步 | 加開 | 放行的等待任務累計 | 可自然到達 | 烏爾達哈 | 格里達尼亞 | 利姆薩 |")
        w("| --- | --- | --- | --- | --- | --- | --- |")
        for i, sc in enumerate(b["greedy"], 1):
            w("| %d | %s | %d | %d | %d | %d | %d |" % (i, sc["add"], sc["freedWaiting"], sc["naturallyReachable"],
                                                      sc["cities"]["uldah"]["all"]["stations"], sc["cities"]["gridania"]["all"]["stations"], sc["cities"]["limsa"]["all"]["stations"]))
        w("")
        w("四種主要能力全開後：")
        for c in CITIES:
            w("- %s：%s" % (c, fmt_city(b["big4"], c)))
        w("")
        w("所有能力代號全開後（剩下的就是缺資料、待整合、需量測）：")
        for c in CITIES:
            w("- %s：%s" % (c, fmt_city(b["all"], c)))
    w("")
    w("## 各能力在三城主線上第一次出現的站")
    w("")
    w("| 能力代號 | 烏爾達哈 | 格里達尼亞 | 利姆薩 |")
    w("| --- | --- | --- | --- |")
    fu = res["firstUseOnMainLine"]
    for t, _ in token_count.most_common():
        cells = []
        for c in CITIES:
            x = fu[c].get(t)
            cells.append("—" if not x else "第 %d 站 %d %s（Lv%s）" % (x["station"], x["id"], x["name"], x["level"]))
        w("| %s | %s |" % (t, " | ".join(cells)))
    w("")
    w("## 只缺單一能力、前置已可玩的最早任務（各列前 6 筆）")
    for t, _ in token_count.most_common():
        rows = [r for r in res["earliestSingleTokenQuests"][t] if r["prerequisitesPlayable"]][:6]
        if not rows:
            continue
        w("")
        w("### %s" % t)
        w("")
        for r in rows:
            w("- %d %s（%s，Lv%s）定義檔%s" % (r["id"], r["name"], r["kind"], r["level"],
                                           "在主樹" if r["definitionFileOnTree"] else ("不在主樹：%s" % r["definitionFile"] if r["definitionFile"] else "未列")))
    w("")
    w("## 三座城主線前 %d 站的安裝現況" % a.stations)
    w("")
    w("正式＝在 playable.json；試玩＝有 trial/<id>.json；e27＝主樹上有 e27-*/<id>.json；基準＝definitions-e25d.json 有這筆。")
    for c in CITIES:
        w("")
        w("### %s" % c)
        w("")
        w("| 站 | 任務 | Lv | 狀態表 | 正式 | 試玩 | e27 | 基準 |")
        w("| --- | --- | --- | --- | --- | --- | --- | --- |")
        for r in res["firstStations"][c]:
            w("| %d | %d %s | %s | %s | %s | %s | %s | %s |" % (r["station"], r["id"], r["name"], r["level"], r["state"].replace("waiting-capability:", "缺 "),
                                                         "是" if r["listed"] else "", "是" if r["trialFile"] else "", "、".join(r["e27"]), "是" if r["baseDefinition"] else ""))
    text = "\n".join(L) + "\n"
    if a.md:
        with open(a.md, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
