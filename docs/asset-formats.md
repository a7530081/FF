# 原生資產格式查核

本文件記錄已觀察到的格式、可重現的解析能力、代表性相依鏈與尚未通過的還原關卡。資料來自本機台服安裝與已提取的 ZIP。檔案總數與副檔名只作為索引資訊，播放與渲染品質另行驗證。

## 工具與證據

台服建置 `2026.11.05.0000.0000` 的提取目錄含 58 個 ZIP、1,647,381 個 ZIP 成員，以及 15,818 份獨立素材。盤點分列壓縮容器與其中的檔案，原始成員大小合計 164,792,314,923 位元組。具名檔沿用匯出對照，其餘候選路徑要在 SqPack 的完整路徑索引、目錄及檔名索引，與匯出的 DAT 編號及位移同時相符。使用 `tools/build_asset_inventory.py` 重新生成，或加 `--verify-only` 逐列對帳並抽驗五個原始容器。[檔案清單](../state/asset-audit/asset_inventory.jsonl) · [參照表、列號與欄位](../state/asset-audit/asset_path_matches.csv) · [覆蓋數量與待查路徑](../state/asset-audit/asset_inventory_summary.json)

- `tools/asset_formats/scan_bins.py` 對 ZIP 中的 BIN 讀取有上限的前綴，輸出以 repo、pack、member 為鍵的 JSONL。輸出包含 CRC、原始大小、格式判定依據、信心層級及觀察到的路徑字串。
- `tools/asset_formats/inspect_native.py` 檢查完整 MTRL、PAP、SKLB 與 PCB 容器的欄位和區段邊界，輸出 SHA-256 與結構資訊。
- 初次抽樣涵蓋 58 個封包，每包至多均勻抽取 2,000 個 BIN，共 62,914 筆。耗時 41.88 秒，讀取錯誤為零。樣本分布依 ZIP 實體順序均勻選取，仍然可能漏掉低頻格式。
- 全量掃描已完成，共檢查全部 971,323 個 BIN，重用 16,699 筆已辨識樣本，其餘重新掃描。322.09 秒完成，讀取錯誤為零，JSONL 的 repo／pack／member 鍵沒有重複。
- 初次抽樣的程式版本未在執行前留下雜湊，相關紀錄保留為未版本化證據。全量執行中的程式快照與捕捉時間另有明確紀錄。後續執行已加入起始程式 SHA-256，並逐筆寫入新產生紀錄。續跑時會核對 ZIP 中央目錄的 CRC 與大小再跳過既有項目。

全量結果如下。完整資料留在本地工作資料中，摘要為 `tools/asset_formats/audit-results.json`。

| 判定 | 數量 |
|---|---:|
| mtrl | 104,468 |
| avfx | 52,431 |
| lvb | 635 |
| pap | 84,172 |
| tmb | 22,157 |
| sklb | 11,804 |
| shcd | 241 |
| shpk | 58 |
| unknown | 95,061 |
| pcb_candidate | 91,491 |
| tex | 203,055 |
| amb | 2,210 |
| lcb | 635 |
| svb | 635 |
| uwb | 635 |
| ggd | 291,315 |
| gzd | 160 |
| cutb | 3,777 |
| envb | 1,918 |
| obsb | 792 |
| skp | 940 |
| eid | 1,574 |
| uld | 1,159 |

其中 307,523 筆通過結構規則，477,248 筆具有已知檔頭。95,061 筆保持 unknown，91,491 筆列為 PCB 碰撞候選，仍須逐檔完整結構驗證。另跨 ffxiv 與 ex1–ex5 各取三個 PCB 候選，共 18 個已完成整棵樹、節點總量、頂點與面索引驗證。此抽樣不會把其餘候選自動升級為完成。

## BIN 的實際內容

BIN 是提取時未分配原始副檔名的輸出容器名稱。實際觀察已確認以下內容存在。

