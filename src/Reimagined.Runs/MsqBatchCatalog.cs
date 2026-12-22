using System.Collections.ObjectModel;
using System.Globalization;
using System.Numerics;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Reimagined.Runs;

public sealed record MsqBatchLanding(int Territory, int Pop, Vector3 Position, float Yaw);
public sealed record MsqBatchEnemy(int NameId, string Name, int Model, float Scale, float Yaw,
    int Range, Vector3 Center, float Radius, string Counter, int Scene, int Wave, bool Human = false,
    int SubdueItem = 0, string? SubdueCounter = null)
{
    internal string ProgressCounter => SubdueCounter ?? Counter;
}
public sealed record MsqBatchPicker(int Item, int Scene, int From, string Counter);
public sealed record MsqBatchPickup(int Seq, int Start, int Total, int Instance, string Field);
internal sealed record MsqDeliveryBalance(string Field, int AtStart, int PerRecipient, int OnlyInstance=0);
public sealed record MsqSignal(float Radius, string? Phrase=null, int Bit=0, int Hint=0, int ProbeItem=0,
    float HalfHeight=0);
public sealed record MsqBatchSite(string Kind, int Actor, int Instance, int Territory,
    Vector3 Position, int[] Scenes, int[] Clips, bool Fade, int EventAction = 0, int EventItem = 0,
    MsqBatchLanding? Move = null, int HeldFrom = 0, MsqBatchEnemy? Enemy = null, string? Flag = null, int SnipeScene = 0, int[]? TradeItems = null, int ConsumeItem = 0,
    MsqBatchPicker? Picker = null, int Units = 0, string? QuantityField = null, MsqBatchPickup? Pickup = null, MsqSignal? Signal = null, int SnipeAgain = 0,
    string? SearchCounter = null)
{
    // EnterTerritory ignores marker distance. A WithinRange cylinder is
    // relative to the unrotated event transform, never the map hint.
    public bool Within(Vector3 here)
    {
        if (!float.IsFinite(here.LengthSquared())) return false;
        var d=here-Position;
        if (Signal is { HalfHeight:>0 } area)
            return Math.Abs(d.Y)<=area.HalfHeight && d.X*d.X+d.Z*d.Z<=area.Radius*area.Radius;
        var radius=Signal?.Radius??6f;
        return Kind=="arrival" || d.LengthSquared()<=radius*radius;
    }
}
public sealed record MsqBatchStage(int Seq, string Op, IReadOnlyList<MsqBatchSite> Sites, string Block, string? Counter=null,
    MsqBatchSite? Departure = null, IReadOnlyList<MsqBatchSite>? Triggers = null, string? HuntGroupCounter = null)
{
    public IReadOnlyList<MsqWildTarget>? Objectives { get; init; }
    internal MsqRide? Ride { get; init; }
    internal bool NeedsSubdueItem => Op=="kill" && Sites.Any(s=>s.Enemy!.SubdueItem>0);
    // Starting a timed report must not enable the ordinary wait action at 255.
    public IReadOnlyList<MsqBatchSite>? WaitTargets() =>
        Op=="kill" ? Triggers?.Where(t=>t.EventAction>0).ToArray() :
        Op=="complete" && Seq==255 && Sites is [{EventAction:>0}] ? Sites : ActionTargets("wait");
    // A client can interact with a trigger. Only the field simulation may credit an enemy.
    public IReadOnlyList<MsqBatchSite>? ActionTargets(string action) =>
        action=="remount" ? Ride?.Lender is {} npc ? [npc] : null : Op switch
        {
            "kill" => action == (Triggers is [{Kind:"npc"}] ? "talk" : "interact") ? Triggers : null,
            "mixed" when action is "wait" or "talk" => Sites.Where(t=>(t.EventAction>0)==(action=="wait")).ToArray(),
            "mixed" => null,
            _ => action == Op ? Sites : null
        };
}
public sealed record MsqBatchRoute(QuestDef Definition, int[] Checks, int[] Clears, IReadOnlyList<MsqBatchStage> Steps);

public sealed partial class ExpansionQuestTrials
{
    // Share the pinned level curve and its baseline check with the existing expansion routes.
    internal static QuestExpTable BatchExperience(string client, QuestExpTable? baseline) =>
        ReadExperience(client, baseline);
}

/// <summary>
/// Projects a fixed set of source rows into the existing quest journal. A projection never
/// spawns an actor, grants a reward, authorizes a map or fabricates a completed objective.
/// The host must check the actual site and current character at each operation.
/// </summary>
public sealed partial class MsqBatchCatalog
{
    public const string IndexHash = "2aabeb589e5aedbc602e5f52187043b0346825a7a155611e6a5edf8235334af3";
    // Independent of the compiler. Comma-separated IDs in the published MSQ order
    // for the 724 remaining entries at ef63ec79. A replacement cannot expand the set.
    private const string MembershipHash = "742a1c659d8b3c56f438b0ba5b1dc0188ff70b8867e625132d60d8d4eca085ba";
    internal const int DedicatedEscort = 66726;
    private static readonly (string Version, int Count)[] Volumes =
        [("2x",22), ("3x",126), ("4x",148), ("5x",152), ("6x",152), ("7x",124)];
    private static readonly UTF8Encoding Strict = new(false, true);
    internal const string Category142 = "戰鬥精英和魔法導師（除設限特職）";

    public static bool Enabled =>
        Environment.GetEnvironmentVariable("OF_MSQ_BATCH") == "1" &&
        Environment.GetEnvironmentVariable("OF_EXPANSION_TERRAIN") == "1" &&
        Environment.GetEnvironmentVariable("OF_SCENES_NEW") == "1" &&
        Environment.GetEnvironmentVariable("OF_E27_EXPANSION_NPCS") == "1";

    public QuestCatalog Catalog { get; }
    public IReadOnlyDictionary<int, MsqBatchRoute> Routes { get; }

    private MsqBatchCatalog(QuestCatalog catalog, Dictionary<int, MsqBatchRoute> routes)
    {
        Catalog = catalog;
        Routes = new ReadOnlyDictionary<int, MsqBatchRoute>(routes);
    }

    public static MsqBatchCatalog Attach(QuestCatalog original, string project, Func<int, bool> served,
        ItemCatalog items, Action<string> say)
    {
        if (!Enabled) return new(original, []);
        try
        {
            var data = Child(Path.GetFullPath(project), "data");
            var client = Child(data, "original-client");
            var directory = Child(Child(client, "quests"), "msq-batch");
            var routes = ReadBatch(directory, original, items);
            _ = Child(client, "e27-level-cap");
            var experience = ExpansionQuestTrials.BatchExperience(client, original.QuestExp);
            var catalog = original.WithIsolatedTrials(routes.Values.Select(r => r.Definition).ToArray(), experience);
            // Map presence is a diagnostic here. It can change and must be rechecked at dispatch.
            var offers = routes.Values.Count(r => r.Steps[0].Op == "accept" && served(r.Steps[0].Sites[0].Territory));
            say($"MSQ BATCH registered={routes.Count} offersOnServedMaps={offers} dedicated={DedicatedEscort}");
            return new(catalog, routes);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidDataException
            or JsonException or InvalidOperationException or KeyNotFoundException or FormatException
            or OverflowException or ArgumentException)
        {
            // Nothing is attached until every volume, reward and prerequisite has passed.
            var reason = e is InvalidDataException ? e.Message : e.GetType().Name;
            say($"MSQ BATCH disabled ({reason})");
            return new(original, []);
        }
    }

