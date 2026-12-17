"""Offline source audit. No imports from the project, builds, saves or runtime calls."""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import re
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
HOST = ROOT / "src/Reimagined.OriginalFront"
RUNS = ROOT / "src/Reimagined.Runs"
FRONT = ROOT / "work/original-client-run"
SYS = ROOT / "work/codex/systems"
INDEX = SYS / "task25-coverage.md"
PROGRAM = HOST / "Program.cs"
BRIDGE = HOST / "BridgeServices.cs"
CLIENT = FRONT / "bridge_front.py"
QUERY = FRONT / "service_queries.py"
CS_PROFILE = HOST / "LocalServiceProfile.cs"
PY_PROFILE = FRONT / "local_services.py"
TSV = HERE / "systems.tsv"
OUTPUT = HERE / "README.md"
FIELDS = "名稱 類別 開關 主機 規則 前端 來源 可核對行為 缺口 取用對照".split()
MODES = ("操作", "預檢", "規則", "歷史")
DIRS = {"o": HOST, "e": HOST / "E27", "f": FRONT, "r": RUNS,
        "s": SYS, "i": HERE.parent, "d": ROOT / "data/original-client", "a": HERE.parent, "t": ROOT / "tools"}
DUTY_SWITCHES = {
    "DUTY_HP_REFERENCE": "DutyHpReferences",
    "DUTY_HP_ESTIMATES": "DutyHpReferences",
    "DUTY_HP_HISTORICAL": "DutyHpReferences",
    "DUTY_CAST_TRIAL": "DutyCastTrial",
    "DUTY_COMPANION_DODGE": "FieldWorld",
    "COPPERBELL_ARENA": "FieldWorld.OriginalSpawns",
    "FIELD_ACTION_RANGE": "FieldWorld.OriginalSpawns",
    "MOB_SKILLS": "MonsterSkills",
}
EXTRAS = [RUNS / "ClientDuties.cs", HOST / "E27/E27MountsMinionsHost.cs",
          FRONT / "e27_gathering_wire.py", FRONT / "adapt_mail.py"]
