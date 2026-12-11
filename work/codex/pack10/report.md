結論：任務5資料完成，沒有套用主資料夾或啟動服務。所有結論限靜態／離線檢查。
引擎格式：311怪、514個配對技能；原版MonsterSkillTable.Read實際讀取312組kit、823個展開攻擊定義。
153個平鋪技能／四場時間軸通過既有validate_mob_data.py，5檔0問題；135未綁定怪逐一列原因。
沙斯塔夏26個物件，其中12個有Accessor、12種Accessor列；依21個參考步驟排序並回對cfc-4。
時間軸為沿用現行引擎政策的INFERRED提案；目前沒有直接讀取這些時間軸的consumer，不能當實機或原版AI驗收。

## 檔案與格式

- mob-skills.json：`mobs`是實際引擎格式（MonsterSkills.cs:31–58）；保留311怪物的514列，逐列回對Action.Name、Cast100ms、Recast100ms、CastType、EffectRange、XAxisModifier、Range，差異0。`skills`與damage_tiers是既有工具的平鋪檢查介面，引擎忽略這兩欄。單獨提供handbook的skills格式，現行引擎會缺mobs而不能讀。
- 傷害採原有最大HP百分比0／5.5／10／20，全部INFERRED；沒有把手冊範例10／25／45／100套成新傷害。351在不同怪物配對有0與20兩種，flat標OPEN、各mob保留自身值，未自行選同一傷害。
- 怪名311與未綁定135均回對TC BNpcName，繁中原文不改；技能名及scalar回對153列TC Action。來源header／page hash與70欄Unknown28既有適配記錄在native-actions.json。
- reader-check/ 是只呼叫Read/AllKits的C#檢查；check-engine.py複製自有src至Codex編譯，原src與state未改。建置與執行exit0；見engine-read-result.json。

## 要求數值核對

| 項目 | 本機資料與判定 |
| --- | --- |
| 351 蓄能晶鬚 | Cast100ms30=3.0秒；CastType5、EffectRange3、Omen1 general_1bf。數值MEASURED-static，自身圓形解讀INFERRED；3+hitbox3.15=6.15是參考／工程半徑，不是Action直接給6.15。 |
| 556 水力球 | Cast100ms35=3.5秒；EffectRange6、Omen4 gl_fan090_1bf，90度取自path。MEASURED-static；+hitbox2的有效8半徑為INFERRED。 |
| 1000 揚沙 | Cast0、Recast200=20秒、單體CastType1。存在與scalar MEASURED-static；第二場使用與AI排程INFERRED。 |
| 722 精準刺、834 跳衝刺 | 名稱與ID吻合；Cast0，Recast分別6／20秒。技能存在不等於已確認原版首領施放順序。 |
| 船長50%撤退／四隻狗 | 本機Action不承載這些機制。Sapphire Madison與Madison2的0..50條件可核對；Kawari第一場按死亡推進、狗生成仍TODO，彼此衝突。時間軸標INFERRED，不宣稱TC實測。 |
| 7／9／76／97／100的距離 | Native Range=-1；flat保留native_range=-1，range=null/OPEN。現行引擎的正半徑是推定fallback，不把它寫成表定值。 |

## 時間軸／機關範圍

三位首領分四場：chopper、madison1、madison2、denn。每筆when、技能、目標、依據與來源均在JSON。排程重用MonsterSkills.cs:13–18、100–110的firstUse／minimum recast政策（INFERRED），例如351起16秒、每6秒；Sapphire只列一次施放，因此原版循環仍OPEN。Denn首發時間、護衛生成與四個漣漪配對未補猜值。

sastasha-objects.md／json分開列handlerType與Accessor型別；兩者不是同一欄。所有26個EObj ID回對data/original-client/duties/cfc-4.json，流程來源與行號列在表內。參考Lua只讀行為，未執行、未複製程式碼。流程／來源差異保留在既有work/e25a/research/sastasha.json conflicts/gaps；本批重用其可核對資料，沒有重掃地形。

135項未綁定清單：unbound-135.md／json。128項有同名候選但缺內容／配置關聯，不直接採用；其他缺唯一來源。這不是缺135筆Action表列，也沒有把未綁定怪補成臆測技能。

## 重跑與未決

依序執行collect.py、build-data.py，再跑tools/claude/validate_mob_data.py對mob-skills與四個timeline；check-engine.py須改用新的out標籤，避免覆蓋舊建置。建置記錄與reader-source留本機不提交。
需要Claude／擁有者決定：採用哪些INFERRED排程、傷害與狗生成位置；新增時間軸consumer；實機確認範圍、預兆、撤退與導演連續流程。本批沒有以資料驗證宣稱副本完整可玩。