| 格式 | 判定方式 | 已完成能力 | 下一個驗證關卡 |
|---|---|---|---|
| PAP | `pap ` 檔頭、動畫筆數與區段邊界 | 讀取動畫名稱、Havok 索引、模型類型、Havok 與 TMLB 區段 | 解碼動畫曲線、骨骼綁定並連續播放 |
| SKLB | `blks` 位元組與版本化 Havok 偏移 | 驗證 Havok 容器與骨架型別標記 | 讀取完整父骨階層及參考姿勢 |
| MTRL | 版本、精確檔案長度、字串與貼圖表邊界 | 讀取貼圖路徑、著色器名稱、色表區及參數數量 | 還原材質與色表在畫面上的外觀 |
| AVFX | `AVFX` 或反序魔術值 | 確認資源存在與前綴相依字串 | 解析節點、掛點、時間序列及粒子渲染 |
| TMB | `TMLB` | 辨識時間軸資源 | 解析動作、特效與音效的時序關係 |
| TEX／ATEX | 80-byte 表頭、格式、尺寸與首個 surface 邊界 | 辨識被匯出成 BIN 的原生貼圖 | 各種壓縮、色彩與透明度的視覺核對 |
| GGD | ` dgg` | 辨識草地網格資料 | 地圖植被位置重建 |
| ULD | `uldh` | 辨識介面配置資料 | 依實際需求讀取節點與圖片關聯 |
| PCB 候選 | 網格前綴、版本及節點數量 | 列為 candidate，保留未完成標記 | 完整碰撞樹、頂點及面索引驗證 |

