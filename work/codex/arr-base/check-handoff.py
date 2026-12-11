"""Cross-check the published handoff without importing or running its generators."""
import argparse
from collections import Counter, defaultdict
import os
import json
from pathlib import Path
import re

ARR = Path(__file__).resolve().parent
EXPECTED_ROUTES = {"uldah":242,"gridania":241,"limsa":241}
LABELS = {"uldah":"烏","gridania":"格","limsa":"利"}
STATES = {"OPEN","等實機","離線就緒"}


def require(test, why):
    if not test:
        raise ValueError(why)


def read(rel):
    return json.loads((ARR/rel).read_bytes())


def stamp(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(",",":"))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report",action="store_true",help="write the independent check report on success")
    args=parser.parse_args()
    model=read("roadmap.json")
    rows=read("quest-status.json")
    graph={q["id"]:(q["kind"],q["name"]) for q in model["input_graph"]}
    status={r["id"]:r for r in rows}
    require(len(rows)==len(status)==len(graph)==len(model["input_graph"])==521,"duplicate or missing quest")
    require(graph=={r["id"]:(r["kind"],r["name"]) for r in rows},"quest set/name/kind differs from roadmap")
    kinds=Counter(r["kind"] for r in rows)
    require(kinds=={"main":298,"class":183,"other":40},"scope changed")
    routes=model["route_stations"]
    require({c:len(s) for c,s in routes.items()}==EXPECTED_ROUTES,"route lengths differ")
    stations=defaultdict(dict)
    for city,route in routes.items():
        for i,station in enumerate(route,1):
            require(station["quests"],f"empty station {city} {i}")
            for q in station["quests"]:
                require(q in status and city not in stations[q],f"invalid station membership {city} {q}")
                stations[q][city]=i
    for q,r in status.items():
        require(r["stations"]==stations[q],f"wrong station on {q}")
        follow=r["followup"]
        require(r["status"] in STATES and r["reason"].strip(),f"invalid decision for {q}")
        require(all(follow.get(k) for k in ("observe","source","field")),f"missing followup for {q}")
    packages=read("coverage-links.json")
    expected=Counter()
    package_counts={}
    for package in packages:
        path=package["file"]
        require((ARR/path).resolve().is_relative_to(ARR),f"outside coverage path {path}")
        data=read(path)
        records=data[package["root"]] if isinstance(data,dict) else data
        count=0
        for record in records:
            ids=[r["id"] for r in record["quests"]] if package["id"]=="quests[].id" else [record[package["id"]]]
            for q in ids:
                require(q in status,f"source quest outside roadmap {path} {q}")
                fields={k:record[k] for k in package["summary"] if k in record}
                require(fields,f"empty coverage fields {path} {q}")
                ref=dict(package=package["name"],file=path,fields=fields,observe=package["observe"],inspect=package["inspect"])
                expected[q,stamp(ref)]+=1
                count+=1
        require(path not in package_counts,f"duplicate coverage path {path}")
        package_counts[path]=count
    actual=Counter((r["id"],stamp(e)) for r in rows for e in r["coverage"])
    require(actual==expected,f"coverage source mismatch: missing {sum((expected-actual).values())}, extra {sum((actual-expected).values())}")
    queue=[]
    for line in (ARR/"live-batch.md").read_text(encoding="utf-8-sig").splitlines():
        if not line.startswith("|") or line.startswith(("|站號","|---")):
            continue
        cells=line.strip("|").split("|")
        require(len(cells)==3,"malformed queue row")
        q=int(re.match(r"^(\d+) ",cells[1])[1])
        r=status[q]
        queue.append(q)
        require(cells[1].startswith(f"{q} {r['name']}，") and cells[2].strip(),f"wrong queue task {q}")
        if r["stations"]:
            require(set(cells[0].split())=={LABELS[c]+str(n) for c,n in stations[q].items()},f"wrong queue station {q}")
    require(len(queue)==len(set(queue))==521 and set(queue)==set(status),"duplicate or missing queue task")
    order=[min(stations[q].values(),default=9999) for q in queue]
    require(order==sorted(order),"queue is not in station order")

    guide=(ARR/"apply-order.md").read_text(encoding="utf-8-sig")
    files=[]
    for directory, children, basenames in os.walk(ARR):
        folder=Path(directory)
        depth=len(folder.relative_to(ARR).parts)
        children[:]=[c for c in children if depth < 3 and not c.startswith(("verify-","."))
                     and not c.endswith("-local") and c not in {"local","local-verify","work","artifacts","bin","obj"}]
        files.extend(folder/name for name in basenames if name.endswith(".patch"))
    names={p.stem:p for p in files}
    require(len(files)==len(names),"ambiguous layer patch stems")
    mentioned=[]
    for stem,path in sorted(names.items()):
        matched=re.search(r"(?<![A-Za-z0-9-])"+re.escape(stem)+r"(?![A-Za-z0-9-])",guide)
        require(matched, f"missing apply-order entry for {path.relative_to(ARR)}")
        require(path.read_bytes().lstrip().startswith(b"diff --git "),f"empty or unrecognized patch {stem}")
        mentioned.append(str(path.relative_to(ARR).as_posix()))
    for m in re.finditer(r"([\w./-]+\.patch)\b",guide):
        token=m[1]
        require(Path(token).stem in names,f"unresolved patch {token}")
        if "/" in token:require((ARR/token).is_file(),f"wrong patch path {token}")
    decision=Counter(r["status"] for r in rows)
    lines=["# 交接總表獨立驗證","",f"521 個唯一任務、521 列實機批次均通過。主線 298、職業 183、其他 40。烏爾達哈 242 站、格里達尼亞及利姆薩各 241 站，任務站序已逐一比對。","",
           "狀態分布為"+"、".join(f"{key} {decision[key]}" for key in sorted(STATES))+"。",
           f"核對 {len(packages)} 份來源共 {sum(actual.values())} 項任務證據引用。來源值、關聯任務與引用次數一致。已確認 {len(mentioned)} 份修補可在套用說明中找到。","","|來源|任務引用數|","|---|---:|"]
    lines.extend(f"|{path}|{count}|" for path,count in sorted(package_counts.items()))
    lines+=["","以 Python 直接執行 check-handoff.py 可重驗。驗證讀取已發布檔案，不呼叫生成器。"]
    report="\n".join(lines)+"\n"
    if args.report:(ARR/"handoff-check.md").write_text(report,encoding="utf8")
    print(report)

if __name__=="__main__":
    main()