    private static Dictionary<int, MsqBatchRoute> ReadBatch(string directory, QuestCatalog original, ItemCatalog items)
    {
        using var index = Verified(directory, "index", IndexHash, 4096);
        var header = index.RootElement;
        Shape(header, "schema", "count", "versions");
        var parts = header.GetProperty("versions");
        Need(Number(header, "schema") == 1 && Number(header, "count") == 724 &&
            parts.GetArrayLength() == Volumes.Length, "invalid index");
        var result = new Dictionary<int, MsqBatchRoute>();
        var ordered = new List<int>(724);
        var lastOrder = -1;
        for (var i = 0; i < Volumes.Length; i++)
        {
            var (version, count) = Volumes[i];
            var entry = parts[i];
            Shape(entry, "version", "count", "sha256");
            Need(Text(entry, "version") == version && Number(entry, "count") == count, "invalid volume");
            using var file = Verified(directory, version, Text(entry, "sha256"), 2_000_000);
            var volume = file.RootElement;
            Shape(volume, "schema", "version", "quests");
            var quests = volume.GetProperty("quests");
            Need(Number(volume, "schema") == 1 && Text(volume, "version") == version &&
                quests.GetArrayLength() == count, "invalid quest list");
            foreach (var row in quests.EnumerateArray())
            {
                var id = Number(row, "id");
                var order = Number(row, "order");
                Need(id is >= 65536 and <= 99999 && order > lastOrder && order < 1035, "invalid scenario order");
                ordered.Add(id);
                lastOrder = order;
                var route = Parse(row, id, items);
                if (id == DedicatedEscort)
                {
                    Need(route.Steps.All(s => s.Op == "blocked" && s.Block == "reserved-escort"), "escort collision");
                    continue;
                }
                Need(original.Find(id) is null && result.TryAdd(id, route), $"duplicate quest {id}");
            }
        }
        var membership = string.Join(',', ordered.Select(x => x.ToString(CultureInfo.InvariantCulture)));
        Need(result.Count == 723 && Digest(membership) == MembershipHash, "invalid batch membership");
        var seen = new HashSet<int>();
        foreach (var id in ordered)
        {
            if (result.TryGetValue(id, out var route))
                Need(route.Definition.Previous.All(p => !result.ContainsKey(p) || seen.Contains(p)), "cyclic prerequisite");
            seen.Add(id);
        }
        return result;
    }

    private static MsqBatchRoute Parse(JsonElement row, int id, ItemCatalog items)
    {
        Shape(row, "id", "order", "name", "level", "category", "previous", "checks", "clears", "steps", "rewards");
        string name = Text(row, "name");
        int level = Number(row, "level");
        Need(!string.IsNullOrWhiteSpace(name) && name.Length <= 128 && level is >= 50 and <= 100 &&
            Number(row, "category") == 142, $"quest identity {id}");
        var previous = Ints(row, "previous");
        var checks = Ints(row, "checks");
        var clears = Ints(row, "clears");
        Need(previous.Length is >= 1 and <= 3 && previous.All(v => v is >= 65536 and <= 99999 && v != id) &&
            previous.SequenceEqual(previous.Order()), $"prerequisites {id}");
        Need(id switch { 66992 => checks is [66990,66991], 70127 => checks is [65955], _ => checks.Length == 0 },
            $"active exclusions {id}");
        Need(id == 65899 ? clears is [59,60,61] : clears.Length == 0, $"historical clears {id}");
        var entries = row.GetProperty("steps");
        int n = entries.GetArrayLength();
        Need(n is >= 2 and <= 256, $"stage count {id}");
        var stages = entries.EnumerateArray().Select((value, i) => Stage(value, i == n - 1 ? 255 : i, id)).ToArray();
        MsqRide.Attach(id,stages);
        foreach (var step in stages.Where(s=>s.Op=="arrival" && s.Departure==null && s.Sites[0].Move!=null && s.Sites[0].Signal==null))
            Need(step.Seq==1 && stages[0].Sites.SingleOrDefault()?.Territory==step.Sites[0].Move!.Territory,
                "entry must return to the origin");
        var deliveries=DeliveryBalances(stages);
        var issuer = stages[0].Sites.SingleOrDefault();
        var receiver = stages[^1].Sites.SingleOrDefault();
        ValidateWild(stages,receiver);
        // The original manifest cannot represent live capture. Bind the report
        // only to its reviewed predecessor and leave unrelated blocks intact.
        if(id==69957 && stages is [{Seq:0,Op:"accept"},{Seq:1,Op:"talk"},
            {Seq:2,Block:"kill"},{Seq:255,Block:"site-report-handover",Sites.Count:0}])
        {
            receiver=new("npc",1039998,8960221,961,new(206.063f,20.562f,629.153f),
                [13,14,15],[],true,EventItem:2003233);
            stages[^1]=new(255,"complete",[receiver],"");
        }
        var spent = stages.Where(s=>s.Sites.Any(t=>t.ConsumeItem>0)).ToArray();
        var probes = stages.Where(s=>s.Op=="probe").ToArray();
        bool instrumentTrade=probes.Length!=0 && receiver is { EventItem:>0 };
        if(instrumentTrade)
        {
            // GetEventItems changes the lamp's journal field when the stone
            // becomes available. Its marker is separate from the search area.
            Need(id==68022 && spent.Length==0 && stages is [
                   {Op:"accept",Sites:[{Instance:6830040}]},
                   {Op:"talk",Sites:[{Instance:6830086, Actor:1019978}]},
                   {Op:"probe",Sites:[{Instance:6980248,Scenes:[7],Signal:{ProbeItem:2002243,Radius:9}}]},
                   {Op:"wait",Sites:[{Instance:6830082,Actor:2007920,EventAction:2,Scenes:[13,14]}]},
                   {Op:"complete",Sites:[{Instance:6830086,Actor:1019978,Scenes:[19,20],EventItem:2002095,HeldFrom:255}]}]
                && stages.All(s=>s.Counter==null && s.Departure==null && s.Sites is [
                    {Territory:613,Picker:null,Flag:null,Move:null,Pickup:null,Units:0,Clips.Length:0}])
                && stages[2].Sites[0].Position==stages[3].Sites[0].Position
                && stages[1].Sites[0].Position==stages[4].Sites[0].Position,
                "invalid tool and pickup relationship");
        }
        else if(probes.Length!=0)
            Need(probes.Length==1 && probes[0].Sites is [{Signal:{Radius:15}}] && spent.Length==0 &&
                stages.All(s=>s.Counter==null && s.Departure==null &&
                s.Op is "accept" or "talk" or "probe" or "wait" or "complete" &&
                s.Sites.All(t=>t.EventItem==0 && t.Picker==null)), "ambiguous carried event item");
        if (spent.Length!=0)
            Need(spent.Length==1 && spent[0].Sites.Count==1 &&
                stages.All(s=>s.Op is "accept" or "talk" or "complete" && s.Counter==null &&
                    s.Departure==null && s.Sites.All(t=>t.EventItem==0)), "ambiguous consumable lifetime");
        var selections = stages.Where(s=>s.Sites.Any(t=>t.Picker!=null)).ToArray();
        if (selections.Length>0)
        {
            var use = selections[0];
            var first = use.Sites[0].Picker;
            Need(selections.Length==1 && first!=null && spent.Length==0 && use.Counter!=first.Counter &&
                use.Sites.All(t=>t.Picker is {} p && p.Item==first.Item && p.Counter==first.Counter &&
                    p.From==first.From && t.Flag!=first.Counter) &&
                use.Sites.SelectMany(t=>t.Scenes).Distinct().Count()==use.Sites.Sum(t=>t.Scenes.Length) &&
                stages.All(s=>s.Op is "accept" or "talk" or "interact" or "arrival" or "wait" or "complete" &&
                    s.Departure==null && s.Sites.All(t=>t.EventItem==0) &&
                    (s.Seq<first.From || s.Seq>=use.Seq || s.Counter==null)), "ambiguous selection inventory");
        }
        if (receiver is { HeldFrom: > 0 })
            Need(stages.Any(s => s.Seq == receiver.HeldFrom) &&
                stages.All(s => s.Op != "blocked" && (s.Seq < receiver.HeldFrom ||
                    s.Departure==null && s.Op!="kill" && (s.Counter==null || s.Seq==receiver.HeldFrom &&
                    (receiver.Pickup!=null || s.Counter=="UI8AL" && s.Op=="talk" &&
                        s.Sites.All(t=>t.Flag==null))))), "ambiguous report item start");
        var rewards = Rewards(row.GetProperty("rewards"), items, stages[^1].Op == "blocked");
        // Reuse the normal journal's target flags, including its collision and completion rules.
        var targetRows = stages.Where(s => s.Sites.Any(t => t.Flag != null))
            .Select(s => new QvSeq(s.Seq, s.Sites.Select(t=>t.Flag).Distinct().Count()==s.Sites.Count ?
                "per-target" : "mixed", "ok", s.Sites.Select(t =>
                    new QvTarget(t.Flag!, t.Kind, t.Actor, t.Flag!, s.Sites.Count(peer=>peer.Flag==t.Flag),
                        null, 0)).ToArray(), [], [])).ToArray();
        if(id==68844 && stages is [{Seq:0},{Seq:1,Block:"kill"},{Seq:255,Block:"site-report-handover"}])
        {
            receiver=new("npc",1027655,7803868,816,new(-424.647f,60.464f,490.093f),
                [11,12],[],false,EventItem:2002535);
            stages[^1]=new(255,"complete",[receiver],"");
        }
        if(id==70461 && stages is [{Seq:0},{Seq:1},{Seq:2},{Seq:3,Block:"kill"},
            {Seq:4,Block:"deliver-item"},{Seq:5,Block:"scene-unbound"},{Seq:255,Op:"complete"}])
        {
            stages[4]=new(4,"deliver",[new("npc",1047356,10443232,1190,new(-226.124f,0.809f,74.388f),
                [35,36],[],false,EventItem:2003508)],"");
            stages[5]=new(5,"talk",[new("npc",1046979,10443308,1190,new(-156.648f,15.936f,-311.015f),
                [42],[],false)],"");
        }
        if(id==67150 && stages is [{Seq:0},{Seq:1,Block:"objective-quantity"},{Seq:2,Op:"talk"},
            {Seq:3,Block:"kill"},{Seq:4,Block:"deliver-item"},{Seq:255,Op:"complete"}])
        {
            stages[1]=new(1,"talk",[
                new("npc",1011928,5802613,398,new(73.204f,-49.196f,-139.04f),[7],[],false),
                new("npc",1011929,5802616,398,new(70.848f,-49.241f,-141.558f),[8],[],false),
                new("npc",1011930,5802668,398,new(81.51f,-49.236f,-150.035f),[9],[],false)],"","UI8AL");
            stages[4]=new(4,"deliver",[new("npc",1011931,5802670,398,new(56.851f,-49.922f,-135.908f),
                [27,28],[],false,EventItem:2001579)],"");
        }
        if(id==68847 && stages is [{Seq:0},{Seq:1,Block:"kill"},{Seq:2,Block:"deliver-item"},{Seq:255,Op:"complete"}])
            stages[2]=new(2,"deliver",[new("npc",1029017,7921732,816,new(-645f,35.862f,-223.09f),
                [13],[],false,EventItem:2002573)],"");
        var def = new QuestDef(id, name, level, Category142, 0, previous, "all",
            issuer is { Kind: "npc" } ? issuer.Actor : 0, receiver is { Kind: "npc" } ? receiver.Actor : 0,
            stages.Select(Projection).ToArray(), rewards)
        {
            IsTrial = true, BatchRoute = true, BatchItemFrom = receiver?.HeldFrom ?? 0,
            BatchCarryUntil = instrumentTrade ? probes[0].Seq : probes.Length==1 ? 255 : spent.Length == 1 ? spent[0].Seq : 0,
            BatchPicker = selections.SingleOrDefault(), BatchDeliveries = deliveries,
            IssuerTerritory = issuer?.Territory ?? 0, ReceiverTerritory = receiver?.Territory ?? 0,
            Vars = targetRows.Length == 0 ? null : new QvQuest(id, false, false, targetRows),
            InstanceCfcIds = clears
        };
        Need(targetRows.All(s => QuestVars.Collision(def, s) == null), "target flag collision");
        return new(ExpansionDutySteps.Bind(def,stages), checks, clears, stages);
    }

