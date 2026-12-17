using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.Runs;
using Reimagined.Server;

internal static class DutyReferenceChecks
{
    // Check the actual loaded templates under controlled geometry. An idle
    // subject at melee range proves the cast fired and damage resolved. This
    // does not infer a room route, boss order or an on-screen tell.
    private static void Replay(SkillCatalog skills, FieldSpawn spawn, int[] expected)
    {
        var fight = new CombatWorld(skills,new EncounterDefinition("review","Stationary cast check",[spawn.Template]));
        var run = new RunState { Id="stand", CharacterId="stand", JobId="THM", BuildId="thm.foundation",
            PermanentLevelAtEntry=spawn.Level };
        run.Abilities["thm.blizzard"]=1;
        var at=spawn.Template.Position;
        fight.AddActor("stand",run,at with { Z=at.Z+.5 });
        fight.SetAutoCast("stand",false);
        if (spawn.Template.Attacks!.Any(a=>a.Shape=="donut"))
        {
            var outer = new RunState { Id="outer", CharacterId="outer", JobId="THM", BuildId="thm.foundation",
                PermanentLevelAtEntry=spawn.Level };
            outer.Abilities["thm.blizzard"]=1;
            fight.AddActor("outer",outer,at with { Z=at.Z+7 });
            fight.SetAutoCast("outer",false);
        }
        fight.Advance((expected.Length>=3 ? 33 : 20)*CombatWorld.TicksPerSecond);
        var events = new List<CombatEvent>();
        fight.EventsSince(0,events);
        foreach(int id in expected)
        {
            var cast=spawn.Template.Attacks!.First(a=>a.ActionId==id);
            var begin=events.FirstOrDefault(e=>e.Kind=="enemy-telegraph" && e.SourceActionId==id && e.ActorId==spawn.Id);
            var resolved=events.FirstOrDefault(e=>e.Kind=="enemy-attack-resolved" && e.InstanceId==begin?.InstanceId);
            if (begin==null || resolved==null || resolved.Tick-begin.Tick!=(long)(cast.TelegraphSeconds*CombatWorld.TicksPerSecond) ||
                !events.Any(e=>e.Kind=="enemy-hit" && e.InstanceId==begin.InstanceId && e.TargetId==(cast.Shape=="donut" ? "outer" : "stand") && e.Amount>0) ||
                cast.Shape=="donut" && events.Any(e=>e.Kind=="enemy-hit" && e.InstanceId==begin.InstanceId && e.TargetId=="stand"))
                throw new InvalidDataException($"missing resolved cast {spawn.Id} action={id}");
        }
        Console.WriteLine($"PASS stationary casts site={spawn.InstanceId} actions={string.Join(",",expected)}");
    }

