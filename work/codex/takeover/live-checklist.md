結論：以下由擁有者自行操作；本批未執行任何遊戲或輸入。先處理開場區服務缺口，不能直接把測試援助當正常流程。

共通：審過並依序套patch、建置新的OriginalFront；使用既有核准的只連loopback啟動方式與測試角色。前端環境 `OF_EVENTS=1`、`OF_SCENES_NEW=1`、`OF_QUEST_CUTSCENE_FLAGS=0`。只在需比較時改成`0xC01`，其他條件保持同一組。操作前記錄patch SHA、build、環境變數及場次時間；不需要回報帳號或存檔內容。

日誌位置：work/original-client-run/logs/play-<stamp>-rules.log（quest refused、spawn sync、select territory）、play-<stamp>-front.log，以及同場lobby-b-*.log中的EVENTS、SCENE、EventPlay/EventReturn/EventFinish、quest-update；截圖由擁有者自行保存並標同一stamp。回報失敗時間前後各20行，刪去個人路徑與帳號資訊。

## 66130 歡迎來到沙漠之都

至少01+02。NPC維蒙德1003987在182，receiver莫莫蒂1003988也在182。**目前182未服務，先看territory-182.md並由Claude補上有資料依據的區域綁定；未補前停在這個卡點，不使用OF_TEST_TERRITORY強行宣稱成功。** 可服務後，由擁有者選擇合法進度角色，談維蒙德接受，確認0→1→2；交任務才看scene4的過場，scene1是對話。成功須同時有畫面、正常EventReturn、一次EventFinish、日誌完成與可繼續操作。黑屏時回報EVENTS scene4、return status、SCENE hold與逾時段；先0再0xC01，兩候選均未實測。

## 65575 歡迎來到森林之都

至少01+02。同一組共通環境。定義的發／交NPC在183，不能假設主城132等同183；先核對183服務與轉場。可服務後談貝爾特南1001148接受、到繆恩1001140交付。逐個記錄報告interaction與候選EObj過場，不把NPC對話成功算成過場已播。成功要完成狀態、畫面及EventReturn一致。失敗回報該quest的SceneRun plan、scene travel request not sent、EventReturn status與hold時序。

## 65938 土地的希望

若決定受控驗65938需要套到04；04仍是待決草案，不要嘗試其餘三項未接生成候選。只套03時能力仍未開，接不到是預期。至少10級且滿足前置，用正常可取得進度的測試角色。到134維爾克里特1003239接受；確認seq1、Level3927183成員在[-320.943,25.954,-526.726]生成。打倒海岸蛞蝓BNpcName962後確認日誌推進；到138利爾夫1003244交付。再查重登、離區、放棄、完成的清怪行為。native放棄封包未接的話停在該缺口，不把C#離線abandon測試算成UI成功。成功須正確位置／名牌、一次記功、398/820更新與完成畫面；失敗回報qq65938.1.3927183.<incarnation>的spawn/death、quest-update、spawn sync failed段。

## 65643 歡迎來到海洋之都

先到03，試過場旗標時用02的環境；04不會解除order-dp。NPC資料在181，服務入口與轉場也須先核對。依scene-order-65643.md，先0→1→2，再在同一任務狀態分別驗scene5、10、11，最後12/13。受控試播入口尚需Claude實作／審查，本批沒有給代理人送輸入。每次只試一條候選鏈、保存畫面及return；成功是NPC/任務進度與合理敘事皆一致，不能只看非零／零狀態。失敗回報handler65643、scene、status、params、SceneRun plan及一次EventFinish是否釋放。