    // One virtual stack spans the entire handover chain. The UI field is
    // sequence-specific, but the total also includes all later recipients.
    private static IReadOnlyDictionary<int,MsqDeliveryBalance>? DeliveryBalances(MsqBatchStage[] stages)
    {
        var withItems=stages.Where(s=>s.Sites.Any(t=>t.EventItem>0)).ToArray();
        if (stages[^1].Sites.SingleOrDefault() is { Pickup: {} pickup } report)
        {
            var source=stages.SingleOrDefault(s=>s.Seq==pickup.Seq);
            Need(withItems.Length==1 && pickup.Seq==report.HeldFrom && pickup.Seq is >=1 and <255 &&
                source!=null && source.Counter!=null && source.Counter!=pickup.Field &&
                source.Sites.All(s=>s.Flag!=pickup.Field) && pickup.Total is >0 and <=15 &&
                pickup.Start>=0 && pickup.Start<pickup.Total, "invalid collection start");
            bool named=pickup.Instance!=0;
            Need(named ? pickup.Field=="UI8CL" && pickup.Total==1 && pickup.Start==0 &&
                    source!.Op=="talk" && source.Sites.Count(t=>t.Instance==pickup.Instance)==1 :
                    pickup.Field=="UI8BH" && source!.Op=="wait" && source.Counter=="UI8AL" &&
                    source.Sites.Count+pickup.Start==pickup.Total, "invalid collection quantity");
            return stages.Where(s=>s.Seq>=pickup.Seq).ToDictionary(s=>s.Seq,
                s=>s.Seq==pickup.Seq ? new MsqDeliveryBalance(pickup.Field,pickup.Start,-1,pickup.Instance) :
                    new MsqDeliveryBalance("UI8BH",pickup.Total,0));
        }
        if (!withItems.Any(s=>s.Sites.Any(t=>t.Units>0)))
        {
            Need(withItems.Length<=1, "ambiguous event item lifecycle");
            return null;
        }
        var first=withItems[0].Sites[0];
        var last=withItems[^1].Seq;
        var total=withItems.Sum(s=>s.Sites.Sum(t=>t.Units));
        Need(first.HeldFrom>=1 && first.HeldFrom<=withItems[0].Seq && last<255 && total is >0 and <=15 &&
            stages.All(s=>s.Op is "accept" or "talk" or "deliver" or "complete" && s.Departure==null &&
                (s.Op=="deliver" || s.Counter==null)) &&
            withItems.All(s=>s.Op=="deliver" && s.Sites.All(t=>t.Units==first.Units &&
                t.EventItem==first.EventItem && t.HeldFrom==first.HeldFrom &&
                t.QuantityField==s.Sites[0].QuantityField && t.QuantityField!=t.Flag &&
                (s.Sites.Count==1 ? t.Flag==null : t.Flag!=null && s.Counter==""))),
            "ambiguous delivery inventory");
        var result=new Dictionary<int,MsqDeliveryBalance>();
        foreach (var s in stages.Where(s=>s.Seq>=first.HeldFrom && s.Seq<=last))
        {
            var trade=s.Op=="deliver";
            var field=trade ? s.Sites[0].QuantityField! : "UI8BH";
            result.Add(s.Seq,new(field,total,trade ? first.Units : 0));
            if (trade) total-=first.Units*s.Sites.Count;
        }
        Need(total==0, "incomplete delivery inventory");
        return result;
    }

