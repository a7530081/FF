# 八人協作演練

角色達職業 Lv.1 後，在城鎮的副本入口選「八人協作演練 · 踩塔與分攤」。八人編制為兩名防護、兩名治療、四名輸出。隊長可邀另一位玩家取代同職責的同伴。地圖使用安裝檔的銅鈴銅山搬石場，目標使用既有伴星蛛蠍的台服名稱、模型和材質。這條 Roguelike 路線重組兩者並設計場地機制。[路線設定](../config/dungeons/eight-party-drill.json) · [敵名及模型核對](../evidence/enemies/tc-display-names.json)

| 場地提示 | 計算方式 |
| --- | --- |
| 兩座塔 | 入場第 1 秒出現，持續 8 秒。每座半徑 3 公尺，限定 3 至 4 名合格隊員。提示出現時鎖定隊長所在的第 1 位及第 2 位隊員排除，六位合格同伴分赴兩塔。少人或超員時，每座失誤造成全隊基礎傷害 450。 |
| 八人分攤 | 第 10.5 秒起，半徑 3 公尺的分攤圈隨隊長移動。8 秒後按圈內存活人數分攤基礎傷害 840，未滿八人另外觸發全隊基礎傷害 450。個人減傷和護盾照常生效。 |
| 退出與結算 | 兩段演練都判定過且敵人倒下，尚有隊員存活即可完成。隊員可在戰鬥中承受失誤並繼續，團滅依既有流程結束。 |

雙塔的人數上下限、半徑，以及讀條起始時排除當時的連線者，來自交接包內記錄的國際服極澤蓮尼亞 Action 43068、Tether 17。合成演練選用固定名冊位置示範這份限制。雙塔擺位、時序、分攤、傷害與怪物配置是本作設計。原討伐的台服逐招時序以及連線演出仍待查證。[交接包的來源說明](../state/encounter-ai-pack/ffxiv_encounter_ai_pack/research/party_npc_contract.md) · [上游塔規則](https://github.com/awgil/ffxiv_bossmod/blob/6e74941cb3ad427f04422e98bb1eb348433d8098/BossMod.Modules/Dawntrail/Extreme/Ex4Zelenia/Adds.cs)

### 權威判定

共用戰鬥層處理一組同時出現的義務。固定座標的塔與依隨指定角色的分攤共用半徑、人數、職責與狀態篩選。開始提示時將排除的隊伍位置鎖定為當時的角色 ID。每 6 tick 根據存活、站位、能否沿直線走到與期限重新求分工，優先保留先前的合格配位。真人走進圈才會被納入計畫，全程保有移動控制。

伺服器結算時先擷取該 tick 全員的實際位置並判定全部同時生效的圈，再處理各圈傷害。撞在兩個互斥圈內的同一人不能重覆計數。分攤標記者提前離場或倒下會留下失敗原因。此版路徑採直接連線和沿途可行走地面檢查，有隔牆或曲折地形的後續討伐仍需要導航與路徑協調。[戰鬥實作](../src/Reimagined.Combat/PartyMechanics.cs)

### 驗證

正式 Release authority 的第一個獨立隊長帶七位 AI，實際結算為 3、3、8，八人各承受 105 分攤傷害。第二隊由兩個不同擁有者操作，東塔只有 2 人到位，第二名玩家隨後走出分攤範圍，實際分攤人數為 7。兩次缺員各觸發額外傷害。兩位隊長皆完成後以既有結算命令回城。快照及事件保存在以下紀錄。平衡與操作感仍需玩家試玩。[HTTP 實測](../evidence/encounters/eight-party-http.json) · [重跑 HTTP](../tests/verify_eight_party_http.py)

戰鬥測試另按 tick 驗證剩五位合格者、滿額與超員、未到位、分攤中心跟隨、恰在邊界、移除目標、無通路、同一人踏入兩塔與移除已到期提示。[測試案例](../tests/Reimagined.Combat.Checks/PartyMechanicChecks.cs) · [完整測試結果](../evidence/combat-checks-v31.json)

```powershell
dotnet run -c Release --project tests/Reimagined.Combat.Checks -- .
python tests/verify_eight_party_http.py --server src/Reimagined.Server/bin/Release/net8.0/Reimagined.Server.dll
```
