using System.Numerics;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Reimagined.Runs;

public sealed record UnlockRouteStep(int Seq,string Op,int Npc,int Instance,int Territory,Vector3 Position,
    int[] Scenes,int EventItem,int Item);
public sealed record UnlockRoute(QuestDef Definition, IReadOnlyList<UnlockRouteStep> Steps);

/// <summary>
/// Existing, opt-in, inventory-backed unlock conversations. Stages are derived from the original
/// quest log. No second persistence store for either the event items or entitlement.
/// </summary>
public sealed class UnlockRouteTrials
{
    private UnlockRouteTrials(QuestCatalog original) => Catalog=original;
    public QuestCatalog Catalog { get; private set; }
    private readonly Dictionary<int,UnlockRoute> routes=[];
    public IReadOnlyDictionary<int,UnlockRoute> Routes => routes;
    private const string Manifest="b940541250fa80495e8223ee143392d645616c067c23b2d7b6672877c168a897";
    private static readonly Dictionary<int,string> Reviewed=new()
    {
        [66957]="01250ac56078fa8f8bde0deb430dcb996db6ef768c8daf09d5b5b69b956eda2d",
        [68553]="25cc39905d0d3c7138d42e8683c221dc1f8833f31ca1a7a812a0ab490f1c7902",
        [66235]="610cafb60fb2e173e378c1393dfb767f8778ea50b22c0c7d93c116f9be95b22b"
    };

    public static bool Ready => QuestVars.On && QuestVars.SeedOn &&
        Environment.GetEnvironmentVariable("OF_QUEST_ALLOW_HANDOVER")=="1" &&
        Environment.GetEnvironmentVariable("OF_E27_GLAMOUR")=="1" &&
        Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1";

    public static int Alternative(int id) => id switch { 66957=>68553, 68553=>66957, _=>0 };
    public static bool Blocked(QuestDef q,ClientQuestLog log)
    {
        int other=Alternative(q.Id);
        return q.IsTrial && other!=0 && (log.Active.ContainsKey(other) || log.Completed.Contains(other));
    }

    // Called on the existing reward transaction's cloned inventory only. The caller commits the clone
    // after all reward additions succeed. Changing the same slot later must report only its final value.
    public static string? Settle(QuestDef q,ClientQuestLog log,bool paid,ClientInventory inv,
        Dictionary<(int,int),SlotChange> changed,InventoryRules rules)
    {
        if (!q.IsTrial || !Reviewed.ContainsKey(q.Id)) return null;
        if (paid || !Ready || Blocked(q,log) || !log.Active.TryGetValue(q.Id,out var progress) ||
            progress.Seq!=255 || progress.Counters.GetValueOrDefault("UI8BH")!=(q.Id==68553 ? 1 : 0))
            return "unlock-route-state";
        if (q.Rewards.Items.Any(i=>rules.Items.Find(i.ItemId)==null)) return "unlock-reward-missing";
        if (q.Id!=66235) return null;
        var source=inv.All().FirstOrDefault(v=>InvContainers.IsBag(v.Container) &&
            v.Stack is { ItemId:4745, Quantity:>0, Hq:false });
        if (source.Stack==null) return "unlock-juice-required";
        var consume=rules.Apply(inv,new("consume",source.Container,source.Slot,1,4745),null);
        if (!consume.Accepted) return "unlock-juice-unavailable";
        foreach (var c in consume.Changed) changed[(c.Container,c.Slot)]=c;
        return null;
    }

