"""Render docs/job-official-guide.md from the official-guide reference JSON and the audit outputs."""
import json, re, collections
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / "data/jobs/reference"
def load(p): return json.load(open(p, encoding="utf8"))
A = load(REF / "acquisition-audit.json")["entities"]
C = load(REF / "official-guide-crosscheck.json")["jobs"]
IDX = load(REF / "official-guide/index.json")["jobs"]
PG = {j["abbr"]: load(REF / "official-guide" / j["file"]) for j in IDX}
L = []
w = L.append

def cell(s): return str(s).replace("|", "/").replace("\n", " ")
def gate_text(r):
    od = r.get("ourData")
    if not od: return "-"
    if not od["implemented"]: return "未實作"
    ab = od["abilities"]
    if not ab:
        return "只在 curated pool／kit（無 catalog 技能可帶 requiredQuestId）"
    parts = []
    for a in ab:
        rq = a["requiredQuestId"]
        parts.append(("requiredQuestId=%d" % rq) if rq else "無 requiredQuestId")
    t = "；".join(sorted(set(parts)))
    if r.get("gateNote"): t += "（升職任務已涵蓋）"
    return t
def quest_text(r):
    bq = r["boundQuest"]
    if isinstance(bq, dict): return "%d %s" % (bq["id"], bq["name"])
    if bq == "unbound": return "unbound：" + "；".join(r.get("unboundChecked", []))
    return "-"
def proj_text(r):
    bq = r["boundQuest"]
    if not isinstance(bq, dict): return "-"
    return ("在（%s%s）" % (bq["projectQuestKind"], "，可玩" if bq["projectQuestPlayable"] else "")) if bq["inProjectJobQuests"] else "不在"

w("# 官方職業指南（台服官網）對照與取得條件稽核")
w("")
w("狀態：2026-12-05。這是參考資料與資料稽核，沒有改動 `src/`、catalog、curated 或 strategies，也沒有實機驗證。")
w("")
w("## 1. 方法")
w("")
w("- **來源**：台服官網職業指南，每個職業一頁，格式 `https://www.ffxiv.com.tw/web/intro/guide/battle/<slug>/`。22 頁（21 個一般職業含 SCH／SMN，另加青魔道士）。基礎職業（劍術士、格鬥士等）沒有自己的頁面，它們的技能出現在對應職業頁，以「學習條件」欄的職業圖示（如「劍術士」）區分。頁面內容以 Lv100 顯示。PvP 區塊不處理。")
w("- **抓取**：2026-12-05 依序抓取、每頁間隔 1.5 秒、通用 User-Agent、不帶任何個人資料。原始 HTML 存於 `work/official_guide/raw/`（僅本機，不入 Git），抓取紀錄在 `work/official_guide/fetch-log.json`。")
w("- **解析**：`tools/job_audit/parse_official_guide.py` → `data/jobs/reference/official-guide/<job>.json` 與 `index.json`。每個技能／特性保留 TC 名稱、等級、取得方式、種類、詠唱、冷卻、MP、距離、範圍、效果文字、頁面圖示相對路徑。取得方式照頁面註記轉成固定值：`level`（無註記）、`class-quest`（註記「透過職業任務獲得」）、`job-quest`（註記「透過特職任務獲得」）；另有 1 筆註記「前提任務」，已原樣保留於 `acquisitionNote`。量譜／介面區段只存文字與圖片網址（沒有下載圖片；介面圖必須來自本機安裝檔）。")
w("- **對照**：`tools/job_audit/audit_official_guide.py`，比對 `data/jobs/generated/<job>/{actions,traits}.json`（本機 TC sheet）。以名稱配對，同名時以等級區分。名稱用 NFKC 與兩個字形變體（残→殘、隠→隱）正規化後仍配不上的，再到完整 Action sheet 以名稱＋等級查找。數值比較：種類、詠唱、冷卻、MP（type 3 ×100）、距離（sheet 為 -1 的武器射程略過）、範圍、威力（頁面與本機 Lv100 區間文字中所有「威力：N」）。**本機 sheet 為準**，差異都記錄雙方數值。")
w("- **取得稽核**：頁面標為任務取得的技能，用 sheet `Action.UnlockLink`（generated `sheet.unlockQuest`）綁定實際任務列，名稱取自 Quest sheet。再對照我方資料：catalog `abilities[].requiredQuestId`（`catalog-manifest.json` 列出的 8 個檔）、curated draftPool／kit levelBindings、`job-promotions.json` 與各 catalog 的 `jobs[].requiredUnlocks`、`job-quests.json`。引擎只依 `AbilityDefinition.RequiredQuestId`（旗標 `jobquest.<id>`）把技能擋在任務之後（`RunService.PermanentlyEligible`），所以「沒有 requiredQuestId」即「沒有閘門」。技能的 job 若其 `requiredUnlocks` 已含該任務（升職任務），判為「升職任務已涵蓋」。")
w("- 輸出：`data/jobs/reference/acquisition-audit.json`（逐列判定）、`data/jobs/reference/official-guide-crosscheck.json`（對照差異）。重跑：先 `parse_official_guide.py`，再 `audit_official_guide.py`，再 `make_official_guide_doc.py`。")
w("")
w("## 2. 涵蓋範圍")
w("")
w("| 職業 | 頁面 | Last Update | 專用技能 | 職能技能 | 特性 | 職能特性 | 頁面標任務的技能 | 量譜／介面區段 |")
w("|---|---|---|---|---|---|---|---|---|")
for j in IDX:
    w("| %s %s | %s | %s | %d | %d | %d | %d | %d | %d |" % (j["abbr"], j["nameTc"], j["slug"], j["lastUpdate"] or "（無技能表）", j["actions"], j["roleActions"], j["traits"], j["roleTraits"], j["questGatedActions"], j["hudSections"]))
