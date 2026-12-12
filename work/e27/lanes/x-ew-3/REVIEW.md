# Review x-ew-3 (read-only)

Verdict: integrate.

- Patch: `git apply --check` OK. 11 new files, no modifications. All are under `data/original-client/quests/e27-x-ew-3/` and `tools/original-client/quests/e27_x_ew_3/`. Nothing in the repo reads them.
- Inert: register.json has registered/enabled/live false. All 8 drafts have registered/enabled false. None of the 39 quests is in playable.json (70062 grep count 0).
- No absolute user paths, personal data, network code or process code in the added lines (grep).
- Checker: extracted the patch to scratch and ran it with the repo venv python. Result: `check_x_ew_3: 0 failures, 8 selftests caught`.
- The checker re-derives the slice from the TC Quest, ScenarioTree and ENpcResident sheets. It compares all 39 quest names, levels, previous quests, positions, and issuer, receiver and step-target names, which covers well over 12 entries. It also checks each territory's NPC-data claim against `data/original-client/npcs`. The assertions are real and each of the 8 planted mutations is caught.
- Caveats, none blocking:
  - 70062 is listed in `quests[]` on scene-map basis "structure". Its own draft says scene dispatch is undetermined, and STATUS says client behaviour is unmeasured. Treat 70062 as unverified when registering.
  - EObj issuer/receiver names are checked only by id range and non-empty name, not against the EObj sheet. STATUS says so.
  - Nothing was played in the client, and STATUS is honest about that.
