# Review: job-PLD

Verdict: integrate (inert inventory, nothing registered).

- `git apply --check` passes. The patch touches only 13 new files under data/original-client/quests/e27-job-PLD/. It edits no existing file and has no code changes.
- `register.json` has an empty `register`, and all 11 quests are held. The data is inert until an integrator merges entries.
- Grep of the patch found no network or process code and no absolute user paths. The checker is pure json/re/hashlib and reads files only.
- I compared 26 names against data/original-client/quests/class-GLA-PLD.json and definitions-e25d.json. They cover the quest titles, NPCs, actions and items, and all 26 were found verbatim. The checker also asserts name, level and definition equality, the sha256, the capability gap against the front and rules served sets, and the action locks.
- Values cite their sources. Inferred names, order-dp steps and OPEN items are labelled in STATUS.md, and nothing is invented.
- STATUS.md is honest about what ran: the generator, the checker and the apply check. It says no client, server or suites were run.
- I did not run the checker. I only read it.
- Minor note: the checker parses SUPPORTED_CAPABILITIES and FrontServedCapabilities by regex, so it breaks if those declarations are reformatted.