w("")
w("頁面 Last Update 都是 2026/09/29（PvP 區塊 2026/11/17，不處理）。本機 TC 用戶端為 2026.11.05，因此頁面可能略舊於本機 sheet。SMN 頁含巨龍／不死鳥等形態技能，因此技能數特別多；SCH／SMN 另有召喚獸技能表、AST 有奧秘卡表、NIN／SAM／DNC 有忍術／居合術／舞步表，這些放在 JSON 的 `extraTables`（只有帶等級的列進入稽核）。")
w("")
w("## 3. 重點結論")
w("")
tot_gated = sum(e["counts"]["questGatedActionsAny"] for e in A.values())
w("- 頁面標任務取得的專用技能共 %d 個（職能技能沒有任何任務條件），全部都能在本機 sheet 綁到實際任務列；**沒有 unbound**。頁面與 sheet 的任務標記相符：頁面標任務的技能，sheet 都有 `UnlockLink`。反方向 sheet 有任務但頁面沒標的另有 %d 個（多為替換／變化形態，其任務與母技能相同，例如忍術、鬥魂旋風腳、虛無收割），已列入各職業表。" % (sum(e["counts"]["questGatedActionsByPage"] for e in A.values()), sum(1 for e in A.values() for r in e["rows"] if r["section"] != "trait" and r["gatedBySheet"] and not r["gatedByPage"])))
vc = collections.Counter()
for e in A.values():
    for r in e["rows"]:
        if r["section"] != "trait" and r["gated"]: vc[r["verdict"]] += 1
w("- 稽核涵蓋的任務取得技能共 %d 個：未實作 %d、**缺閘門 %d**、正確 %d。沒有任何「等級錯誤」與「任務錯誤」。" % (sum(vc.values()), vc["not implemented"], vc["missing gate"], vc["ok"]))
w("- 已實作的 10 個職業中，缺閘門的技能見第 4 節總表與第 5 節各表。其中真正可補的做法：在對應 catalog ability 加 `requiredQuestId`，並把該任務加進 `job-quests.json`（目前 20 筆 class／1 筆 job 之外，多數 job quest 不在專案任務資料裡，補閘門前必須先有可玩任務，否則技能永遠無法解鎖）。")
w("- 頁面有 1 筆註記「前提任務」（DRK 腐穢黑暗 Lv86），不是 class／job 任務標記，原樣保留。")
w("- 頁面特性有 %d 項標任務取得；我方資料沒有特性層級的任務閘門欄位，所以特性只記錄不判定。" % sum(e["counts"]["questGatedTraits"] for e in A.values()))
w("")
w("## 4. 缺閘門總表（已實作但沒有 requiredQuestId）")
w("")
w("| 職業 | 技能 | Lv | 任務 | 任務在 job-quests.json |")
w("|---|---|---|---|---|")
for ab, e in A.items():
    for r in e["rows"]:
        if r["section"] != "trait" and r["verdict"] == "missing gate":
            w("| %s | %s | %s | %s | %s |" % (ab, r["name"], r["pageLevel"], quest_text(r), proj_text(r)))
