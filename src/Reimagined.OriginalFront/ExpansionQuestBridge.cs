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
        Action<string> say, ItemCatalog itemData,bool supplyReady=false) =>
        new(ExpansionQuestTrials.Load(original,project,Environment.GetEnvironmentVariable("OF_EXPANSION_QUEST_TRIAL"),
            Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1",served,itemData,say,supplyReady),itemData);

    internal bool Contains(int id) => protectedIds.Contains(id);

    // This is reached only from the targeted emote path. A dialogue or quest-op can never supply it.
    internal ExpansionQuestSite? EmoteTarget(int emote, string? target, int territory, Vector3? feet,
        Func<QuestSnapshot> readSnapshot)
    {
        const int id = 67129;
        if (emote!=30 || target is not {Length:22} || territory!=401 || feet is not {} current ||
            !trials.Routes.TryGetValue(id,out var route) || !trials.Catalog.ServedFor(route.Definition,"emote"))
            return null;
        var site = route.Sites.SingleOrDefault(s=>s.Seq==1 && s.Op=="emote" &&
            target==$"placed:{s.Npc}:{s.Instance}" && s.Territory==territory);
        if (site==null || !(Vector3.DistanceSquared(site.Position,current)<=36f)) return null;
        var q = route.Definition;
        var state = readSnapshot();
        if (state.Level<q.Level || !items.CategoryAllows(142,state.Job) || state.Completed.Contains(id) ||
            !q.Previous.All(state.Completed.Contains) || state.Active.Where(e=>e.Quest==id).ToArray() is not [{Seq:1}])
            return null;
        return site;
    }

    internal bool Allow(int id,string op,JsonObject m,int territory,Vector3? feet,Func<QuestSnapshot> readSnapshot)
    {
        // Test-aid grants must never open a route via the preceding quest. Ordinary gameplay on a
        // separately implemented prerequisite is still handled by that quest's original rules.
        if (op=="grant") return !Contains(id);
        if (!trials.Routes.TryGetValue(id,out var route)) return true;
        if (route.Compiled && (!ExpansionQuestTrials.CompiledEnabled ||
            Environment.GetEnvironmentVariable("OF_SCENES_NEW") != "1")) return false;
        if ((id is 69546 or 69550 || route.RequiresSceneProof) && !ExpansionQuestTrials.SceneProofEnabled) return false;
        bool delivering = id==67122 && op=="hand-over";
        bool siteInteraction = id==67128 && op=="interact";
        if (feet is not {} current || !delivering && !siteInteraction && op is not ("accept" or "talk" or "complete"))
            return false;
        if (id is 67121 or 67128 && route.Definition.Capabilities.Any(c=>!Catalog.ServedFor(route.Definition,c)))
            return false;
        if (id is 67122 or 67129 && !trials.Catalog.ServedFor(route.Definition,id==67122 ? "hand-over" : "emote"))
            return false;
        if (delivering)
        {
            if (QuestHost.ReadEventItem(m) is not { Seq:1, Item:2001573, Quantity:1 }) return false;
        }
        else if (id==67121 && op=="complete")
        {
            if (QuestHost.ReadSupplyParcel(m)==null) return false;
        }
        else if (m["items"]!=null || m["raw"]!=null) return false;

        static bool Integer(JsonNode? value, int expected) =>
            value is JsonValue scalar && scalar.TryGetValue<int>(out int actual) && actual==expected;
        if (!Integer(m["questId"],id) || !Integer(m["result"],1) ||
            m["cancelled"] is {} cancel && (cancel is not JsonValue flag || !flag.TryGetValue<bool>(out var b) || b) ||
            m["token"]!=null || m["scenes"] is not JsonArray played ||
            m["seq"] is not JsonValue number || !number.TryGetValue<int>(out int seq)) return false;
        foreach (var key in new[] {"action","emote","eobj","eventAction","eventItem","questBattleId","cfcId"})
            if (!(siteInteraction && key=="eobj") && m[key]!=null && !Integer(m[key],0)) return false;

        var site = route.Sites.SingleOrDefault(s=>s.Seq==seq &&
            (siteInteraction ? s.Op=="interact-eobj" && Integer(m["eobj"],s.Npc) : s.Op==op));
        if (site==null || territory!=site.Territory || !(Vector3.DistanceSquared(site.Position,current)<=36f) ||
            !Integer(m["npc"],siteInteraction ? 0 : site.Npc) || !Integer(m["instance"],site.Instance) ||
            !Integer(m["scene"],site.Scenes[^1]) || played.Count!=site.Scenes.Length ||
            played.Where((v,i)=>!Integer(v,site.Scenes[i])).Any()) return false;

        // The front returns the completed scene ID, not the clip ID or every scene in the batch.
        var requiredScene = (id,seq) switch
        {
            (67778,2) or (69546,1) => 4,
            (69546,255) => 9,
            (69550,1) => 5,
            _ => 0
        };
        var required = route.Compiled ? site.RequiredClips : requiredScene == 0 ? [] : new[] { requiredScene };
        if (required.Length > 0)
        {
            if (m["cutsceneDone"] is not JsonArray done || done.Count != required.Length ||
                done.Where((v,i)=>!Integer(v,required[i])).Any()) return false;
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
