# REVIEW wire-gold-saucer (2026-12-12, read-only review at HEAD 6c1f9cba)

Verdict: **integrate** (nits below are optional and need not block it).

## Checks

| Check | Result |
|---|---|
| `git apply --check wire-gold-saucer.patch` (repo root) | OK; `src/Reimagined.OriginalFront/E27` still absent afterwards |
| Patch touches only NEW files | yes: 4 `new file mode` entries (GoldSaucerHost.cs, e27_gold_saucer_front.py / _replay.json / _test.py); no existing file edited |
| Lane folder | contains only HOOKS.md, STATUS.md, register.json, the patch (plus this REVIEW.md) |
| Inert / default off | nothing constructs `GoldSaucerHost` or imports `e27_gold_saucer_front` until hooks H1-H3/F1-F3 are added; `OF_SAUCER` must equal "1" (read per call in the front, per instance in the host); with the switch on the front still only logs and sends one rules message, and it never answers the client |
| Hook anchors | all six quoted anchors exist at the stated lines in the current working tree (Program.cs 113/809/4361, bridge_front.py 92/971/2375, run-suites.sh 87), though HEAD has moved from 63e94e35 to 6c1f9cba |
| Absolute paths / private data | none in the patch. The test reads the TC export through the existing `tools/store/exdio.py` (its own constant path), so it is not introduced by the lane |
| Network / process code | none: no sockets, subprocess or Process. `link.send` is the existing bridge rules link; the test uses a fake Link |
| Tests assert something | the front test compares each rules message and the existing 721/177 answer, plus sheet and data rechecks. In the host self-test, `JsonNode.DeepEquals` is run against the fixture, then the ledger cases and the disabled answer are checked. STATUS reports a negative control that I did not rerun |
| Nothing invented | constants match the sheets; refusal reasons are labelled implementation_choice; every unknown (triad window wire, MGP slot, payouts, decks, territory 144 NPCs, other games) is listed as OPEN |

## Name spot-check against the installed TC sheets (named_tables, `_tc` pages)

All 35 TripleTriad NPC links in data/original-client/npcs/*.json were compared with ENpcResident col 0, and **35/35 match verbatim**.
Examples include 莫莫蒂 1001353 (0x230009), 巴德龍 1000972 (0x230011), 莫丁 1000916, 奧・卡爾卡雅 1000919, 爾・阿夏 1003281, 瓦瓦拉哥 1000856, 維蒙德 1001285,
雅雅凱 1002279, 斯威夫特 1004576, 耶蘿・姆恩 1001691, 德羅因 1035181, 繆恩 1000100, 沃爾賽勒 1000168, 麥森塔 1001276, 諾艾斯 1000282, 懶散的帝國兵 1011789 and 吉布里隆 1011192.
The lane has 35 distinct handlers.
I also checked these rows:
- Item 29 = 金碟幣.
- PlaceName 1484 = 金碟遊樂園.
- TerritoryType 144 = w1eb, PlaceName column 1484.
- TripleTriad has 142 rows, 0x230000..0x23008d.

## Claims verified by code reading

- `event_packets.handler_kind(0x23xxxx)` returns 'type0x23' because HANDLER_TYPE has no TripleTriad entry. The 'TripleTriad' entry of `event_flow.SCENE_UNSAFE_KINDS` (line 77) therefore never matches. This is accurately reported and is a pre-existing issue outside the lane, so the owner of event_flow should decide on it.

## Nits (optional)

1. `GoldSaucerHost.Disabled` / the reason 'saucer-disabled' has no caller. H2 is guarded by `when saucer is not null`, so with the switch off a stray saucer-op falls through to the Bridge's generic handling, and STATUS's refusal list overstates this path. Either add an `else` case in H2 or mark it unused.
2. STATUS/HOOKS cite HEAD 63e94e35. Refresh this to the integration HEAD (the anchors are unchanged).
3. `decode_talk` accepts payloads of 12 bytes or more, not the full 16 B. This is harmless because only target and handler are read.

Not run by the reviewer: suites, the build, the self-test, the front test, the game and the servers (I used read-only sheet reads only).