w("")
w("## 5. 各職業任務取得表（只列有任務條件的專用技能）")
w("")
w("欄位：頁面＝頁面註記（class-quest／job-quest／無註記但 sheet 有任務，記為 sheet-only）；任務＝sheet `UnlockLink` 對應的 Quest 列；專案任務資料＝是否在 `job-quests.json`；目前閘門＝我方 catalog 的 requiredQuestId。")
w("")
order = list(A.keys())
for ab in order:
    e = A[ab]
    rows = [r for r in e["rows"] if r["section"] != "trait" and r["gated"]]
    cn = e["counts"]
    w("### %s %s" % (ab, e["name"]))
    w("")
    w("專用技能 %d（頁面）、特性 %d、任務取得技能 %d（頁面標 %d）、unbound %d、已實作 %d。" % (cn["actions"], cn["traits"], cn["questGatedActionsAny"], cn["questGatedActionsByPage"], cn["unbound"], cn["implementedInOurData"]))
    w("")
    if not rows:
        w("沒有任務取得的技能。" if ab != "BLU" else "頁面沒有技能表（見第 7 節）。")
        w("")
        continue
    w("| 技能 | Lv | 頁面 | 任務（sheet） | 專案任務資料 | 目前閘門 | 判定 |")
    w("|---|---|---|---|---|---|---|")
    for r in rows:
        pa = r["pageAcquisition"] if r["pageAcquisition"] != "level" else "sheet-only"
        w("| %s | %s | %s | %s | %s | %s | %s |" % (cell(r["name"]), r["pageLevel"], pa, cell(quest_text(r)), proj_text(r), cell(gate_text(r)), r["verdict"]))
    w("")

w("## 6. 本機 sheet 與頁面的差異")
w("")
w("以下 sheet 為準。逐筆雙方數值在 `official-guide-crosscheck.json`。")
w("")
w("| 職業 | 配對 | 頁面有 sheet 無（generated） | sheet 有頁面無 | 等級差 | 種類差 | 數值差（Lv100 特性所致／其他） | 特性：頁面獨有／sheet 獨有／等級差 |")
w("|---|---|---|---|---|---|---|---|")
others = []
for ab, x in C.items():
    lo = [r for r in x["localOnly"] if not r["limitBreak"] and not r["conditionalOnly"]]
    vd = x["valueDiff"]
    tr = [d for d in vd if d["localHasTraitLink"] and d["field"] in ("cast", "recast", "mp", "radius", "range") and d["page"] is not None and d["local"] is not None and d["page"] < d["local"]]
    oth = [d for d in vd if d not in tr]
    for d in oth: others.append((ab, d))
    t = x["traits"]
    w("| %s | %d | %d | %d | %d | %d | %d／%d | %d／%d／%d |" % (ab, x["matched"], len(x["pageOnly"]), len(lo), len(x["levelDiff"]), len(x["kindDiff"]), len(tr), len(oth), len(t["pageOnly"]), len(t["localOnly"]), len(t["levelDiff"])))
w("")
w("名稱：所有專用技能名稱在字形正規化後都能配對。頁面使用字形變體：「残影」（sheet 為「殘影」）、「葉隠」（sheet 為「葉隱」），以及特性「暗血 II」（sheet 為「暗血II」，多一個空格）。")
w("")
w("頁面有但 generated 沒有的列（共 %d，皆為 `IsPlayerAction` 為假的替換／形態技能，generated 的成員規則沒有收進來，但完整 Action sheet 有該名稱與等級，例如 25808 紅寶石毀滅 Lv6、16504 鐵臂拳 Lv80、25776 幻影野槌 Lv86）：" % sum(len(x["pageOnly"]) for x in C.values()))
w("")
po = []
for ab, x in C.items():
    for r in x["pageOnly"]:
        po.append("%s %s Lv%s (Action %s)" % (ab, r["name"], r["level"], "/".join(str(f["actionId"]) for f in r["inFullActionSheet"]) or "sheet 無此名稱／等級"))
w("；".join(po) + "。")
w("")
w("sheet 有、頁面沒有的非限制技、非條件技列：")
w("")
for ab, x in C.items():
    lo = [r for r in x["localOnly"] if not r["limitBreak"] and not r["conditionalOnly"]]
    if lo: w("- %s：%s" % (ab, "、".join("%s Lv%s%s" % (r["name"], r["level"], ("（" + r["owner"] + "）") if r["owner"] else "") for r in lo)))
