# open-chocobo lane STATUS (2026-12-12)

Patch: `open-chocobo-0001-data-and-tools.patch` (7 NEW files, `git apply --check` from repo root = OK). Unpacked copy in `payload/`.
Nothing in the main tree was touched. Nothing was played or started; no server/port/game. Engineering checks only.

## What the patch adds (all inert: `enabled:false`, no import, no switch, no shared list edited)
- `data/original-client/e27-open-chocobo/unlock-quests.json` (5 quests, TC Quest sheet re-read + repo join)
- `.../porters.json` (chocobo porter stands/routes/fares; 9 stands with an NPC placement, 91 sheet stands with routes)
- `.../buddy-sheets.json` (raw TC Buddy, BuddyAction, BuddyRank, BuddySkill, BuddyItem, BuddyEquip; 2/8/21/11/21/112 rows)
- `.../register.json` (what the integrator may merge; lists blockers per quest)
- `tools/e27_open_chocobo/build.py` (regenerates the three data files; reads the TC install and repo read-only), `check.py` (29 checks), `gate.py` (inert offer-gate evaluator)
- Run: `E27_REPO=<repo> python -I -B -X utf8 tools/e27_open_chocobo/check.py` -> ALL PASS (incl. byte-identical regeneration, which needs the TC install and LF checkout; with core.autocrlf the byte compare may fail, data is otherwise unaffected).

## Inventory: what the original requires (MEASURED = TC sheet, file:line not applicable, sheet row given)
There is no TC quest named 我的小陸行鳥 (docs/original-client-quests.md says the same). The chain in the TC Quest sheet:

| quest | name | Lv | gate (Quest sheet) | issuer -> target | reward / unlock |
|---|---|---|---|---|---|
| 66236 | 我的專屬陸行鳥（雙蛇黨） | 20 | GrandCompany 2 雙蛇黨; QuestLock 66237,66238; GrandCompanyRank 0 (none); no previous | 沃爾賽勒 (132) -> 辛格爾 (132, 陸行鳥廄) | item 6001 陸行鳥笛, QuestRewardOther 17, script HOW_TO_CHOCOBO=85, cutscene NCUT0 237 |
| 66237 | ...（黑渦團） | 20 | GC 1 | 爾・阿夏 (128) -> 弗雷蓋姆 (129) | same, NCUT0 239 |
| 66238 | ...（不滅隊） | 20 | GC 3 | 斯威夫特 (130) -> 米米古恩 (130) | same, NCUT0 238 |
| 66698 | 可靠的搭檔 | 30 | previous ANY of 66236/7/8; MountRequired | 多塞特 (153 黑衣森林南部林區) -> 呂凱洛 (148 彎枝牧場) | scripts HOWTO_BUDDY_SUMMON=96, HOWTO_BUDDY_BAG_UNLOCK=252; 搭檔 (companion) unlock |
| 67096 | 培育陸行鳥的秘訣 | 30 | previous 66698 | 呂凱洛 (148) | item 8165 克拉卡蘿蔔 x5; UNLOCK_FARMING_CHOCOBO=219, HOWTO_FARMING_CHOCOBO=184 |

Steps of 66236-38 (Quest text rows): accept -> exchange 軍票 for the voucher at the GC supply officer (RITEM0 = 6018 雙蛇黨陸行鳥券 / 6017 黑渦團陸行鳥券 / 6019 不滅隊陸行鳥券; seal items 21/20/22) -> hand it to the stable NPC -> the NPC brings the chocobo (ENpcBase 1006001/1006002/1006003 `陸行鳥`, Level rows 4165417/4165581/4165549) -> 「給陸行鳥取名字」 -> report. 66698: talk 呂凱洛 -> pick 新鮮的基沙爾野菜 (RITEM0 4868) -> hand over -> kill 3x 護巢席茲 (BNpcName 221, MEASURED via QuestListenerParams[3].ConditionValue) together with the companion at 酸模避風港 -> report.
Sheets involved: Quest, Buddy(2 rows), BuddyAction (離開, 跟隨, 自由戰術, 防護戰術, ... verbatim), BuddyRank (21 exp thresholds), BuddySkill, BuddyItem, BuddyEquip (112 barding names), ChocoboTaxiStand (93), ChocoboTaxi (326), Mount 1 專屬陸行鳥, GrandCompany (0 平民 / 1 黑渦團 / 2 雙蛇黨 / 3 不滅隊).
Rental: "租用陸行鳥" has no string in any local data (grep data/docs); the nearest TC feature is the chocobo porter (陸行鳥廄 NPCs, fares 5-60 Gil). INFERRED that this is what was meant; real rental NPCs, if any, are OPEN.

