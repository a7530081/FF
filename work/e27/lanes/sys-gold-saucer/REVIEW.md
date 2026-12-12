# Review: sys-gold-saucer
Verdict: integrate (inert until registered).
- git apply --check OK; 7 new files only under tools/gold_saucer/ (+ empty __init__.py); nothing existing edited.
- Default off: OF_SAUCER=1 read only by host.switch_on; nothing imports host.py. No absolute paths, network, subprocess or socket code.
- catalog.json identical to Codex out/catalog.json (449 cards). 14 spot-checked ids (1-5,50,100,150,200,250,300,350,400,449): name and sides all equal the TripleTriadCard / TripleTriadCardResident sheets read directly.
- Values cited (MGP Item 29 -> docs/original-client-store.md:13); mini-ticket payouts not shipped, test uses a labelled FAKE 6->8; payouts/rules OPEN and refused.
- check_saucer.py asserts real behaviour (449 count, weekly suffix, 9-move match, duplicate/overdraft/one-time settle). I did not rerun it (read-only); STATUS says scratch-copy PASS and is honest about what did not run.
- Minor, non-blocking: Ledger is memory-only; solo NPC move policy is Codex's own, not original behaviour.