w("（殘影、葉隱兩列只是字形變體，頁面實際有列出。）")
w("")
w("數值差中非「Lv100 特性造成」的項目（頁面較高、無特性連結、或無法由特性解釋，需要人工判讀）：")
w("")
w("| 職業 | 技能 | 欄位 | 頁面 | sheet | 備註 |")
w("|---|---|---|---|---|---|")
for ab, d in others:
    note = "頁面較高或不可比較，需人工判讀" if (isinstance(d["page"], (int, float)) and isinstance(d["local"], (int, float)) and d["page"] > d["local"]) or d["field"] in ("potency", "radius", "range") else "頁面 Lv100 值較短，可能是未連結的特性（加速／減縮），待查"
    w("| %s | %s | %s | %s | %s | %s |" % (ab, d["name"], d["field"], d["page"], d["local"], note))
w("")
w("頁面顯示 Lv100 的值，而 sheet 保存基礎值，凡有連結特性的 cast／recast／MP 縮短（例如即刻詠唱 60→40 秒、各職業 GCD 2.5→2.0／2.12 秒、神聖魔法精通使 MP 減半）都已在上表歸為「特性所致」，不是實際衝突。")
w("")
w("已知的頁面本身錯誤：")
w("")
w("- PLD 特性：頁面在 Lv94 列出「戰逃反應效果提高」（內容是威力提高），sheet 該列是「技能威力提高II」(650)；sheet 的「戰逃反應效果提高」(665) 是 Lv54、任務 67570「心中聖劍」。頁面 Lv54 那列正確。")
w("- DNC 特性：頁面「防守之桑巴」Lv88，sheet 為「防守之桑巴效果提高」(456)。")
w("- BRD 影噬箭：頁面威力 180／280，sheet 200／300（頁面可能略舊）。")
w("")
w("## 7. 取得職業的方式")
w("")
w("頁面只在 Header 寫「初始職業」（10 個有基礎職業的職業有寫）；沒有基礎職業的職業，頁面沒說解鎖等級或任務，下表的等級與任務取自本機 sheet（generated index 的 `startingLevel`、`unlockQuestId`，即 ClassJob 的前提等級與解鎖任務）與專案 `job-quests.json`。")
w("")
w("| 職業 | 頁面「初始職業」 | 基礎職業 | sheet StartingLevel | sheet 解鎖任務 | 專案任務資料 | 備註 |")
w("|---|---|---|---|---|---|---|")
for ab, e in A.items():
    a = e["acquisition"]
    q = a.get("sheetUnlockQuestInProjectData")
    qid = a["sheetUnlockQuestId"]
    qt = "-"
    if qid:
        if isinstance(q, dict): qt = "%d %s（%s，Lv%s，發布者 %s）" % (qid, q["name"], q["kind"], q["requiredLevel"], q["issuer"])
        else: qt = "%d（%s）" % (qid, q)
    pq = "；".join("%d %s[%s Lv%s]" % (x["questId"], x["name"], x["kind"], x["requiredLevel"]) for x in a["projectQuests"] if x["kind"] in ("promotion", "recruitment", "enrollment", "job")) or "-"
    base = a["startingClass"] or "-"
    note = "基礎職業，從頭可用" if e["isBaseClass"] else ""
    if e["isLimitedJob"]: note = "設限特職（見下）"
    if not e["isBaseClass"] and not a["startingClass"]: note = (note + "；" if note else "") + "無基礎職業；頁面未寫解鎖條件"
    w("| %s %s | %s | %s | %s | %s | %s | %s |" % (ab, e["name"], a["pageStartingClassText"] or "-", base, a["sheetStartingLevel"], cell(qt), cell(pq), note))
