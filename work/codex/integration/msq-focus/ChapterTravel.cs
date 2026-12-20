using System.Numerics;
using System.Reflection;
using System.Text.Json.Nodes;
using Reimagined.Runs;
using Reimagined.Server;

// Uses msq-host's isolated Bridge. Placement at a checked floor and a return to
// the starting town are test assistance. Neither operation sets attunement bits.
internal static partial class Probe
{
    sealed partial class Session
    {
        sealed record CrystalCheck(int id, int zone, bool listed, int group, long instance,
            bool landing, bool exactFloor, bool reachable, float[]? feet, string? reason);

        sealed class TravelCheck(int territory, int hub, int target)
        {
            public int zone { get; } = territory;
            public int main { get; } = hub;
            public int shard { get; } = target;
            public string? reason { get; set; }
            public string phase { get; set; } = "geometry";
            public long funding { get; set; }
            public long before { get; set; }
            public long fee { get; set; }
            public long after { get; set; }
            public bool paid { get; set; }
            public bool free { get; set; }
            public bool roundTrip { get; set; }
            public List<string> refusals { get; } = [];
        }

        static bool CrystalFault(Exception e) => e is InvalidDataException or IOException or
            InvalidOperationException or ArgumentException or KeyNotFoundException or
            UnauthorizedAccessException or RuleException or TargetInvocationException;

        static string CrystalError(Exception e) => e is InvalidDataException &&
            System.Text.RegularExpressions.Regex.IsMatch(e.Message, @"\A[a-z0-9.:-]{1,100}\z")
            ? e.Message : e is RuleException r ? r.Code : e.GetType().Name;

        // Check the exact pop independently: FieldTerritory.Stand may also search
        // nearby rings. For interaction use the actual marker, never the pop.
        static bool ExactPop(TerritoryMap map, double[] point)
        {
            var mover = map.Collision.Mover;
            float x=(float)point[0], y=(float)point[1], z=(float)point[2];
            return mover.World.TryGetGround(x,z,y+1,y-1,mover.Settings.MinStandNormalY,out var floor,out _) &&
                Math.Abs(floor-point[1])<1 && mover.CanStandAt(new Vector3(x,floor,z));
        }

        static float[]? CrystalFloor(TerritoryMap map, TravelCatalog.ChapterCrystal crystal, bool main)
        {
            var mover = map.Collision.Mover;
            double radius = main ? TerritoryNpcs.AetheryteRange : TerritoryNpcs.ShardRange;
            // Try distinct ground layers rather than accepting a ceiling at another height.
            for(int ring=0; ring*.25 < radius; ring++)
            for(int j=0; j<Math.Max(1,8*ring); j++)
            {
                double theta = Math.Tau*j/Math.Max(1,8*ring);
                float x=(float)(crystal.X + ring*.25*Math.Cos(theta));
                float z=(float)(crystal.Z + ring*.25*Math.Sin(theta));
                for(int k=0;k<12;k++)
                {
                    float hi=(float)crystal.Y + (k%2==0 ? -k/2 : (k+1)/2);
                    if(!mover.World.TryGetGround(x,z,hi,hi-1,mover.Settings.MinStandNormalY,out var y,out _) ||
                        !(Math.Abs(y-crystal.Y) <= StoryBook.VerticalTolerance)) continue;
                    var feet = new Vector3(x,y,z);
                    if(!mover.CanStandAt(feet) || map.Exits.Any(e=>e.Contains(feet + .9f*Vector3.UnitY))) continue;
                    return [x,y,z];
                }
            }
            return null;
        }

        CrystalCheck InspectCrystal(TravelCatalog cat, TravelCatalog.ChapterCrystal c)
        {
            var a=cat.Aetherytes[c.Id];
            bool landing=false, exact=false;
            float[]? floor=null;
            CrystalCheck Result(string? why) => new(c.Id, c.Territory, a.TeleportListed, a.Group,
                c.InstanceId, landing, exact, floor!=null, floor, why);
            try
            {
                if(world.Map(c.Territory) is not {Kind:"field" or "town"} map) return Result("missing-map");
                if(a.Arrival is not {Length:3} p || a.Territory!=c.Territory || a.Invisible || a.RequiredQuest!=null)
                    return Result("invalid-catalog-row");
                landing=runs.ChapterLandingReady?.Invoke(a)==true;
                exact=ExactPop(map,p);
                floor=CrystalFloor(map,c,a.TeleportListed);
                return Result(!landing ? "host-landing-refused" : !exact ? "pop-floor-unconfirmed" :
                    floor==null ? "no-marker-floor" : null);
            }
            catch(Exception e) when(CrystalFault(e)) {return Result(CrystalError(e));}
        }