    private static void CheckSchedule(TerritoryMap map, string dir, List<FieldSpawn> original)
    {
        var area = map.TerritoryId;
        var config = JsonNode.Parse(File.ReadAllBytes(Path.Combine(dir,DutyCastSchedule.FileName)))!;
        int cfc = area switch { 1047=>58, 1040=>6, 1038=>3, _ => throw new InvalidDataException("schedule test map") };
        var root=Path.GetFullPath(Path.Combine(dir,"..",".."));
        using var duty=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root,"duties",$"cfc-{cfc}.json")));
        string file=cfc switch { 58=>"e28-arr-d3/cfc-58.json", 6=>"e28-arr-d2/enc-6.json", _=>"e28-arr-d1/cfc3-copperbell.json" };
        using var source=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root,"encounters",file)));
        var cases = new Dictionary<string,Action<JsonNode>>
        {
            ["extra member"]=z=>z["arbitraryScript"]="none",
            ["unknown schema"]=z=>z["adapter"]="external",
            ["other duty"]=z=>z["cfc"]=61,
            ["eight member"]=z=>z["groupSize"]=8,
            ["different sync"]=z=>z["sync"]=49,
            ["duplicate actor"]=z=>z["actors"]!.AsArray().Add(z["actors"]![0]!.DeepClone()),
            ["unknown member"]=z=>z["actors"]![0]!["casts"]![0]!["typo"]=3,
            ["unverified action"]=z=>z["actors"]![0]!["casts"]![0]!["action"]=79999,
            ["changed cast"]=z=>z["actors"]![0]!["casts"]![0]!["seconds"]=3.75,
            ["excess damage"]=z=>z["actors"]![0]!["casts"]![0]!["damage"]=150,
            ["other base"]=z=>z["actors"]![0]!["base"]=98133,
            ["changed auto"]=z=>z["actors"]![0]!["auto"]=701,
            ["repeated action"]=z=>z["actors"]![0]!["casts"]!.AsArray().Add(z["actors"]![0]!["casts"]![0]!.DeepClone())
        };
        if (area==1047)
        {
            cases["self prerequisite"]=z=>z["actors"]![0]!["casts"]![1]!["after"]="wind-cover-2";
            cases["missing prerequisite"]=z=>z["actors"]![0]!["casts"]![2]!["after"]="invalid";
            cases["unrepeatable flag"]=z=>z["actors"]![0]!["casts"]![0]!["once"]=false;
            cases["threshold order"]=z=>z["actors"]![0]!["casts"]![1]!["below"]=.8;
            cases["missing cover"]=z=>z["actors"]![0]!["cover"]=null;
            cases["bad cover"]=z=>z["actors"]![0]!["cover"]!["instances"]![1]=33;
        }
        else
        {
            cases["invalid second actor"]=z=>z["actors"]![1]!["base"]=72542;
            if (area==1038)
            {
                cases["missing dual identity"]=z=>z["actors"]![1]!["casterBase"]=null;
                cases["helper as caster"]=z=>z["actors"]![1]!["casterBase"]=9020;
                cases["wrong anchor"]=z=>z["actors"]![0]!["arenaAnchor"]=123;
                cases["ring hole"]=z=>z["actors"]![1]!["casts"]![0]!["inner"]=7;
                cases["cone angle"]=z=>z["actors"]![1]!["casts"]![1]!["angle"]=90;
            }
        }
        foreach (var (label,change) in cases)
        {
            var altered=config.DeepClone();
            var row=altered["duties"]!.AsArray().Single(x=>x!["territory"]!.GetValue<int>()==area)!;
            change(row);
            var copy=original.ToList();
            try
            {
                var rules=DutyCastSchedule.Read(JsonSerializer.SerializeToElement(altered),area,map.BgName)!;
                DutyCastTrial.Attach(map,rules,duty.RootElement,source.RootElement,copy);
            }
            catch(Exception ex) when (ex is InvalidDataException or JsonException or InvalidOperationException)
            {
                if (!original.SequenceEqual(copy)) throw new InvalidDataException("partial application "+label);
                continue;
            }
            throw new InvalidDataException($"invalid schedule accepted {area} {label}");
        }
        Console.WriteLine($"PASS schedule {area} rejected {cases.Count} invalid rule sets without changing a room");
    }

    private static void Require(bool ok, string label)
    {
        if (!ok) throw new InvalidDataException(label);
    }

    // Equip through the same bag operations as a character. The two samples
    // are level 50, item level 115, not a minimum-item-level damage benchmark.
    internal static void EquipFifty(RunService s, string job, Func<Operation> op)
    {
        int[] slots = [0,2,3,4,6,7,8,9,10,11,12];
        int[] ids = job switch {
            "MRD" => [10598,10670,10677,10684,10698,10705,10976,10964,10970,10982,10982],
            "ACN" => [10646,10922,10929,10936,10950,10957,11072,11060,11066,11078,11078],
            _ => throw new InvalidDataException("unreviewed duty test job")
        };
        var before = s.GetInventorySnapshot(op());
        Require(before.Level == 50 && before.Job == job, "wrong duty character");
        foreach (var (slot,id) in slots.Zip(ids))
        {
            Require(s.FindItem(id)?.ItemLevel == 115 && s.GrantItem(op(),id,1).Result.Accepted, "grant " + id);
            var bag = s.GetInventorySnapshot(op()).Slots;
            var piece = bag.Single(x => x.ItemId == id && x.Quantity == 1 &&
                x.Container != InvContainers.Equipped && InvContainers.Movable(x.Container));
            var old = bag.FirstOrDefault(x => x.Container == InvContainers.Equipped && x.Slot == slot && x.Quantity > 0);
            var move = new InventoryRequest(old == null ? "move" : "exchange",piece.Container,piece.Slot,
                SrcItem:id,DstContainer:InvContainers.Equipped,DstSlot:slot,DstItem:old?.ItemId??0);
            Require(s.InventoryOperate(op(),move).Result.Accepted, $"equip {id} at {slot}");
        }
        var gear = s.EquippedGear("test-owner","test-character").Gear;
        var after = s.GetInventorySnapshot(op());
        Require(slots.Zip(ids).All(x => gear.Any(g => g.Slot==x.First && g.ItemId==x.Second && g.Condition>0))
            && before.Gil==after.Gil && after.Level==50 && after.Job==job, "level 50 equipped loadout");
        Console.WriteLine($"PASS duty 50 gear={job} itemLevel={after.ItemLevel} weapon={ids[0]} slots={slots.Length}");
    }

    internal static void CheckFiftyBoss(FieldSpawn spawn)
    {
        int expected = (spawn.InstanceId, spawn.BNpcNameId, spawn.BNpcBaseId) switch {
            (4248226,557,1882) => 66977, (4248840,2116,1883) => 77022, (4302710,2118,1438) => 108500,
            (4304853,2134,1972) => 62291, (4305469,2135,1437) => 75000, (4305650,2136,1441) => 94000,
            (4305689,2137,1974) => 262421, (4305719,2137,1975) => 244634,
            _ => throw new InvalidDataException("unexpected level 50 placement")
        };
        Require(spawn.Template.Level == 50 && spawn.Template.MaxHealth == expected &&
            spawn.StatSource.Contains(DutyHpCohorts.Rule), $"HP source {spawn.Id} expected {expected} got {spawn.Template.MaxHealth}");
    }

    public static void Run(string root, TerritoryCatalog catalog, SkillCatalog skills)
    {
        string dir = Path.Combine(root, "data/original-client/spawns/encounters");
        using var data = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(dir,DutyHpReferences.FileName)));
        var profile = data.RootElement;
        // Synthetic identities prove the model is not a lookup of one duty.
        var sample = new[]{10,15,20,25,30}.Select((lv,ix)=>
            new DutyHealthModel.Sample(ix+1,lv,lv+2,18*lv*lv,"source-"+ix)).ToArray();
        Require(DutyHealthModel.Estimate(sample,600,23,25)==18*23*23, "new area interpolation");
        void Reject(DutyHealthModel.Sample[] calibration, int area=600, int lv=23, int cap=25)
        {
            try { DutyHealthModel.Estimate(calibration,area,lv,cap); }
            catch(InvalidDataException) { return; }
            throw new InvalidDataException("invalid estimate was used");
        }
        Reject(sample,1);
        Reject(sample,lv:9);
        Reject(sample,cap:33);
        Reject(sample[..4]);
        Reject(sample.Select(x=>x with { Source="same" }).ToArray());
        Reject(sample.Select(x=>x.Territory==3 ? x with { Hp=x.Hp*2 } : x).ToArray());
        var damaged=JsonNode.Parse(profile.GetRawText())!;
        var model=damaged["modelRows"]!.AsArray().Single()!;
        Require(!DutyHealthModel.Validate(profile, profile.GetProperty("modelRows")[0]) &&
            DutyHpReferences.Parse(profile,1039,true).Find(3446839,259,444,24,[])==null,
            "historical conflict must hold even if estimates are on");
        foreach (string field in new[] { "status", "source", "calibration", "site", "repeat", "publisher" })
        {
            var modified=damaged.DeepClone();
            var candidate=modified["modelRows"]!.AsArray().Single()!;
            if (field=="status") candidate["status"]="approved";
            if (field=="site") candidate["instance"]=999000;
            if (field=="source") modified["rows"]!.AsArray().First(r=>r!["role"]!.GetValue<string>()=="final")!["hp"]=10000;
            if (field=="calibration") modified["models"]![DutyHpReferences.Model]!["calibration"]![0]!["hp"]=5870;
            if (field=="repeat") modified["modelRows"]!.AsArray().Add(candidate.DeepClone());
            if (field=="publisher") modified["sources"]!["dragons"]!["url"]="https://example.invalid/t";
            try
            {
                DutyHpReferences.Parse(JsonSerializer.SerializeToElement(modified),1039,true);
                throw new InvalidOperationException("unreviewed estimate accepted "+field);
            }
            catch(InvalidDataException) { }
        }
        int predicted=model["hp"]!.GetValue<int>();
        model["hp"]=predicted+1;
        try
        {
            DutyHpReferences.Parse(JsonSerializer.SerializeToElement(damaged),model["territory"]!.GetValue<int>(),true);
            throw new InvalidOperationException("stale model prediction accepted");
        }
        catch(InvalidDataException) { }
        Console.WriteLine("PASS generic HP fit, independent holdouts, exclusion and stale-output guards");
        foreach (string mode in new[] { "copied", "duplicate", "invalid", "model" })
        {
            var copy=JsonNode.Parse(profile.GetRawText())!;
            var held=copy["heldRows"]!.AsArray().Single()!;
            if (mode=="copied") copy["rows"]!.AsArray().Add(held.DeepClone());
            if (mode=="duplicate") copy["heldRows"]!.AsArray().Add(held.DeepClone());
            if (mode=="invalid") held["instance"]=0;
            if (mode=="model") copy["modelRows"]!.AsArray().Add(held.DeepClone());
            try
            {
                DutyHpReferences.Parse(JsonSerializer.SerializeToElement(copy),1038,true);
                throw new InvalidOperationException("reserved HP site used "+mode);
            }
            catch(InvalidDataException) { }
        }
        Console.WriteLine("PASS held placements cannot re-enter through active HP lists");
        var wind = DutyHpReferences.Parse(profile,1047);
        var warnings = new List<string>();
        Require(wind.Find(4246177,239,1644,44,warnings)?.Hp == 47300 &&
            wind.Find(4246419,1570,1644,44,warnings) == null &&
            wind.Find(4246177,1570,1644,44,warnings) == null &&
            wind.Find(4246177,239,1647,44,warnings) == null &&
            wind.Find(4246177,239,1644,50,warnings) == null &&
            DutyHpReferences.Parse(profile,294).Find(4246177,239,1644,44,warnings)==null &&
            warnings.Count==3,"wind identity guards");
        Require(DutyHpReferences.Scale(47300,1)==47300 && DutyHpReferences.Scale(47300,.5)==23650 &&
            DutyHpReferences.Scale(47300,double.PositiveInfinity)==47300 &&
            DutyHpReferences.Scale(47300,1e18)==47300,"safe scaling");
        var invalid=JsonNode.Parse(profile.GetRawText())!;
        var rows=invalid["rows"]!.AsArray();
        rows.Add(rows.First(x=>x!["territory"]!.GetValue<int>()==1047)!.DeepClone());
        try
        {
            DutyHpReferences.Parse(JsonSerializer.SerializeToElement(invalid),1047);
            throw new InvalidOperationException("duplicate reference accepted");
        }
        catch(InvalidDataException) { }
        var cohortBytes=File.ReadAllBytes(Path.Combine(dir,DutyHpCohorts.FileName));
        var altered=cohortBytes.ToArray();
        altered[0]=(byte)' ';
        try
        {
            DutyHpCohorts.Read(altered,1047);
            throw new InvalidOperationException("unreviewed group file accepted");
        }
        catch(InvalidDataException) { }
        var windows=System.Text.Encoding.UTF8.GetBytes(System.Text.Encoding.UTF8.GetString(cohortBytes).Replace("\r\n","\n").Replace("\n","\r\n"));
        Require(DutyHpCohorts.Read(windows,1048)!=null && DutyHpCohorts.Read(windows,1047)==null,"group input portability");
        int changed=0, skipped=0, unchanged=0, estimated=0, groupCount=0;
        // Two former rooms in the level-24 layout have no confirmed replacement.
        // Treat exact misses as visible debt, never as working encounters.
        var missingGroups=new List<(int,long)>();
        var unavailable = new HashSet<(int,long)>{ (1038,2790179), (1039,3910755), (1039,3910790) };
        var kits=new Dictionary<long,int[]>
        {
            [2790179]=[28546], [2790304]=[28762,28763,28760], [1332316]=[987], [3446839]=[701], [3633770]=[705,855], [3633633]=[860],
            [4000969]=[902,903], [4001014]=[1022,1023,1025,1026], [4248840]=[29146], [4305469]=[28478], [4246177]=[667,667,662,660,659]
        };
        string? priorHistory=Environment.GetEnvironmentVariable(DutyHpReferences.HistoricalSwitch);
        string? priorCasts=Environment.GetEnvironmentVariable(DutyCastTrial.Switch);
        string? priorEstimate=Environment.GetEnvironmentVariable(DutyHpReferences.EstimatesSwitch);
        string? priorArena=Environment.GetEnvironmentVariable("OF_COPPERBELL_ARENA");
        string? previous=Environment.GetEnvironmentVariable(DutyHpReferences.Switch);
        try
        {
            Environment.SetEnvironmentVariable(DutyCastTrial.Switch, null);
            Environment.SetEnvironmentVariable("OF_COPPERBELL_ARENA", null);
            var profiles = profile.GetProperty("rows").EnumerateArray().Concat(profile.GetProperty("modelRows").EnumerateArray());
            foreach(int zone in profiles.Select(x=>x.GetProperty("territory").GetInt32()).Append(1036).Append(1040).Append(1043).Append(1044).Append(1048).Distinct())
            {
                var path=Path.Combine(dir,zone+".json");
                using var d=JsonDocument.Parse(File.ReadAllBytes(path));
                var bg=d.RootElement.GetProperty("territory").GetProperty("bg").GetString()!;
                Require(catalog.RegisterInstance(zone,bg,"reference "+zone),"missing terrain "+zone);
                var map=catalog.FieldMaps[zone];
                Environment.SetEnvironmentVariable(DutyHpReferences.HistoricalSwitch,null);
                Environment.SetEnvironmentVariable(DutyHpReferences.Switch,null);
                Environment.SetEnvironmentVariable(DutyHpReferences.EstimatesSwitch, "1");
                var off=FieldTerritory.Load(map,root,[],datasetPath:path).Spawns.ToDictionary(x=>x.InstanceId);
                Environment.SetEnvironmentVariable(DutyHpReferences.Switch,"1");
                Environment.SetEnvironmentVariable(DutyHpReferences.EstimatesSwitch, null);
                var enabled=FieldTerritory.Load(map,root,[],datasetPath:path);
                Require(!enabled.Issues.Any(x=>x.Contains(DutyHpReferences.Rule)), "HP reference warning in "+zone);
                var expected=profile.GetProperty("rows").EnumerateArray().Where(x=>x.GetProperty("territory").GetInt32()==zone)
                    .ToDictionary(x=>x.GetProperty("instance").GetInt64(),x=>x.GetProperty("hp").GetInt32());
                Require(enabled.Spawns.Count==off.Count,"HP change altered spawn count");
                foreach(var live in enabled.Spawns)
                {
                    var old=off[live.InstanceId];
                    Require((live.Level,live.Home,live.BNpcNameId,live.BNpcBaseId)==(old.Level,old.Home,old.BNpcNameId,old.BNpcBaseId),"wrong actor");
                    if(expected.Remove(live.InstanceId,out var value))
                    {
                        Require(live.Template.MaxHealth==value && live.StatSource.Contains(DutyHpReferences.Rule)
                            && !old.StatSource.Contains(DutyHpReferences.Rule),"wrong reference at "+live.Id);
                        if(zone==1047) Require(old.Template.MaxHealth==2010 && value==47300,"wind baseline");
                        changed++;
                    }
                    else
                    {
                        Require(old.Template.MaxHealth==live.Template.MaxHealth && old.StatSource==live.StatSource,"unrelated actor changed "+live.Id);
                        unchanged++;
                    }
                }
                var models=profile.GetProperty("modelRows").EnumerateArray().Where(x=>x.GetProperty("territory").GetInt32()==zone &&
                    x.GetProperty("status").GetString()=="approved")
                    .ToDictionary(x=>x.GetProperty("instance").GetInt64(),x=>x.GetProperty("hp").GetInt32());
                foreach (var row in profile.GetProperty("variantRows").EnumerateArray().Where(x=>x.GetProperty("territory").GetInt32()==zone))
                {
                    models.Add(row.GetProperty("instance").GetInt64(),row.GetProperty("hp").GetInt32());
                    using var layout=JsonDocument.Parse(File.ReadAllBytes(Path.ChangeExtension(path,".hp.json")));
                    var values=layout.RootElement.GetProperty("hp").EnumerateObject().ToDictionary(x=>long.Parse(x.Name),x=>x.Value.GetInt32());
                    Require(DutyVariantHealth.Validate(row,d.RootElement,values)==315,"variant calibration");
                    void RejectVariant(JsonElement sample, IReadOnlyDictionary<long,int> changes, JsonElement source)
                    {
                        try { DutyVariantHealth.Validate(sample,source,changes); }
                        catch (InvalidDataException) { return; }
                        throw new InvalidDataException("accepted invalid variant source");
                    }
                    RejectVariant(row,new Dictionary<long,int>(values) { [4064937]=316 },d.RootElement);
                    RejectVariant(row,new Dictionary<long,int>(values) { [3978761]=316 },d.RootElement);
                    var fewer=new Dictionary<long,int>(values);
                    fewer.Remove(3978761);
                    RejectVariant(row,fewer,d.RootElement);
                    foreach (string field in new[]{"linkRaw","layer","moveAiRaw","x_arr"})
                    {
                        var source=JsonNode.Parse(d.RootElement.GetRawText())!;
                        var target=source["ambient"]!.AsArray().SelectMany(g=>g!["points"]!.AsArray()).Single(x=>x!["instanceId"]!.GetValue<int>()==4064937)!;
                        if (field=="x_arr")
                        {
                            var donor=source["ambient"]!.AsArray().SelectMany(g=>g!["points"]!.AsArray()).Single(x=>x!["instanceId"]!.GetValue<int>()==3978761)!;
                            target["x_arr"]!["packId"]=donor["x_arr"]!["packId"]!.GetValue<string>();
                        }
                        else target[field]="changed";
                        RejectVariant(row,values,JsonSerializer.SerializeToElement(source));
                    }
                    Console.WriteLine("PASS three-pack layout estimate, changed packs, identity and conflicting donors");
                }
                Environment.SetEnvironmentVariable(DutyHpReferences.EstimatesSwitch, "1");
                var grouped=new Dictionary<long,DutyHpReferences.Entry>();
                if (DutyHpCohorts.Read(cohortBytes,zone) is { } area)
                {
                    int cfc=area.GetProperty("cfc").GetInt32();
                    using var book=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root,"data","original-client","duties",$"cfc-{cfc}.json")));
                    grouped=DutyHpCohorts.Parse(area,book.RootElement,d.RootElement);
                    // Independent rejection checks use copies, never the published input.
                    if (zone is 1037 or 1044 or 1048)
                    {
                        void RejectChange(Action<JsonNode> change)
                        {
                            var copy=JsonNode.Parse(area.GetRawText())!;
                            change(copy);
                            try
                            {
                                DutyHpCohorts.Parse(JsonSerializer.SerializeToElement(copy),book.RootElement,d.RootElement);
                                throw new InvalidOperationException("accepted stale group "+zone);
                            }
                            catch(InvalidDataException) { }
                        }
                        RejectChange(x=>x["bg"]="other");
                        RejectChange(x=>x["sync"]=99);
                        RejectChange(x=>x["groups"]![0]!["hp"]=0);
                        RejectChange(x=>x["groups"]![0]!["body"]=9020);
                        RejectChange(x=>x["groups"]![0]!["layers"]![0]="other");
                        RejectChange(x=>x["groups"]!.AsArray().Add(x["groups"]![0]!.DeepClone()));
                    }
                    if (zone==1037)
                        Require(grouped.Count==9 && grouped.Values.Count(v=>v.Hp==172)==3 &&
                            grouped.Values.Count(v=>v.Hp==980)==6,"same-name adds merged with lane monsters");
                    if (zone==1044)
                        Require(grouped[4304853].Hp==62291 && !grouped.Keys.Any(DutyCatalog.PraetoriumHeld().Contains) &&
                            grouped[4326208].Hp==1812,"legacy room, add or phase leaked");
                    if (zone==1048)
                        Require(grouped.Count==2 && grouped[4305689].Hp==262421 && grouped[4305719].Hp==244634,
                            "phase bodies merged or swapped");
                }
                var combined=FieldTerritory.Load(map,root,[],datasetPath:path);
                var groupIssues=combined.Issues.Where(x=>x.Contains(DutyHpReferences.Rule)).ToList();
                Require(groupIssues.Count==0, "estimate issue in "+zone+" "+string.Join(" / ",groupIssues));
                Require(combined.Spawns.Count==off.Count,"model altered placement count");
                var active=enabled.Spawns.ToDictionary(x=>x.InstanceId);
                foreach(var stage in combined.Spawns)
                {
                    if(grouped.Remove(stage.InstanceId,out var entry))
                    {
                        Require(entry.Estimated && stage.Template.MaxHealth==entry.Hp &&
                            stage.StatSource.Contains("estimate "+entry.Source) &&
                            !active[stage.InstanceId].StatSource.Contains(DutyHpCohorts.Rule),"group not applied "+stage.Id);
                        groupCount++;
                    }
                    else if(models.Remove(stage.InstanceId,out var value))
                    {
                        string kind=zone==1036 ? DutyHpReferences.VariantModel : DutyHpReferences.Model;
                        Require(stage.Template.MaxHealth==value && stage.StatSource.Contains("estimate "+kind) &&
                            !active[stage.InstanceId].StatSource.Contains(kind), "wrong model "+stage.Id);
                        estimated++;
                    }
                    else Require(stage.StatSource==active[stage.InstanceId].StatSource &&
                        stage.Template.MaxHealth==active[stage.InstanceId].Template.MaxHealth,"model leaked into "+stage.Id);
                }
                Require(models.Count==0,"unavailable estimate in "+zone);
                Console.WriteLine($"HP-GROUPS zone={zone} missing={string.Join(",",grouped.Keys)} cumulative={groupCount}");
                foreach (long id in grouped.Keys)
                {
                    Require(combined.Issues.Any(i=>i.Contains($"m{zone}.{id} ") && i.Contains("no standable floor")),
                        $"unexplained missing group {zone}/{id}");
                    missingGroups.Add((zone,id));
                }
                if (zone==1038)
                    Require(!combined.Spawns.Any(s=>s.BNpcNameId==554 && s.StatSource.Contains(DutyHpReferences.Rule)),
                        "unidentified split body changed");
                if (zone is 1039 or 1040)
                {
                    Environment.SetEnvironmentVariable(DutyHpReferences.HistoricalSwitch,"1");
                    var prior=FieldTerritory.Load(map,root,[],datasetPath:path);
                    Environment.SetEnvironmentVariable(DutyHpReferences.HistoricalSwitch,null);
                    var historical=profile.GetProperty("historicalRows").EnumerateArray().Where(x=>x.GetProperty("territory").GetInt32()==zone)
                        .ToDictionary(x=>x.GetProperty("instance").GetInt64(),x=>x.GetProperty("hp").GetInt32());
                    Require(!prior.Issues.Any(x=>x.Contains(DutyHpReferences.Rule)) && prior.Spawns.Count==combined.Spawns.Count &&
                        historical.Count==(zone==1039 ? 1 : 4),"historical comparison incomplete");
                    var withoutHistory=combined.Spawns.ToDictionary(x=>x.InstanceId);
                    foreach (var stage in prior.Spawns)
                    {
                        var regular=withoutHistory[stage.InstanceId];
                        if(historical.Remove(stage.InstanceId,out var hp))
                            Require(stage.StatSource.Contains("pre-6.1") && stage.Template.MaxHealth==hp &&
                                !regular.StatSource.Contains("pre-6.1") && regular.Template.MaxHealth!=hp &&
                                stage.Home==regular.Home && stage.BNpcBaseId==regular.BNpcBaseId,"historical identity "+stage.Id);
                        else Require(stage.Template.MaxHealth==regular.Template.MaxHealth && stage.StatSource==regular.StatSource,
                            "historical scope "+stage.Id);
                    }
                    Require(historical.Count==0,"unavailable historical placement");
                    Console.WriteLine($"PASS separate pre-6.1 comparisons zone={zone}");
                }
                if(zone is 1037 or 1038 or 1039 or 1040 or 1042 or 1043 or 1044 or 1047)
                {
                    if (zone==1038)
                    {
                        Environment.SetEnvironmentVariable(DutyCastTrial.Switch,"1");
                        var withoutFloor=FieldTerritory.Load(map,root,[],datasetPath:path);
                        Environment.SetEnvironmentVariable(DutyCastTrial.Switch,null);
                        var boss=withoutFloor.Spawns.Single(x=>x.InstanceId==2790304);
                        Require(!withoutFloor.Issues.Any(i=>i.Contains(DutyCastTrial.Rule)) &&
                            withoutFloor.Spawns.Count==combined.Spawns.Count &&
                            !withoutFloor.Spawns.Any(x=>x.InstanceId==2790179) &&
                            withoutFloor.Spawns.Count(x=>x.StatSource.Contains(DutyCastTrial.Rule))==1 &&
                            boss.Template.Attacks!.Select(a=>a.ActionId).SequenceEqual(new[]{6499,28762,28763,28760}),
                            "Copperbell final lost when first-room floor adaptation off");
                        Console.WriteLine("PASS Copperbell final independent of optional first-room floor");
                        Environment.SetEnvironmentVariable("OF_COPPERBELL_ARENA", "1");
                    }
                    var baseline=zone==1038 ? FieldTerritory.Load(map,root,[],datasetPath:path) : combined;
                    if (zone is 1038 or 1040 or 1047) CheckSchedule(map,dir,baseline.Spawns.ToList());
                    Environment.SetEnvironmentVariable(DutyCastTrial.Switch, "1");
                    var experimental=FieldTerritory.Load(map,root,[],datasetPath:path);
                    Environment.SetEnvironmentVariable(DutyCastTrial.Switch, null);
                    if (zone==1038) Environment.SetEnvironmentVariable("OF_COPPERBELL_ARENA", null);
                    var before=baseline.Spawns.ToDictionary(x=>x.InstanceId);
                    var bad=experimental.Issues.Where(i=>i.Contains(DutyCastTrial.Rule)).ToArray();
                    Require(bad.Length==0 && experimental.Spawns.Count==before.Count,"cast loading "+zone+": "+string.Join(", ",bad));
                    foreach(var s in experimental.Spawns)
                    {
                        var was=before[s.InstanceId];
                        Require(was.Home==s.Home && was.Template.MaxHealth==s.Template.MaxHealth, "casts altered placement/hp "+s.Id);
                        if(kits.Remove(s.InstanceId,out var expectedKit))
                        {
                            Require(s.Template.IsBoss && s.Template.Attacks is { Count: >1 } attacks &&
                                attacks[0].IsAuto && attacks[0].ActionId==(s.InstanceId switch { 2790304=>6499, 4305469=>872, _=>870 }) && attacks.Skip(1).Select(a=>a.ActionId).SequenceEqual(expectedKit) &&
                                was.Template.Attacks is [{ ActionId:0 }], "bad actual kit "+s.Id+" "+s.StatSource);
                            Replay(skills,s,zone==1047 ? [659] : expectedKit);
                        }
                        else if (zone==1047 && s.InstanceId is >=4246138 and <=4246141)
                            Require(!was.IsStaticCover && s.IsStaticCover && s.WanderRange==0 && s.Aggro=="passive" &&
                                s.Template.PursuitSpeed==0 && s.Template.Position==was.Template.Position,
                                "shelter detached from cast geometry");
                        else Require(was.StatSource==s.StatSource && was.Template.IsBoss==s.Template.IsBoss &&
                            was.Template.Attacks!.SequenceEqual(s.Template.Attacks!),"cast cross-identity leak "+s.Id);
                    }
                    if(zone==1047)
                    {
                        using var windDoc=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/encounters/e28-arr-d3/cfc-58.json")));
                        using var windDuty=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/duties/cfc-58.json")));
                        using var rulesFile=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(dir,DutyCastSchedule.FileName)));
                        var rules=DutyCastSchedule.Read(rulesFile.RootElement,zone,map.BgName)!;
                        var custom=combined.Spawns.Select(x=>x.InstanceId!=4246177 ? x : x with {
                            Template=x.Template with { Attacks=[new EnemyAttackDefinition("authored-single")] }
                        }).ToList();
                        var saved=custom.ToArray();
                        DutyCastTrial.Attach(map,rules,windDuty.RootElement,windDoc.RootElement,custom);
                        Require(saved.SequenceEqual(custom),"authored single attack without a catalog ID replaced");
                        foreach(var broken in new[]{ combined.Spawns.Where(x=>x.InstanceId!=4246140).ToList(),
                            combined.Spawns.Select(x=>x.InstanceId!=4246177?x:x with { BNpcBaseId=1570 }).ToList() })
                        {
                            try { DutyCastTrial.Attach(map,rules,windDuty.RootElement,windDoc.RootElement,broken); }
                            catch(InvalidDataException)
                            {
                                Require(!broken.Any(x=>x.StatSource.Contains(DutyCastTrial.Rule)),"partial cast update");
                                continue;
                            }
                            throw new InvalidDataException("accepted missing cover or wrong base");
                        }
                    }
                }
                if (zone==1038)
                {
                    Require(!active.ContainsKey(2790179) && expected.ContainsKey(2790179), "review the legacy first room");
                    Environment.SetEnvironmentVariable("OF_COPPERBELL_ARENA", "1");
                    var adapted=FieldTerritory.Load(map,root,[],datasetPath:path).Spawns.ToDictionary(x=>x.InstanceId);
                    Environment.SetEnvironmentVariable("OF_COPPERBELL_ARENA", null);
                    var room=map.Pops[4087034].Position;
                    var first=adapted[2790179];
                    Require(adapted.Count==off.Count+1 && active.All(p=>adapted[p.Key].Home==p.Value.Home) &&
                        System.Numerics.Vector3.Distance(room, first.Home)<.3f &&
                        first.StatSource.Contains("adapted arena from PopRange 4087034") &&
                        first.Template.MaxHealth==expected[2790179],"copperbell arena adaptation");
                    Console.WriteLine($"PASS Copperbell opt-in floor site=2790179 anchor=4087034 max={first.Template.MaxHealth}");
                }
                foreach(var pair in expected)
                {
                    Require(unavailable.Remove((zone,pair.Key)) && enabled.Issues.Any(i=>
                        i.Contains($"m{zone}.{pair.Key} ") && i.Contains("no standable floor")),
                        $"new or unexplained missing reference {zone}/{pair.Key}");
                    Console.WriteLine($"HP-SKIP zone={zone} placement={pair.Key} no standable floor");
                    skipped++;
                }
            }
        }
        finally
        {
            Environment.SetEnvironmentVariable(DutyHpReferences.HistoricalSwitch,priorHistory);
            Environment.SetEnvironmentVariable(DutyCastTrial.Switch,priorCasts);
            Environment.SetEnvironmentVariable(DutyHpReferences.Switch,previous);
            Environment.SetEnvironmentVariable(DutyHpReferences.EstimatesSwitch,priorEstimate);
            Environment.SetEnvironmentVariable("OF_COPPERBELL_ARENA",priorArena);
        }
        Require(kits.Count==0,"missing actors "+string.Join(",",kits.Keys));
        Console.WriteLine("PASS trial kits 11 reviewed placements, 21 distinct active casts, same-name alternates unchanged");
        var unavailableGroups=new HashSet<(int,long)> { (1039,1513280), (1039,1513293), (1039,1513631),
            (1039,3642508), (1039,1513620) };
        Require(missingGroups.Count==unavailableGroups.Count && unavailableGroups.SetEquals(missingGroups),
            "review unavailable groups "+string.Join(",",missingGroups));
        Require(changed+skipped==profile.GetProperty("rows").GetArrayLength() && unavailable.Count==0 &&
            groupCount+missingGroups.Count==281 && estimated==1 && profile.GetProperty("modelRows").GetArrayLength()==1,"reference or model coverage");
        Console.WriteLine($"PASS duty HP comparisons changed={changed} unchanged={unchanged} unavailable={skipped} opt-in-estimates={estimated} grouped={groupCount} grouped-unavailable={missingGroups.Count} version-held=1");
    }
}
