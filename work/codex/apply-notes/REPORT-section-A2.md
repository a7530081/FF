任務20 A2：既有修補的CRLF套用（work/codex/apply-notes/）

12份canonical LF修補中3份碰index CRLF；四個乾淨local sparse clone、10次套用及EOL還原驗證通過。false autocrlf重現需ignore/mixed，true則plain通過並保持CRLF。
補counter、takeover02、04草稿的可重現clone-only腳本；依01→02→03→04前置，不改主目錄或索引。logical內容/BOM與git ls-files--eol核對。
未建置／遊戲／服務／視窗；04仍草稿；等Claude提交01–03後再做新基準E。根.gitattributes只提建議，未修改。
