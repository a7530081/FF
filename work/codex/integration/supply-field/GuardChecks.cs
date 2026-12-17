using System.Numerics;
using System.Reflection;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.Geometry;
using Reimagined.Runs;
using Reimagined.Server;

internal static partial class SupplyField
{
    const string Switch = "OF_HW_SUPPLY_397";
    static readonly List<string> controls = [];
    static void Guard(bool ok,string label)
    {
        Check(ok,label);
        controls.Add(label);
    }

    // Only the isolated process changes the switch. Write fault samples under this run, never to project data.
    static void CheckSources(TerritoryMap map,JsonElement group)
    {
        var source=Path.GetFullPath(Path.Combine(Root,Spawn));
        List<FieldSpawn> Load(string path,TerritoryMap? location=null) =>
            FieldTerritory.ReadDatasetSpawns(location??map,path,new Dictionary<int,EnemyDefinition>(),[]);
        foreach(string? value in new string?[]{null,"0","true","01","1 "})
        {
            Environment.SetEnvironmentVariable(Switch,value);
            Guard(FieldWorlds.ReviewedSupplyDataset(Root)==null && Load(source).Count==0,"closed: "+(value??"unset"));
        }
        Environment.SetEnvironmentVariable(Switch,"1");
        Guard(FieldWorlds.ReviewedSupplyDataset(Root)==source,"canonical path");
        Guard(FieldWorlds.ReviewedSupplyDataset(Mirror)==null,"missing candidate");
        Guard(!FieldWorlds.SupplySite(long.MinValue) && !FieldWorlds.SupplySite(long.MaxValue) &&
              !FieldWorlds.SupplySite(2039700482) && !FieldWorlds.SupplySite(2039700497) &&
              Enumerable.Range(2039700483,14).All(x=>FieldWorlds.SupplySite(x)),"14 ids and boundaries");
        var other=Path.Combine(Output,"noncanonical.json");
        File.Copy(source,other);
        Guard(Load(other).Count==0,"renamed candidate cannot load all groups");
        var changed=Path.GetFullPath(Path.Combine(Mirror,Spawn));
        Directory.CreateDirectory(Path.GetDirectoryName(changed)!);
        File.Copy(source,changed);
        var selected=FieldWorlds.ReviewedSupplyDataset(Mirror);
        Guard(selected==changed,"independent path preflight");
        string body=File.ReadAllText(changed,Encoding.UTF8);
        string wrong=body.Replace("2039700483","2039700484",StringComparison.Ordinal);
        File.WriteAllText(changed,wrong);
        Guard(body!=wrong && new FileInfo(changed).Length==new FileInfo(source).Length &&
              FieldWorlds.ReviewedSupplyDataset(Mirror)==null && Load(selected!).Count==0,
              "duplicate after preflight with unchanged byte count");
        var fewer=JsonNode.Parse(body)!;
        fewer["ambient"]!.AsArray().Single(x=>x!["groupKey"]!.GetValue<string>()==Key)!["points"]!.AsArray().RemoveAt(0);
        File.WriteAllText(changed,fewer.ToJsonString());
        Guard(FieldWorlds.ReviewedSupplyDataset(Mirror)==null && Load(changed).Count==0,"missing site");
        File.WriteAllText(changed,"{");
        Guard(FieldWorlds.ReviewedSupplyDataset(Mirror)==null && Load(changed).Count==0,"malformed metadata");
        TerritoryMap Model(int id,string bg,string kind,TerritoryCollision terrain) => new()
        {
            TerritoryId=id,Kind=kind,BgName=bg,BgPath=map.BgPath,Collision=terrain,Exits=map.Exits,Pops=map.Pops
        };
        Guard(Load(source,Model(401,"a2f1","field",map.Collision)).Count==0,"wrong territory");
        Guard(Load(source,Model(397,"a2f1","field",map.Collision)).Count==0,"wrong background");
        Guard(Load(source,Model(397,"r2f1","instance",map.Collision)).Count==0,"wrong map kind");
        // Drop only a small floor patch from an in-memory subset of the existing collision triangles.
        // No geometry or actor is authored. The source world and its on-disk pack remain unchanged.
        var points=group.GetProperty("points").EnumerateArray().Select(p=>Vec(p.GetProperty("position"))).ToArray();
        var patch=points[0];
        var pack=map.Collision.World.Pack;
        var coords=new List<float>(); var materials=new List<ulong>(); var indices=new List<uint>();
        var v=pack.Vertices;
        for(int i=0;i<pack.TriangleCount;i++)
        {
            int k=9*i;
            float x1=Math.Min(v[k],Math.Min(v[k+3],v[k+6])),x2=Math.Max(v[k],Math.Max(v[k+3],v[k+6]));
            float z1=Math.Min(v[k+2],Math.Min(v[k+5],v[k+8])),z2=Math.Max(v[k+2],Math.Max(v[k+5],v[k+8]));
            if(x1>500 || x2<310 || z1>480 || z2<170) continue;
            if(x1<=patch.X+4 && x2>=patch.X-4 && z1<=patch.Z+4 && z2>=patch.Z-4) continue;
            for(int j=0;j<9;j++) coords.Add(v[k+j]);
            materials.Add(pack.Materials[i]); indices.Add(pack.SourceIndex[i]);
        }
        var holes=TerritoryCollision.FromWorld(new CollisionWorld(new CollisionPack(
            coords.ToArray(),materials.ToArray(),indices.ToArray(),pack.Sources)),"r2f1");
        Guard(points.Count(p=>FieldTerritory.Stand(holes,p,1.5f,6)!=null)==13,"13 floors remain in memory");
        Guard(Load(source,Model(397,"r2f1","field",holes)).Count==0,"one missing floor rejects the entire batch");
        Write("controls.json",new{controls});
    }

