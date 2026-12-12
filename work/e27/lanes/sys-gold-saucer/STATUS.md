# sys-gold-saucer STATUS

Not queued for integration. Delivers gold-saucer.patch (7 NEW files under tools/gold_saucer/, nothing existing edited; `git apply --check` OK at HEAD 5d3ce6a).

Files: saucer.py (Codex rules, moved from repo-root saucer.py), catalog.json (449 cards), host.py (SaucerHost.handle dict dispatcher + MGP Ledger with one-time op ids), check_saucer.py, register.json (integrator merges; queued_for_integration=false), ENTRY-SPEC.md (hooks/packets/switches/tests), __init__.py.
Switch: OF_SAUCER=1 (host env), default off, nothing imports host.py = inert.

Evidence
- MEASURED: Codex check results are in work/codex/systems/gold-saucer/README.md (not rerun from its tree); event_flow.py:77 TripleTriad is scene-unsafe; docs/original-client-features.md:234 (Gold Saucer window: ignore, verify no hang); docs/original-client-store.md:13 (MGP = Item 29); no Gold Saucer opcode in docs/original-client-*-packets.md.
- INFERRED: MGP goes through the inventory packet path; ledger keyed by op id; solo NPC move policy (Codex's own, not original).
- OPEN: all wire opcodes/fields, card/MGP persistence, payout tables and legal mini-ticket lines (test uses a FAKE payout 6->8), first-player draw, special rules other than 4/6/8, realtime activities, racing, fashion, mahjong.

Ran: check_saucer.py from a scratch copy with the venv python (-I -B -X utf8): PASS. Did not run: .NET, any server/game, live client.
Live-only questions: Triple Triad window opcodes/sequence, MGP display update path, deck approval flow, real payouts.