# A proposed class alone is insufficient. Require registration, a concrete handler
# and a read-only request. The original TSV remains the fallback for unmounted work.
OPTIONAL = {
    "危命任務": ("Fate", "fates", "查詢區域候選與條件，缺正式場次拒絕加入"),
    "青魔法": ("BlueBook", "blue-book", "查詢圖鑑和任務，尚無核准施法配對"),
    "理髮、改名與自訂 NPC 對話": ("Appearance", "appearance", "查詢前置、已學髮型及三城對話，陸行鳥改名不能當作玩家改名"),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def relative(path):
    return path.relative_to(ROOT).as_posix()


@lru_cache(None)
def read(path):
    return path.read_text(encoding="utf-8-sig")


def locate(path, token=None):
    """Return the first supporting code line, ignoring line comments."""
    require(path.is_file(), f"找不到 {relative(path)}")
    result = {"path": relative(path)}
    if token:
        for index, line in enumerate(read(path).splitlines(), 1):
            if line.strip().startswith(("//", "#", "*")):
                continue
            if token in line.split("//", 1)[0]:
                return dict(result, line=index, anchor=token)
        raise ValueError(f"{relative(path)} 找不到 {token}")
    return result


def resolve(spec, allowed):
    tag, name = spec.split(":", 1)
    require(tag in allowed and len(tag) == 1 and re.fullmatch(r"[\w./-]+", name),
            f"不支援的來源 {spec}")
    base = DIRS[tag]
    suffix = {"f": ".py", "i": "/README.md", "s": "", "d": "", "a": "", "t": ""}.get(tag, ".cs")
    path = base / (name + suffix)
    require(path.resolve().is_relative_to(base.resolve()), f"路徑超出範圍 {spec}")
    return path


def manifest(index, table):
    expected = re.findall(r"^\|[1-5]\|([^|]+)\|", index, re.M)
    reader = csv.DictReader(io.StringIO(table), delimiter="\t", quoting=csv.QUOTE_NONE)
    require(reader.fieldnames == FIELDS, "清單欄位不同")
    rows = list(reader)
    require(len(expected) == len(set(expected)) == 47, "原始清單應為 47 項且名稱不重複")
    require([r["名稱"] for r in rows] == expected, "未依原始清單順序逐一覆蓋")
    for row in rows:
        require(None not in row and all(row.values()), f"{row['名稱']} 欄位不完整")
        require(row["類別"] in MODES, f"{row['名稱']} 分類未識別")
        require((row["主機"] != "-") == (row["類別"] in MODES[:2]), f"{row['名稱']} 主機與分類不符")
        require((row["規則"] == "-") == (row["類別"] == "歷史"), f"{row['名稱']} 缺少規則")
    return rows


def profile(cs, py):
    left = re.search(r"string\[\]\s+Systems\s*=\s*\[(.*?)\];", cs, re.S)
    right = re.search(r'SYSTEMS = tuple\(.*?in """(.*?)"""\.split\(\)\)', py, re.S)
    require(left and right, "請檢查設定檔格式")
    keys = re.findall(r'"OF_(\w+)"', left[1])
    require("SERVICE_INDEX" in keys and len(keys) == len(set(keys)), "共享開關重複或缺少索引")
    require(keys == right[1].split(), "主機和前端的共享開關有差異")
    return keys


def registrations(text):
    matches = re.findall(r"^\s*activities\.Register\((\w+)Activity\.Attach\(ctx(?=[,)]).*?\)\);", text, re.M | re.S)
    require(len(matches) == len(re.findall(r"^\s*activities\.Register\(", text, re.M)), "未辨識的活動掛接形式")
    require(len(matches) == len(set(matches)), "重複註冊活動")
    return set(matches)


def activity(name):
    path = HOST / (name + "Activity" + ("Host" if name == "Company" else "") + ".cs")
    locate(path, "class " + name + "Activity")
    search = re.search(r'^\s*public string MessageType => "([-\w]+-op)"', read(path), re.M)
    require(search, f"{name}Activity 缺少明確的請求識別")
    return path, search[1]


def routes():
    for path, need in (
        (PROGRAM, ["LocalServiceProfile.Apply()", "AttachActivities(project)", "HandleActivity(type, m)",
                   'case "store-sync" or "store-op"', "storeHost.Handle(m)"]),
        (BRIDGE, ["activities.TryHandle(type, message, Emit)", "activities.Routes.ToArray()"]),
        (CLIENT, ["local_services.apply(os.environ)", "sq.on_chat(self, ch[1])", "sq.on_result(self, m)",
                  "self._store_client(op, p)"]),
        (QUERY, ['os.getenv("OF_SERVICE_INDEX") == "1"']),
        (CS_PROFILE, ['mode is null or "" or "0"', 'mode != "systems"']),
        (PY_PROFILE, ['mode in (None, "", "0")', 'mode != "systems"']),
    ):
        for token in need:
            locate(path, token)
    return {m[1]: m[2] for m in re.finditer(r'^\s*"([\w-]+)": _Query\("([\w-]+)"', read(QUERY), re.M)}


def adapt(row, registered, topics):
    item = OPTIONAL.get(row["名稱"])
    if not item or item[0] not in registered:
        return
    name, subdir, action = item
    path, request = activity(name)
    locate(path, '"status"')
    row.update(類別="預檢", 主機="A:" + name, 可核對行為=action)
    if name == "Appearance":
        row.update(開關="APPEARANCE", 規則=f'o:{name}Activity@"status"', 缺口="費用、確認套用、玩家改名資格")
    elif name == "BlueBook":
        row["缺口"] = "轉職、見證施法、學習、裝備與施法"
    if (HERE.parent / subdir / "README.md").is_file():
        row["附錄"] = "i:" + subdir
    row["前端"] = next(("Q:" + key for key, value in topics.items() if request == value), "-")


def examine(row, registered, topics, preset):
    adapt(row, registered, topics)
    host, rule, front = [row[k] for k in ["主機", "規則", "前端"]]
    evidence = {"資料": locate(resolve(row["來源"], "dsi"))}
    if "附錄" in row:
        evidence["報告"] = locate(resolve(row["附錄"], "i"))
    if row["取用對照"] != "-" and (row["名稱"] not in OPTIONAL or host.startswith("A:")):
        reader, raw = row["取用對照"].split("@", 1)
        data_path = resolve(raw, "dsta")
        evidence["取用"] = locate(resolve(reader, "oer"), data_path.name)
        if raw != row["來源"]:
            evidence["檔案"] = locate(data_path)
    paths = [PROGRAM]
    request = None
    if host.startswith("A:"):
        name = host[2:]
        require(name in registered, f"{name} 未註冊")
        code, request = activity(name)
        paths.append(code)
        evidence["註冊"] = locate(BRIDGE, f"activities.Register({name}Activity.Attach(ctx))")
        evidence["主機"] = locate(code, f'"{request}"')
    elif host != "-":
        require(host.startswith("p@"), f"不支援的主機 {host}")
        evidence["主機"] = locate(PROGRAM, host[2:])
    if rule != "-":
        spec, token = rule.split("@", 1)
        paths.append(resolve(spec, "oerf"))
        evidence["規則"] = locate(paths[-1], token)
    label = "—"
    if front.startswith("Q:"):
        topic = front[2:]
        require(topic in topics and (not request or topics[topic] == request), f"{topic} 缺少對應查詢")
        label = ("錢包查詢" if topic == "saucer" else "唯讀查詢") + " " + topic
        evidence["前端"] = locate(QUERY, f'"{topic}": _Query(')
    elif front != "-":
        label, token = front.split("@", 1)
        evidence["前端"] = locate(CLIENT, token)
    flags = []
    for key in row["開關"].split():
        if key == "-":
            continue
        name = "OF_" + key
        if key in preset:
            source = locate(CS_PROFILE, '"' + name + '"')
        else:
            source = None
            for path in paths + EXTRAS:
                for quote in ('"', "'"):
                    token = quote + name + quote
                    if token in read(path):
                        source = locate(path, token)
                        break
                if source:
                    break
            require(source, f"額外開關未定位 {name}")
        flags.append(dict(name=name, profile=key in preset, evidence=source))
    return dict(system=row["名稱"], category=row["類別"], action=row["可核對行為"], gap=row["缺口"],
                frontend=label, request=request, flags=flags, evidence=evidence)


def audit():
    locate(HOST / "StoreHost.cs", '"OF_STORE_SALON"')
    locate(SYS.parent / "takeover3/live-batch-next.md")
    rows = manifest(read(INDEX), read(TSV))
    keys = profile(read(CS_PROFILE), read(PY_PROFILE))
    registered = registrations(read(BRIDGE))
    topics = routes()
    duty = {key: dict(profile=key in keys, evidence=locate(ROOT / "src/Reimagined.Server" / (file + ".cs"),
                                                          '"OF_' + key + '"'))
            for key, file in DUTY_SWITCHES.items()}
    duty["DUTY_ITEM_SYNC"] = dict(profile="DUTY_ITEM_SYNC" in keys,
        evidence=locate(HOST / "DutyDifficultyHost.cs", '"OF_DUTY_ITEM_SYNC"'))
    require("Flight" in registered and "FLIGHT_PROGRESS" in keys and
            activity("Flight")[1] == topics.get("flight") == "flight-op", "風脈掛接或查詢有變")
    require("Chapter" in registered and "CHAPTERS" in keys and
            activity("Chapter")[1] == topics.get("chapters") == "chapters-op", "章節掛接或查詢有變")
    require(topics.get("progress") == "service-index", "角色摘要入口有變")
    locate(BRIDGE, "runs.ReadServiceProgress(")
    reports = []
    for row in rows:
        try:
            reports.append(examine(row, registered, topics, keys))
        except ValueError as error:
            raise ValueError(row["名稱"] + " " + str(error)) from error
    mapped = {r["主機"][2:] for r in rows if r["主機"].startswith("A:")}
    # Chapters and currents provide additional diagnostics outside the original 47 systems.
    require(mapped | {"Chapter", "Flight"} == registered, f"請核對活動變動 {sorted(registered ^ (mapped | {'Chapter', 'Flight'}))}")
    counts = Counter(r["category"] for r in reports)
    return dict(mode="source-only", duty=duty, profile=["OF_" + x for x in keys], registered=sorted(registered),
                counts={key: counts[key] for key in MODES}, rows=reports)


def link(label, path):
    return "[" + label + "](" + Path(os.path.relpath(path, HERE)).as_posix() + ")"


def markdown(report):
    counts = "、".join(f"{key} {n} 項" for key, n in report["counts"].items())
    duty = " ".join(link("`" + key + "`", ROOT / item["evidence"]["path"]) +
                    ("" if item["profile"] else "†") for key, item in report["duty"].items())
    lines = [
        "# 本機系統對照",
        "",
        f"按{link('原清單', INDEX)}逐列核對 47 項，{counts}。總類與子活動各占一列，不能拿來計算可玩率。",
        "本表只核對原始碼、資料檔存在和既有離線結果，沒有新增實機驗收。"
        "「操作」有局部操作或練習可測，「預檢」只能驗資格、查詢或拒絕條件，"
        "「規則」尚缺對應的正式主機輸入，「歷史」未列入現行活動。",
        "",
        f"{link('主機', CS_PROFILE)}與{link('前端', PY_PROFILE)}預設不套用服務組合。"
        f"選用 `OF_LOCAL_SERVICES=systems` 才同時指定 {len(report['profile'])} 個開關。"
        "表內省略 `OF_`，† 表示組合未包含。各欄列相關選項，部分只控制額外檢查。"
        "`GATHER_HANDLER_TYPE` 須先確認數值。"
        f"{link('唯讀查詢', QUERY)}另需 `OF_SERVICE_INDEX`。"
        "前端欄只標本次找到的接點，唯讀查詢只寫本機日誌。觀察或回覆無法證明原版介面可操作。— 表示此層未確認。",
        "",
        f"主機共掛接 {len(report['registered'])} 個活動處理器。另掛接的[章節查詢](../chapters/README.md)和[風脈查詢](../flight-progress/README.md)不在原 47 項內。"
        "[進度查詢](../queries/README.md)只傳回目前角色的統計，不會領獎或啟動交易。",
        "",
        "戰鬥另核對 " + duty + "。本表只核對開關與程式入口，實際血量、品級同步、怪物射程和同伴迴避依各場規則驗證，不計入 47 項。",
        "",
        f"商城另見{link('郵件與商城報告', HERE.parent / 'mail/README.md')}。"
        f"{link('本機入口', PROGRAM)}有 `OF_STORE` 報價、結帳和滿包改寄，"
        "網頁與貨幣獎勵另有選項。舊商城外觀變更還需 `OF_STORE_SALON`，與理髮資格查詢分開。僅限本機模擬。"
        f"合併實機安排見{link('待測清單', SYS.parent / 'takeover3/live-batch-next.md')}。",
        "",
        "|序|系統與證據|層級|相關選項|前端接點|可核對行為|待補或待驗|",
        "|--:|---|---|---|---|---|---|",
    ]
    for i, item in enumerate(report["rows"], 1):
        ev = item["evidence"]
        name = link(item["system"], ROOT / ev["資料"]["path"])
        for k in ("主機", "規則", "檔案", "報告"):
            if k in ev:
                name += " " + link(k, ROOT / ev[k]["path"])
        flags = " ".join("`" + f["name"][3:] + "`" + ("" if f["profile"] else "†")
                         for f in item["flags"]) or "—"
        ui = item["frontend"]
        if "前端" in ev:
            ui = link(ui, ROOT / ev["前端"]["path"])
        lines.append("|" + "|".join([str(i), name, item["category"], flags, ui, item["action"], item["gap"]]) + "|")
    lines.extend([
        "",
        "## 重查",
        "",
        "在本目錄執行 `python -B verify.py`。預設唯讀，原清單、活動註冊、開關、程式位置或報告不符會回報。"
        "`--json` 顯示各列第一筆對應行與路徑，`--write` 只更新本頁。"
        "系統名連到報告或本機資料。另列的檔案是程式引用的代表性資料，並非完整依賴。維護判定請調整 [systems.tsv](systems.tsv) 並人工核對行為，程式只檢查引用與分類一致性。",
    ])
    return "\n".join(lines) + "\n"


def self_test():
    index, data = read(INDEX), read(TSV)
    first = data.splitlines(keepends=True)[1]
    checks = [
        (manifest, index, data.replace(first, "")),
        (manifest, index, data + first),
        (manifest, index, data.replace("\t操作\t", "\t規則\t", 1)),
        (profile, read(CS_PROFILE), read(PY_PROFILE).replace("SERVICE_INDEX", "MISSING", 1)),
        (registrations, "activities.Register(XActivity.Attach(ctx));\n" * 2),
        (registrations, "activities.Register(new Unknown());"),
        (resolve, "d:../outside.json", "d"),
    ]
    for method, *args in checks:
        try:
            method(*args)
        except ValueError:
            continue
        raise ValueError(f"負例未攔下 {method.__name__}")
    for row in manifest(index, data):
        if row["名稱"] not in OPTIONAL:
            continue
        # An unmounted class must never become a host claim. Exercise the
        # transition in memory only if the proposed class file already exists.
        name = OPTIONAL[row["名稱"]][0]
        candidate = row.copy()
        adapt(candidate, set(), {})
        require(candidate == row, f"{name} 未註冊即判為主機")
        if not (HOST / (name + "Activity.cs")).is_file():
            continue
        _, request = activity(name)
        adapt(candidate, {name}, {})
        require(candidate["類別"] == "預檢" and candidate["前端"] == "-", f"{name} 缺少路由分離")
        adapt(candidate, {name}, {"test": request})
        require(candidate["前端"] == "Q:test", f"{name} 查詢偵測失敗")
    print(f"negative checks passed {len(checks)}, optional registrations checked")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--json", action="store_true")
    mode.add_argument("--self-test", action="store_true")
    opts = parser.parse_args()
    if opts.self_test:
        self_test()
    report = audit()
    if opts.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return
    body = markdown(report)
    for raw in re.findall(r"\]\(([^)]+)\)", body):
        path = (HERE / raw).resolve()
        require(path.is_relative_to(ROOT) and path.is_file(), f"文件連結無效 {raw}")
    if opts.write:
        require(OUTPUT.resolve().parent == HERE and not OUTPUT.is_symlink(), "拒絕目錄外的報告")
        OUTPUT.write_text(body, encoding="utf-8", newline="\n")
    else:
        require(OUTPUT.is_file() and read(OUTPUT) == body, "報告需更新，核對後用 --write 產出")
    print(f"source-only rows={len(report['rows'])} registered={len(report['registered'])} "
          f"profile={len(report['profile'])} counts={report['counts']}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        sys.exit(str(error))