    private static MsqBatchStage Stage(JsonElement value, int seq, int quest)
    {
        bool linkedTrip=(quest,seq) is (69183,4) or (69318,1);
        if (linkedTrip && Text(value,"op")!="blocked")
            Need(value.TryGetProperty("departure",out _) && Text(value,"op")==(quest==69183?"arrival":"talk"),
                "missing linked departure");
        if (Text(value,"op")=="wild") return Wild(value,seq);
        bool counted = value.TryGetProperty("counter", out _);
        bool passage = value.TryGetProperty("departure", out var departure);
        bool triggered = value.TryGetProperty("triggers",out var triggers);
        if (triggered)
        {
            Need(Text(value,"op") == "kill","triggers require enemies");
            if (value.TryGetProperty("huntGroupCounter",out _))
                Shape(value,"seq","op","sites","block","triggers","huntGroupCounter");
            else Shape(value,"seq","op","sites","block","triggers");
        }
        else if (passage) Shape(value, "seq", "op", "sites", "block", "departure");
        else if (counted) Shape(value, "seq", "op", "sites", "block", "counter");
        else Shape(value, "seq", "op", "sites", "block");
        var op = Text(value, "op");
        var sites = value.GetProperty("sites");
        var block = Text(value, "block");
        Need(Number(value, "seq") == seq, "missing or duplicate stage");
        Need(!passage || op is "arrival" or "talk" or "complete", "departure without destination");
        if (op == "blocked")
        {
            Need(!counted && !string.IsNullOrWhiteSpace(block) && sites.GetArrayLength() == 0, "invalid closed stage");
            return new(seq, op, [], block);
        }
        if (op == "kill")
        {
            Need(!counted && !passage && block.Length == 0 && seq is >0 and <255, "invalid encounter stage");
            var hunt=Hunt(seq,sites);
            if (!triggered)
            {
                Need(!hunt.NeedsSubdueItem && hunt.Sites.All(s=>s.Enemy is {Scene:>0} e && e.Counter!="UI8BL"),"unexpected range hunt counter");
                return hunt;
            }
            Need(triggers.GetArrayLength() is >=1 and <=4,"invalid encounter trigger count");
            var objects=triggers.EnumerateArray().Select(t=>
                Site(t,Text(t,"kind")=="npc" ? "talk" : "interact",seq,trigger:true)).ToArray();
            var meter=value.TryGetProperty("huntGroupCounter",out _) ? Text(value,"huntGroupCounter") : null;
            var groups=hunt.Sites.GroupBy(s=>s.Enemy!.Range).ToDictionary(g=>g.Key,g=>g.ToArray());
            var restrained=hunt.Sites.Where(s=>s.Enemy!.SubdueItem>0).ToArray();
            Need(restrained.Select(s=>s.Enemy!.SubdueItem).Distinct().Count()<=1 &&
                restrained.All(s=>groups[s.Enemy!.Range].Length==1 && objects.Any(t=>
                    t.Instance==s.Enemy.Range && t.Kind=="eobj" && t.EventAction==50)),
                "unbound subdue action");
            var fields=groups.Values.Select(g=>g[0].Enemy!.ProgressCounter).Where(f=>f.Length>0)
                .Concat(objects.Select(t=>t.SearchCounter).OfType<string>()).ToArray();
            Need((objects.Length==1 ? meter==null : meter=="UI8AH") &&
                objects.Count(t=>t.SearchCounter==null)==groups.Count &&
                objects.Select(t=>t.Actor).Distinct().Count()==objects.Length &&
                objects.Select(t=>t.Instance).Distinct().Count()==objects.Length &&
                objects.SelectMany(t=>t.Scenes).Distinct().Count()==objects.Sum(t=>t.Scenes.Length) &&
                fields.Distinct().Count()==fields.Length, "ambiguous encounter triggers");
            foreach (var t in objects)
            {
                bool contact=t.Kind=="npc" && objects.Length==1 && t.Scenes is [>0] && t.EventAction==0;
                bool watch=objects.Length==1 && t is {Kind:"eobj",EventAction:56,Scenes:[],SearchCounter:null};
                Need((contact || watch || t.Kind=="eobj" && t.Scenes is [>0,_] && t.Scenes[1]==t.Scenes[0]+1) &&
                    t.Territory==hunt.Sites[0].Territory && t.Clips.Length==0 && !t.Fade && t.Move==null &&
                    t.Picker==null && t.Signal==null && t.SnipeScene==0 && hunt.Sites.All(s=>s.Instance!=t.Instance),
                    "invalid encounter contact");
                if (t.SearchCounter!=null)
                    Need(!groups.ContainsKey(t.Instance),"search cannot also spawn enemies");
                else
                    Need(groups.TryGetValue(t.Instance,out var group) && group.All(s=>
                        s.Enemy is { Radius:6 } e && e.Center==t.Position && (watch
                        ? e is {Scene:-1, Counter:"", Wave:1, SubdueItem:0}
                        : e.Scene==t.Scenes[^1]) &&
                        (t.EventAction>0 || e.Wave==1 && (contact || e.Counter.Length>0 || objects.Length==1 && group.Length==2))),
                        "unbound encounter trigger");
            }
            return hunt with {Triggers=Array.AsReadOnly(objects),HuntGroupCounter=meter};
        }
        var counter = counted ? Text(value,"counter") : null;
        Need(block.Length == 0 && (counted ? sites.GetArrayLength() is >= 2 and <= 5 &&
            counter is "" or "UI8AL" or "UI8AH" && op is "talk" or "interact" or "deliver" or "wait" or "mixed" or "say" :
            sites.GetArrayLength() == 1 && op != "mixed") &&
            (seq switch { 0 => op == "accept", 255 => op == "complete", _ => op is "talk" or "interact" or "wait" or "arrival" or "deliver" or "mixed" or "say" or "probe" }),
            "unsupported stage");
        var all = sites.EnumerateArray().Select(site => Site(site,
            op=="mixed" ? (site.TryGetProperty("eventAction",out _) ? "wait" : "talk") : op, seq,passage)).ToArray();
        // A rescue group shares one nibble, but retains per-instance credits.
        bool rescue=op=="mixed" && counter=="" && all.All(t=>t.Kind=="npc") &&
            all.Any(t=>t.EventAction==26) && all.Any(t=>t.EventAction==0) &&
            all.GroupBy(t=>t.Flag).Count()>1 &&
            all.All(t=>t.EventAction==26 || t.EventAction==0 && t.Scenes.Length==1) &&
            all.GroupBy(t=>t.Flag).All(g=>g.Count()==1 || g.All(t=>t.EventAction==26));
        // Two independent objectives can each require two different instances.
        // Per-actor flags in a single objective must still be distinct.
        bool survey=op=="mixed" && counter=="" && all.Length==4 &&
            all.Count(t=>t is {Kind:"npc",Flag:"UI8AL",EventAction:0})==2 &&
            all.Count(t=>t is {Kind:"eobj",Flag:"UI8BH",EventAction:7 or 54})==2;
        if (op=="mixed")
            Need((all.Length>=3 || all.Any(t=>t is {Kind:"npc",Flag:"UI8AL"}) &&
                    all.Any(t=>t is {Kind:"eobj",Flag:"UI8BH",EventAction:54})) &&
                all.All(t=>t.Flag!=null && !t.Fade && t.Clips.Length==0) &&
                (rescue || (survey || counter=="UI8AH") && all.Any(t=>t.Kind=="npc") && all.Any(t=>t.Kind=="eobj") &&
                    all.All(t=>t.Kind=="npc" ? t.Scenes is [>0] && t.EventAction==0 :
                        t.Scenes is [>0,_] && t.Scenes[1]==t.Scenes[0]+1 && (survey || t.EventAction is 2 or 31 or 41 or 54))) &&
                all.SelectMany(t=>t.Scenes).Distinct().Count()==all.Sum(t=>t.Scenes.Length),
                "invalid mixed objective");
        if (op=="wait" && all.Any(t=>t.Kind=="npc"))
            Need(counted
                ? counter=="UI8AL" && all.All(t=>t.Kind=="npc" && t.EventAction is 35 or 72 &&
                    t.EventAction==all[0].EventAction && !t.Fade) &&
                    all.SelectMany(t=>t.Scenes).Distinct().Count()==2*all.Length
                : all[0].EventAction!=35 || all[0].Fade, "ambiguous rescue interaction");
        if (counted)
            Need(all.Select(s => s.Actor).Distinct().Count() == all.Length &&
                all.Select(s => s.Instance).Distinct().Count() == all.Length &&
                all.All(s => s.Territory == all[0].Territory && s.Move == null), "ambiguous objective targets");
        if(op=="say")
            Need((!counted || counter=="UI8AL") && all.Select(t=>t.Signal!.Bit).Order()
                .SequenceEqual(Enumerable.Range(1,all.Length)) &&
                all.Select(t=>t.Signal!.Phrase).Distinct().Count()==1 &&
                all.Select(t=>t.Scenes[0]).Distinct().Count()==all.Length, "ambiguous speech contacts");
        if (counter == "" || all.Any(t => t.Flag != null))
            Need(counted && (op is "talk" or "wait" or "mixed" || op=="deliver" && all.All(t=>t.Units>0) || op=="interact" && all.All(t=>t.Picker!=null)) && all.All(t => t.Flag != null && t.Flag != counter) &&
                (rescue || survey || all.Select(t => t.Flag).Distinct().Count() == all.Length), "invalid target flags");
        if (counted && op == "deliver")
            Need(all.Select(s => s.EventItem).Distinct().Count() == 1 &&
                all.All(s => (!s.Fade || s.Units>0 && s.Fade==all[0].Fade) && s.Clips.Length == 0 && s.Scenes.Length == 2) &&
                all.SelectMany(s => s.Scenes).Distinct().Count() == 2 * all.Length,
                "ambiguous trade recipients");
        var from = passage ? Site(departure, "depart", seq) : null;
        if (from != null)
        {
            var to = all[0];
            // Some scripts reserve intervening scenes for bystanders, or continue to a third zone.
            bool bystanders = quest==69183 && seq==4 &&
                from is {Actor:1030333,Instance:7937220,Territory:813,Scenes:[30],Fade:false,Move:{Pop:7954162}} &&
                to is {Actor:5020000,Instance:10810334,Territory:818,Scenes:[24],Clips:[24],Fade:false,Move:null};
            bool onward = quest==69318 && seq==1 && op=="talk" &&
                from is {Actor:1030533,Instance:8049587,Territory:819,Scenes:[10],Fade:true,Move:{Pop:8011414}} &&
                to is {Actor:1033888,Instance:8370933,Territory:844,Scenes:[3],Clips:[],Fade:true,Move:{Territory:351,Pop:8401635}} &&
                sites[0].TryGetProperty("prompt",out var onwardPrompt) && onwardPrompt.GetString()=="normal";
            Need(!linkedTrip || bystanders || onward, "wrong linked departure");
            Need(from.Territory != to.Territory && from.Move?.Territory == to.Territory &&
                (op == "arrival" ? (bystanders || from.Scenes[0] == to.Scenes[^1] + 1 ||
                    from.Scenes[0] == to.Scenes[^1] + 2 && to is {Scenes:[_],Fade:false,Move:null} &&
                    to.Clips.SequenceEqual(to.Scenes)) &&
                    (to.Move == null || to.Move.Territory == from.Territory) &&
                    (!to.Fade || to.Move != null || to.Scenes.Length == 2)
                : onward || op == "talk" && to.Fade && to.Scenes.Length == 2 && to.Scenes[1] == to.Scenes[0]+1 &&
                    from.Scenes[0] == to.Scenes[1]+1 && to.Clips is [var last] && last == to.Scenes[1] &&
                    to.Move?.Territory == from.Territory ||
                  op == "complete" && to is {Fade:false, Move:null, Scenes:[_,_], Clips:[var end]} &&
                    end == to.Scenes[1] && from.Scenes[0] > end ||
                  op == "complete" && to.Scenes.Length == 3 && to.Clips is [var film] && film == to.Scenes[0] &&
                    from.Scenes[0] > to.Scenes[^1] && to.Move?.Territory == from.Territory ||
                  to.Scenes.Length == 1 && from.Scenes[0] > to.Scenes[0] &&
                    (to.Move == null && (from.Fade || from.Scenes[0] >= to.Scenes[0] + 2 &&
                        (op == "talk" || op == "complete" && !to.Fade && to.Clips.Length==0)) ||
                     from.Scenes[0] == to.Scenes[0] + 1 &&
                     (to.Clips.SequenceEqual(to.Scenes) || op=="talk" && to is
                        {Fade:true, Clips:[], Actor:1013183, Instance:5861241, Territory:428, Scenes:[4],
                         Move:{Territory:418, Pop:5827491}} && from is {Actor:1011223, Instance:5820725,
                         Move:{Pop:5821838}}) &&
                        (op == "complete" && to.Move == null || op == "talk" && to.Move?.Territory == from.Territory))),
                "departure and arrival disagree");
        }
        else if (op == "arrival" && all[0].Signal==null)
            Need(all[0].Move==null || all[0].Scenes.Length==1 &&
                seq==1 && all[0].Fade && all[0].Move!.Territory!=all[0].Territory, "passage without guide");
        return new(seq,op,all,block,counter,from);
    }

