// E28 quest-var-sync: one deterministic quest flow driver shared by the checks (Program.cs) and the golden capture that recorded the
// switch-off bytes from the code BEFORE this capability (golden-off.json, written once by work/e28/tools/capture_quest_vars_golden).
// It only calls public RunService quest ops. Engineering model: nothing here was played in the client.
using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.QuestVars.Checks;

public sealed record FlowStep(string Op, int Target, int Instance, bool Accepted, string? Reason, int Seq, int[] Vars, string Counters);

public static class Flows
{
    /// <summary>The quests whose switch-off bytes are frozen in golden-off.json (plain playable.json plus the 66207 / 66003 trial files).</summary>
    public static readonly int[] GoldenQuests = [66207, 66003, 66245, 66433, 66711, 66313, 66474, 66297, 66379, 66496, 66499, 66155, 65839, 65864, 66164];

    static int seq;
    public static Operation Op() => new("qv-" + ++seq, "owner", "character");

    public static RunService Fresh(SkillCatalog skills, ItemCatalog cat, StarterData starters, ShopCatalog shops, string path, QuestCatalog quests, int level, IEnumerable<int> done)
    {
        var s = new RunService(skills, path);
        s.AttachItems(cat, starters);
        s.AttachQuests(quests, shops);
        s.CreateCharacter(Op(), "MRD");
        if (level > 1) s.GrantCareerExperience(Op(), "MRD", Enumerable.Range(1, level - 1).Sum(RunService.CareerExperienceToNext));
        var d = done.ToArray();
        if (d.Length > 0) s.QuestGrant(Op(), d);
        return s;
    }

    static FlowStep Step(string op, int target, int instance, QuestOutcome o, RunService s, int quest)
    {
        var e = o.Entry ?? s.GetQuestSnapshot(Op()).Active.FirstOrDefault(x => x.Quest == quest);
        return new FlowStep(op, target, instance, o.Accepted, o.Reason, e?.Seq ?? -1, e?.Vars ?? [], e is null ? "" : JsonSerializer.Serialize(e.Counters));
    }

    /// <summary>Accept, then every target of every step in definition order (a repeat of the first target after it, to record the refusal),
    /// until the report step. <paramref name="order"/> optionally permutes the targets of one sequence.</summary>
    public static List<FlowStep> Run(RunService s, QuestDef q, Func<int, IReadOnlyList<int>, IReadOnlyList<int>>? order = null)
    {
        var res = new List<FlowStep>();
        res.Add(Step("accept", q.IssuerNpc, 0, s.QuestAccept(Op(), q.Id, q.IssuerNpc), s, q.Id));
        for (var guard = 0; guard < 24; guard++)
        {
            var cur = s.GetQuestSnapshot(Op()).Active.FirstOrDefault(x => x.Quest == q.Id);
            if (cur is null || cur.Seq == 255) break;
            var st = q.Step(cur.Seq);
            if (st is null) break;
            var before = cur.Seq;
            if (st.Type is "talk" or "deliver-item")
            {
                var targets = order?.Invoke(st.Seq, st.TargetNpcs) ?? st.TargetNpcs;
                for (var i = 0; i < targets.Count; i++)
                {
                    var o = st.Type == "talk" ? s.QuestTalk(Op(), q.Id, targets[i]) : s.QuestHandOver(Op(), q.Id, targets[i]);
                    res.Add(Step(st.Type == "talk" ? "talk" : "hand-over", targets[i], 0, o, s, q.Id));
                    if (i == 0 && o.Accepted && (o.Entry?.Seq ?? -1) == before)
                        res.Add(Step(st.Type == "talk" ? "talk" : "hand-over", targets[i], 0, st.Type == "talk" ? s.QuestTalk(Op(), q.Id, targets[i]) : s.QuestHandOver(Op(), q.Id, targets[i]), s, q.Id));
                    if ((s.GetQuestSnapshot(Op()).Active.FirstOrDefault(x => x.Quest == q.Id)?.Seq ?? -1) != before) break;
                }
            }
            else if (st.Type == "interact-eobj")
            {
                var places = st.TargetEobjPlacements.OrderBy(p => p.LevelRow).Select(p => (p.Base, p.LevelRow)).ToList();
                if (places.Count == 0) places = st.TargetEobjs.Select(b => (b, 0)).ToList();
                var ids = order?.Invoke(st.Seq, places.Select(p => p.Item1).ToArray());
                if (ids is not null) places = ids.Select(b => places.First(p => p.Item1 == b)).ToList();
                for (var i = 0; i < places.Count; i++)
                {
                    var o = s.QuestInteract(Op(), q.Id, places[i].Item1, places[i].Item2);
                    res.Add(Step("interact", places[i].Item1, places[i].Item2, o, s, q.Id));
                    if (i == 0 && o.Accepted && (o.Entry?.Seq ?? -1) == before)
                        res.Add(Step("interact", places[i].Item1, places[i].Item2, s.QuestInteract(Op(), q.Id, places[i].Item1, places[i].Item2), s, q.Id));
                    if ((s.GetQuestSnapshot(Op()).Active.FirstOrDefault(x => x.Quest == q.Id)?.Seq ?? -1) != before) break;
                }
            }
            else break;
            if ((s.GetQuestSnapshot(Op()).Active.FirstOrDefault(x => x.Quest == q.Id)?.Seq ?? -1) == before) break;
        }
        var end = s.GetQuestSnapshot(Op()).Active.FirstOrDefault(x => x.Quest == q.Id);
        if (end is not null && q.Step(end.Seq) is { Type: "report" } rep && rep.TargetNpcs.Count > 0 && q.Trade is null)
            res.Add(Step("hand-over", rep.TargetNpcs[0], 0, s.QuestHandOver(Op(), q.Id, rep.TargetNpcs[0]), s, q.Id));
        return res;
    }

    public static string Text(IEnumerable<FlowStep> steps) => string.Join("\n", steps.Select(f =>
        $"{f.Op} {f.Target}/{f.Instance} {(f.Accepted ? "ok" : "refused:" + f.Reason)} seq {f.Seq} vars {string.Join("", f.Vars.Select(v => v.ToString("x2")))} {f.Counters}"));
}