w("")
w("青魔道士（頁面全文為說明文，沒有技能表）：")
w("")
bn = A["BLU"]["acquisition"]["pageNotes"]
w("- 頁面的任務名稱「自稱青魔道士的男人」與 sheet 任務 68728 的名稱「自稱青魔道士的男子」不同（頁面此處是 NPC 稱呼），以 sheet 為準。")
w("- 設限特職，沒有初始職業，從 Lv1 開始，等級上限 80（頁面）。不能推進主線任務，部分內容不能參加（隨機任務、優雷卡、深層迷宮等，頁面列表）。")
w("- 解鎖：完成特職任務，由「自稱青魔道士的男人」（利薩姆羅敏薩下層甲板）接取，需先完成主線任務「超越幻想，究極武器」（頁面）。本機 sheet 的 ClassJob 解鎖任務為 68728；專案 job-quests.json 已有一筆 BLU promotion。")
w("- 青魔法取得：用技能「學習」，在魔物使用過可學習的技能後將其擊敗，有機會學會；升級不會學習青魔法；學習與使用不受等級影響。已學青魔法登記於「青魔法書」；有效技能最多 24 個，可存 5 組有效技能組。天青圖騰（完成特職任務「藍色假面誕生」後，向來生迴廊的異男子嘎希加取得）可使用後學會部分青魔法。")
w("- 其他內容：假面狂歡（32 關單人挑戰，需任務「第二代藍色假面」、青魔道士 Lv50）、青魔道士紀錄（全青魔道士組隊，需 Lv60 與任務「在銅鈴銅山大發雷霆之人」）。")
bl = A["BLU"]["localActions"]
w("- 本機 sheet：ClassJob 36 有 %d 個動作列（含限制技），其中 %d 個有 `UnlockLink` 任務；各列開放等級分佈 %s。頁面沒有逐法術表，因此學習來源（哪隻魔物）需要另找來源，未在此處驗證。" % (bl["count"], bl["withUnlockQuest"], bl["unlockLevels"][:12]))
w("")
w("## 8. 各職業量譜與專用介面（頁面「職業專用介面」區段摘要）")
w("")
w("頁面各職業的介面說明只描述量譜是什麼、何時出現（通常是學到某個技能或特性之後），並附圖。本節只摘要要素與開放等級；全文與圖片網址在各職業 JSON 的 `hud`。圖片尚未下載，介面素材必須自本機 ULD 取得。")
w("")
for j in IDX:
    ab = j["abbr"]; pg = PG[ab]
    hud = pg.get("hud")
    if not hud:
        w("- **%s %s**：沒有此區段（頁面為說明文）。" % (ab, j["nameTc"]) if ab == "BLU" else "- **%s %s**：未解析到介面區段。" % (ab, j["nameTc"]))
        continue
    titles = [s["title"] for s in hud if s["title"]]
    text = "\n".join(t for s in hud for t in s["text"])
    lv = sorted(set(int(x) for x in re.findall(r"(\d+)級", text)))
    terms = []
    for t in [x.strip("「」") for s_ in hud for x in s_.get("highlighted", [])] + re.findall(r"「([^」]{1,12})」", text):
        for t2 in re.split(r"[」「、。]+", t):
            t2 = t2.strip()
            if t2 and len(t2) <= 14 and t2 not in terms: terms.append(t2)
    imgs = sum(len(s["images"]) for s in hud)
    w("- **%s %s**：區段「%s」；提到的等級 %s；點名要素 %s；圖 %d 張。" % (ab, j["nameTc"], "、".join(titles) or "（無標題）", "、".join("Lv%d" % x for x in lv) or "無", "、".join(terms[:14]) or "-", imgs))
w("")
w("## 9. 未決問題與限制")
w("")
w("- 頁面只有 Lv100 的內容；等級區間內的數值（例如威力隨等級變化）以本機 sheet／ActionTransient 為準，頁面無法驗證。")
w("- 青魔道士：學習來源（哪隻魔物使用哪個技能）、天青圖騰可學的法術清單，頁面與本機 sheet 都沒有逐筆資料；未驗證。")
w("- 沒有基礎職業的職業（暗黑騎士等），頁面沒有寫解鎖等級與任務；上表採本機 sheet，未與頁面互證。")
w("- 灰機 Wiki 位於機器人檢查之後，依指示沒有嘗試。")
w("- `UnlockLink` 對應的任務本身是否在專案可玩任務資料裡：多數 job quest（如 PLD 66592 以後、BLM 66610 以後）不在 `job-quests.json`，要補閘門必須先建立這些任務的可玩版本；目前只有 class 任務（20 筆）、升職任務與 1 筆 job 任務存在。")
w("- 頁面名稱錯誤與字形變體見第 6 節，採 sheet 名稱。")
w("- 稽核只比對資料，沒有確認引擎在實機上如何呈現被閘住的技能。")
open(ROOT / "docs/job-official-guide.md", "w", encoding="utf8").write("\n".join(L) + "\n")
print(len(L), "lines")