## What our server already has
- Mount 1 is fully served once the item is used: unlock-items.json 6001 -> ACS 903, `travel unlock-mount 1`, mount actions, speed (docs/original-client-play.md 2429, 1435, 1865-1888). Only the quest route to the item (66236-38) is missing; today the test aid (`travel unlock-mount 1`) is the only way.
- All three GC chocobo quests are listed in definitions-e25d but blocked (playable-blocked-e25d.json: "grand company requirement", "steps [2] are mapped by order alone"); capability `hand-over` is front-served (ClientQuests.cs:105) but the trade item is not wired.
- Chocobo porters: no handler. event_flow.py:77-78 lists `ChocoboTaxiStand` as an unserved handler kind. Route data exists (data/territories/transports/*.json, gap C02). TownPresence.cs:64 only names the station.
- No GC membership/rank state (ClientInventory.cs:59 `GrandCompany 0 = none (no GC system yet)`); no GCShop (gap P04, P05); no Buddy/companion state or packets (docs/claude/research/07 only has the Kawari recipe: class 253 summon state, BattleNpc subkind 3 owned by the player, class 264 with companion id and 4; base id and control parameters OPEN).

## Exact gap list (capability / packet missing) -> why nothing playable was patched
1. 66236-38: (a) GC membership + rank state (derivable: last completed 66219/66220/66221, see gate.py; INFERRED pairing); (b) GCShop stock/price/rank for items 6017-6019 and seals: `GCShopItem` sheet is NOT in named_tables (only GCShop 4 rows and GCShopItemCategory), so price and rank are OPEN; (c) hand-over of RITEM item with `eventItemId` null in scenes/66236.json (the hand-over wiring has no event item); (d) naming dialog for the chocobo (scene 4, actor 陸行鳥 1006001-3): client UI result packet not measured; (e) scenes 3/4/5 are `order-dp` only and scene 2 is an unused cutscene (NCUT0 237/239/238): measure in client. Any one of these keeps the quests closed.
2. 66698/companion: quest is absent from the 521-quest set (needs a definitions entry from the Quest row; the lane has the sheet data), `eobj-interact` not front-served, kill step needs placements for BNpcName 221 (OPEN), summon/dismiss/follow/stance packets (BuddyAction commands 901-906 seen in sheet only), companion base id, BuddyRank exp and BuddyItem feeding rules, barding via BuddyEquip: all unmeasured.
3. 67096: `eobj-interact` (野菜渣 EObj 2004432-2004436, event items 2001360/2001359 from scenes/67096.json) not served; scene map `order-dp`.
4. Porters: needs a ChocoboTaxiStand handler (scene/menu + warp with Gil fare). Fare/time/targets are ready in porters.json. Unlock/attunement condition: OPEN (neither sheet has a column). Arrival position per stand and the in-client menu/packet shape: OPEN, need a live session. Only 9 of 91 routed stands have an NPC placement in the built territories (others unbuilt).
5. Not chocobo-related but listed by the unlock sets: 66572/70057 (魔導裝甲 mount) need quest-battle director 0x8006; untouched.

## Questions only a live session can answer
- Does the client accept the porter menu/scene result with our existing warp op, and what is the stand arrival point? (Handler kind ChocoboTaxiStand is not traced.)
- What packet does the naming dialog return, and is a name stored server-side?
- Which actor/packet shows the summoned companion (subkind 3, class 253/264) and what base id does the client need?
- Is a GC rank checked at 66236 offer time by Lua (Quest.GrandCompanyRank reads none)?

## Evidence labels
MEASURED: Quest/Buddy*/ChocoboTaxi*/GrandCompany/Item/BNpcName/ENpcResident/Level/PlaceName sheet rows (D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd, read-only, existing readers tools/story/_msq_schema.py and tools/job_audit/local_excel.py). DERIVED: repo joins (definitions-e25d, scenes/*.json, transports/*.json). INFERRED: enlistment quest <-> GC pairing, Buddy column meanings, porter = "租用". OPEN: everything in the gap list.
Not run: any client/server run, dotnet build (no C# was added), the e14 suites.
