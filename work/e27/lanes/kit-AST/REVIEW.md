# kit-AST review (read-only)

Verdict: integrate (minor notes below; no blocking defect found).

- Applies: `git apply --check kit-AST.patch` exit 0 from the repo root. The patch has 12 new-file diffs and edits no existing file.
- Inert: the kit data sits under data/jobs/e28-kits/AST and is loaded only through hook H1 (manifest entry). H5-H7 return at once without `astRules` / `castSecondsReduction`. The hooks are applied separately (HOOKS.md, apply_hooks.py) and are not in the patch.
- Absolute paths: the only match is the default EXD path in tools/e28/kit_ast/check_ast_kit.py (`D:/Download/FINAL FANTASY XIV TC/...`). It is overridable by argv[2] and sits in a tool, not in runtime data. Nit: make it a required argument or read it from an environment variable.
- Spot check (12 actions, kit-table.json against data/jobs/generated/ast/actions.json sheet block): 3596, 3598, 25874, 3606, 37017, 37029, 3614, 16556, 25871, 3615, 3612 and 7439 agree on name, unlock level, cast, recast, charges, MP (generated value x100) and UnlockLink / quest (3598 -> 67558, 3615 -> 67553, 3612 -> 67554). 0 mismatches. I did not re-read the raw binary exd. The lane's check_ast_kit.py (A1-A7, 0 failures) covers that, and I did not run it.
- Web-informed parts are labelled as such: rotation order is from thebalanceffxiv S2/S3 (patch 7.3), the card values on the AST are marked INFERRED, and the thresholds are marked implementation_choice. Opener mismatch against the guide is disclosed.
- Nothing invented that I could find. The gaps list (ground star, channels, HP-scaled heals, crits, front gauge wire, no CompanionWeaponId for AST) is stated openly.
- Tests assert something: the 95/95 run in run-final.log has per-level PASS lines with owned counts and action sequences. The lane reports that mutating a name, a level or a percentage made the checker fail (5 failures), so the checks are not vacuous. I did not rerun this.
- STATUS honest: it says engineering evidence only, not run in the client, tools/suite not run, and suites that count every catalog job may change.
- Notes: (1) 神諭 37029 has a raw primary cost value 3893 in the generated block while the kit has MP 0. The cost type is probably not MP, but confirm. (2) The HOOKS conflicts with kit-DRG / WAR / SAM / SCH are documented, so apply the hooks in order and re-run AstKit.Checks after the other kit lanes land. (3) AST needs the CompanionWeaponId and gauge wire work before it can be used as a companion or have a client gauge.
