using System.Text.Json;
using Reimagined.Combat;
using static Reimagined.Server.DutyCastSchedule;

namespace Reimagined.Server;

// This opt-in translates approved numeric casts. It never executes a script,
// creates a helper, changes victory credit or replaces a supplied monster kit.
internal static class DutyCastTrial
{
    internal const string Switch = "OF_DUTY_CAST_TRIAL";
    internal const string Rule = "duty-cast-trial-v1";

    internal static void Apply(TerritoryMap map, string dataset, List<FieldSpawn> spawns, List<string> issues)
    {
        if (Environment.GetEnvironmentVariable(Switch) != "1" || !MonsterSkillTable.Enabled ||
            map.Kind != "instance") return;
        try
        {
            string dir=Path.GetDirectoryName(dataset)!;
            using var config=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(dir,FileName)));
            var area=Read(config.RootElement,map.TerritoryId,map.BgName);
            if (area is null) return;
            string root=Path.GetFullPath(Path.Combine(dir,"..",".."));
            string file=area.Adapter switch
            {
                "d1" when area.Cfc==56 => "e28-arr-d1/cfc56-ifrit.json",
                "d1" when area.Cfc==2 => "e28-arr-d1/cfc2-tam-tara.json",
                "d1" when area.Cfc==3 => "e28-arr-d1/cfc3-copperbell.json",
                "d2" => $"e28-arr-d2/enc-{area.Cfc}.json",
                "d3" => $"e28-arr-d3/cfc-{area.Cfc}.json",
                "d4" when area.Cfc is 15 or 16 => $"e28-arr-d4/{area.Cfc}.json",
                _ => throw new InvalidDataException("unknown encounter adapter")
            };
            using var catalog=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root,"duties",$"cfc-{area.Cfc}.json")));
            using var doc=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root,"encounters",file)));
            Attach(map,area,catalog.RootElement,doc.RootElement,spawns);
        }
        catch (Exception ex) when (ex is InvalidDataException or KeyNotFoundException or InvalidOperationException
            or JsonException or IOException or UnauthorizedAccessException or FormatException or OverflowException
            or ArgumentException or IndexOutOfRangeException)
        {
            issues.Add($"{Rule} held for zone {map.TerritoryId}: {ex.Message}");
        }
    }

    internal static void Attach(TerritoryMap map, Duty area, JsonElement catalog, JsonElement data, List<FieldSpawn> spawns)
    {
        var d=catalog.GetProperty("duty");
        Require(map.Kind=="instance" && map.TerritoryId==area.Territory && map.BgName==area.Bg &&
            d.GetProperty("cfc").GetInt32()==area.Cfc && d.GetProperty("territoryType").GetInt32()==area.Territory &&
            d.GetProperty("bg").GetString()==area.Bg && d.GetProperty("dutyClass").GetString()==area.Kind &&
            d.GetProperty("totalPlayers").GetInt32()==area.GroupSize && d.GetProperty("parties").GetInt32()==1 &&
            d.GetProperty("levelRequired").GetInt32()==area.Level && d.GetProperty("levelSync").GetInt32()==area.Sync,
            "duty class, party, level or map mismatch");
        bool late=area.Adapter=="d4";
        if (late) DutyLateCasts.CheckSource(data,area);
        else DutyDungeonCasts.CheckSource(data,area);
        var pending=new List<(int Index,FieldSpawn Spawn)>();
        var propsToFix=new Dictionary<long,FieldSpawn>();
        foreach (var actor in area.Actors)
        {
            // The first Copperbell room requires a separate floor correction.
            // If it is turned off, the correctly grounded final remains eligible.
            // Missing required actors, duplicate IDs or bad anchors still abort.
            if (area is { Cfc:3, Territory:1038, Adapter:"d1", Bg:"w1d1" } &&
                actor is { Instance:2790179, Base:107, Name:548, CasterBase:14460, Level:17, Role:"mid", ArenaAnchor:4087034 } &&
                Environment.GetEnvironmentVariable("OF_COPPERBELL_ARENA")!="1" &&
                !spawns.Any(s=>s.InstanceId==actor.Instance)) continue;
            var host=spawns.Single(s=>s.InstanceId==actor.Instance);
            var key=$"{area.Territory}.ambient.{actor.Name}.{actor.Base}";
            var xyz=actor.Position;
            bool positioned=actor.ArenaAnchor is long anchor
                ? map.Pops.TryGetValue(anchor,out var pop) && System.Numerics.Vector3.Distance(host.Home,pop.Position)<.3f
                : Math.Abs(host.Home.X-xyz[0])<.5 && Math.Abs(host.Home.Z-xyz[2])<.5 &&
                    host.Home.Y-xyz[1] is >= -6.01 and <= 1.51;
            Require(positioned && host.GroupId==key && host.BNpcNameId==actor.Name && host.BNpcBaseId==actor.Base &&
                host.Level==actor.Level && host.Template.Position.IsFinite, $"placement changed {actor.Instance}");
            if (late) DutyLateCasts.CheckCatalog(catalog,actor,host);
            else if (actor.CasterBase is int modern)
            {
                // Explicit old layout -> new caster bridge. Keep the actual
                // placement identity, stats and completion key on the old base.
                var evidence=catalog.GetProperty("bosses").EnumerateArray().Single(b=>
                    b.GetProperty("bnpcNameId").GetInt32()==actor.Name && b.GetProperty("role").GetString()==actor.Role);
                Require(evidence.GetProperty("placementBaseCandidates").EnumerateArray().Single().GetInt32()==actor.Base &&
                    evidence.GetProperty("observedBases").TryGetProperty(modern.ToString(System.Globalization.CultureInfo.InvariantCulture),
                        out var observed) && observed.GetInt32()>0, "stale caster mapping");
            }
            var boss=late ? DutyLateCasts.CheckActor(data,area,actor,host) :
                DutyDungeonCasts.CheckActor(data,area,actor,host);
            CombatCover[]? cover=null;
            FieldSpawn[] props=[];
            if (actor.Cover is { } shelter)
            {
                props=spawns.Where(s=>s.BNpcNameId==shelter.Name).OrderBy(s=>s.InstanceId).ToArray();
                Require(props.Select(p=>p.InstanceId).SequenceEqual(shelter.Instances.Order()) &&
                    props.All(p=>p.BNpcBaseId==shelter.Base && p.Level==shelter.Level && p.Template.Position.IsFinite &&
                        Math.Abs(p.Home.Y-host.Home.Y)<2 && p.Template.Position.Distance(host.Template.Position) is >5 and <30),
                    "missing or invalid shelter");
                cover=props.Select(p=>new CombatCover(p.Template.Position,shelter.Radius)).ToArray();
            }
            var kit=Compile(actor,cover,step=>late ? DutyLateCasts.Shape(area,actor,boss,step) :
                DutyDungeonCasts.Shape(area,actor,boss,step));
            if (host.Template.Attacks is not [{ Id:"field-strike", ActionId:0 }] ||
                host.Template.Phases is not null) continue;
            // Commit props only with the schedule that references them. A
            // missing actor or a pre-existing authored kit changes neither.
            foreach (var prop in props)
            {
                Require(prop.Template.Attacks is [{ Id:"field-strike", ActionId:0 }] &&
                    prop.Template.Phases is null && !area.Actors.Any(a=>a.Instance==prop.InstanceId),
                    "active enemy cannot be used as static shelter");
                propsToFix[prop.InstanceId]=prop;
            }
            pending.Add((spawns.IndexOf(host),host with
            {
                Template=host.Template with { IsBoss=true, Attacks=kit, SourceReference=host.Template.SourceReference+" "+Rule },
                StatSource=host.StatSource+"; "+Rule+" adapted scheduling and percentages"+(cover==null ? "" : "; static cover")+
                    (actor.CasterBase is int caster ? $"; legacy {actor.Base} adapted caster {caster}" : "")
            }));
        }
        // Stage updates so failure on the last actor leaves the entire room alone.
        foreach (var prop in propsToFix.Values)
            pending.Add((spawns.IndexOf(prop),prop with
            {
                IsStaticCover=true, WanderRange=0, Aggro="passive",
                Template=prop.Template with { PursuitSpeed=0 },
                StatSource=prop.StatSource+"; static shelter, no combat"
            }));
        foreach (var (index,spawn) in pending) spawns[index]=spawn;
    }
}