        void TravelFixturePosition(int zone, Vector3 p)
        {
            Require(!host.Auto && !host.InDuty && !fields.Present(Id) && world.Maps.ContainsKey(zone),
                "town-position-unavailable");
            var actor=Id;
            Require(arrive.Invoke(host,[zone,(double)p.X,(double)p.Y,(double)p.Z,0d,"isolated crystal fixture"]) is true,
                "town-position-refused");
            host.Drain();
            Ready();
            Require(Id==actor && Zone==zone && Vector3.DistanceSquared(Feet,p)<.00001f,"unexpected-town-position");
        }

        void TravelTransaction(TravelCatalog cat, CrystalCheck main, CrystalCheck? shard, TravelCheck check)
        {
            check.phase="fresh";
            Fresh(new Row(main.zone,0,1,142,[],[],[],[],new Reward(0,0,[],[],"")),"-travel");
            Require(Act(new JsonObject{["type"]="inv-sync"}).Any(v=>(string?)v["type"]=="inv"),"inventory-sync");
            var start=Feet;
            var actor=Id;
            bool Attuned(int id)=>Read().ClientQuests?.Attuned.Contains(id)==true;
            Require(Zone==130 && !Attuned(main.id) && (shard==null || !Attuned(shard.id)),"pre-attuned");
            long fare=cat.Fee(130,main.zone);
            Require(cat.Telepo.ContainsKey(130) && cat.Telepo.ContainsKey(main.zone) && fare is >=100 and <=999,
                "missing-fare-input");
            check.funding=Math.Max(0L,fare-Read().Gil);
            if(check.funding>0) Require(runs.ChangeGil(Operation(),check.funding).Result.Accepted,"fixture-funding");
            check.before=Read().Gil;

            JsonObject RequestTravel(JsonObject msg, string? refuse=null, int destination=0)
            {
                long token=++serial;
                msg["ctx"]=token;
                bool attune=(string?)msg["type"]=="aetheryte-op";
                string type=attune?"aetheryte-result":"travel-result";
                var before=Read();
                var here=Feet;
                int zone=Zone;
                var replies=Act(msg);
                var response=replies.SingleOrDefault(v=>(string?)v["type"]==type && (long?)v["ctx"]==token)
                    ?? throw new InvalidDataException("no-correlated-reply");
                Require(Id==actor && (attune ? (int?)response["id"]==(int?)msg["id"] :
                    (string?)response["op"]==(string?)msg["op"]),"wrong-reply");
                if(replies.Any(v=>(string?)v["type"]=="travel-failed"))
                    throw new InvalidDataException("arrival-refused");
                if(refuse!=null)
                {
                    Require((bool?)response["accepted"]==false && Reason(response)==refuse &&
                        Ledger(before)==Ledger(Read()) && Zone==zone && Feet==here,"unexpected-refusal:"+Reason(response));
                    check.refusals.Add(refuse);
                    return response;
                }
                Require((bool?)response["accepted"]==true,"rejected:"+Reason(response));
                if(destination!=0)
                {
                    var end=cat.Aetherytes[destination];
                    var p=end.Arrival!;
                    Require(replies.Count(v=>(string?)v["type"]=="zone" && (int?)v["territory"]==end.Territory)==1 &&
                        (int?)response["territory"]==end.Territory && Zone==end.Territory &&
                        Vector3.DistanceSquared(Feet,new Vector3((float)p[0],(float)p[1],(float)p[2]))<.00001f,
                        "unconfirmed-arrival");
                    Ready();
                }
                else Require(Zone==zone && Feet==here && before.Gil==Read().Gil,"unexpected-query-effect");
                return response;
            }
            JsonObject Query()=>new(){["type"]="travel-op",["op"]="teleport-query",["aetheryte"]=main.id};
            JsonObject Commit()=>new(){["type"]="travel-op",["op"]="teleport-commit"};
            JsonObject Network(int target)=>new(){["type"]="travel-op",["op"]="aethernet",["from"]=main.id,["to"]=target};
            JsonObject Visit(CrystalCheck site)=>new(){["type"]="aetheryte-op",["op"]="attune",
                ["id"]=site.id,["instance"]=site.instance};
            void Stand(CrystalCheck site)
            {
                var p=site.feet!;
                TravelFixturePosition(site.zone,new Vector3(p[0],p[1],p[2]));
            }
            void Attune(CrystalCheck site)
            {
                Stand(site);
                var wrong=Visit(site);
                wrong["instance"]=site.instance+1;
                RequestTravel(wrong,"chapter-crystal-instance");
                Require(!Attuned(site.id),"false-attunement");
                var reply=RequestTravel(Visit(site));
                Require((bool?)reply["newlyAttuned"]==true && Attuned(site.id),"no-new-attunement");
                Require((bool?)RequestTravel(Visit(site))["newlyAttuned"]==false,"duplicate-attunement");
            }

            check.phase="preconditions";
            Require((int?)RequestTravel(Query(),"not-attuned")["code"]==5,"not-attuned-code");
            RequestTravel(Visit(main),"chapter-crystal-location");
            check.phase="main-attunement";
            Attune(main);
            if(shard!=null) RequestTravel(Network(shard.id),"not-attuned");
            TravelFixturePosition(130,start);
            check.phase="teleport-query";
            var query=RequestTravel(Query());
            Require((long?)query["fee"]==fare && Read().Gil==check.before,"wrong-quote");
            check.phase="teleport-commit";
            var paid=RequestTravel(Commit(),destination:main.id);
            check.fee=(long?)paid["fee"]??-1;
            check.after=Read().Gil;
            Require(check.fee==fare && check.after==check.before-fare && (long?)paid["gil"]==check.after,
                "wrong-charge");
            RequestTravel(Commit(),"no-pending-teleport");
            check.paid=true;
            if(shard==null) {check.reason="no-confirmed-shard";return;}
            check.phase="shard-attunement";
            Attune(shard);
            Stand(main);
            check.phase="aethernet";
            var free=RequestTravel(Network(shard.id),destination:shard.id);
            Require((long?)free["fee"]==0 && Read().Gil==check.after && (long?)free["gil"]==check.after &&
                Attuned(main.id) && Attuned(shard.id),"wrong-shard-charge");
            if(shard.zone!=main.zone)
            {
                Stand(shard);
                var back=new JsonObject {["type"]="travel-op",["op"]="aethernet",["from"]=shard.id,["to"]=main.id};
                Require((long?)RequestTravel(back,destination:main.id)["fee"]==0 && Read().Gil==check.after,
                    "wrong-return-charge");
                check.roundTrip=true;
            }
            check.free=true;
            check.phase="done";
        }

