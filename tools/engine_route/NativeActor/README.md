# 原作角色組裝與動畫能力驗證

## 已驗證的輸出

`state/conversion-cache/c0101/player.scn` 是可由 Godot 直接載入的壓縮 PackedScene。它包含 c0101 原作模型、原生骨骼權重、基礎及部分骨架、原作 PAP 評估出的動畫，沒有依賴佔位角色或手製動作。

載入場景後，可用場景 metadata 的 `animation_player_path` 與 `skeleton_path` 取得 AnimationPlayer 和 Skeleton3D。`native_asset_manifest` 記錄模型、部分骨架、動畫時長與尚未完成的材質能力。

已提供 idle、move_forward、move_backward、run_forward、sprint、jump_start、jump_air、jump_land 八個動畫名稱。來源為同一 c0101 的 idle.pap 與 move_a.pap。

## 建置

1. 使用 AssetBridge 讀取原生 MDL，輸出 model.gltf、skin-data.json 與原生 TEX 解碼圖。
2. 使用 `inspect_native.py` 的 SKLB/PAP section 偏移擷取 Havok payload。
3. 使用 `tools/asset_formats/export_native_clip.py` 先依 Havok animation index 擷取單一動畫和 binding，再加入 c0101 skeleton，透過 XAT 評估 FBX。不得直接向多動畫容器呼叫 toFbxAnimation：上游實作錯用 skeletonIdx 選動畫，會忽略要求的動畫 index。
4. 讀取 faceskeletontemplate.est 與 hairskeletontemplate.est，解析模型 set 對應的部分骨架 ID。本次 c0101 face1/hair1 都對應 skeleton3，不能把模型 ID 當骨架 ID。
5. 將來源 config 交給 `build_actor.gd`。工具使用 `NativeActorBuilder.gd`，保留 MDL 原生骨骼 palette 及八組權重，按名稱綁定骨架，補上原生部分骨架，寫出 PackedScene。

目前實際來源設定存於 `state/conversion-cache/c0101/source-config.json`。攜帶式引擎為工作區 `work/engine_route/godot/Godot_v4.7.2-stable_win64_console.exe`。在專案根目錄上兩層的工作區執行引擎，指定 `--headless --path outputs/FFXIVReimagined/tools/engine_route/NativeActor --script build_actor.gd -- <config.json> <player.scn> <evidence.json>`。

這份設定只宣告已驗證的 c0101、face1、hair1、e0001 配備。不能據此宣稱其他種族、性別或外觀組合通過。

## 確認過的相容性修復

- 原生 MDL 高階 wrapper 預設會嘗試讀取未初始化的 race-migration tree。AssetBridge 使用同一成熟解析器的原始資料合併 API，保留原生材質引用，避免為唯讀匯出初始化會依賴遊戲快取的遷移狀態。
- 身體皮膚材質可被裝備模型引用，材質路徑必須按原生 `mt_c####b####` 編碼解析。臉部材質也可能沒有 v0001 子目錄。
- XAT 產生的 FBX key 時間正確，但 take 的長度被匯入為 0.001 秒。組裝器以各段實際最後 key 時間修復長度，沒有任意改變 key 時間。
- hair.shpk／charactertattoo.shpk 的覆蓋 alpha 位於原生 normal 貼圖 alpha。橋接器依此衍生 preview albedo，brown 預覽顏色是明確設定值，沒有假稱為帳號角色外觀資料。characterocclusion.shpk 暫按框架作透明處理。

## 實際測試

`capture_actor.gd` 重新載入已存 PackedScene，由引擎連續推進七種原作動畫，輸出每段取樣影格與 JSON。使用 `--fixed-fps 30 --write-movie <locomotion.avi>` 可取得連續影片。

證據位於 `tools/engine_route/evidence/actor-c0101/`，包含 source-provenance.json、scene-playback.json、14 張 PNG 及 281-frame／30 FPS 的連續 AVI。骨架有 187 bones，原生帶權重骨名全部解析到骨架。實測 GPU 是 RTX 4090，這不能證明 RTX 3060 目標效能。

## 尚未通過的項目

原生材質／色表完整重建、角色自訂顏色與可選子網格、武器／裝備附掛、施法特效與判定時序、動作取消、連續移動與腳底貼地、動畫混合的遊戲手感與高品質驗收仍待處理。這是資產能力的實際部分驗證，不代表第一階段或完整遊戲通過。

## 施法與上游缺陷修正

2026-12-04 實際畫面檢查發現 XAT `Commands::ToFbxAnimation` 使用 `m_animations[skeletonIdx]`，忽略 animationIdx。已將所有八段 locomotion 及三段施法重新以單動畫容器匯出、重建場景並重錄；修正前影片不作為動作身分證據。目前同一路徑的 player.scn 包含 11 段正確選取的原作動畫。

施法來源為 c0101 PAP catalog asset1077306，`cbbm_mgc_thm_1`／index139、`cbbm_mgc_thm_2lp`／140、`cbbm_mgc_thm_3`／141，對應 `cast_start`、`cast_loop`、`cast_release`。精確名稱與稽核的 Fire 開始及結束 TMB 相符。cast_start、cast_release 非循環；cast_loop 循環。原生武器及 VFX 尚未綁入。

`evidence/actor-c0101/caster/` 保存 181-frame／30 FPS 影片與九張取樣圖。`evidence/actor-c0101/exports/` 保存各段 single-container 指令、1/1/1 驗證及雜湊。

## 原作一級服裝與咒杖

可載入 `state/conversion-cache/c0101/player-starter.scn`；設定為 source-config-starter.json。保留所有11段動作，以原生 e0004 上衣、褲裝、靴子及 e0005 手套取代底衣，原生咒杖附掛 n_buki_r。外觀項目也保存在 native_asset_manifest.appearance_items。

本機 ClassJob7 的 sourceColumn31／offset48 指向真正起始武器 Item2055風化咒杖。其 ModelMain=0x9000f0385，解碼為 weapon0901/body0015/materialvariant9。AssetBridge 支援明確的 `--material-variant 9`，不再把所有武器材質強制選為v0001。

服裝使用本機 Item2958草布厚袍、3274草布垮褲、3515草布半指手套及3740鞣革軟腿靴，均為LevelEquip1、ClassJobCategory1（全職業）。這是有來源的相容外觀選擇，不宣稱它們全部是原版任務起始物品，不授予裝備數值／解鎖。CharaMakeClassEquip7類別的預覽其實是45–50級黑魔AF，沒有混入一級外觀。

evidence/actor-c0101/starter/ 保存來源欄位、原生檔案雜湊、13張取樣圖及261-frame影片。原作色表／shader仍未完整重建，目前白色布料不代表原作正確染色；武器握持及裝備裁切仍須遊戲操作檢查。
