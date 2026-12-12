# 67185 與 69945 共存修補

比對基準 `63e94e35`。在獨立副本按本目錄 `verified.json` 的 patches 順序套共用依賴、蒼天 67185 原檔及曉月 69945 替代檔 `ew-sky.patch`。略過原 `ew-base/69945-service/sky.patch`，已套原曉月版本的副本不適用。曉月單獨重播時採用本目錄 `Probe.cs`，使用原 69945 的宿主和資料。兩版 Probe 都有頂層陳述，請分別編入各自的測試入口。

## 衝突與契約

兩份原修補皆新增 `src/Reimagined.Runs/SkyJourney.cs`，且同一 partial RunService 內蒼天巢狀型別 SkyContact 與曉月方法 SkyContact 同名。TakeSky 也同名，原參數不同。保留蒼天，曉月改為 EwSkyJourney.cs，曉月自有識別字內的 Sky 改 EwSky，另在 HallDoor、HallSelected、DoorRequest 前加 Ew。完整映射見 verified.json 的 renames。

曉月入口依次為 TakeEwSky、EwSkyDoor、EwSkyArrived、EwSkyContact、EwSkyWon、EwSkyBack、GiveEwSky。七處 enabled 預設值皆為 false。比對兩份原模板和補丁新增本文，曉月修補及 Probe 反向改名後逐字相同（統一 LF），包含參數順序、欄位、回執檢查、交易字串及拒絕條件。未調整外部呼叫者，未註冊至主程式。

## 重現

從儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/ew-base/sky-compat/verify.py --check` 可唯讀核對三份輸出。去掉 `--check` 可在此目錄重產。原始輸入 SHA-256 固定，變更需先覆核。此處只做靜態比對，跨版建置、重播與實機結果另計。

另執行 `py -3 -B -X utf8 work/codex/ew-base/sky-compat/replay.py` 可在此目錄下的兩份獨立暫存副本各套完整的兩版修補，分別執行蒼天原 Probe 和曉月改名 Probe。兩者輸出必須各自完整符合原 verified.json 的 result，包括蒼天 120 次檢查、108 次拒絕與曉月 912 次檢查、828 次拒絕。兩者都通過才寫 replay.json。這只覆蓋同一組修補在獨立宿主的相容性，未檢查同一宿主切換任務。verified.json 為靜態產物，重播結果以另產的 replay.json 為準。