    private static MsqBatchStage Hunt(int seq, JsonElement sites)
    {
        static Vector3 Point(JsonElement v)
        {
            Need(v.GetArrayLength() == 3, "invalid encounter coordinates");
            var p = new Vector3(v[0].GetSingle(), v[1].GetSingle(), v[2].GetSingle());
            Need(Math.Abs(p.X)<100000 && Math.Abs(p.Y)<100000 && Math.Abs(p.Z)<100000, "invalid encounter coordinates");
            return p;
        }
        var group = new List<MsqBatchSite>();
        Need(sites.GetArrayLength() is >= 1 and <= 8, "invalid encounter size");
        foreach (var s in sites.EnumerateArray())
        {
            Shape(s,"kind","actor","instance","territory","position","scenes","clips","fade","enemy");
            int actor=Number(s,"actor"), row=Number(s,"instance"), zone=Number(s,"territory");
            Need(Text(s,"kind")=="enemy" && actor is >0 and <1000000 && row>0 && zone>0 &&
                !s.GetProperty("fade").GetBoolean() && Ints(s,"scenes").Length==0 && Ints(s,"clips").Length==0 &&
                group.All(a => a.Instance!=row && a.Territory==zone), "ambiguous encounter");
            var e=s.GetProperty("enemy");
            string[] fields=["nameId","name","model","scale","yaw","range","center","radius","counter","scene","wave"];
            bool human=e.TryGetProperty("human",out var type) && type.GetBoolean();
            if (e.TryGetProperty("appearance",out var look))
            {
                fields=[..fields,"appearance"];
                string[] keys=["modelChara","scale","modelType","npcEquip","main","off","gear"];
                bool custom=Number(look,"modelType")==1;
                Shape(look,custom ? [..keys,"bnpcCustomize","customize26"] : keys);
                Need(Number(look,"modelChara")==Number(e,"model") &&
                    look.GetProperty("scale").GetSingle()==e.GetProperty("scale").GetSingle() &&
                    (custom || !human && Number(look,"modelType")==2) && Number(look,"npcEquip")>0 &&
                    look.GetProperty("main").TryGetUInt64(out _) && look.GetProperty("off").TryGetUInt64(out _) &&
                    look.GetProperty("gear").GetArrayLength()==10 &&
                    look.GetProperty("gear").EnumerateArray().All(p=>p.TryGetUInt64(out _)) &&
                    (!custom || Number(look,"bnpcCustomize")>0 && look.GetProperty("customize26").GetArrayLength()==26 &&
                        look.GetProperty("customize26").EnumerateArray().All(v=>v.TryGetByte(out _))),
                    "invalid encounter appearance");
            }
            bool subdue=e.TryGetProperty("subdueItem",out _);
            if (subdue) fields=[..fields,"subdueItem","subdueCounter"];
            Shape(e,human ? [..fields,"human"] : fields);
            var info=new MsqBatchEnemy(Number(e,"nameId"),Text(e,"name"),Number(e,"model"),
                e.GetProperty("scale").GetSingle(),e.GetProperty("yaw").GetSingle(),Number(e,"range"),
                Point(e.GetProperty("center")),e.GetProperty("radius").GetSingle(),Text(e,"counter"),
                Number(e,"scene"),Number(e,"wave"),human,subdue ? Number(e,"subdueItem") : 0,
                subdue ? Text(e,"subdueCounter") : null);
            Need(!subdue || human && info.SubdueItem is >=2_000_000 and <3_000_000 &&
                 info.SubdueCounter is "UI8BL" or "UI8CH" && info.Counter=="" && info.Wave==1,
                 "invalid subdue action");
            Need(info.NameId>0 && !string.IsNullOrWhiteSpace(info.Name) && info.Name.Length<=128 &&
                (human ? info.Model==0 : info.Model>0) && info.Scale is >0 and <=10 && Math.Abs(info.Yaw)<=Math.Tau &&
                info.Range>0 && info.Radius is >0 and <=100 && info.Counter is "" or "UI8AL" or "UI8BH" or "UI8BL" &&
                info.Scene is (-1 or >0 and <=65535) && info.Wave is >=1 and <=8, "invalid encounter identity");
            group.Add(new("enemy",actor,row,zone,Point(s.GetProperty("position")),[],[],false,Enemy:info));
        }
        foreach (var range in group.Select(s=>s.Enemy!).GroupBy(e=>e.Range))
        {
            var first=range.First();
            Need(range.All(e=>e.Center==first.Center && e.Radius==first.Radius && e.Counter==first.Counter &&
                    e.Scene==first.Scene) && range.Select(e=>e.Wave).Distinct().Order()
                    .SequenceEqual(Enumerable.Range(1,range.Max(e=>e.Wave))), "inconsistent encounter waves");
        }
        return new(seq,"kill",group.AsReadOnly(),"");
    }

