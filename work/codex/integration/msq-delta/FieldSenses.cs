using System.Numerics;
using System.Text.Json;
using Reimagined.Server;

internal static partial class Probe
{
    sealed partial class Session
    {
        public int CheckSenses(string stage, Row[] catalog)
        {
            using var file=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(Root,"data/original-client/ambient-expansion.json")));
            var regions=file.RootElement.GetProperty("zones").EnumerateObject().Select(z=>
                int.Parse(z.Name,System.Globalization.CultureInfo.InvariantCulture)).Chunk(6);
            var checks=new List<object>();
            int passed=0;
            var row=catalog.First(r=>r.Level==50 && r.Steps.All(s=>s.Op!="kill"));
            foreach(var maps in regions)
            foreach(string mode in new[]{"vision","hearing","passive"})
            {
                var sample=(
                    from z in maps
                    let f=fields.Territories[z]
                    from s in f.Spawns
                    where s.Aggro==mode && s.StatSource.Contains("estimated senses")
                    let aim=new Vector3((float)Math.Sin(s.Facing),0,(float)Math.Cos(s.Facing))
                    let point=FieldTerritory.Stand(f.Map.Collision,s.Home+(mode=="vision"?5f:-5f)*aim,1f,1f)
                    where point.HasValue
                    let at=point.GetValueOrDefault()
                    where Vector3.DistanceSquared(s.Home,at) is >18f and <32f &&
                        f.Map.Collision.World.HasLineOfSight(s.Home+Vector3.UnitY*1.4f,at+Vector3.UnitY*1.4f)
                        && f.Spawns.All(t=>t==s || Vector3.DistanceSquared(t.Home,at)>17f*17f)
                    select (z,s,at)).FirstOrDefault();
                var (id,site,floor)=sample;
                if(site is null) throw new InvalidDataException($"no isolated {mode} candidate for {maps[0]}");
                Fresh(row,"-sense-"+id+"-"+mode);
                Require((bool)arrive.Invoke(host,[id,(double)floor.X,(double)floor.Y,(double)floor.Z,0d,"field notice fixture"])!, "travel");
                host.Drain(); Ready();
                int targetAt=-1,damageAt=-1;
                var hp=fields.View(Read(),Field<long>(host,"tick"))!.Self.Health;
                for(int i=1;i<=(mode=="passive"?240:400);i++)
                {
                    host.Tick();host.Drain();
                    var v=fields.View(Read(),Field<long>(host,"tick"))!;
                    var enemy=v.Monsters.Single(m=>m.Id==site.Id);
                    if(enemy.State=="engaged" && enemy.TargetId==Id && targetAt==-1) targetAt=i;
                    if(v.Self.Health<hp) {damageAt=i;break;}
                }
                bool ok=mode=="passive" ? targetAt<0 && damageAt<0 : targetAt>=0 && damageAt>=targetAt;
                checks.Add(new{zone=id,mode,site.Id,site.BNpcBaseId,site.BNpcNameId,site.Level,targetAt,damageAt,ok});
                Console.WriteLine($"SENSE {id} {mode} {site.Id} target={targetAt} damage={damageAt} ok={ok}");
                if(ok) passed++;
            }
            WriteNew("senses.json",new{schema=1,stage,release,modules,catalogHash,profileHash,liveClient=false,
                assistedPlacement=true,passed,checks});
            Progress.WriteLine($"Senses {passed}/{checks.Count}");
            Require(passed==15 && checks.Count==15,"field sensing");
            return 0;
        }
    }

    static int Senses(string stage, Row[] catalog)
    {
        using var session=new Session();
        return session.CheckSenses(stage,catalog);
    }
}
