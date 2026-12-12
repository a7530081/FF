# Review: lane x-sb-1 (read-only)

Reviewer date: 2026-12-12. HEAD at review: e5349750. Engineering review only: nothing was played and no game or server was started. No suites were run.

## Verdict: integrate

The two items below are optional nits. They do not block integration.

## Checks

| check | result | evidence |
|---|---|---|
| patch applies | OK | `git apply --check work/e27/lanes/x-sb-1/x-sb-1.patch` at e5349750 (STATUS records 35acaefa) |
| new files only, lane folder only | OK | 30 `diff --git` entries, 30 `--- /dev/null`; every `+++` is under `data/original-client/quests/e27-x-sb-1/` (13 drafts, 13 `scenes/`, register, inventory, check.py, test_check.py) |
| inert / default-off | OK | `register.json` `quests: []`; each draft has `e27.registered false`. A grep of src/, work/original-client-run/ and tools/ finds no `e27-x-sb-1` and no `e27-*` or quests/*/ enumeration. The two directory enumerations in src (JobData generated/, Territories baked packs) do not reach this folder. Scene maps sit in `e27-x-sb-1/scenes/`, not in `quests/scenes/` |
| absolute paths / private data | nit | No user-profile path, user name or credential. `register.json` and `inventory.json` `installedBuild` give the read-only install path `D:/Download/FINAL FANTASY XIV TC/素材提取/...` as descriptive text. It is not read by code |
| network / process code | OK | No socket, subprocess, http, urllib, Popen or loopback code in the patch. test_check.py writes only to an OS temp dir |
| names verbatim (spot-check, 40 entries) | OK | Reviewer script on the TC sheets via work/quest-data/common.rd. Quest rows match: 67982 跨越長城, 67987 梅・娜格的任務, 68004 訴說多瑪的人, 68010 魚道現身！, 68016 失去鬥志的協助者, 68490 孤立無援, 68174 信仰之證, including levels 60/61/62. ENpcResident rows match: 1020304 勞班, 1020527 莉瑟, 1020499 寶明, 1020528 寶山, 1020529 緋桐, 1021167 阿難陀族鬥士, 1020460 漢考克, 1023683 海盜眾的雜兵, 1020842 格里賽爾蒂絲, 1020848 安古里・庫艾爾, 1023650 算盤. EObjName rows match: 2008680 沉甸甸的麻袋, 2008813 拉爾戈護身符, 2008157 指定地點, 2007852 保管的武具, and 2008679/2008179 are empty, which the patch writes as "(unnamed)". PlaceName rows match: 2406/2409/2403/2927/1960. CFC 238 漂流海域賽蓮海 has territory 1142. QB 155 and 159 are present and 5005 is absent, as STATUS says. All 11 TerritoryType Name/PlaceName pairs match the STATUS table |
| nothing invented | OK | Kill display names stay `OPEN`, and check.py enforces this. 68004 HOMEI/HOZAN is labelled INFERRED and its pairing OPEN. 665 to QB 5005 is labelled INFERRED. Drafts null the fields whose sources are ARR-only |
| checker / tests assert | OK | Reviewer run on a scratch `git apply` copy: `check.py --root D:/Download/remake --lane <copy> --sheets` gives `PASS (sheets)` with rc 0, and `test_check.py --root D:/Download/remake --sheets` gives `15/15`. 13 of the 15 cases are negative mutations: name, blockers, territory blocker, registering blocked, slice, served lie, kill name, capability lie, missing quest, draft cap, draft missing, sheet ENpc name, Level-row position |
| STATUS.md honest | OK (nit) | The counts agree with the patch: 41 open, 0 resolved, 13 drafts (8 at Lv60 territory-only, 5 at Lv61-62) and 1 proposal. MEASURED, INFERRED and OPEN are labelled and the not-run items are listed. Only the HEAD hash is stale (35acaefa vs e5349750), and the patch still applies |

## Optional nits

1. In `installedBuild`, consider dropping the absolute install path or making it relative, such as `<TC install>/素材提取/named_tables/exd`.
2. In STATUS.md section 4, record that the apply check also passes at e5349750.
