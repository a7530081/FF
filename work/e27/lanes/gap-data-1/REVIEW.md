# Review gap-data-1 (read-only, 2026-12-12, written during the FINAL pass)

Verdict: integrate. The lane had no REVIEW.md, and WAVE3-SUMMARY took its verdict from the task summary. This review replaces that.

- **Applies cleanly.** `git apply --check` passes from the repo root at HEAD 5e744f74, and again at the later HEADs recorded in FINAL/READY.md. The patch creates 11 new files, all under `data/original-client/quests/e27-gap-data-1/`. No existing file is touched.
- **Inert.** `register.json` has `register: []`. No loader reads this folder: `ClientQuests` reads only `playable.json`. Every record has `registrable: false`, and each still needs at least one capability outside `FrontServedCapabilities` = {guild-join, scene-zone-move, hand-over, cutscene} (`src/Reimagined.Runs/ClientQuests.cs:105`).
- **Names verbatim.** I re-read the TC sheets myself through `tools/job_audit/local_excel.py` and did not reuse the lane checker:
  - All 9 quest names match the `Quest` sheet Column0.
  - Every `name` next to a `bnpcNameId` / `enpcBaseId` / `eobjId` / `itemId` / `eventItemId` in the 9 records matches its sheet. That is 0 mismatches over the four gap-data lanes together (483 references).
  - Spot list: BNpcName 3153 斷罪黨的甲板員, 3154 斷罪黨的船醫, 1177 蜥蜴人破壞者, 1107 賊眉鼠眼的無賴, 1809 第五大隊劍鬥士, 1810 第五大隊繩鬥士.
  - Spot list: ENpcResident 1003996 穿袍子的少女, 1004887 飛空艇乘務員, 1002237 吉姆托塔, 1008277 咕波洛・叩普, 1006578 同盟軍聯絡軍官, 1006690 敏菲利亞. ENpcResident 1034221 has an empty name, as the lane states for 66572.
  - EObj rows with an empty EObjName keep `name: null`. "指定地點" is inherited from definitions-e25d (321 occurrences there) and was not invented here.
- **Nothing invented.** Each resolution carries evidence labels. Kill names are INFERRED from Level rows plus AkuTrack/Sapphire reference, and scene mappings are INFERRED. 66572 is marked `superseded` (row 70057), and every quest stays closed.
- **Tests assert something.**
  - The staged checker reports `checked 16 items in 9 records + 8 observations OK`.
  - I ran my own mutations on a scratch copy: kill name 船醫→甲板員, bnpcNameId 1809→1810, and superseding id 70057→70058. Each one fails with exit 1.
- **Loader hazard check.** Every kill row has either a counter or `eventEnemy.levelRow` (`ClientQuests.cs:197` throws otherwise).
- **Nit (fixed in FINAL).** The checker hard-coded the repo root and the install path. It now accepts `--root` and `--exd`, with the old values as defaults.
- **Honesty.** STATUS says nothing was run in the client. The six scene-order gates and the live checks are kept.
