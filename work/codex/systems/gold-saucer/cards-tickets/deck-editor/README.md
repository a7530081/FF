# 九宮幻卡玩家卡組編輯

Addon 9437–9444 給出編輯、確認及對局拒絕原因。五格中最多一張五星，四星與五星合計最多兩張，三星以下可自由搭配。已收錄的卡也不能在一副牌內重複。無法對局的編輯稿由玩家確認後保存，真正開局時再依當前收藏和星等核對。NPC 固定牌、隨機手牌和借牌選拔各有自己的規則，本層用於普通玩家自組牌。

本機 TripleTriadCardResident 欄 5、位移 22，連到 TripleTriadCardRarity 欄 0；449 張具名且四邊合法的卡均可取得星等。R10 schema 僅供定位，測具實際讀取台服 EXH 和 EXD。原生指南 CmnGscTripleTriadGuide_00238 第 38 列也指向卡組編輯畫面。

依序套用金碟 rules.patch、cards-tickets.patch、本包 editor.patch。PlayerDeck 預設關閉。由宿主供應收藏與核可的 NPC 牌組；存檔、收藏解鎖與對局選單待實機。執行 `py -3 -B -X utf8 check.py` 可重播三副合法牌的雙方先手對局，並核對六種無效牌組、取消保存、確認保存及開局拒絕。