        // Only inspect explicitly indexed, local alternatives. These checks do not
        // update the catalogue, spawn a character or authorize travel.
        public object ReviewTravelPops(bool heavensward)
        {
            var rows = new List<object>();
            (string,int)[] areas = heavensward
                ? [("hw",397),("hw",398),("hw",400),("hw",401),("hw",402),("hw",418),("hw",419),("hw",478)]
                : [("dt",1188),("shb",815)];
            foreach(var (suffix,zone) in areas)
            {
                var map=world.Map(zone) ?? throw new InvalidDataException("map-not-loaded");
                using var doc=System.Text.Json.JsonDocument.Parse(File.ReadAllBytes(Path.Combine(Root,
                    "data/original-client",heavensward ? "e27-blk-npcs-hw/aetherytes.json" : "travel/aetherytes-"+suffix+".json")));
                foreach(var row in doc.RootElement.GetProperty("aetherytes").EnumerateArray())
                {
                    var id=row.GetProperty("aetheryteId").GetInt32();
                    if(row.GetProperty("territory").GetInt32()!=zone || !heavensward && id is not (140 or 141 or 161 or 204)) continue;
                    foreach(var item in row.GetProperty("levels").EnumerateArray())
                    {
                        var pop=item.GetProperty("levelId").GetInt64();
                        var point=item.GetProperty("position").EnumerateArray().Select(p=>p.GetDouble()).ToArray();
                        var target=new Vector3((float)point[0],(float)point[1],(float)point[2]);
                        var floor=FieldTerritory.Stand(map.Collision,target);
                        rows.Add(new{zone,id,pop,slot=item.GetProperty("slot").GetInt32(),inside=map.Pops.ContainsKey(pop),exact=ExactPop(map,point),
                            grounded=floor is {} p && Math.Abs(p.Y-point[1])<1});
                    }
                }
            }
            return rows;
        }

