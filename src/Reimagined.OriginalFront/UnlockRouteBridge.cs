using System.Numerics;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>Checks the exact reviewed NPC and trade before normal quest dispatch.</summary>
internal sealed class UnlockRouteBridge
{
    private readonly UnlockRouteTrials trials;
    private readonly ItemCatalog items;
    private readonly HashSet<int> protectedIds;
    private UnlockRouteBridge(UnlockRouteTrials trials,ItemCatalog items)
    {
        this.trials=trials;
        this.items=items;
        protectedIds=trials.Routes.Keys.SelectMany(id=>new[]{id,UnlockRouteTrials.Alternative(id)}).Where(id=>id>0).ToHashSet();
    }

    internal QuestCatalog Catalog=>trials.Catalog;
    internal bool Contains(int id)=>protectedIds.Contains(id);
    internal static UnlockRouteBridge Attach(QuestCatalog original,string project,Func<int,bool> served,Action<string> say,
        ItemCatalog itemData)=>new(UnlockRouteTrials.Load(original,project,served,say,itemData),itemData);

    internal bool Allow(int id,string op,JsonObject m,int territory,Vector3? feet,Func<QuestSnapshot> snapshot)
    {
        if (op=="grant") return !Contains(id);
        if (!trials.Routes.TryGetValue(id,out var route)) return !Contains(id);
        if (!UnlockRouteTrials.Ready || feet is not {} pos ||
            op is not ("accept" or "talk" or "hand-over" or "complete")) return false;
        static bool Is(JsonNode? n,int value)=>n is JsonValue v && v.TryGetValue<int>(out int actual) && value==actual;
        if (!Is(m["questId"],id) || !Is(m["result"],1) || m["items"]!=null || m["token"]!=null ||
            m["cancelled"] is {} cancel && (cancel is not JsonValue flag || !flag.TryGetValue<bool>(out var b) || b) ||
            m["seq"] is not JsonValue seqNode || !seqNode.TryGetValue<int>(out int seq) ||
            m["scenes"] is not JsonArray played || m["choice"]!=null && !Is(m["choice"],-1)) return false;
        foreach (var key in new[]{"action","emote","eobj","eventAction","questBattleId","cfcId"})
            if (m[key]!=null && !Is(m[key],0)) return false;

        var site=route.Steps.SingleOrDefault(s=>s.Seq==seq && s.Op==op);
        if (site==null || territory!=site.Territory || !(Vector3.DistanceSquared(site.Position,pos)<=36f) ||
            !Is(m["npc"],site.Npc) || !Is(m["instance"],site.Instance) || !Is(m["scene"],site.Scenes[^1]) ||
            played.Count!=site.Scenes.Length || played.Where((v,i)=>!Is(v,site.Scenes[i])).Any()) return false;
        if (site.EventItem>0 ? !Is(m["eventItem"],site.EventItem) : m["eventItem"]!=null && !Is(m["eventItem"],0))
            return false;
        if (site.Item>0 ? !Is(m["item"],site.Item) || !Is(m["qty"],1) : m["item"]!=null && !Is(m["item"],0))
            return false;
        if (site.Item==0 && m["qty"]!=null && !Is(m["qty"],site.EventItem>0 ? 1 : 0)) return false;

        var state=snapshot();
        int other=UnlockRouteTrials.Alternative(id);
        if (state.Level<route.Definition.Level || !items.CategoryAllows(1,state.Job) || state.Completed.Contains(id) ||
            other>0 && (state.Completed.Contains(other) || state.Active.Any(e=>e.Quest==other))) return false;
        var active=state.Active.Where(e=>e.Quest==id).ToArray();
        if (op=="accept") return active.Length==0;
        return active is [var entry] && entry.Seq==seq && entry.Vars.Length==6 &&
            entry.Vars[1]>>4==(site.EventItem>0 ? 1 : 0);
    }
}
