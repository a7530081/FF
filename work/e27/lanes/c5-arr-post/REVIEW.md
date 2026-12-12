# Review: lane c5-arr-post (read-only)

Verdict: **integrate** (the merge step from STATUS.md is still required. Drop 65963 from `e27-msq2x-24-25/register.json` `open[]` when the lanes merge.)

## Checks

| Check | Result |
|---|---|
| Patch applies | `git apply --check` at the current HEAD: exit 0, 4 files |
| New files only, in the lane's folders | 4 `/dev/null` adds: `data/original-client/quests/e27-arr-post/{stations,register}.json`, `tools/original-client/quests/e27_arr_post/{arr_post.py,test_arr_post.py}`. Nothing is modified. Applied into an empty scratch repo, the result equals `stage/` (ignoring CR differences). |
| Inert / default-off | `quests: []`, `switches: []`. Nothing in `src/**/*.cs` or `work/original-client-run/*.py` names `e27-arr-post` (the checker enforces this). |
| Paths / private data | The patch contains only the install EXD default `D:/Download/FINAL FANTASY XIV TC/...`, the same convention as `tools/story/build_*.py`. It has no user name or credentials. STATUS.md, which is not in the patch, names the scratch path under the user profile, as other lanes do. |
| Network / process | None. Only files are read. The tests write to a tempdir only. |
| TC names | I read 16 rows myself through `_msq_schema` (Quest Name + ScenarioTree Column4): 66711, 69410, 66882, 66896, 66979, 66996, 65588, 65614, 65620, 65899, 65965, 65963, 65964, 65961, 70127, 65959. All 16 match `stations.json`. Order = msq-arr `convergenceSuffix[141:221]`: equal. Installed count from playable.json: 37, the same as claimed. |
| Codex use | Codex `scope.json` / `quest-status.json` are compared only. Names, order and previous quests are re-derived from the sheets. FiveSages.cs is explicitly not adopted. |
| Second rule set | None. The lane only keeps a table. The 66711 qty-0 multi-talk issue goes to the shared rule as an owner decision and is not fixed per quest. |
| Multi-human | None |
| Checker / tests assert something | `arr_post.py check` against stage data without lanes: 0 errors. There are 14 negative mutation tests (name, previous, join, tree order, owner, missing row, inPlayable, quests[], switches, counts, decision text, two versions, OPEN without blocker, lane status). 6 + 14 + 1 = 21, the same as claimed. |
| STATUS.md honest | Yes. It labels MEASURED / INFERRED / OPEN, says nothing was played and lists what was not run. The source matches its claims: HEAD ClientQuests.cs:545 does `Credit(..., Math.Min(st.Qty, ...))`, and HandOver advances on the first deliver-item. |

## Nits (non-blocking)
1. `check` needs `state/test-work/story-schemas/04c6...Quest.yml`, which git does not track. It exists locally, but the checker fails on a clean clone.
2. `INSTALL_EXD` is hard-coded. The CLI has no `--exd` override, although `build`/`check` accept the parameter.
3. The owner decisions are still open: the 65963 remap (default register) and the 66711 multi-target qty-0 talk rule (option A). The 66711 issue is a live bug in an installed quest and should be put on the shared-rule queue.

Not run: lane unit tests with `E27AP_LANES`, the game, servers, suites.
