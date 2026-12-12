# c5-sys-market STATUS

Deliverable: STATUS.md only. No patch, register.json or HOOKS.md. `git apply --check`: n/a (no patch file).

## Codex proposal judged
work/codex/systems/task25-coverage.md:48 row 2 "市場與交易" -> solo-round3/market/{README.md, market.py, checks.py, sample.json, market.patch}. market.py = default-off `Listings` escrow: list_item (retainer owner check, marketable set, bag debit), search (price-sorted), withdraw (can_hold gate, refund). No sale, no payout, no tax. It is the only market rule set in the tree (no other e27 lane covers market; sys-shops/wire-shops are NPC shops, a different system), so no choice between versions was needed.

## Decisions
| Item | Decision | Reason |
|---|---|---|
| Listings escrow (market.py) | 先留 | Owner decision absent (README itself says so: personal display only vs NPC buyer with explicit price/stock). Without a buyer a listing only moves items out of the bag and back; nothing a single player can use. Needs retainers, and the retainer window is only a stub (features.md:147,233: RetainerInformation 693 empty, reply layout not documented). |
| Search by price | 先留 | Needs the ItemSearchCategory link and the client market-board packets; both unverified. |
| Tax 5% / mannequin tax-free | 先留 (data only) | Rules only text, no engine. |
| Empty market-board answer (no error dialog) | 先留 | features.md:231 lists 362/381/493/923 (TW names, "no listings") but no packet doc gives sizes or layouts; protocol.md:107 flags request 544 as an 8 B conflict with the community 40 B struct; inventory-packets.md:246 lists 0x170..0x194 as "not named; outside Stage 1". A reply cannot be written from documented packets. |
| Offline replay test | not written | The only documented packet content for this system is none; a test of Codex's Python dict would test a rule we are not adopting. |

## Evidence
- MEASURED (named_tables/exd/Addon_0_tc.exd): text 按整套出售 present (Addon 6994 text, consistent with Codex quote).
- MEASURED (HowToPage_0_tc.exd, byte search): 僱傭一位僱員, 成交價格的5%, 不需要交稅 all present (HowToPage 800/830/2493 as Codex quotes). Row-id attribution not re-checked.
- MEASURED (docs): features.md:147,231,233; protocol.md:107; inventory-packets.md:246 as above.
- INFERRED: that the real client needs a MarketBoard "no listings" reply to avoid hanging when opened (community-based).
- OPEN: opcodes/layouts of market and retainer replies in TC 7.3; request 544 real size; whether the client opens the board from the town board NPC without a retainer; Codex's retainer-owner and "marketable" sets (no local source named; Item sheet has a trade/market flag column not yet mapped here).

## Ran
Read-only: grep of docs, a byte search of two exd files with the venv python (-I -B -X utf8). No tests, no host, no client, no scratch tree.

## Shortest live measurement
With the login-burst recorder on and nothing else changed, walk to the town market board NPC (and separately summon the bell), open the board, search one item; record the client opcode and size, and every server opcode the client waits on (watch for repeated requests). That fixes request 544/others and the empty-reply layout.

## Owner decisions (conservative defaults)
- Market in single player: default = none (closed); retainers/listings not built.
- If wanted later: personal display only vs NPC buyer with fixed price/stock: default = undecided, nothing wired.
- Tax: 5% stays text only.