        public object MapCoverage()
        {
            var cat=Field<TravelCatalog>(runs,"travelCatalog");
            var maps=world.AllMaps.Where(m=>m.Kind is "field" or "town" or "indoor")
                .DistinctBy(m=>m.TerritoryId).OrderBy(m=>m.TerritoryId).ToDictionary(m=>m.TerritoryId);
            var links=maps.Values.SelectMany(m=>m.Exits.Select(e=>new
            {
                from=m.TerritoryId,to=e.DestinationTerritoryId,exit=e.InstanceId,
                hasLanding=e.DestinationPopId is {} pop && maps.TryGetValue(e.DestinationTerritoryId,out var dest) &&
                    dest.Pops.ContainsKey(pop)
            })).ToArray();
            var lines=cat.ZoneLines.SelectMany(l=>l.Candidates.Append(l.Territory).Distinct().Where(maps.ContainsKey)
                .Select(origin=>new{from=origin,to=l.Dest,exit=l.ExitId,
                    hasLanding=l.DestPos!=null && maps.ContainsKey(l.Dest)})).ToArray();
            return new
            {
                areas=maps.Values.Select(m=>new{zone=m.TerritoryId,m.Kind,m.BgName,fee=cat.Telepo.ContainsKey(m.TerritoryId)}).ToArray(),
                links, lines,
                crystals=cat.Aetherytes.Values.OrderBy(a=>a.Id).Select(a=>new
                {
                    a.Id,a.Territory,a.TeleportListed,a.Invisible,a.Group,arrival=a.Arrival!=null,
                    loaded=maps.ContainsKey(a.Territory),chapter=cat.ChapterCrystals.ContainsKey(a.Id)
                }).ToArray()
            };
        }

        public object ChapterTravelProbe()
        {
            var cat=Field<TravelCatalog>(runs,"travelCatalog");
            Require(TravelCatalog.ChapterTravelEnabled && runs.ChapterLandingReady!=null &&
                cat.ChapterCrystals.Count>0 && isolated.StartsWith(Output+Path.DirectorySeparatorChar,StringComparison.Ordinal),
                "chapter-travel-inactive");
            var filter=Environment.GetEnvironmentVariable("MSQ_TRAVEL_ZONES");
            int[] zones=string.IsNullOrWhiteSpace(filter)
                ? cat.ChapterCrystals.Values.Select(c=>c.Territory).Distinct().Order().ToArray()
                : filter.Split(',').Select(s=>int.Parse(s,System.Globalization.CultureInfo.InvariantCulture)).ToArray();
            Require(zones.Length>0 && zones.Distinct().Count()==zones.Length && zones.All(z=>z>0),"invalid-zone-list");
            var rows=new List<CrystalCheck>();
            var samples=new List<TravelCheck>();
            var absent=new List<int>();
            foreach(var zone in zones)
            {
                var markers=cat.ChapterCrystals.Values.Where(c=>c.Territory==zone).OrderBy(c=>c.Id).ToArray();
                if(markers.Length==0) {absent.Add(zone);continue;}
                // Terrain is retained by the session. The CLI can run disjoint groups
                // of two to four maps in fresh sessions without retaining geometry.
                if(zones.Length>4 && GC.GetTotalMemory(false)>Math.Min(3L<<30,GC.GetGCMemoryInfo().TotalAvailableMemoryBytes/2))
                {
                    foreach(var c in markers)
                    {
                        var a=cat.Aetherytes[c.Id];
                        rows.Add(new(c.Id,zone,a.TeleportListed,a.Group,c.InstanceId,false,false,false,null,"split-session-required"));
                    }
                    continue;
                }
                var local=markers.Select(c=>InspectCrystal(cat,c)).ToArray();
                rows.AddRange(local);
                foreach(var hub in local.Where(c=>c.listed && c.group>0))
                {
                    var shard=local.FirstOrDefault(c=>!c.listed && c.group==hub.group && c.reason==null);
                    if(hub.id==70 && zones.Contains(419))
                        shard=InspectCrystal(cat,cat.ChapterCrystals[83]);
                    var sample=new TravelCheck(zone,hub.id,shard?.id??0);
                    samples.Add(sample);
                    if(hub.reason!=null) {sample.reason=hub.reason;continue;}
                    try {TravelTransaction(cat,hub,shard,sample);}
                    catch(Exception e) when(CrystalFault(e)) {sample.reason=CrystalError(e);}
                }
            }
            return new {catalog=cat.ChapterCrystals.Count,zones,absent,rows,samples,
                ready=rows.Count(x=>x.reason==null),paid=samples.Count(x=>x.paid),free=samples.Count(x=>x.free),
                failures=samples.Count(x=>x.reason!=null)};
        }
    }
}