    private static MsqBatchSite Site(JsonElement valueSite, string op, int seq, bool passage = false, bool trigger = false)
    {
        string[] keys = ["kind", "actor", "instance", "territory", "position", "scenes", "clips", "fade"];
        MsqBatchLanding? move = null;
        if (valueSite.TryGetProperty("move", out var landing))
        {
            Need(seq == 0 ? op == "accept" : op is "talk" or "interact" or "wait" or "depart" or "complete" or "arrival" or "deliver",
                "invalid movement stage");
            keys = [..keys, "move"];
            Shape(landing,"territory","pop","position","yaw");
            var point3 = landing.GetProperty("position");
            Need(point3.GetArrayLength() == 3, "invalid landing position");
            var feet = new Vector3(point3[0].GetSingle(), point3[1].GetSingle(), point3[2].GetSingle());
            move = new(Number(landing,"territory"),Number(landing,"pop"),feet,landing.GetProperty("yaw").GetSingle());
            Need(move.Pop > 0 && move.Territory > 0 && Math.Abs(move.Yaw) <= Math.Tau &&
                Math.Abs(feet.X) < 100_000 && Math.Abs(feet.Y) < 100_000 && Math.Abs(feet.Z) < 100_000,
                "invalid landing");
        }
        string? flag = null;
        if (valueSite.TryGetProperty("flag", out var marker))
        {
            keys = [..keys, "flag"];
            flag = marker.GetString();
            Need((op is "talk" or "wait" or "deliver" || op=="interact" && valueSite.TryGetProperty("selectItem",out _)) && flag is "UI8AL" or "UI8AH" or "UI8BL" or "UI8BH" or "UI8CL" or "UI8CH",
                "invalid target flag");
        }
        var kind = Text(valueSite, "kind");
        bool nativeAim = valueSite.TryGetProperty("snipeScene", out _);
        int snipeScene = nativeAim ? Number(valueSite,"snipeScene") : 0;
        if (nativeAim) keys = [..keys, "snipeScene"];
        bool repeatedAim = nativeAim && valueSite.TryGetProperty("snipeAgain", out _);
        int again = repeatedAim ? Number(valueSite,"snipeAgain") : 0;
        if (repeatedAim) keys = [..keys, "snipeAgain"];
        bool consume = valueSite.TryGetProperty("consumeItem",out _);
        int consumed = consume ? Number(valueSite,"consumeItem") : 0;
        if (consume)
        {
            keys = [..keys,"consumeItem"];
            Need(op=="talk" && kind=="npc" && nativeAim && consumed is >= 2_000_000 and <3_000_000 &&
                move==null && !passage && flag==null, "invalid consumable");
        }
        bool prompted = valueSite.TryGetProperty("prompt", out var prompt);
        if (prompted) keys = [..keys, "prompt"];
        bool prelude = valueSite.TryGetProperty("rewardScene", out var reward);
        if (prelude) keys = [..keys, "rewardScene"];
        bool trade = op == "complete" && valueSite.TryGetProperty("eventItem", out _);
        if (trade) keys = [..keys, "eventItem", "heldFrom"];
        MsqBatchPickup? pickup=null;
        if (trade && valueSite.TryGetProperty("collectSeq",out _))
        {
            keys=[..keys,"collectSeq","collectStart","tradeCount"];
            bool one=valueSite.TryGetProperty("collectInstance",out _);
            if (one) keys=[..keys,"collectInstance","collectField"];
            pickup=new(Number(valueSite,"collectSeq"),Number(valueSite,"collectStart"),Number(valueSite,"tradeCount"),
                one ? Number(valueSite,"collectInstance") : 0, one ? Text(valueSite,"collectField") : "UI8BH");
            Need(!one || pickup.Instance>0 && pickup.Field=="UI8CL", "invalid item station");
        }
        int[]? tradeItems = null;
        if (op=="complete" && valueSite.TryGetProperty("tradeItems",out _))
        {
            keys = [..keys,"tradeItems"];
            tradeItems=Ints(valueSite,"tradeItems");
            Need(!trade && prelude && !prompted && !passage && move==null && tradeItems.Length is 1 or 2 &&
                tradeItems.All(t=>t is >=2_000_000 and <3_000_000),"invalid field trade");
        }
        MsqBatchPicker? picker = null;
        if (valueSite.TryGetProperty("selectItem",out _))
        {
            keys = [..keys,"selectItem","selectScene","selectFrom","selectCounter"];
            picker = new(Number(valueSite,"selectItem"),Number(valueSite,"selectScene"),
                Number(valueSite,"selectFrom"),Text(valueSite,"selectCounter"));
            Need(op is "talk" or "interact" && !trade && !prompted && !prelude && !nativeAim &&
                !passage && move==null && picker.Item is >=2_000_000 and <3_000_000 &&
                picker.From>=1 && picker.From<=seq && picker.Counter is "UI8BH" or "UI8CH",
                "invalid selection");
        }
        var split=op=="deliver" && valueSite.TryGetProperty("tradeCount",out _);
        if (split) keys=[..keys,"tradeCount","tradeCounter","heldFrom"];
        int units=split ? Number(valueSite,"tradeCount") : 0;
        var field=split ? Text(valueSite,"tradeCounter") : null;
        Need(!split || units is >=1 and <=15 && field is "UI8BH" or "UI8CH" or "UI8DH",
            "invalid delivery quantity");
        MsqSignal? signal=null;
        if(op=="say")
        {
            keys=[..keys,"sayRadius","sayText","sayMode","sayHint","sayBit"];
            signal=new(valueSite.GetProperty("sayRadius").GetSingle(),Text(valueSite,"sayText"),
                Number(valueSite,"sayBit"),Number(valueSite,"sayHint"));
            Need(signal.Radius==1 && Text(valueSite,"sayMode")=="include" && signal.Hint>0 &&
                signal.Phrase is {Length:>0 and <=80} && !string.IsNullOrWhiteSpace(signal.Phrase) &&
                !signal.Phrase.Any(char.IsControl), "invalid quest phrase");
        }
        if(op=="probe")
        {
            keys=[..keys,"radius","probeItem"];
            signal=new(valueSite.GetProperty("radius").GetSingle(),ProbeItem:Number(valueSite,"probeItem"));
            Need(signal.Radius==(signal.ProbeItem==2002243 ? 9 : 15) && signal.ProbeItem is >=2_000_000 and <3_000_000, "invalid quest instrument");
        }
        bool cylinder=op=="arrival" && valueSite.TryGetProperty("halfHeight",out _);
        if (cylinder)
        {
            keys=[..keys,"radius","halfHeight"];
            signal=new(valueSite.GetProperty("radius").GetSingle(),HalfHeight:valueSite.GetProperty("halfHeight").GetSingle());
            Need(!passage && signal.Radius is >=1 and <=145 && signal.HalfHeight is >=1 and <=100,
                "invalid event cylinder");
        }
        bool timedReward = op == "complete" && valueSite.TryGetProperty("eventAction", out _);
        bool timedTrigger = trigger && valueSite.TryGetProperty("eventAction", out _);
        string? searchCounter=null;
        if (trigger && valueSite.TryGetProperty("searchOnly",out var search))
        {
            searchCounter=Text(valueSite,"searchCounter");
            Need(search.GetBoolean() && timedTrigger && searchCounter is "UI8AL" or "UI8BH","invalid search counter");
            keys = [..keys,"searchOnly","searchCounter"];
        }
        bool timed = timedReward || timedTrigger || op=="wait";
        Shape(valueSite, timed ? [..keys, "eventAction"] : op == "deliver" ? [..keys, "eventItem"] : keys);
        var eventItem = op == "deliver" || trade ? Number(valueSite, "eventItem") : tradeItems?[0] ?? 0;
        var heldFrom = trade || split ? Number(valueSite, "heldFrom") : 0;
        var eventAction = timed ? Number(valueSite, "eventAction") : 0;
        Need(!timed || MsqWaitTicket.DurationSeconds(eventAction)>0 && (!timedTrigger || eventAction is 50 or 56), "invalid wait");
        var actor = Number(valueSite, "actor");
        var instance = Number(valueSite, "instance");
        var territory = Number(valueSite, "territory");
        Need((op == "arrival" ? kind == "arrival" && actor == (cylinder ? 5_000_000 : 5_020_000) :
              op == "probe" ? kind=="probe" && actor==5_010_000 :
            kind == "npc" && actor is >= 1_000_000 and < 2_000_000 && op != "interact" &&
                (op != "wait" || eventAction is 26 or 35 or 53 or 72) ||
            kind == "eobj" && actor is >= 2_000_000 and < 3_000_000 && op != "talk" && eventAction is not (26 or 35 or 72) && (eventAction!=53 || valueSite.GetProperty("scenes").GetArrayLength()==3)) &&
            instance > 0 && territory > 0, "invalid actor");
        var point = valueSite.GetProperty("position");
        Need(point.GetArrayLength() == 3, "invalid position");
        var pos = new Vector3(point[0].GetSingle(), point[1].GetSingle(), point[2].GetSingle());
        Need(float.IsFinite(pos.X) && float.IsFinite(pos.Y) && float.IsFinite(pos.Z), "invalid coordinate");
        var scenes = Ints(valueSite, "scenes");
        var clips = Ints(valueSite, "clips");
        bool watch=timedTrigger && eventAction==56;
        Need((watch ? kind=="eobj" && seq>0 && scenes.Length==0 && clips.Length==0 : scenes.Length > 0) &&
            scenes.All(n => n is >= 0 and <= ushort.MaxValue) &&
            (seq != 0 || scenes[0] == 0) && scenes.Where(clips.Contains).SequenceEqual(clips), "invalid scene plan");
        var site = new MsqBatchSite(kind, actor, instance, territory, pos, scenes, clips,
            valueSite.GetProperty("fade").GetBoolean(), eventAction, eventItem, move, heldFrom, Flag:flag, SnipeScene:snipeScene, TradeItems:tradeItems, ConsumeItem:consumed, Picker:picker, Units:units, QuantityField:field, Pickup:pickup, Signal:signal, SnipeAgain:again, SearchCounter:searchCounter);
        if (seq==0 && scenes.Length>3)
            Need(kind=="npc" && actor==1047521 && instance==10306962 && territory==1189 &&
                scenes is [0,1,2,3] && clips is [3] && site.Fade &&
                move is {Territory:1189,Pop:10307193},"invalid offer continuation");
        if(signal!=null && !cylinder)
            Need(move==null && !site.Fade && scenes is [>0] && (op=="probe" ?
                clips.Length==0 : scenes[0]==signal.Hint+1 && (clips.Length==0 || clips.SequenceEqual(scenes))),
                "invalid action scene");
        bool pair = scenes is [> 0, _] && scenes[1] == scenes[0]+1;
        bool lastFilm = clips.Length == 1 && clips[0] == scenes[^1];
        if (!trigger && eventAction is 20 or 56)
            Need(op=="wait" && kind=="eobj" && move==null && !prompted && (eventAction==20
                ? scenes is [>0] && lastFilm && !site.Fade : pair && clips.Length==0 && site.Fade),
                "invalid concluding inspection");
        bool three = scenes is [>0, _, _] && scenes[1] == scenes[0]+1 && scenes[2] == scenes[1]+1;
        if (picker!=null)
            Need(clips.Length==0 && (site.Fade ? three : pair) && scenes[0]==picker.Scene,
                "selection scene mismatch");
        bool reportReturn = passage && op == "complete" && prelude && three && site.Fade && !prompted &&
            !trade && move != null && clips.Length == 1 && clips[0] == scenes[0];
        bool reportTravel = prelude && three && site.Fade && move != null && prompted &&
            clips.Length == 1 && clips[0] == scenes[1];
        if (kind=="npc" && op=="wait")
            Need(pair && move==null && (eventAction==35 || site.Fade==(eventAction==53)) && clips.Length==0 && !prompted &&
                (eventAction==26 ? flag!=null && !site.Fade : flag==null),
                "invalid timed NPC interaction");
        if (repeatedAim)
            Need(!consume && op=="interact" && kind=="eobj" && scenes is [>0, _, _, _, _] &&
                scenes.SequenceEqual(Enumerable.Range(scenes[0],5)) && scenes[1]==snipeScene && scenes[3]==again &&
                clips.Length==0 && site.Fade && move==null, "invalid second aim sequence");
        else if (nativeAim)
            Need((consume || op == "interact" && kind == "eobj") && three && scenes[1] == snipeScene &&
                (lastFilm && !site.Fade && move?.Territory == territory ||
                 clips.Length==0 && site.Fade && move==null), "invalid aim sequence");
        if (move != null && op is "accept" or "deliver")
            Need(kind == "npc" && (lastFilm || split && pair && site.Fade && clips.Length==0 && move.Territory!=territory ||
                op == "accept" && scenes is [0,1] &&
                site.Fade && clips.Length == 0 && move.Territory != territory), "invalid movement after offer or delivery");
        if (prompted)
        {
            bool normal = prompt.GetString() == "normal";
            Need(op switch {
                "talk" => kind == "npc" && (pair && lastFilm && (normal || prompt.GetString() == "flag") ||
                          normal && three && site.Fade && move != null &&
                              (lastFilm || clips.Length == 0 && move.Territory == territory) ||
                          scenes is [> 0] && !site.Fade && clips.Length == 0 &&
                              (normal && move == null || prompt.GetString()=="direct" && move != null) ||
                          normal && clips.Length == 0 && site.Fade &&
                          (scenes is [> 0] && move != null || pair && move == null)),
                "wait" => normal && (eventAction==12 && site.Fade ||
                          eventAction is 12 or 13 && pair && lastFilm && move!=null) && scenes.Length is 2 or 3 &&
                          scenes.SequenceEqual(scenes.Order()) && (clips.Length == 0 || lastFilm),
                "complete" => normal && prelude && (pair && lastFilm || reportTravel ||
                    three && site.Fade && move==null && clips.Length==1 && clips[0]==scenes[1]),
                _ => false
            }, "invalid scene confirmation");
        }
        if (trade)
            Need(prelude && !prompted && (pair || three && lastFilm && !site.Fade && pickup==null)
                && eventItem is >= 2_000_000 and < 3_000_000 &&
                heldFrom is >= 1 and <= 255, "invalid report item");
        bool previewLanding = prelude && !prompted && !trade && pair &&
            clips.Length == 1 && clips[0] == scenes[0] && move?.Territory == territory;
        if (timedReward)
            Need(prelude && reward.GetInt32()==scenes[^1] && site.Fade && !passage && !prompted && !trade &&
                (kind=="eobj" && eventAction==1 && move?.Territory==territory && lastFilm &&
                    scenes is [>0,_,_,_] && scenes.SequenceEqual(Enumerable.Range(scenes[0],4)) ||
                 kind=="npc" && eventAction==26 && move==null && pair && clips.Length==0),
                "invalid timed reward");
        else if (prelude)
            Need(op == "complete" && kind == "npc" && (move == null || prompted || reportReturn || previewLanding ||
                 !trade && !site.Fade && three && clips.Length==1 && clips[0]==scenes[1] && move.Territory==territory ||
                 !trade && pair && (site.Fade && clips.Length == 0 ||
                    !site.Fade && lastFilm && move.Territory==territory)) &&
                reward.GetInt32() == scenes[^1] && (pair && (clips.Length == 0 || lastFilm || previewLanding ||
                    !trade && !prompted && !site.Fade && clips.Length==1 && clips[0]==scenes[0]) ||
                reportReturn || three && (clips.Length == 1 && clips[0] == scenes[1] ||
                    (trade || tradeItems!=null) && lastFilm && !site.Fade ||
                    tradeItems!=null && clips.Length==0)), "invalid report prelude");
        else if (op == "complete")
            Need(scenes is [> 0] || scenes is [> 0, _] && scenes[1] == scenes[0] + 1 &&
                clips.Contains(scenes[1]), "invalid reward continuation");
        if (op == "complete" && move != null)
            Need(timedReward && move.Territory == territory ||
                 kind == "npc" && (move.Territory == territory || reportTravel || reportReturn ||
                 !prelude && !site.Fade && pair && lastFilm), "invalid post-reward landing");
        if (op == "depart")
            Need(kind == "npc" && move != null && scenes is [> 0] && clips.Length == 0, "invalid departure");
        if (split) Need(pair && clips.Length==0 && heldFrom>=1 && heldFrom<seq,
            "invalid delivery sequence");
        if (op == "deliver")
            Need(kind == "npc" && eventItem is >= 2_000_000 and < 3_000_000 &&
                scenes.Length is 2 or 3 && scenes[0] > 0 && scenes[1] == scenes[0] + 1 &&
                (scenes.Length == 2 ? clips.Length == 0 || !site.Fade && lastFilm :
                    !site.Fade && scenes[2] == scenes[1] + 1 && lastFilm), "invalid handover");
        if (cylinder)
            Need(scenes is [>0] && (move==null
                ? !site.Fade && clips.Length==0
                : move.Territory==territory && (site.Fade ? clips.Length==0 : clips.SequenceEqual(scenes))),
                "invalid event range scene");
        else if (op == "arrival")
            Need(scenes is [> 0] && (site.Fade ? clips.Length == 0 : move == null && clips.SequenceEqual(scenes)) ||
                pair && site.Fade && move == null && clips.Length == 1 && clips[0] == scenes[0], "invalid arrival");
        return site;
    }

