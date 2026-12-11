#!/usr/bin/env python3
"""檢查怪物技能表與首領時間軸檔（第 10 包）。只讀。格式說明在 docs/claude/packages/pack-10-data-format.md。

用法：
    python tools/claude/validate_mob_data.py work/codex/pack10/mob-skills.json work/codex/pack10/timelines/*.json
    python tools/claude/validate_mob_data.py --self-test      # 用內建範例跑一次

結束代碼：0 全部通過，1 有錯誤。
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys

SHAPES = {"single", "circle", "cone", "line", "donut", "cross"}
BASIS = {"MEASURED", "MEASURED-static", "INFERRED", "OPEN"}
TARGETS = {"self", "tank", "random", "all", "healer", "farthest", "nearest", "position"}
WHEN_KEYS = {"t", "hp_below", "every", "on"}
ON_EVENTS = {"pull", "phase_start", "add_dead", "reengage"}


def _num(v: object) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def check_skills(doc: object, name: str) -> tuple[list[str], dict[int, dict]]:
    errs: list[str] = []
    table: dict[int, dict] = {}
    if not isinstance(doc, dict) or not isinstance(doc.get("skills"), list):
        return [f"{name}: 最外層要是物件，並有 skills 陣列"], table
    tiers = doc.get("damage_tiers", {})
    if not isinstance(tiers, dict) or not tiers:
        errs.append(f"{name}: 缺 damage_tiers（級距名稱對應最大生命百分比）")
        tiers = {}
    for tname, pct in tiers.items():
        if not _num(pct) or not 0 <= pct <= 100:
            errs.append(f"{name}: damage_tiers.{tname} 要是 0 到 100 的數字")
    for i, s in enumerate(doc["skills"]):
        where = f"{name}: skills[{i}]"
        if not isinstance(s, dict):
            errs.append(f"{where} 不是物件")
            continue
        sid = s.get("id")
        if not isinstance(sid, int) or isinstance(sid, bool) or sid <= 0:
            errs.append(f"{where} 的 id 要是正整數")
            continue
        where = f"{name}: 技能 {sid}"
        if sid in table:
            errs.append(f"{where} 重複出現")
        table[sid] = s
        if not isinstance(s.get("name"), str) or not s["name"].strip():
            errs.append(f"{where} 缺 name（照繁中資料表原文）")
        if not _num(s.get("cast_seconds")) or s["cast_seconds"] < 0:
            errs.append(f"{where} 的 cast_seconds 要是不小於 0 的數字")
        shape = s.get("shape")
        if shape not in SHAPES:
            errs.append(f"{where} 的 shape 要是 {sorted(SHAPES)} 之一")
        for key in ("range", "width", "inner_range", "angle"):
            if key in s and s[key] is not None and (not _num(s[key]) or s[key] < 0):
                errs.append(f"{where} 的 {key} 要是不小於 0 的數字或 null")
        basis = s.get("basis") if isinstance(s.get("basis"), dict) else {}

        def missing(key: str) -> bool:
            """A shape field may be null only when its basis is marked OPEN."""
            if s.get(key) is None:
                return basis.get(key) != "OPEN"
            return not _num(s[key])

        if shape in {"circle", "cone", "line", "donut", "cross"} and missing("range"):
            errs.append(f"{where} 的形狀是 {shape}，需要 range（還不知道就寫 null 並把 basis.range 標成 OPEN）")
        if shape == "cone" and (missing("angle") or (_num(s.get("angle")) and not 0 < s["angle"] <= 360)):
            errs.append(f"{where} 是扇形，需要 0 到 360 之間的 angle")
        if shape in {"line", "cross"} and (missing("width") or (_num(s.get("width")) and s["width"] <= 0)):
            errs.append(f"{where} 的形狀是 {shape}，需要大於 0 的 width")
        if shape == "donut" and (missing("inner_range") or (
                _num(s.get("inner_range")) and _num(s.get("range")) and s["inner_range"] >= s["range"])):
            errs.append(f"{where} 是環形，需要小於 range 的 inner_range")
        tier = s.get("damage_tier")
        if tier is not None and tier not in tiers:
            errs.append(f"{where} 的 damage_tier「{tier}」不在 damage_tiers 裡")
        basis = s.get("basis")
        if not isinstance(basis, dict) or not basis:
            errs.append(f"{where} 缺 basis（每個數值的依據）")
        else:
            for k, v in basis.items():
                if v not in BASIS:
                    errs.append(f"{where} 的 basis.{k}「{v}」不是 {sorted(BASIS)} 之一")
            if tier is not None and basis.get("damage_tier") == "MEASURED":
                errs.append(f"{where} 的傷害級距是實作選擇，不能標成 MEASURED")
    return errs, table


def check_when(when: object, where: str) -> list[str]:
    if not isinstance(when, dict) or len(when) == 0:
        return [f"{where} 的 when 要是物件"]
    errs = []
    unknown = set(when) - WHEN_KEYS - {"start"}
    if unknown:
        errs.append(f"{where} 的 when 有不認得的欄位 {sorted(unknown)}")
    triggers = [k for k in when if k in WHEN_KEYS]
    if len(triggers) != 1:
        errs.append(f"{where} 的 when 要剛好一種觸發條件（t、hp_below、every、on）")
        return errs
    k = triggers[0]
    v = when[k]
    if k == "t" and (not _num(v) or v < 0):
        errs.append(f"{where} 的 t 要是不小於 0 的秒數")
    if k == "hp_below" and (not _num(v) or not 0 < v < 100):
        errs.append(f"{where} 的 hp_below 要在 0 與 100 之間")
    if k == "every":
        if not _num(v) or v <= 0:
            errs.append(f"{where} 的 every 要是大於 0 的秒數")
        if "start" in when and (not _num(when["start"]) or when["start"] < 0):
            errs.append(f"{where} 的 start 要是不小於 0 的秒數")
    if k == "on" and v not in ON_EVENTS:
        errs.append(f"{where} 的 on 要是 {sorted(ON_EVENTS)} 之一")
    if "start" in when and k != "every":
        errs.append(f"{where} 的 start 只能搭配 every")
    return errs


def check_timeline(doc: object, name: str, skills: dict[int, dict] | None) -> list[str]:
    errs: list[str] = []
    if not isinstance(doc, dict):
        return [f"{name}: 最外層要是物件"]
    for key in ("content_id", "territory"):
        if not isinstance(doc.get(key), int) or isinstance(doc.get(key), bool):
            errs.append(f"{name}: 缺整數欄位 {key}")
    boss = doc.get("boss")
    if not isinstance(boss, dict) or not isinstance(boss.get("name"), str) or not boss["name"].strip():
        errs.append(f"{name}: boss.name 要是繁中資料表的名稱")
    entries = doc.get("entries")
    if not isinstance(entries, list) or not entries:
        errs.append(f"{name}: entries 要是非空陣列")
        entries = []
    phases = {p.get("name") for p in doc.get("phases", []) if isinstance(p, dict)}
    for i, e in enumerate(entries):
        where = f"{name}: entries[{i}]"
        if not isinstance(e, dict):
            errs.append(f"{where} 不是物件")
            continue
        errs += check_when(e.get("when"), where)
        actions = [k for k in ("skill", "retreat", "summon", "phase") if k in e]
        if len(actions) != 1:
            errs.append(f"{where} 要剛好一種動作（skill、retreat、summon、phase）")
            continue
        act = actions[0]
        if act == "skill":
            sid = e["skill"]
            if not isinstance(sid, int) or isinstance(sid, bool):
                errs.append(f"{where} 的 skill 要是技能編號")
            elif skills is not None and sid not in skills:
                errs.append(f"{where} 引用的技能 {sid} 不在技能表裡")
            if e.get("target", "tank") not in TARGETS:
                errs.append(f"{where} 的 target 要是 {sorted(TARGETS)} 之一")
        if act == "retreat" and e["retreat"] is not True:
            errs.append(f"{where} 的 retreat 要寫 true")
        if act == "summon":
            s = e["summon"]
            if (not isinstance(s, dict) or not isinstance(s.get("name"), str)
                    or not isinstance(s.get("count"), int) or s["count"] < 1):
                errs.append(f"{where} 的 summon 要有 name 與不小於 1 的 count")
        if act == "phase" and e["phase"] not in phases:
            errs.append(f"{where} 切到的階段「{e['phase']}」不在 phases 裡")
        if "phase_only" in e and e["phase_only"] not in phases:
            errs.append(f"{where} 的 phase_only「{e['phase_only']}」不在 phases 裡")
        if e.get("basis") not in BASIS:
            errs.append(f"{where} 缺 basis，要是 {sorted(BASIS)} 之一")
    expect = doc.get("expect", {})
    if isinstance(expect, dict) and "retreat_hp_below" in expect:
        found = [e["when"].get("hp_below") for e in entries
                 if isinstance(e, dict) and e.get("retreat") is True and isinstance(e.get("when"), dict)]
        if found != [expect["retreat_hp_below"]]:
            errs.append(f"{name}: 預期在血量 {expect['retreat_hp_below']}% 撤退一次，實際是 {found}")
    return errs


def load(path: str) -> object:
    with open(path, encoding="utf-8-sig") as fh:
        return json.load(fh)


def validate(paths: list[str]) -> list[str]:
    errs: list[str] = []
    skills: dict[int, dict] | None = None
    timelines: list[tuple[str, object]] = []
    for p in paths:
        try:
            doc = load(p)
        except (OSError, ValueError) as exc:
            errs.append(f"{p}: 讀不進來（{exc}）")
            continue
        if isinstance(doc, dict) and "skills" in doc:
            e, table = check_skills(doc, p)
            errs += e
            skills = {**(skills or {}), **table}
        else:
            timelines.append((p, doc))
    for p, doc in timelines:
        errs += check_timeline(doc, p, skills)
    if skills is None and timelines:
        errs.append("沒有給技能表，所以沒有檢查時間軸引用的技能是否存在")
    return errs


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", help="技能表與時間軸檔，可以用萬用字元")
    ap.add_argument("--self-test", action="store_true", help="檢查 tools/claude/examples 裡的範例")
    args = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except (AttributeError, ValueError):
        pass
    paths: list[str] = []
    if args.self_test:
        here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "examples", "pack10")
        paths = sorted(glob.glob(os.path.join(here, "*.json")) + glob.glob(os.path.join(here, "timelines", "*.json")))
    for f in args.files:
        matched = sorted(glob.glob(f))
        paths += matched if matched else [f]
    if not paths:
        ap.error("沒有給檔案")
    errs = validate(paths)
    for e in errs:
        print(e)
    print(f"檢查了 {len(paths)} 個檔案，{len(errs)} 個問題。")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
