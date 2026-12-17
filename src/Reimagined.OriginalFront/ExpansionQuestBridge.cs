using System.Numerics;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>Only server-owned position and quest state can authorize a reviewed scene result.</summary>
internal sealed class ExpansionQuestBridge
{
    private readonly ExpansionQuestTrials trials;
    private readonly ItemCatalog items;
    private readonly HashSet<int> protectedIds;
    internal QuestCatalog Catalog => trials.Catalog;

    private ExpansionQuestBridge(ExpansionQuestTrials trials, ItemCatalog items)
    {
        this.trials = trials;
        this.items = items;
        protectedIds = trials.Routes.Values.SelectMany(r=>r.Definition.Previous.Append(r.Definition.Id)).ToHashSet();
    }

    internal static ExpansionQuestBridge Attach(QuestCatalog original, string project, Func<int,bool> served,
        Action<string> say, ItemCatalog itemData) =>
        new(ExpansionQuestTrials.Load(original,project,Environment.GetEnvironmentVariable("OF_EXPANSION_QUEST_TRIAL"),
            Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1",served,itemData,say),itemData);

    internal bool Contains(int id) => protectedIds.Contains(id);

    internal bool Allow(int id,string op,JsonObject m,int territory,Vector3? feet,Func<QuestSnapshot> readSnapshot)
    {
        // Test-aid grants must never open a route via the preceding quest. Ordinary gameplay on a
        // separately implemented prerequisite is still handled by that quest's original rules.
        if (op=="grant") return !Contains(id);
        if (!trials.Routes.TryGetValue(id,out var route)) return true;
        if (feet is not {} current || op is not ("accept" or "talk" or "complete")) return false;

        static bool Integer(JsonNode? value, int expected) =>
            value is JsonValue scalar && scalar.TryGetValue<int>(out int actual) && actual==expected;
        if (!Integer(m["questId"],id) || !Integer(m["result"],1) ||
            m["cancelled"] is {} cancel && (cancel is not JsonValue flag || !flag.TryGetValue<bool>(out var b) || b) ||
            m["items"]!=null || m["token"]!=null || m["scenes"] is not JsonArray played ||
            m["seq"] is not JsonValue number || !number.TryGetValue<int>(out int seq)) return false;
        foreach (var key in new[] {"action","emote","eobj","eventAction","eventItem","questBattleId","cfcId"})
            if (m[key]!=null && !Integer(m[key],0)) return false;

        var site = route.Sites.SingleOrDefault(s=>s.Seq==seq && s.Op==op);
        if (site==null || territory!=site.Territory || !(Vector3.DistanceSquared(site.Position,current)<=36f) ||
            !Integer(m["npc"],site.Npc) || !Integer(m["instance"],site.Instance) ||
            !Integer(m["scene"],site.Scenes[^1]) || played.Count!=site.Scenes.Length ||
            played.Where((v,i)=>!Integer(v,site.Scenes[i])).Any()) return false;

        // SceneRun must have received scene 4's own completion before it can send the intermediate talk.
        if (id==67778 && seq==2)
        {
            if (m["cutsceneDone"] is not JsonArray { Count:1 } done || !Integer(done[0],4)) return false;
        }
        else if (m["cutsceneDone"]!=null) return false;

        var q = route.Definition;
        var options = q.Rewards.OptionalItems;
        if (op=="complete" && options.Count>0)
        {
            if (m["choice"] is not JsonValue selected || !selected.TryGetValue<int>(out int value) ||
                !(value>=0 && value<options.Count || options.Any(i=>i.ItemId==value))) return false;
        }
        else if (m["choice"]!=null && !Integer(m["choice"],-1) && !Integer(m["choice"],0)) return false;

        var state = readSnapshot();
        if (state.Level<q.Level || !items.CategoryAllows(142,state.Job) || state.Completed.Contains(id) ||
            !q.Previous.All(state.Completed.Contains)) return false;
        var active = state.Active.Where(e=>e.Quest==id).ToArray();
        return op=="accept" ? active.Length==0 : active is [var entry] && entry.Seq==seq;
    }
}
