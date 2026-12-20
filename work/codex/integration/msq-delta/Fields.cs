using System.Diagnostics;
using System.Numerics;
using System.Text.Json;
using Reimagined.Server;

internal static partial class Probe
{
    sealed partial class Session
    {
        public int AuditAmbient(string stage, Row[] catalog)
        {
            using var file = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(Root,"data/original-client/ambient-expansion.json")));
            var zones = file.RootElement.GetProperty("zones");
            var rows = new List<object>();
            int total=0, groups=0, active=0, withAction=0, visitedFields=0;
            Fresh(catalog.First(r=>r.Level>=50 && r.Steps.All(s=>s.Op!="kill")), "-fields");
            foreach(var zone in zones.EnumerateObject())
            {
                var id=int.Parse(zone.Name,System.Globalization.CultureInfo.InvariantCulture);
                Require(fields.IsField(id),"missing field "+id);
                var clock=Stopwatch.StartNew();
                var field=fields.Territories[id];
                clock.Stop();
                var expected=zone.Value.EnumerateArray().Select(a=>(a[0].GetInt32(),a[1].GetInt32())).ToHashSet();
                var sites=field.Spawns.Where(s=>s.StatSource.Contains("estimated senses")).ToArray();
                var supply=field.Spawns.Except(sites).ToArray();
                Require(field.Map.Kind=="field" && (supply.Length==0 || id==397 && supply.Length==14 &&
                    supply.All(s=>s.BNpcBaseId==4803 && s.BNpcNameId==3471 && FieldWorlds.SupplySite(s.InstanceId))),"unexpected placements "+id);
                Require(field.Grid.Values.SelectMany(v=>v).Order().SequenceEqual(Enumerable.Range(0,field.Spawns.Count)) &&
                    field.Spawns.Select(s=>s.InstanceId).Distinct().Count()==field.Spawns.Count,"grid or identity "+id);
                Require(sites.All(s=>expected.Contains((s.BNpcBaseId,s.BNpcNameId)) &&
                    s.Id==$"m{id}.{s.InstanceId}" && s.Template.MaxHealth>0 && s.Template.Attacks is {Count:>0} &&
                    s.RespawnSeconds>0 && !s.Template.IsBoss && s.Aggro is "passive" or "vision" or "hearing" &&
                    s.SightRange==14 && s.HearingRange==10 && s.LeashRange>0 &&
                    !(id==613 && s.Level>=70) && !(id==397 && FieldWorlds.SupplySite(s.InstanceId)) &&
                    FieldTerritory.Stand(field.Map.Collision,s.Home,.25f,.25f) is {} floor &&
                    Vector3.DistanceSquared(floor,s.Home)<.1f),"unverified home or template "+id);
                var pairs=sites.Select(s=>(s.BNpcBaseId,s.BNpcNameId)).Distinct().Order().ToArray();
                var missing=expected.Except(pairs).Select(p=>new[]{p.Item1,p.Item2}).ToArray();
                var assigned=sites.Count(s=>s.Template.Attacks?.Any(a=>a.ActionId>0)==true);
                var sight=sites.Count(s=>s.Aggro=="vision");
                var hearing=sites.Count(s=>s.Aggro=="hearing");
                total+=sites.Length; groups+=pairs.Length; withAction+=assigned; active+=sight+hearing;
                var first=sites.FirstOrDefault();
                bool inView=false;
                if(first is not null)
                {
                    var at=first.Home;
                    if((bool)arrive.Invoke(host,[id,(double)at.X,(double)at.Y,(double)at.Z,0d,"ambient isolated sample"])!)
                    {
                        host.Drain(); Ready(); host.Tick(); host.Drain();
                        var view=fields.View(Read(),Field<long>(host,"tick"));
                        inView=Zone==id && view!=null && view.Monsters.Any(m=>m.Id==first.Id &&
                            m.BNpcBaseId==first.BNpcBaseId && m.BNpcNameId==first.BNpcNameId && m.Health>0);
                        if(inView) visitedFields++;
                    }
                }
                var overlaps=field.Issues.FirstOrDefault(i=>i.StartsWith("ambient:"));
                var noGround=field.Issues.Count(i=>i.Contains("no standable floor"));
                Console.WriteLine($"FIELD {id} {pairs.Length}/{expected.Count} groups {sites.Length} sites {assigned} skills {noGround} no ground sample={inView} {overlaps}");
                rows.Add(new{id,expected=expected.Count,groups=pairs.Length,sites=sites.Length,supply=supply.Length,
                    sight,hearing,passive=sites.Length-sight-hearing,assigned,missing,noGround,overlaps,
                    inView,sample=first?.InstanceId,ms=clock.ElapsedMilliseconds,
                    warning=field.Issues.FirstOrDefault(i=>i.Contains("expansion") || i.Contains("unreadable"))});
            }
            var summary=new{maps=rows.Count,visitedFields,groups,total,active,withAction};
            WriteNew("fields.json",new{schema=1,stage,release,modules,catalogHash,profileHash,liveClient=false,
                assistedPlacement=true,summary,rows});
            Progress.WriteLine(JsonSerializer.Serialize(summary));
            Require(rows.Count==30 && visitedFields==rows.Count,"some expansion fields unavailable");
            return 0;
        }
    }

    static int Ambient(string stage, Row[] catalog)
    {
        using var session=new Session();
        return session.AuditAmbient(stage,catalog);
    }
}