    private static QuestStepDef Projection(MsqBatchStage stage)
    {
        if (stage.Op == "wild") return new(stage.Seq,"batch-wild",[],[]){WildTargets=stage.Objectives};
        if (stage.Op == "kill")
        {
            var objects=stage.Triggers?.Where(t=>t.Kind=="eobj").ToArray() ?? [];
            var npcs=stage.Triggers?.Where(t=>t.Kind=="npc").Select(t=>t.Actor).ToArray() ?? [];
            return new(stage.Seq,"batch-kill",npcs,[])
            {
                BatchHunt=stage,
                TargetEobjs=objects.Select(t=>t.Actor).ToArray(),
                TargetEobjPlacements=objects.Select(t=>(t.Actor,t.Instance)).ToHashSet()
            };
        }
        if (stage.Op is "blocked" or "arrival" or "probe") return new(stage.Seq, stage.Op, [], []);
        if (stage.Op=="mixed")
        {
            var objects=stage.Sites.Where(s=>s.Kind=="eobj").ToArray();
            return new(stage.Seq, "batch-mixed", stage.Sites.Where(s=>s.Kind=="npc").Select(s=>s.Actor).ToArray(), [])
            {
                Qty=stage.Sites.Count, TodoCounter=string.IsNullOrEmpty(stage.Counter) ? null : stage.Counter,
                TargetEobjs=objects.Select(s=>s.Actor).ToArray(),
                TargetEobjPlacements=objects.Select(s=>(s.Actor,s.Instance)).ToHashSet()
            };
        }
        var site = stage.Sites[0];
        var type = stage.Op switch { "complete" => "report", "interact" => "interact-eobj", "wait" => "wait-at-location", _ => stage.Op };
        var actors = stage.Sites.Select(s => s.Actor).ToArray();
        var qty = stage.Counter == null ? 0 : actors.Length;
        return site.Kind == "npc" ? new(stage.Seq, type, actors, []) {Qty=qty,TodoCounter=string.IsNullOrEmpty(stage.Counter) ? null : stage.Counter} :
            new QuestStepDef(stage.Seq, type, [], [])
            {
                Qty=qty, TodoCounter=string.IsNullOrEmpty(stage.Counter) ? null : stage.Counter,
                TargetEobjs = actors,
                TargetEobjPlacements = stage.Sites.Select(s => (s.Actor,s.Instance)).ToHashSet()
            };
    }