    public static UnlockRouteTrials Load(QuestCatalog original,string project,Func<int,bool> served,Action<string> say,
        ItemCatalog items)
    {
        var result=new UnlockRouteTrials(original);
        var raw=Environment.GetEnvironmentVariable("OF_UNLOCK_ROUTE_TRIAL");
        if (string.IsNullOrWhiteSpace(raw)) return result;
        var selection=new HashSet<int>();
        foreach (var token in raw.Split(',',StringSplitOptions.TrimEntries))
            if (token.Length!=5 || !token.All(char.IsAsciiDigit) || !int.TryParse(token,out int id) ||
                !Reviewed.ContainsKey(id) || !selection.Add(id))
            {
                say("UNLOCK ROUTE disabled: invalid or duplicate selection");
                return result;
            }
        if (!Ready)
        {
            say("UNLOCK ROUTE disabled: scenes, cosmetics, hand-over and quest vars with seeding required");
            return result;
        }
        try
        {
            var text=Read(Path.Combine(project,"work","codex","integration","unlock-routes","plans.json"));
            Verify(Manifest,text);
            using var doc=JsonDocument.Parse(text);
            foreach (var plan in doc.RootElement.GetProperty("quests").EnumerateArray())
            {
                var id=plan.GetProperty("questId").GetInt32();
                if (!selection.Contains(id)) continue;
                try
                {
                    Check(original.Find(id)==null && original.QuestExp!=null,"existing definition or missing quest EXP");
                    var route=Build(id,plan,Path.Combine(project,"data"),served,items);
                    result.Catalog=result.Catalog.WithIsolatedTrial(route.Definition);
                    result.routes.Add(id,route);
                    say($"UNLOCK ROUTE {id} isolated trial ready");
                }
                catch (Exception e) when (SourceError(e)) { say($"UNLOCK ROUTE {id} disabled: {Reason(e)}"); }
            }
        }
        catch (Exception e) when (SourceError(e))
        {
            say($"UNLOCK ROUTE disabled: {Reason(e)}");
            return new(original);
        }
        return result;
    }

    private static UnlockRoute Build(int id,JsonElement plan,string data,Func<int,bool> served,ItemCatalog items)
    {
        string client=Path.Combine(data,"original-client");
        string path=Path.Combine(client,"quests",plan.GetProperty("lane").GetString()!);
        string file=$"{id}.json";
        string definition=Read(Path.Combine(path,file));
        string scenes=Read(Path.Combine(path,"scenes",file));
        string source=Read(Path.Combine(data,"story","scenes",file));
        Verify(Reviewed[id],definition,scenes,source);
        using var defJson=JsonDocument.Parse(definition);
        var def=id==66957 ? defJson.RootElement : defJson.RootElement.GetProperty("definition");
        bool dye=id==66235;
        string evidence=Read(Path.Combine(client,dye ? "e27-open-dye" : "e27-open-glamour",
            dye ? "dye-table.json" : "glamour-dossier.json"));
        Verify(dye ? "09a068a4adbc48dd6491e7178b2b6150bb0f385c1020bf5b60106a7785dc0f43"
            : "b899c1b98b7825363692d4d05e12bc9df68813677c2dd8b90791a8604e936e17",evidence);
        using var dossier=JsonDocument.Parse(evidence);
        var row=dye ? dossier.RootElement.GetProperty("unlockQuest") :
            dossier.RootElement.GetProperty("quests").EnumerateArray().Single(v=>v.GetProperty("questId").GetInt32()==id);
        Check(def.GetProperty("questId").GetInt32()==id && def.GetProperty("level").GetInt32()==15 &&
            row.GetProperty("previousQuests").GetArrayLength()==0 && row.GetProperty("classJobCategory").GetProperty("id").GetInt32()==1 &&
            row.GetProperty("questLock").EnumerateArray().Select(v=>v.GetInt32()).SequenceEqual(dye?[]:[Alternative(id)]),
            "unlock prerequisites mismatch");
        Check(!dye || (row.GetProperty("requiredItem").GetProperty("item").GetInt32()==4745 && items.Find(4745)!=null),
            "ordinary trade item unavailable");
        var steps=new List<QuestStepDef>();
        var sites=new List<UnlockRouteStep>();
        foreach (var s in plan.GetProperty("steps").EnumerateArray())
        {
            int Number(string key)=>s.GetProperty(key).GetInt32();
            var site=new UnlockRouteStep(Number("seq"),s.GetProperty("op").GetString()!,Number("npc"),Number("instance"),
                Number("territory"),Position(s),s.GetProperty("scenes").EnumerateArray().Select(e=>e.GetInt32()).ToArray(),
                Number("eventItem"),Number("item"));
            Check(served(site.Territory),$"map {site.Territory} unavailable");
            CheckActor(client,id,site);
            var kind=site.Op switch { "hand-over"=>"deliver-item","complete"=>"report",_=>site.Op };
            steps.Add(new(site.Seq,kind,[site.Npc],[]));
            sites.Add(site);
        }
        var rewards=def.GetProperty("rewards");
        var fixedItems=rewards.GetProperty("items").EnumerateArray().Select(v=>
            new QuestRewardItemDef(v.GetProperty("itemId").GetInt32(),v.GetProperty("count").GetInt32())).ToArray();
        Check(fixedItems.All(i=>items.Find(i.ItemId)!=null && i.Count>0),"missing fixed reward");
        var prize=new QuestRewardDef(rewards.GetProperty("gil").GetInt64(),rewards.GetProperty("expFactor").GetInt32(),
            fixedItems,[]);
        // A single item is held during the actual hand-over sequence only. Do not carry it into
        // the next sequence, even when the optional legacy "keep" setting is in use.
        var trade=sites.Single(s=>s.EventItem!=0 || s.Item!=0);
        QvQuest? vars=dye ? null : new(id,false,false,
            [new(trade.Seq,"single","ok",[],[],[new(trade.EventItem,"UI8BH",1,1)])]);
        var quest=new QuestDef(id,def.GetProperty("name").GetString()!,15,
            def.GetProperty("requirements").GetProperty("categoryName").GetString()!,0,[],"all",
            sites[0].Npc,sites[^1].Npc,steps,prize)
        {
            IsTrial=true, Capabilities=["hand-over"], Vars=vars,
            IssuerTerritory=sites[0].Territory, ReceiverTerritory=sites[^1].Territory
        };
        return new(quest,sites);
    }

