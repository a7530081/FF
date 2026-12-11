# 十條抽查
結論：以下只核對物理schema、framing及固定build，不代表R10驗收紀錄已重現，更不證明原版登入／進區。

| 聲明 | R10依據 | 專案／本地依據 | R10值／本地值 | 結果 |
| --- | --- | --- | --- | --- |
| EObj實體欄數 | legacy/r6/catalog/schema/EObj.json:5 | 素材提取/named_tables/exd/eobj.exh，EXHF+8 u16BE | 20 ／ 20 | MEASURED-static |
| EObj.PopType實體位移/型別 | legacy/r6/catalog/schema/EObj.json:46 | eobj.exh欄描述8 | [6, 3] ／ [6, 3] | MEASURED-static |
| EventAction實體欄數 | legacy/r6/catalog/schema/EventAction.json:5 | 素材提取/named_tables/exd/eventaction.exh，EXHF+8 u16BE | 6 ／ 6 | MEASURED-static |
| EventAction.CastTime實體位移/型別 | legacy/r6/catalog/schema/EventAction.json:79 | eventaction.exh欄描述2 | [12, 3] ／ [12, 3] | MEASURED-static |
| ParamGrow實體欄數 | legacy/r6/catalog/schema/ParamGrow.json:5 | 素材提取/named_tables/exd/paramgrow.exh，EXHF+8 u16BE | 15 ／ 15 | MEASURED-static |
| ParamGrow.HpModifier實體位移/型別 | legacy/r6/catalog/schema/ParamGrow.json:82 | paramgrow.exh欄描述8 | [26, 5] ／ [26, 5] | MEASURED-static |
| frame bytes | modules/tw_protocol/README.zh-TW.md:15,27 | work/original-client-run/lobby_b.py:159 | 40 ／ 40 | MEASURED-static |
| segment bytes | modules/tw_protocol/README.zh-TW.md:15,27 | work/original-client-run/lobby_b.py:155 | 16 ／ 16 | MEASURED-static |
| IPC bytes | modules/tw_protocol/README.zh-TW.md:15,27 | work/original-client-run/lobby_b.py:162 | 16 ／ 16 | MEASURED-static |
| 固定build | modules/tw_protocol/README.zh-TW.md:5 | data/original-client/opcodes-tc-7.3.json:4 | 2026.11.05.0000.0000 ／ 2026.11.05.0000.0000 | MEASURED-static |
