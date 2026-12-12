# Review: sys-gathering
Verdict: integrate (no fixes required; optional notes below).
- git apply --check rc=0; 6 new files only (src/Reimagined.Runs x2, tests project x2, data/.../gathering x2). No edits to shared files.
- Inert: GatheringGate has no caller; Enabled only when OF_GATHER=="1"; register.json enabled:false. No network/process code, no absolute paths or private data (grep clean).
- Names: 7 item ids/names (3,4,5050,5380,5396,5509,28766) match data/original-client/items/items.json verbatim. Values come from Codex extract (hashes in points.json headers).
- Tests assert real states (17 PASS incl. refusal/stale/bag-full/gate). I did not run them (read-only); STATUS.md honestly says measured only in a scratch copy.
- Notes: Resolve guards only partially (quantity upper bound unchecked, by design resolver-owned); csproj not yet in run-suites.sh (listed as hook 6); TreatWarningsAsErrors may fail on main tree, rerun after integrating.
