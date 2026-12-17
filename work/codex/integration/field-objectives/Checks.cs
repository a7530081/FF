global using System.Numerics;
global using System.Text.Json;
global using System.Text.Json.Nodes;
global using Reimagined.Combat;
global using Reimagined.Runs;
global using Reimagined.Server;
global using Reimagined.OriginalFront;
global using Death = Reimagined.Server.FieldWorlds.FieldDeath;
using System.Text.Json.Serialization;
using System.Security.Cryptography;

internal sealed partial class FieldObjectives
{
    private const int Supply=67121, Patrol=67128;
    private const string Selection="OF_EXPANSION_QUEST_TRIAL";
    private const string Routes="67121,67122,67127,67128,67129";
    private const string Prefix="xq-field-objectives-";
    private const string SupplyFlag="OF_HW_SUPPLY_397", PatrolFlag="OF_HW_PATROL_401";
    private static readonly string[] Common=["OF_E27_EXPANSION_NPCS","OF_SCENES_NEW","OF_QUEST_VARS"];
    private static readonly string[] Trade=[SupplyFlag,"OF_QUEST_ALLOW_HANDOVER","OF_QUEST_ITEM_RECEIPTS"];
    private static readonly string[] PatrolFlags=[PatrolFlag,"OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_EVENT_ENEMIES"];
    private static readonly JsonSerializerOptions Json=new(JsonSerializerDefaults.Web) {
        Converters={new JsonStringEnumConverter(JsonNamingPolicy.CamelCase)} };
    private readonly string root, output, mirror;
    private readonly bool smoke;
    private readonly SkillCatalog jobs;
    private readonly StarterData starter;
    private readonly ItemCatalog items;
    private readonly QuestCatalog original;
    private readonly EncounterSettings kit;
    private readonly TerritoryCatalog maps;
    private readonly Dictionary<int,Site[]> plans;
    private readonly ExpansionQuestBridge expansion;
    private readonly QuestCatalog book;
    private readonly List<object> results=[];
    private readonly List<object> events=[];
    private int checks, serial, reloads, payouts, refusals, credits, fullBags;
    private string label="setup";
    private static void Set(string name,string? value)=>Environment.SetEnvironmentVariable(name,value);
    private static int Main(string[] args)
    {
        try
        {
            if (args.Length!=3 || args[2] is not ("smoke" or "all"))
                throw new ArgumentException("Use check.ps1");
            new FieldObjectives(Path.GetFullPath(args[0]),Path.GetFullPath(args[1]),args[2]=="smoke").Run();
            return 0;
        }
        catch(Exception error) { Console.Error.WriteLine(error); return 1; }
    }
    private void Check(bool condition,string message)
    {
        if (!condition) throw new InvalidDataException($"{label}: {message}");
        checks++;
    }
    private T Read<T>(string relative)=>JsonSerializer.Deserialize<T>(File.ReadAllBytes(Path.Combine(root,relative)),Json)!;
    private FieldObjectives(string root,string scratch,bool smoke)
    {
        this.root=root;
        this.smoke=smoke;
        string leaf=Path.GetFileName(scratch);
        if (Path.GetDirectoryName(scratch)!=Path.Combine(root,"work","e27","suite","results") ||
            !leaf.StartsWith(Prefix,StringComparison.Ordinal) || !Guid.TryParseExact(leaf[Prefix.Length..],"N",out _) ||
            Directory.Exists(Path.Combine(scratch,"synthetic")))
            throw new ArgumentException("Fresh isolated directory required");
        output=Directory.CreateDirectory(Path.Combine(scratch,"synthetic")).FullName;
        mirror=Path.Combine(output,"static");
        foreach (string flag in Common.Concat(Trade).Concat(PatrolFlags).Append("OF_QUEST_EMOTE")) Set(flag,"1");
        Set(Selection,Routes);
        maps=LoadMaps();
        jobs=JobData.LoadManifest(Path.Combine(root,"data/jobs"));
        items=ItemCatalog.Load(Path.Combine(root,"data/original-client/items/items.json"));
        starter=StarterData.Load(root);
        original=QuestCatalog.Load(Path.Combine(root,"data/original-client/quests/playable.json"));
        kit=new EncounterSettings([Read<EncounterSet>("config/dungeons/totorak-study.json")],
            fieldRoutes:Read<EncounterSet[]>("config/travel/field-hunts.json"),
            questEquipment:jobs.NativeItems.Where(item=>item.Slot!=null).Select(item=>item.AsEquipment()));
        plans=Read<Plan>("work/codex/integration/expansion-quest/plans.json").Quests
            .Where(q=>q.QuestId is Supply or Patrol or 67122 or 67127 or 67129)
            .ToDictionary(q=>q.QuestId,q=>q.Steps);
        Check(plans.Count==5,"Missing approved routes");
        Check(FieldWorlds.ReviewedSupplyDataset(root)!=null,"Missing reviewed candidate dataset");
        expansion=ExpansionQuestBridge.Attach(original,root,Served,Console.WriteLine,items,true);
        book=expansion.Catalog;
        Check(book.Quests.Count==original.Quests.Count+5 && plans.Keys.All(id=>book.Find(id)!=null && expansion.Contains(id)),
            "Incomplete route registration");
        Gates();
        foreach(int prior in new[]{67120,67126})
        {
            // Isolated prerequisites only. All target and follow-up quests use unmodified definitions.
            Check(book.Find(prior)==null && expansion.Contains(prior),"Re-evaluate fixture prerequisite "+prior);
            book=book.WithIsolatedTrial(new QuestDef(prior,"fixture",1,"",0,[],"all",11,12,
                [new(0,"accept",[11],[]),new(255,"report",[12],[])],new(0,0,[],[])){IsTrial=true});
        }
    }
    private sealed record Plan(QuestPlan[] Quests);
    private sealed record QuestPlan(int QuestId,Site[] Steps);
    private sealed record Site(int Seq,string Op,int Npc,int Eobj,int Instance,int Territory,float[]? Position,int[]? Scenes)
    {
        internal Vector3 Point=>Position is [var x,var y,var z] ? new(x,y,z) : throw new InvalidDataException(Op);
    }
    private bool Served(int zone)=>maps.FieldMaps.ContainsKey(zone);
    private TerritoryCatalog LoadMaps()
    {
        // Do not construct a catalog against the live project root. Copy only the two reviewed
        // static map packs plus their independent geometry index and combat settings.
        const string prefix="state/conversion-cache/territories/";
        foreach(string rel in new[]{TerritoryCatalog.ServedIndexPath,TerritoryCatalog.GeometryGatePath,
            prefix+"r2f1/collision/collision.rcol",prefix+"r2f1/scene/markers.json",
            prefix+"a2f1/collision/collision.rcol",prefix+"a2f1/scene/markers.json",
            "config/travel/field-hunts.json",FieldMonsterHpTable.RelativePath,FieldMonsterHpV3.RelativePath,
            MonsterSkillTable.RelativePath})
        {
            var from=Path.Combine(root,rel);
            var to=Path.Combine(mirror,rel);
            Directory.CreateDirectory(Path.GetDirectoryName(to)!);
            File.Copy(from,to);
            using var src=File.OpenRead(from);
            using var dst=File.OpenRead(to);
            Check(SHA256.HashData(src).SequenceEqual(SHA256.HashData(dst)),"Static input mismatch: "+rel);
        }
        var catalog=TerritoryCatalog.Load(mirror,eager:false);
        Check(catalog.FieldMaps.Count==2 && catalog.Map(397)?.BgName=="r2f1" &&
            catalog.Map(401)?.BgName=="a2f1","Expected only 397 and 401");
        Check(FieldMonsterHpV3.For(mirror)!=null,"Missing HP model");
        return catalog;
    }
    private void Gates()
    {
        void Probe(string reason,bool supply,bool patrol,bool ready=true,Func<int,bool>? available=null)
        {
            var bridge=ExpansionQuestBridge.Attach(original,root,available??Served,_=>{},items,ready);
            Check((bridge.Catalog.Find(Supply)!=null)==supply && (bridge.Catalog.Find(Patrol)!=null)==patrol,
                "Unexpected field registration: "+reason);
        }
        Set(Selection,null);
        Probe("empty",false,false);
        Set(Selection,"67121,67128,67128");
        Probe("duplicate",false,false);
        Set(Selection,"67121,67128");
        Probe("no candidate",false,true,false);
        Probe("missing 401",true,false,available:z=>z==397);
        Probe("missing 397",false,true,available:z=>z==401);
        foreach (string flag in Common.Concat(Trade).Concat(PatrolFlags))
        {
            Set(flag,null);
            Probe(flag,PatrolFlags.Contains(flag),Trade.Contains(flag));
            Set(flag,"1");
        }
        Set("OF_QUEST_VARS_COMPLETE","first");
        Probe("first only",true,false);
        Set("OF_QUEST_VARS_COMPLETE",null);
        Set(Selection,Routes);
        Probe("both",true,true);
        Check(original.Find(Supply)==null && original.Find(Patrol)==null,"Original catalog changed");
        foreach (int id in new[]{Supply,Patrol})
        {
            var quest=book.Find(id)!;
            Check(quest.IsTrial && quest.Level==50 && quest.Previous.SequenceEqual([id-1]) &&
                  quest.Steps.Select(s=>s.Seq).SequenceEqual([0,1,2,255]),"Quest shape "+id);
            Check(quest.Rewards.Items.Count==0 && quest.Rewards.Gil==(id==Supply?545:658) &&
                  quest.Rewards.ExpFactor==400 && quest.Rewards.OptionalItems.Select(i=>i.ItemId).SequenceEqual(Options(id)) &&
                  quest.Rewards.OptionalItems.All(i=>i.ItemId==5825 ? i.Count==5 && !i.Hq : i.Count==1 && i.Hq),
                  "Unexpected reward "+id);
        }
    }
    private static int[] Options(int quest)=>quest==Supply ? [10803,10887,10929,5825] : [10824,10908,10950,5825];
    private void Run()
    {
        int[][] orders=[[1,2,4],[1,4,2],[2,1,4],[2,4,1],[4,1,2],[4,2,1]];
        for(int index=0;index<(smoke?1:4);index++) Scenario(Supply,index,[]);
        for(int index=0;index<(smoke?1:orders.Length);index++) Scenario(Patrol,index,orders[index]);
        var result=new { status="verified-offline-only", mode=smoke?"smoke":"all", checks, refusals, credits,
            payouts, fullBags, reloads, results, events };
        File.WriteAllText(Path.Combine(output,"summary.json"),JsonSerializer.Serialize(result,new JsonSerializerOptions { WriteIndented=true }));
        Console.WriteLine($"PASS offline only: {checks} checks, {credits} field credits, {payouts} payouts, {reloads} reloads");
    }
}