    // Invoke the actual internal take and predicate on a newly created synthetic session.
    // No private state mutation, no assembly-name spoofing, no direct combat or quest credits.
    static int checkedDeaths;
    static void CheckDeath(FieldWorlds fields,SkillCatalog jobs,string actor,long tick,FieldKillView kill,FieldSpawn site)
    {
        const BindingFlags priv=BindingFlags.NonPublic;
        var type=typeof(FieldWorlds);
        var world=(CombatWorld)type.GetMethod("WorldOf",priv|BindingFlags.Instance)!.Invoke(fields,[actor])!;
        var get=type.GetMethod("TakeDefeats",priv|BindingFlags.Instance)!;
        var filter=type.GetMethod("IsConfirmedSupplyDeath",priv|BindingFlags.Static)!;
        Array Take(string id,CombatWorld context,long at) => (Array)get.Invoke(fields,[id,context,at])!;
        bool Confirm(object value)=>(bool)filter.Invoke(null,[value])!;
        Check(Take("different-actor",world,tick).Length==0 && Take(actor,new CombatWorld(jobs),tick).Length==0 &&
            Take(actor,world,tick-1).Length==0,"Wrong owner/world/tick must not take");
        var batch=Take(actor,world,tick);
        Check(batch.Length==1 && Take(actor,world,tick).Length==0,"One-shot consumption");
        var death=batch.GetValue(0)!;
        var record=death.GetType();
        Check(ReferenceEquals(record.GetProperty("Spawn")!.GetValue(death),site) &&
              ReferenceEquals(record.GetProperty("Kill")!.GetValue(death),kill) && Confirm(death),"Live approved death");
        object Fixture(FieldKillView e, FieldSpawn s)=>Activator.CreateInstance(record,e,s)!;
        Check(!Confirm(Fixture(kill,site with {})) && !Confirm(Fixture(kill with {MonsterId="m397.2039700482"},site)) &&
              !Confirm(Fixture(kill with {Generation=-1},site)) && !Confirm(Fixture(kill with {TerritoryId=401},site)) &&
              !Confirm(Fixture(kill with {BNpcNameId=3472},site)) && !Confirm(Fixture(kill with {Level=49},site)),
              "Cloned placement, stale or wrong identity");
        try
        {
            Environment.SetEnvironmentVariable(Switch,"0");
            Check(!Confirm(death),"Disabled predicate");
        }
        finally {Environment.SetEnvironmentVariable(Switch,"1");}
        CheckReceipts(actor,world,batch,kill,site);
        checkedDeaths++;
    }
}