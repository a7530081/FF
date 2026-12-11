結論：任務20 A2完成。12份canonical補丁已掃，3份觸index CRLF；四個全新local sparse clone、兩種autocrlf、10次套用均驗證並恢復正確EOL。

已完成：counter-policy、takeover02、takeover04草稿（含01→02→03前置）實走；false設定重現plain fail/ignore pass/mixed EOL，true設定plain pass且Git保持CRLF。logical內容/BOM/冪等與ls-files--eol通過。
產出：report.md、eol-inventory.json、verification.json、scan-patches.py、apply-eol.py、三個clone-only PowerShell wrapper、powershell-syntax.json。
未決：A1 BOM修補由同伴交付，不在本任務重寫；任務20 E等Claude的01–03提交再核新base。04仍草稿，不宣稱玩法完成。
未修改主目錄/索引/根設定；未建置/程式suite/服務/遊戲/視窗；clone、canonical與詳細結果留本機ignored。
