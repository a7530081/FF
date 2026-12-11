# 原作資產相容性驗證工具

此工具讀取本機 SqPack 的指定 MDL，使用 xivModdingFramework 解析 Dawntrail v6 幾何，讀取對應 MTRL 的字串與 TEX 路徑，再用 Lumina 解碼貼圖，輸出靜態 glTF。Godot 會載入實際 glTF 並產生 1280×720 截圖及執行證據。

目前已驗證 m0001 原作蠍型怪物。證據在 evidence/monster-m0001。這是第一階段的局部能力檢查，骨架綁定、動作播放、原生著色器、技能特效與場景組裝仍待驗證。

## 重跑

從本資料夾執行 `./Run-AssetProbe.ps1`。預設來源為 `D:\Download\FINAL FANTASY XIV TC\game\sqpack`，預設模型為 `chara/monster/m0001/obj/body/b0001/model/m0001b0001.mdl`。所有轉換結果寫入專案 work/engine_route。可用 `-GameSqPack`、`-Model`、`-OutputDirectory` 指定來源與輸出。

工具鏈已以攜帶式形式下載至工作區，未安裝全域引擎。Run-AssetProbe.ps1 會使用以下位置。

- work/engine_route/dotnet10，官方 .NET SDK 10.0.404。
- work/engine_route/Lumina-master，未修改的 Lumina 原始碼。
- work/engine_route/xivModdingFramework-master，未修改的 xivModdingFramework 原始碼。
- work/engine_route/nuget，NuGet 套件快取。
- work/engine_route/godot，官方 Godot 4.7.2 Windows 攜帶版。

SDK8.0.428 另存 work/engine_route/dotnet，供遊戲規則核心使用。資產工具使用 SDK10，是因現行 Lumina 原始碼依賴 .NET10 與較新的 C# 語言功能。

## 已確認的相容性問題

Lumina 的 GameData.GetFile<MdlFile> 對這份台服 MDL v6 發生 EndOfStreamException。Lumina 自己從 SqPack 讀出的原始資源與先前提取器的原生 MDL 具有相同 SHA256，因此這個樣本的錯誤屬於高階模型解析器相容性。使用支援 Dawntrail 的 xivModdingFramework.GetTTModel(byte[], path) 後，能讀出 2,973 個頂點、4,000 個三角形及 35 個骨名。

Lumina 材質包裝器也有初始化與新版本資料集相容風險。此驗證只讀取 MTRL 的固定表頭、紋理偏移及字串區，並驗證資料邊界。漫反射貼圖以原生檔名的 _d.tex 後綴識別。這個材質映射是原作漫反射的近似呈現，尚未實作 characterlegacy.shpk、色表及特殊貼圖通道。

## 第三方來源與授權

- Lumina 的下載原始碼 LICENSE 為 WTFPL v2，保存在 LUMINA-LICENSE。
- xivModdingFramework 為 GPL-3.0-or-later，保存在 XIVMODDINGFRAMEWORK-LICENSE.txt。本資產工具與遊戲規則核心分開執行。任何未來發布仍需遵守依賴與原作資產的授權。
- Godot 為 MIT。
- 第三方框架的 NuGet 還原會報告舊版 ImageSharp、SqlClient 等相依套件的已知弱點。此工具目前只用於本機受控來源資產，未提供網路上傳解析服務。對外解析不受信任資產前，必須更新或移除這些相依套件並重新驗證。

## 來源

- https://github.com/NotAdam/Lumina
- https://github.com/TexTools/xivModdingFramework
- https://github.com/godotengine/godot/releases/tag/4.7.2-stable
- https://docs.godotengine.org/en/stable/tutorials/assets_pipeline/importing_3d_scenes/available_formats.html
