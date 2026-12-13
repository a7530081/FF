# Gold Saucer rules-side entry spec (default-off, not queued)

Sources: work/codex/systems/gold-saucer (spec.md, README.md, rules.patch, live-checklist.md), work/e26/plan/systems-wiring.md section 2.

## What exists (this patch, all new files, inert)
- saucer.py: Codex rules moved from repo root (weekly suffix match, MiniTicket, paired flips 4/6, BasicMatch).
- catalog.json: 449 TripleTriad cards (copy of Codex out/catalog.json, native table extract).
- host.py: transport-agnostic dispatcher `SaucerHost.handle(dict)`; `Ledger` (MGP, one-time op ids); switch `OF_SAUCER=1` read by the host only.
- check_saucer.py: offline checks.

## Hooks the host/front need (none exist; OPEN)
1. Front: a handler for the Triple Triad window opcodes (open, select deck, place card, result). event_flow.py:77 lists TripleTriad as scene-unsafe, i.e. the front currently refuses it. No opcode, field width or order is known: docs/original-client-*-packets.md (event, inventory, travel) contain nothing for Gold Saucer; original-client-features.md:234 says the Gold Saucer window should be ignored and verified not to hang.
2. Character state: owned cards (persisted), MGP balance (Item 29, docs/original-client-store.md:13), per-day ticket counts, unsettled tickets. Career/SaveStore has none. Ledger here is memory-only.
3. Inventory: MGP is an item; changes must go through the inventory packet path (835/836, inventory-packets.md) not gil.
4. Host: pre-approved deck validation (rarity limits, tutorial row 38), the first-player draw (source/distribution unmeasured), NPC opponent decks.
5. Registration: a FrontServedCapabilities-style entry (ClientQuests.cs:105) only after a live session proves the window; until then content stays closed.

## Default-off switches
`OF_SAUCER` (host env, unset = off). Not read by anything yet. MGP rewards are deliberately not granted by triad.result (reward table OPEN); mini.settle refuses without payouts supplied.

## Must exist first
Wire capture of the Triple Triad window (live session), MGP/card persistence, verified payout tables and mini-ticket legal lines, special-rule rows other than 4/6/8.
