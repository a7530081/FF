# c5-sys-mail STATUS

Deliverable: STATUS.md only. No patch, no register.json, no HOOKS.md (nothing safe to patch). `git apply --check`: n/a (no patch file).

## One version chosen
A mailbox rule set already exists: E21 store mail (ClientStore.cs: ClientStoreState.Mailbox, StoreBuy(mail=true) at :275-315, claim moving items that fit into the bag, leftovers stay at :320-328; StoreHost "store-op claim"; bridge_front.py C_MAIL_CLAIM "client 352 mail claim", OF_STORE_MAIL switch).
Codex solo-round3/mail (Inbox: ingest/open/claim with recipient check, read-before-claim, can_hold retry) would be a second mailbox rule set. NOT adopted as code. Keep the existing store mailbox as the single one.

## Decisions
| Item | Decision | Reason |
|---|---|---|
| Codex mail.py Inbox (generic trusted-letter inbox) | 先留 | Duplicates the existing Mailbox claim path; no owner decision on any non-store letter source; the recipient check is meaningless in single player (one character). Its useful rules (atomic all-or-nothing claim, retry after bag space) match ClientStore.cs:320-328 only partly: the existing code keeps leftovers and moves what fits (partial), Codex is all-or-nothing. Which one the original does is OPEN. |
| Friend mail send/history (Addon 447/448/2182, 69, 94) | 先留 | Needs friends to send to; single player has none. Recorded only. |
| Mail window stub (empty mailbox answer to RequestMailbox) | 先留 | docs/original-client-features.md:232 lists it (S size, UNTESTED), but the 8 B request opcode (510 or 580 or 386 candidates, features.md:89) is not identified, so no reply can be written from documented packets. |
| Client-side inventory hook | 接 (note only) | inventory-packets.md:161: InventoryActionAck 836 type 1 clears container 2002 (MailEdit) - MEASURED; existing, nothing to add. |
| Store mail delivery wording | 先留 | Addon 1808-1811 already cited in docs/original-client-store.md:11,53. |

## Evidence
- MEASURED (sheet Addon_0_tc.exd, scanned rows): 69 附件 (leading bytes garbled by my crude decode), 94 添加到附件, 447 "確定要刪除還未寫完的郵件嗎？附件道具可以取回…", 448 選擇附件道具, 1808 特典與商城道具郵件, 1809 管理員郵件, 1810 特典及商城道具, 1811 (claim explanation: request undelivered items, cannot submit twice in a short time), 2182 (past 20 friend mails shown: recipient, date, time, attachment). Codex's quoted text for 447/448/2182 matches.
- MEASURED: existing code locations above; 836 type 1 row.
- INFERRED: that a TC 7.3 mailbox request exists in the 8 B login burst (community names only).
- OPEN: RequestMailbox opcode and reply layout; claim opcode beyond client 352 as already used by the store; retention period and capacity of the real mailbox (Codex also lists as OPEN); whether claim is partial or all-or-nothing; administrator mail (1809) content.
- Codex's HowToPage 40 quote (friend mail via town postman or house yard moogle mailbox) is a clue: not re-verified here.

## Ran
Read-only: grep of docs/src/work, a byte-level read of Addon_0_tc.exd for the rows above. No tests, no host, no client, no scratch tree needed.

## Shortest live measurement
Open the Moogle mailbox in game (postman NPC or inn) with OF_STORE_MAIL on and the login burst recorder active; log which of 510/580/386 is sent when the mail window opens, and the claim opcode when pressing the 1810 request button. That fixes the empty-mailbox reply and request packets.

## Owner decisions (conservative defaults)
- Whether any non-store mail exists (system/administrator letters, reward mail): default = no; store mail only.
- Whether friend mail is wanted at all in single player: default = no.
- Partial vs all-or-nothing claim: default = keep existing partial behaviour.
