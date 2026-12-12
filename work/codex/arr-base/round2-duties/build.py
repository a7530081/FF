"""Rebuild per-duty data and result contracts. Writes only the delivery directory."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
ORDER = (6,8,57,11,58,15,16,830,27,32,72,77,79,59,60,61,84)

def read(path):
    return json.loads(path.read_bytes())

def as_text(obj):
    return json.dumps(obj, ensure_ascii=False, indent=1)

def save(path, text):
    path.write_bytes(text.encode("utf-8"))

def addition(path, value):
    lines = as_text(value).splitlines()
    return (f"diff --git a/{path} b/{path}\nnew file mode 100644\n--- /dev/null\n+++ b/{path}\n"
            + f"@@ -0,0 +1,{len(lines)} @@\n" + "".join("+" + line + "\n" for line in lines))

def normalize_source(doc):
    layout = doc["layout"]
    raw = layout.get("source")
    if isinstance(raw, str):
        parts = raw.replace(chr(92), "/").split("/")
        if "scenes" in parts:
            relative = parts[parts.index("scenes"):]
            if relative[:2] != ["scenes", "lgb"] or ".." in relative:
                raise ValueError("unexpected layout source")
            layout["source"] = "/".join(relative)
        elif ":" in raw or parts[0] == "" or ".." in parts:
            raise ValueError("unrecognized absolute layout source")

def main():
    coverage = {r["cfc"]: r for r in read(HERE.parent/"15-duty-coverage/coverage.json")["rows"]}
    for cfc in ORDER:
        row = coverage[cfc]
        territory = row["territory"]
        doc = read(HERE/"local/rebuilt"/f"cfc-{cfc}.json")
        assert doc == read(HERE.parent/"15-duty-coverage/candidates"/f"cfc-{cfc}.json")
        normalize_source(doc)
        qid, = [q["id"] for q in row["quests"]]
        q = read(ROOT/f"data/story/msq/quests/{qid}.json")
        duty, = [d for d in q["content"]["instanceContent"] if d["cfcId"] == cfc]
        assert duty["territoryId"] == territory
        events = []
        for todo in q["objectives"]["todos"]:
            results = [a["id"] for a in todo["targets"] if a["role"] == "content-result"]
            if not results:
                continue
            result, = results
            zones = sorted({l["territoryId"] for l in todo["levelDetails"]})
            events.append(dict(seq=todo["completesSeq"],result=result,territories=zones,
                               acceptsClear=result==5010000 and zones==[territory]))
        clear = [x["seq"] for x in events if x["acceptsClear"]]
        assert len(clear) == (0 if cfc in (59,60,61) else 1)
        rule = dict(cfc=cfc,territory=territory,quest=qid,sourceInstruction=duty["instruction"],
                    clearSequence=clear,objectives=events,partySize=doc["duty"]["totalPlayers"],
                    allowUndersized=doc["duty"]["allowUndersized"],finalDeathBinding=None,
                    reason=row["reason"],registered=False)
        directory=HERE/f"cfc-{cfc}"
        directory.mkdir(exist_ok=True)
        save(directory/"result.json",as_text(rule)+"\n")
        save(directory/f"cfc-{cfc}.patch",addition(f"data/original-client/duties/cfc-{cfc}.json",doc)
             +addition(f"data/original-client/duties/result-contracts/{cfc}.json",rule))
        marker = (doc["entrance"].get("marker") or {}).get("instanceId")
        pops = [p["instanceId"] for p in doc["layout"]["popRanges"]]
        report = [f"# CFC {cfc} {row['name']}", "",
            f"區域 {territory}，原隊伍 {rule['partySize']} 人。原生任務 {qid} 的通關階段為 {clear or '無；僅列內容條件'}。逐階段對照見 result.json。",
            f"1. 在同場記錄進入前位置、區域及入場後首個角色位置。原入口候選 {marker}，版面有 {len(pops)} 個 PopRange（{pops}）；不能只憑第一個點選入口。",
            f"2. 記錄最後一次擊倒前後的區域、實例、Name、Base 與通關事件。證據缺口：{row['reason']}。",
            f"3. 離場對照原位置、任務階段與獎勵。重送同次結果與別場結果應不推進。{'' if clear else '65899 沒有本副本通關 ToDo，不以通關推進階段。'}",
            "", "修補檔加入獨立資料及結果條件，須由宿主整合後驗收。現有入口索引維持原樣。未驗證首領死亡、正常通關及實機返回。"]
        if cfc == 32:
            report.append("任務 65902 的 SEQ_04 已確認首領 Name 3374。先分辨區域 1063 中 Base 14634（模型 1020）與 9020（模型 480）；記錄最後一次死亡實例、通關及離場後任務階段。")
        save(directory/"live-checklist.md","\n".join(report)+"\n")
if __name__ == "__main__":
    main()
