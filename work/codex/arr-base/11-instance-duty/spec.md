# 副本通關與任務進度

三個 CFC 都能由本地資料定位。兩條主任務在基準定義已具備副本步驟，第三條 66196 的銅鈴通關步驟被編成個人任務戰。原版台服的報名、進區、首領死亡、結算與返回原野尚缺同場次證據。

| 任務與關卡 | 等級／同步 | CFC／區域 | 首領 BNpcName（中段 → 最終） | 通關後應到 |
|---|---|---|---|---|
| 65781 沙斯塔夏 | 15／18 | 4／1036 | 1204、1382 → 1206 | seq4 → 255 回報 |
| 66213 塔姆・塔拉 | 16／19 | 2／1037 | 455 → 73 | seq2 → 255 回報 |
| 66196 銅鈴銅山 | 17／20 | 3／1038 | 548、554 → 101 | seq3 → 4 對話 |

依據為 data/original-client/duties/cfc-{4,2,3}.json 的 duty、bosses，以及 data/original-client/quests/definitions-e25d.json 的相應 quests[].instances、steps。CFC2 的 119、79 標為 candidate。三列副本皆為四人、90 分鐘，CFC 自身的 unlockQuest 欄空白。本地 DutyHost.cs 的 Unlocked() 以等級與是否見過關聯任務作門檻。這項實作允許即時配隊，精確台服解鎖時機待實測。

66196 的原生任務資料 data/story/msq/quests/66196.json 第 194、207、355、382 行將 CFC3、QB44 及 ToDo[2]「突破銅鈴銅山」區分開。該 ToDo 的完成階段為 3，Level 4217168 在區 1038。QB44 使用區 274。下一個 ToDo 是回區 130 找佩恩特德・梅薩。基準 definitions 的 seq3、5 均為 quest-battle，只有 seq3 可據此校正為 instance-entry。後續對話、QB44、獎勵都需各自完成，CFC3 的重送不得連帶推進。原生 hooks.IsAcceptEvent 在 seq3 接受 BASE_ID_PLAYER，並未給出原版伺服器的通關訊息。

## 服務路徑

- src/Reimagined.OriginalFront/DutyHost.cs 第 100、112、122 行分別處理報名、確認進入、首領死亡。取消或已有場次時有獨立回覆。進入位置是資料中的推定入口。
- src/Reimagined.OriginalFront/Program.cs 第 2446 行從本地實體死亡送 boss-down；第 2037、2052 行把成功結算的 CFC 交給任務 host。QuestHost.cs 第 99 行到 RunService.Quests.cs 第 146 行，再到 ClientQuests.cs 的 DutyCleared。基準僅對目前為 instance-entry 且 CFC 相符的任務前進。回野外與回報 NPC 為後續操作。
- src/Reimagined.Runs/ClientDuties.cs 第 102–107 行按 BNpcName 判定。基準對空的 final 清單使用 All，可能在已知的中段首領死亡就誤清；三個正例都有具名 final，仍須保留缺 final 的反例。測試須另涵蓋純中段死亡、未知名、重複結算與退出。
- work/original-client-run/duty_sastasha.py 第 28 行依 CFC 載入 director 設定，data/original-client/duties/ 只有 director-4.json。CFC2、3 的怪物及房間資料無法證明機關全程可玩。Program.cs 第 3734 行的 1036 進入檢查屬於自測。
- R10 的 modules/quests/examples/sastasha_one_predecessor.json 只列前置完成任務 66210。modules/duties/provenance/reborn_global73/BossMod/Modules/RealmReborn/Dungeon/ 下 D01Sastasha、D02TamTaraDeepcroft、D03Copperbell 的模組提供外版首領線索；本表採用本地 CFC 資料中的角色及 BNpcName。這些線索沒有台服進出場或任務結算實錄。

能力是否能向原版全面開放，仍須比對下列實機檢查的同場次結果。離線層能驗證伺服器判定、資料修正與拒絕條件。

## 本層重建結果

隔離副本的 E25d 產生器從歷史輸入完整重建前後兩次。本機原生 ToDo 的特殊結果 ID 在 seq3 為 5010000、seq5 為 5020000；產生器同時檢查兩組 ID、CFC3／1038、QB44／274、ToDo[2] 的 Level 與舊步驟類型。六份輸出做 JSON 深比較，唯一差異是 definitions.json 中 66196 的 seq3.type 改為 instance-entry。只把這一欄同步到 definitions-e25d.json。data-ready.json 維持 68 筆，沒有 66196。playable.json、playable-blocked.json、playable-rules-ready.json、playable-before-after.json 均與前置版本相同。

## 固定提交與本機區域資產

上述 Program.cs 引用已用 git show 4e6d583:src/Reimagined.OriginalFront/Program.cs 重核。該版本第 2446 行送出 boss-down，第 2037 行進入 DutyAnswer，第 2052 行轉送 duty-cleared，第 3734 行是 CFC4 本地自測。

本表候選取自同一提交 data/original-client/spawns/encounters/{territory}.json 的 ambient[].points。最後兩欄量測本機 state/conversion-cache/territories/{bg}/collision/collision.rcol 與 scene/markers.json 的檔案長度，單位 bytes。三區六檔均存在。

| 區域／bg | 最終首領群組 | 候選 instanceId 與座標 | collision.rcol | markers.json |
|---|---|---|---:|---:|
| 1036／s1d1 | 1036.ambient.1206.417 | 3978771，[-334.2874, 5.5767, 318.569] | 10,034,952 | 658,898 |
| 1037／f1d1 | 1037.ambient.73.76 | 1332316，[-48.8292, 14.0459, -13.9193] | 7,792,445 | 650,088 |
| 1038／w1d1 | 1038.ambient.101.112 | 2790304，[-102.4949, -58.5038, 15.3149] | 6,786,346 | 566,228 |

三個 ambient 群組各含一點，來源分級為 Sapphire 3.3 的 legacy_layout_candidate。1038 另有觀察群 obs:1038:101:9020 的三個 clusters，base 與 ambient 候選 112 不同，不能代替上述實例。這些點與 BNpcName 可供離線檢查。快取存在和候選位置都沒有涵蓋台服原版首領出現、可攻擊或死亡結算的實測。
