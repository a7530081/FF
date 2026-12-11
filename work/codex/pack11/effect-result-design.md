結論：只供 Claude Code 實機驗證的未接線草稿，不可當作台服已接受的封包實作。

現況：主線 E24 已延後 HP、StatusEffectList 的 HP 與死亡，MP 立即；OF_HIT_DELAY_S 預設 0.6 是 implementation_choice。EffectResult 尚未發送；0x3E2 / 0x118 只有收錄參考，不能直接認定此台服版本接受。

規劃順序：規則在動作鎖定時算出權威傷害；前端送 ActionEffect 並保留實際 global sequence。以 (entity id, incarnation) 排隊 immutable HP/MP 快照；延遲後送帶同一 RelatedActionSequence 的結果與新血量，接著才送死亡與從可見死亡時刻計算的屍體 TTL。多目標每個目標各有結果，相同 sequence 不可被後續動作覆寫；同目標以排隊順序維持 HP 單調時間線。MP 消耗即時，回血/DoT/自然回復必須明訂是否經同一通道。

草稿 ResultDraft 只管理可預覽 envelope，不序列化不明封包，不修改權威規則 HP，不連接 bridge。延遲不同的連續命中會取前一 due 的最大值並以 order 排序；退區/刪除要 cancel，重生必須新 entity/incarnation。StatusEffectList 在結果尚未生效時仍須用最後可見 HP，避免側漏新 HP。不能讓一個被壓掉的 auto Effect 只剩 HP 下降。

接線前檢查：在隔離副本確認 TC handler 長度/偏移/opcode；驗證只 Effect 是否自行變 HP、EffectResultBasic 能否同步、global sequence 如何對上；逐技能量測火球/劍擊/怪物自動攻擊到飄字及 HP 的延遲。不可把 0.6、舊 ActionTimeline 參考號或網路文件的延遲當作實測。此輪不啟動遊戲，全部 OPEN。

離線測試只證明排程順序、sequence 不變、刪除取消、新 incarnation 不污染，不能證明原版 UI 的生效點。正式驗收仍需新場次 timing_audit；舊紀錄重算僅驗證分析器沒有回歸。
