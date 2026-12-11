#!/usr/bin/env python3
"""依「補上哪一項能力，可以多走通幾個任務」排出剩下工作的順序。只讀輸入檔，不改任何專案檔案。

用法（在專案根目錄）：
    python tools/claude/unlock_rank.py work/codex/unlock/quests.json --out work/codex/unlock/rank.md
    python tools/claude/unlock_rank.py quests.json --weight main=3 class=1 --json rank.json

輸入檔格式見 tools/claude/examples/unlock/quests.example.json：
    {"quests": [{"id": 1, "name": "…", "kind": "main", "requires": [前置任務編號],
                 "missing": ["還缺的能力或資料"], "live_verified": false}]}

兩個數字的差別：
- 「可玩」是這個任務自己什麼都不缺。
- 「走得到」是它自己不缺，而且它前面一整串任務也都不缺。新角色實際玩得到的是後者。
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import emit  # noqa: E402


class InputError(ValueError):
    pass


def load(path: str) -> list[dict]:
    try:
        with open(path, encoding="utf-8-sig") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        raise InputError(f"讀不到輸入檔：{exc}") from exc
    quests = data.get("quests") if isinstance(data, dict) else data
    if not isinstance(quests, list) or not quests:
        raise InputError("輸入檔要有非空的 quests 陣列")
    seen: set = set()
    out = []
    for i, q in enumerate(quests):
        if not isinstance(q, dict) or "id" not in q:
            raise InputError(f"第 {i + 1} 筆沒有 id")
        qid = q["id"]
        if qid in seen:
            raise InputError(f"任務 {qid} 重複")
        seen.add(qid)
        missing = q.get("missing") or []
        requires = q.get("requires") or []
        if not isinstance(missing, list) or not isinstance(requires, list):
            raise InputError(f"任務 {qid} 的 missing 與 requires 要是陣列")
        out.append({
            "id": qid,
            "name": str(q.get("name") or ""),
            "kind": str(q.get("kind") or "other"),
            "requires": list(requires),
            "missing": sorted({str(m).strip() for m in missing if str(m).strip()}),
            "live_verified": bool(q.get("live_verified")),
        })
    return out


class Graph:
    def __init__(self, quests: list[dict], weights: dict[str, float]):
        self.q = {x["id"]: x for x in quests}
        self.order = [x["id"] for x in quests]
        self.w = {qid: float(weights.get(x["kind"], weights.get("*", 1.0))) for qid, x in self.q.items()}
        self.unknown_requires = sorted(
            {(qid, r) for qid, x in self.q.items() for r in x["requires"] if r not in self.q}, key=str)
        self.children: dict = {qid: [] for qid in self.q}
        for qid, x in self.q.items():
            for r in x["requires"]:
                if r in self.q:
                    self.children[r].append(qid)
        self.tokens = sorted({m for x in self.q.values() for m in x["missing"]})

    def reach(self, solved: set[str]) -> set:
        """Quests that lack nothing outside `solved`, with every listed prerequisite reachable too."""
        ok = {qid for qid, x in self.q.items() if set(x["missing"]) <= solved}
        indeg = {qid: sum(1 for r in self.q[qid]["requires"] if r in self.q) for qid in ok}
        stack = [qid for qid in ok if indeg[qid] == 0]
        got: set = set()
        while stack:
            qid = stack.pop()
            got.add(qid)
            for c in self.children[qid]:
                if c in ok:
                    indeg[c] -= 1
                    if indeg[c] == 0:
                        stack.append(c)
        return got

    def weight(self, ids) -> float:
        return sum(self.w[i] for i in ids)

    def frontier(self, reached: set) -> list:
        """Blocked quests whose prerequisites are all reachable: the walls a player hits next."""
        res = []
        for qid in self.order:
            x = self.q[qid]
            if qid in reached or not x["missing"]:
                continue
            if all(r in reached or r not in self.q for r in x["requires"]):
                res.append(qid)
        return res

    def behind(self, qid) -> int:
        """How many quests sit after this one in its chains."""
        seen: set = set()
        stack = list(self.children[qid])
        while stack:
            c = stack.pop()
            if c not in seen:
                seen.add(c)
                stack.extend(self.children[c])
        return len(seen)


def greedy(g: Graph) -> list[dict]:
    solved: set[str] = set()
    reached = g.reach(solved)
    ceiling = g.reach(set(g.tokens))
    steps = []
    while len(reached) < len(ceiling) and len(solved) < len(g.tokens):
        best = None
        for t in g.tokens:
            if t in solved:
                continue
            after = g.reach(solved | {t})
            gain_w = g.weight(after) - g.weight(reached)
            front = sum(g.w[q] for q in g.frontier(reached) if t in g.q[q]["missing"])
            key = (gain_w, front, -len(t), t)
            if best is None or key[:2] > best[0][:2] or (key[:2] == best[0][:2] and t < best[1]):
                best = (key, t, after)
        key, t, after = best
        if key[0] <= 0 and key[1] <= 0:
            # Nothing left helps the current walls: the rest only matters behind other tokens.
            rest = [x for x in g.tokens if x not in solved]
            counts = {x: sum(1 for q in g.q.values() if x in q["missing"]) for x in rest}
            t = sorted(rest, key=lambda x: (-counts[x], x))[0]
            after = g.reach(solved | {t})
        steps.append({
            "token": t,
            "gain": len(after) - len(reached),
            "gain_weighted": round(g.weight(after) - g.weight(reached), 2),
            "reachable_after": len(after),
            "alone": len(after) > len(reached),
        })
        solved.add(t)
        reached = after
    return steps


def analyse(quests: list[dict], weights: dict[str, float]) -> dict:
    g = Graph(quests, weights)
    now = g.reach(set())
    ceiling = g.reach(set(g.tokens))
    kinds = sorted({x["kind"] for x in quests})
    per_kind = {k: {"total": 0, "playable": 0, "reachable": 0, "live_verified": 0} for k in kinds}
    for x in quests:
        row = per_kind[x["kind"]]
        row["total"] += 1
        row["playable"] += 0 if x["missing"] else 1
        row["reachable"] += 1 if x["id"] in now else 0
        row["live_verified"] += 1 if x["live_verified"] else 0
    tokens = []
    for t in g.tokens:
        mention = [x for x in quests if t in x["missing"]]
        only = [x for x in mention if x["missing"] == [t]]
        after = g.reach({t})
        tokens.append({"token": t, "mentions": len(mention), "only_blocker": len(only),
                       "reach_gain_alone": len(after) - len(now)})
    tokens.sort(key=lambda r: (-r["reach_gain_alone"], -r["only_blocker"], -r["mentions"], r["token"]))
    walls = [{"id": q, "name": g.q[q]["name"], "kind": g.q[q]["kind"], "missing": g.q[q]["missing"],
              "behind": g.behind(q)} for q in g.frontier(now)]
    walls.sort(key=lambda r: (-r["behind"], str(r["id"])))
    stuck = sorted((qid for qid in g.q if qid not in ceiling), key=str)
    return {
        "totals": {"quests": len(quests), "playable": sum(1 for x in quests if not x["missing"]),
                   "reachable": len(now), "live_verified": sum(1 for x in quests if x["live_verified"]),
                   "reachable_if_all_solved": len(ceiling)},
        "per_kind": per_kind,
        "walls": walls,
        "tokens": tokens,
        "order": greedy(g),
        "unknown_requires": [{"quest": q, "requires": r} for q, r in g.unknown_requires],
        "never_reachable": stuck,
    }


def render(res: dict, src: str, top: int) -> str:
    t = res["totals"]
    L = ["# 解鎖排序", "",
         f"輸入：{src}。這份報告只做計算，數字準不準取決於輸入檔。", "",
         f"共 {t['quests']} 個任務：自己不缺東西的有 {t['playable']} 個，"
         f"從頭一路走得到的有 {t['reachable']} 個，實機驗證過的有 {t['live_verified']} 個。", "",
         "| 類別 | 總數 | 可玩 | 走得到 | 實機驗證 |", "| --- | --- | --- | --- | --- |"]
    for k, r in res["per_kind"].items():
        L.append(f"| {k} | {r['total']} | {r['playable']} | {r['reachable']} | {r['live_verified']} |")
    L += ["", "## 建議的順序", "",
          "每一步都選「補上之後，走得到的任務增加最多」的那一項。標了「要搭配」的項目單獨補上不會增加，"
          "要和排在它後面的項目一起才見效。", "",
          "| 順位 | 補上什麼 | 多走得到幾個 | 累計走得到 | 備註 |", "| --- | --- | --- | --- | --- |"]
    for i, s in enumerate(res["order"], 1):
        note = "" if s["alone"] else "要搭配"
        L.append(f"| {i} | {s['token']} | {s['gain']} | {s['reachable_after']} | {note} |")
    if not res["order"]:
        L.append("| | 沒有可排的項目 | | | |")
    L += ["", "## 現在擋在最前面的任務", "",
          "前置都走得到、自己還缺東西的任務。「後面還有」是排在它之後的任務數。", "",
          "| 任務 | 類別 | 還缺 | 後面還有 |", "| --- | --- | --- | --- |"]
    for w in res["walls"][:top]:
        name = f"{w['id']} {w['name']}".strip()
        L.append(f"| {name} | {w['kind']} | {'、'.join(w['missing'])} | {w['behind']} |")
    if len(res["walls"]) > top:
        L.append(f"| 另有 {len(res['walls']) - top} 個沒列出 | | | |")
    L += ["", "## 每一項各擋了多少", "",
          "| 項目 | 提到它的任務 | 只差它的任務 | 單獨補上多走得到 |", "| --- | --- | --- | --- |"]
    for r in res["tokens"]:
        L.append(f"| {r['token']} | {r['mentions']} | {r['only_blocker']} | {r['reach_gain_alone']} |")
    if res["unknown_requires"]:
        L += ["", "## 要注意", "",
              f"有 {len(res['unknown_requires'])} 筆前置任務不在輸入檔裡，計算時當成已完成。前幾筆："]
        for u in res["unknown_requires"][:10]:
            L.append(f"- 任務 {u['quest']} 的前置 {u['requires']}")
    if res["never_reachable"]:
        L += ["", f"有 {len(res['never_reachable'])} 個任務就算全部補齊也走不到，通常是前置互相指向。前幾個："
              + "、".join(str(x) for x in res["never_reachable"][:10])]
    return "\n".join(L) + "\n"


def parse_weights(items: list[str]) -> dict[str, float]:
    out: dict[str, float] = {}
    for it in items:
        k, sep, v = it.partition("=")
        if not sep:
            raise InputError(f"--weight 要寫成 類別=數字，收到 {it}")
        try:
            out[k] = float(v)
        except ValueError as exc:
            raise InputError(f"--weight 的數字看不懂：{it}") from exc
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("input", help="任務清單 JSON")
    ap.add_argument("--out", help="報告寫到這個檔案，不給就印出來")
    ap.add_argument("--json", dest="json_out", help="另外輸出 JSON")
    ap.add_argument("--weight", nargs="*", default=[], help="類別權重，例如 main=3 class=1")
    ap.add_argument("--top", type=int, default=30, help="最前面的任務列幾個")
    args = ap.parse_args(argv)
    try:
        res = analyse(load(args.input), parse_weights(args.weight))
    except InputError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    if args.json_out:
        os.makedirs(os.path.dirname(os.path.abspath(args.json_out)) or ".", exist_ok=True)
        with open(args.json_out, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(res, fh, ensure_ascii=False, indent=1)
    emit(render(res, os.path.basename(args.input), args.top), args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