    private static QuestRewardDef Rewards(JsonElement value, ItemCatalog items, bool reportBlocked)
    {
        Shape(value, "gil", "expFactor", "items", "optional", "block");
        QuestRewardItemDef[] Map(string key)
        {
            var grants = value.GetProperty(key).EnumerateArray().Select(row =>
            {
                Shape(row, "id", "count", "hq");
                var id = Number(row, "id");
                var count = Number(row, "count");
                var hq = row.GetProperty("hq").GetBoolean();
                Need(id > 0 && count > 0 && items.Find(id) is { } item && (!hq || item.CanHq),
                    $"unknown reward {id}");
                return new QuestRewardItemDef(id, count) { Hq = hq };
            }).ToArray();
            Need(grants.Select(i => i.ItemId).Distinct().Count() == grants.Length, "duplicate reward");
            return grants;
        }
        var reward = new QuestRewardDef(value.GetProperty("gil").GetInt64(), Number(value, "expFactor"),
            Map("items"), Map("optional"));
        Need(reward.Gil is >= 0 and <= 10_000 && reward.ExpFactor is >= 0 and <= 400 &&
            reward.Items.Count <= 4 && reward.OptionalItems.Count <= 5, "invalid reward");
        if (Text(value, "block").Length != 0)
            Need(reportBlocked && reward.Gil == 0 && reward.ExpFactor == 0 &&
                reward.Items.Count == 0 && reward.OptionalItems.Count == 0, "unsafe blocked reward");
        return reward;
    }

    private static string Child(string directory, string name)
    {
        var folder = new DirectoryInfo(Path.Combine(directory, name));
        Need(folder.Exists && !folder.Attributes.HasFlag(FileAttributes.ReparsePoint), "missing or linked batch directory");
        return folder.FullName;
    }

    private static JsonDocument Verified(string directory, string stem, string hash, int cap)
    {
        // Every stem comes from this assembly. The manifest cannot choose a file path.
        var file = new FileInfo(Path.Combine(directory, stem + ".json"));
        Need(file.Exists && file.Length > 0 && file.Length <= cap &&
            !file.Attributes.HasFlag(FileAttributes.ReparsePoint), "missing, linked or oversized index");
        using var stream = file.Open(FileMode.Open, FileAccess.Read, FileShare.Read);
        Need(stream.Length == file.Length, "changed index size");
        var bytes = new byte[checked((int)file.Length)];
        stream.ReadExactly(bytes);
        string raw = Strict.GetString(bytes).Replace("\r\n", "\n", StringComparison.Ordinal);
        Need(raw.EndsWith('\n') && !raw.EndsWith("\n\n", StringComparison.Ordinal) && !raw.Contains('\r') &&
            Digest(raw) == hash, $"unrecognized index {stem}");
        return JsonDocument.Parse(raw);
    }

    private static string Digest(string text) =>
        Convert.ToHexString(SHA256.HashData(Strict.GetBytes(text))).ToLowerInvariant();
    private static int Number(JsonElement row, string key) => row.GetProperty(key).GetInt32();
    private static string Text(JsonElement row, string key) =>
        row.GetProperty(key).GetString() ?? throw new InvalidDataException("missing text");
    private static int[] Ints(JsonElement row, string key)
    {
        var ids = row.GetProperty(key).EnumerateArray().Select(i => i.GetInt32()).ToArray();
        Need(ids.Distinct().Count() == ids.Length, "duplicate identifier");
        return ids;
    }
    private static void Shape(JsonElement row, params string[] keys)
    {
        // Require every key exactly once. Also reject duplicate JSON names and unrecognized keys.
        Need(row.EnumerateObject().Count() == keys.Length && keys.All(k => row.TryGetProperty(k, out _)),
            "unknown fields");
    }
    private static void Need(bool valid, string error)
    {
        if (!valid) throw new InvalidDataException(error);
    }
}
