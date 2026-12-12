# c5-arr-post HOOKS (integrator, 2026-12-12, HEAD f61df076)

The lane is table-only: `register.json` has `quests: []` and `switches: []`. Nothing in src/ or the front reads `e27-arr-post`, and the `Inert` test enforces that. No code hook is needed.

1. `git apply work/e27/lanes/c5-arr-post/FINAL/0001-e27-c5-arr-post.patch`. It adds 4 new files.
2. **Merge step (data edit in another lane, not in this patch).** When msq2x-24-25 is merged, remove the `open[]` entry with `questId` 65963 from `data/original-client/quests/e27-msq2x-24-25/register.json`. That entry is element 24 of 25 in its `open` array. msq2x-255 registers 65963. `register.json` `superseded` records the same step. With or without the removal, the arr-post checker gives 0 errors, both merged and unmerged (measured in scratch). The superseded listing is ignored in the `otherLanes` comparison. Without the removal, msq2x-24-25's own data would call a registered quest OPEN.
3. **Re-check after the three msq2x lanes are merged.** Run `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/original-client/quests/e27_arr_post/arr_post.py check --repo-root . --lanes <folder with the three lane patches applied> --merged`.
4. **Shared-rule queue (owner decision 2, not patched here).** 66711 拂曉之所在 (installed) advances seq 1 after the first of its five talks. ClientQuests.cs:545 credits `Math.Min(st.Qty, …)` with qty 0, and the step then advances at :419.
   - The proposed shared rule is option A. When every ToDo of a talk step has qty 0 and each target has its own counter, all targets must be talked to.
   - Codex FiveSages.cs is a quest-specific second rule set and is not adopted.