格式規則依照成熟開源解析器的資料結構與本機檔頭核對。檔頭相符只能證明格式存在。完整解析、畫面還原與遊玩功能是後續獨立關卡。[Physis 格式模組](https://github.com/redstrate/Physis/blob/main/src/lib.rs)

## 已確認的怪物相依鏈

已找到怪物 `m0001` 的一組相依鏈。樣本檔僅按需解出至工作快取，原 ZIP 與安裝檔保持唯讀。

| 用途 | 原始遊戲路徑 | 驗證結果 |
|---|---|---|
| 模型 | `chara/monster/m0001/obj/body/b0001/model/m0001b0001.mdl` | 原生 MDL，266,124 bytes |
| 骨架 | `chara/monster/m0001/skeleton/base/b0001/skl_m0001b0001.sklb` | 4,800 bytes，Havok 區段 4,640 bytes |
| 材質 | `chara/monster/m0001/obj/body/b0001/material/v0001/mt_m0001b0001_a.mtrl` | 2,528 bytes，四個貼圖槽，2,048-byte 色表區 |
| 漫反射貼圖 | `chara/monster/m0001/obj/body/b0001/texture/v01_m0001b0001_d.tex` | 512 × 512，BC1 |
| 法線貼圖 | `chara/monster/m0001/obj/body/b0001/texture/v01_m0001b0001_n.tex` | 512 × 512，BC1 |
| 高光貼圖 | `chara/monster/m0001/obj/body/b0001/texture/v01_m0001b0001_s.tex` | 512 × 512，BC1 |
| ID 貼圖 | `chara/monster/m0001/obj/body/b0001/texture/v01_m0001b0001_id.tex` | 512 × 512，BC5 |
| 著色器 | `shader/sm5/shpk/characterlegacy.shpk` | 38,493,594 bytes，ShPk/DX11 表頭 |

材質內四個偏移實際解析到上述貼圖路徑。模型字串表也包含 `/mt_m0001b0001_a.mtrl`，骨架內含 `hkaSkeleton`、`parentIndices` 與 `referencePose` 型別資訊。這條相依鏈仍需以骨架與材質渲染核對證明視覺品質。[Physis 材質結構](https://github.com/redstrate/Physis/blob/main/src/mtrl.rs)、[Lumina 材質解析](https://github.com/NotAdam/Lumina/blob/master/src/Lumina/Data/Files/MtrlFile.cs)

## 已確認的人型動作樣本

- `chara/human/c0101/obj/body/b0001/model/c0101b0001_top.mdl`，77,500 bytes。
- `chara/human/c0101/skeleton/base/b0001/skl_c0101b0001.sklb`，8,625 bytes。
- `chara/human/c0101/animation/a0001/bt_common/resident/idle.pap`，33,541 bytes。
- `chara/human/c0101/animation/a0001/bt_common/resident/move_a.pap`，71,620 bytes。
- `chara/human/c0101/animation/a0001/bt_common/resident/move_b.pap`，50,758 bytes。

Idle PAP 已讀出 `cbna_add_dmg_f` 與 `cbnm_id0` 兩個動畫項目。Havok 區段長度為 33,078 bytes，並找到兩段 TMLB。PAP 中的動作名稱與容器讀取通過後，仍須透過成熟的 Havok 解碼方案取得曲線，才能判定實際動作可播放。[Physis PAP 結構](https://github.com/redstrate/Physis/blob/main/src/pap.rs)

SKLB 的舊提取辨識規則只匹配 ASCII `SKLB`／`sklb`，本機檔案實際為 `blks`，因此骨架先前留在 BIN 類別。新掃描器已納入正確規則與版本化偏移。[Physis 骨架解析](https://github.com/redstrate/Physis/blob/main/src/skeleton.rs)

## 持續驗收要求

1. 所有格式判定保存原始 ZIP、member、CRC、大小與依據。
2. candidate 與 unknown 持續列入缺失清單，直到完整結構驗證完成。
3. 相依字串必須經資產索引確認存在，再升級為已解析相依。
4. 模型、材質、骨架與動畫各自通過後，還要共同在引擎中驗證。
5. 截圖、連續動作錄影和原作對照是視覺還原的必要證據。
6. 資產可載入與戰鬥可玩分別驗收，程式編譯與檔案存在不構成階段完成。

## 2026-12-04 原作角色骨架與動畫追加驗證

同一 c0101 的 MDL 權重、SKLB 骨架與 PAP 動畫已在 Godot 實際綁定及播放。臉部與頭髮的部分骨架 ID 由原生 EST 表解析，face1/hair1 都對應 skeleton3。106 個基礎骨骼再補 78 個臉部與 3 個頭髮骨骼，共 187 個骨骼，所有被模型權重使用的骨名均解析成功。

可載入輸出為 state/conversion-cache/c0101/player.scn。已在引擎重新載入此 PackedScene，連續播放 idle、前後步行、跑步、衝刺及跳躍三段動畫。證據為 tools/engine_route/evidence/actor-c0101/scene-playback.json 和 locomotion.avi。這次使用的是原生 PAP 曲線經 XAT 評估後的 FBX，沒有用模型旋轉代替動畫。

材質目前使用原生 diffuse／base 貼圖及可驗證的 normal-alpha coverage，皮膚、髮色、色表及可選外觀子網格的完整 shader 行為仍未通過。實際畫面不能作為正式畫質驗收通過的依據。完整轉換與驗證方法記於 tools/engine_route/NativeActor/README.md。

後續視覺複核發現 XAT 多動畫匯出錯用 skeletonIdx，造成要求不同 animation index 時仍選動畫0。已修正為先隔離單一動畫及 binding，再加入相容骨架；全部 locomotion 場景及影片已重建，原先動作身分結論由本次修正取代。穩定工具為 tools/asset_formats/export_native_clip.py，每段保留來源雜湊及 1/1/1 容器驗證。

追加 c0101 PAP asset1077306 的原作咒術開始、持續及發射三段（THM 原生名稱對應 Havok indices139、140、141），與技能稽核 Fire TMB 的動畫名稱相符，已在相同角色場景實際播放並錄影。武器附掛、原作 VFX 與技能時序仍待完成。

## 2026-12-04 托托・拉克千獄原生地形

ContentFinderCondition1→Territory1039 的來源鏈由主代理稽核，原生場景為 `bg/ffxiv/fst_f1/rad/f1r1/level/bg.lgb`。LGB 裝飾模型不包含完整地板；另外確認 `bg/ffxiv/fst_f1/rad/f1r1/bgplate/terrain.tera` 的142個32單位地形板。資料偏移、座標計算沿用成熟 Lumina TeraFile.GetPlatePosition，142個編號MDL均已以原生索引確認存在，沒有重掃資產庫。

地形MDL的宣告屬性間有padding，原 xivModdingFramework reader 假設連續讀取而失敗。保留成熟欄位解碼器，修正為依各頂點stride及宣告DataOffset定位；reviewable修改在 tools/engine_route/AssetBridge/vertex-stride.patch。重新建置後10個首領附近地形板與15個結構模型轉換成功，地板、原作地形及首領蛛網已在引擎實際顯示。

state/conversion-cache/totorak/terrain-native.json 保存完整地形instance；models/model-lookup.json 保存已轉換模型查表。實際圖與報告在 tools/engine_route/evidence/totorak/。從地形水平三角形抽樣得到工程落點約(224,-39.29175,-144)。仍須碰撞、角色行走、原作光照與shader比對，不能據此宣稱副本還原完成。

## 一級咒術外觀及敵人身分查核

追加原生一級相容服裝與真正起始咒杖組裝：state/conversion-cache/c0101/player-starter.scn。Item2055由ClassJob7原生sourceColumn31指向，ModelMain0x9000f0385對應w0901b0015/materialvariant9；服裝Item2958、3274、3515、3740的LevelEquip均為1，ClassJobCategory1。服裝是明確的外觀選擇，不宣稱為全部原版起始庫存，也不授予數值或高階解鎖。來源及實際影片在evidence/actor-c0101/starter/。

本機BNpcName確認440為霸星蛛蠍的毒尾、441守衛鞭、442豹尾花、444霸星蛛蠍。名稱表不直接連到BNpcBase；目前planmap.lgb只有EventNPC及PopRange，沒有BattleNPC。不能將NameId當作BaseId，或用m0001替代所有敵人。Name→Base→ModelChara尚未驗證，保持未解析。

後續透過固定Sapphire來源commit620aed104d06943b229c1dd2d18e60fd5088d76d的f1r1生成資料補上部分名稱→Base對照，再獨立查本機BNpcBase／ModelChara／IMC。確認442→270→ModelChara34→m0005b0001 variant1、441→271（另有1355）→35→同模型variant2、444→259→23→m0001b0003 variant2、443→260→22→同模型variant1。原生IMC再次確認這四組variant各自對應material1／2；模型尺度為1、0.5、2.5、1.5。來源與四個實際渲染模型在evidence/enemies/，查表在state/conversion-cache/enemies/model-lookup.json。Sapphire的生成紀錄不證明現台服完整生成／AI時序，且目前模型為靜態匯入；尾部440與花苞437仍未取得完整路徑，不使用替代蠍模型。

## 原作技能圖示及黑魔量譜

目前58個能力皆有明確圖示來源：Action或Trait原生Icon欄位，匯出47張不同原生圖示；九個新設計被動明確標為借用原作圖示，不宣稱為原版技能。state/conversion-cache/ui/icons/ability-icons.json提供能力ID→PNG絕對路徑、sourceIconId、來源表／row及bindingKind。使用存在的_hr1原生圖示，不縮放、不重新著色，僅將解碼BGRA通道排列為PNG RGBA並保留sRGB宣告。47張PNG的CRC、8bit RGBA、sRGB及58條路徑完整性通過，證據evidence/ui/icon-validation.json。

黑魔原生ui/uld/jobhudblm0.uld及jobhudblm1.uld均存在。使用成熟Lumina UldFile取得atlas、原生UV矩形、widget／component；七張依賴atlas實際解碼，主要JobHudBLM0.png為392×364，JobHudBLM1.png為144×192。layout JSON及PNG保存在state/conversion-cache/ui/gauges/，採原生標準解析度且uvScale=1，避免高解析圖與原生UV錯配。視覺確認可見火冰球、冰心／通曉與星極魂圖素；量譜完整狀態機與原版行為仍須獨立對照。