    private static void CheckActor(string client,int id,UnlockRouteStep site)
    {
        using var table=JsonDocument.Parse(Read(Path.Combine(client,"npcs",$"{site.Territory}.json")));
        var root=table.RootElement;
        var npc=root.GetProperty("npcs").EnumerateArray().Single(n=>n.GetProperty("instanceId").GetInt32()==site.Instance);
        var row=npc.GetProperty("levelRow");
        var policy=npc.GetProperty("spawn").GetProperty("policy").GetString();
        // The shared issuer has a gated layer for a later shop quest. The exact Quest handlers
        // independently name both unlocks. Never add a standing spawn or modify the layer table.
        var link=npc.GetProperty("handlers").EnumerateArray().Single(h=>h.GetProperty("kind").GetString()=="Quest" &&
            h.GetProperty("handlerId").GetInt32()==id && h.GetProperty("questId").GetInt32()==id);
        Check(root.GetProperty("territory").GetInt32()==site.Territory && npc.GetProperty("enpcBaseId").GetInt32()==site.Npc &&
            row.GetProperty("row").GetInt32()==site.Instance && row.GetProperty("territory").GetInt32()==site.Territory &&
            Vector3.Distance(site.Position,Position(npc))<0.02f && link.GetProperty("level").GetInt32()==15 &&
            link.GetProperty("role").GetString()==(site.Seq==1 ? "involved" : "issuer+target") &&
            (policy=="standing" || policy=="quest-gated" && id is 66235 or 68553 &&
                (site.Territory,site.Instance,site.Npc)==(140,4201198,1004990)), "NPC instance or quest handler mismatch");
    }
    private static Vector3 Position(JsonElement o)
    {
        var p=o.GetProperty("position");
        Check(p.GetArrayLength()==3,"invalid NPC coordinates");
        return new(p[0].GetSingle(),p[1].GetSingle(),p[2].GetSingle());
    }
    private static string Read(string path)
    {
        var f=new FileInfo(path);
        Check(f.Exists && f.Length is >0 and <=2_000_000 && !f.Attributes.HasFlag(FileAttributes.ReparsePoint),
            "missing, oversized or linked data");
        return File.ReadAllText(path,Encoding.UTF8).Replace("\r\n","\n",StringComparison.Ordinal);
    }
    private static void Verify(string fingerprint,params string[] content) =>
        Check(Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(string.Join('\0',content))))
            .Equals(fingerprint,StringComparison.OrdinalIgnoreCase),"unreviewed source change");
    private static void Check(bool ok,string reason)
    {
        if (!ok) throw new InvalidDataException(reason);
    }
    private static bool SourceError(Exception e) => e is IOException or InvalidDataException or UnauthorizedAccessException
        or JsonException or InvalidOperationException or FormatException or OverflowException or KeyNotFoundException;
    private static string Reason(Exception e) => e is InvalidDataException ? e.Message : e.GetType().Name;
}
