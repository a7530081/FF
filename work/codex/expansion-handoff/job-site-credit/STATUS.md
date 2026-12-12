# 17 段地點互動

MEASURED　基準 3519f49c。從根目錄執行 `py -3 -B work/codex/expansion-handoff/job-site-credit/verify.py`。重算 job-emote-locations 的腳本分支與擺位，核對目標數量及 UI8AL 門檻。依 job-coverage/stack.json、job-direct-wins/direct.patch、job-emote-locations/locations.patch、[sites.patch](sites.patch) 試套。獨立副本 21 條合成路線，27 次記點，513 項檢查含 324 項反例，詳見 [verified.json](verified.json)。

70388／2 三種起點各測一次循環順序，三個不同擺位才推進，重開後同一擺位不能再計。70392／3 三擇一分開測。68454／9 需表情 140。67553／4 從指定段落起測，未從戰鬥串接。

INFERRED　僅在可信宿主可獨立證明同一實例完成互動、原旗標未設、新旗標已確認、計數增加一時才呼叫 ObserveJobSite。預設關閉，無主程式接線。

OPEN　實機回呼、實際旗標寫入時機、串接前後段。允入或一般點擊不足以推進。
