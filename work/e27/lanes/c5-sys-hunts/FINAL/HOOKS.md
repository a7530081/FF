# c5-sys-hunts hooks

Apply `c5-sys-hunts-0001.patch` (5 new files). Nothing registers; the C# file compiles into Reimagined.OriginalFront (SDK glob) and stays unused.

## Required now
None. Do not add the hooks below yet: no bill can be accepted from the client (board / bill / progress packets are OPEN, see STATUS.md O1-O3), so they would only count kills for nobody.

## Deferred (add only after O1 + O2 are measured), Program.cs, right after the `fields = new FieldWorlds(...) { ... };` statement that starts at Program.cs:291 at HEAD (`project` = a.ProjectRoot, Program.cs:136):

```csharp
var e27Hunts = E27.HuntBills.Attach(project, Console.Error.WriteLine); hunts = e27Hunts; if (e27Hunts is not null) fields.KillListener += (_, c, key, k) => e27Hunts.OnKill(c, key, k.TerritoryId, k.BNpcNameId, null);
```
plus the field `private E27.HuntBills? hunts;` next to `private FieldWorlds fields` (Program.cs:74). Use `+=` (never `=`): StoryQuestHost (Reimagined.Server/StoryQuestHost.cs:41) assigns the same delegate with `=` and must be constructed first if both are present.

## Optional offline test step
`work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 data/original-client/e27-sys-hunts/check_hunts.py`
The C# replay `HuntBills.SelfCheck(path)` has no runner in the tree; STATUS.md lists the scratch console used. An integrator may call it from an existing self-test entry instead of adding a project.

## FINAL addendum (2026-12-12, HEAD f61df076)
REVIEW nit 1 applied inside FINAL patch: HuntBills now has `Period` (daily board, order type 0) and `WeeklyPeriod` (weekly elite board, order type 4); a daily reset no longer expires a weekly bill. Host must set both keys. In the deferred hook, set e27Hunts.Period and e27Hunts.WeeklyPeriod from the host clock before the first Accept (reset boundaries are OPEN, STATUS O5). SelfCheck has 28 checks. The project compiles with the file (see READY.md).
