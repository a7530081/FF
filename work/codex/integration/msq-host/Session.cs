using System.Diagnostics;
using System.Numerics;
using System.Reflection;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

internal static partial class Probe
{
    sealed record Rejection(string Test, int Seq, string Reason, double? Distance);
    sealed record Milestone(int Seq, string Op, int Zone, int Instance, int? Next, double Distance, int[] Scenes, float[] Feet,
        double WalkMetres=0,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
        Defeat? Kill=null);
    sealed record Passage(int Seq,string Operation,int From,int To,int Pop,string Message,double FloorOffset);
    sealed class Evidence
    {
        public Evidence() { }
        public Evidence(Row q)
        {
            Id=q.Id; Version=versionOf[q.Id]; Level=q.Level;
            Required=q.Previous; Historical=q.Clears;
        }
        public int Id { get; init; }
        public string Version { get; init; } = "";
        public int Level { get; init; }
        public int[] Required { get; init; } = [];
        public int[] Historical { get; init; } = [];
        public int[] Additional { get; set; } = [];
        public int[] Seeded { get; set; } = [];
        public bool Registered { get; set; }
        public bool OfferMapServed { get; set; }
        public bool CharacterReady { get; set; }
        public bool Accepted { get; set; }
        public bool Paid { get; set; }
        public bool ClaimReplayRejected { get; set; }
        public List<Milestone> Progress { get; init; } = [];
        public List<Passage> Travel { get; init; } = [];
        public List<Rejection> Refusals { get; init; } = [];
        public int? StoppedAt { get; set; }
        public string? Blocker { get; set; }
        public int? StoppedZone { get; set; }
        public string? Fault { get; set; }
        public long Gil { get; set; }
        public long Experience { get; set; }
        public int ItemCount { get; set; }
        public int? Choice { get; set; }
    }

    static T Field<T>(object obj, string name) =>
        (T)(obj.GetType().GetField(name, BindingFlags.Instance|BindingFlags.NonPublic)?.GetValue(obj)
            ?? throw new InvalidDataException("missing field "+name));

    sealed partial class Session : IDisposable
    {
        readonly Bridge host;
        readonly RunService runs;
        readonly TerritoryCatalog world;
        readonly FieldWorlds fields;
        readonly QuestCatalog quests;
        readonly MethodInfo arrive;
        readonly string isolated;
        readonly HashSet<string> visited=[];
        int serial;
        string Id => host.CharacterId;
        int Zone => Field<int>(host,"territory");
        Vector3 Feet => host.StudyPlayerFeet() ?? Field<Vector3>(host,"townFeet");
        Operation Operation()=>new($"msq-fixture-{++serial}",Bridge.Owner,Id);
        Career Read()=>runs.GetCharacter(Bridge.Owner,Id).Career;
        JsonObject[] Act(JsonObject msg) { host.Handle(msg); return host.Drain().Select(s=>JsonNode.Parse(s)!.AsObject()).ToArray(); }
        void Ready() => Act(new JsonObject{["type"]="ready"});

        public Session()
        {
            var dir=Path.Combine(Output,"of-selftest-"+Guid.NewGuid().ToString("N"));
            Require(!Directory.Exists(dir) && !File.Exists(dir),"fixture already exists");
            var created=Directory.CreateDirectory(dir);
            Require(!created.Attributes.HasFlag(FileAttributes.ReparsePoint) && created.Parent?.FullName==Output &&
                created.GetFileSystemInfos().Length==0, "unsafe fixture location");
            isolated=created.FullName;
            var options=new Reimagined.OriginalFront.Args(Root,isolated,0,130,false,0,true,"MSQ Fixture",false,
                ClientTimed:false,NativeMove:false){ExplicitTerritory=true};
            host=new Bridge(options)
            {
                QuestTrialIds=QuestTrial.FromEnvironment(),
                StationSwitches=StationTrial.FromEnvironment()
            };
            try
            {
                host.Load();
                // Catalog construction is atomic. Report the original refusal once before creating test roles.
                var registration=host.Log.LastOrDefault(line=>line.StartsWith("MSQ BATCH ",StringComparison.Ordinal));
                Require(registration?.StartsWith("MSQ BATCH registered=",StringComparison.Ordinal)==true,
                    registration ?? "missing batch registration");
                runs=Field<RunService>(host,"runs");
                world=Field<TerritoryCatalog>(host,"territories");
                fields=Field<FieldWorlds>(host,"fields");
                quests=Field<QuestCatalog>(host,"quests");
                arrive=typeof(Bridge).GetMethod("ArriveTravel",BindingFlags.NonPublic|BindingFlags.Instance)
                    ?? throw new InvalidDataException("missing position helper");
                var live=Field<Reimagined.OriginalFront.Args>(host,"a");
                Require(live.SelfTest && live.Port==0 && live.StateDir==isolated && !live.AutoEngage,"host safety");
                Require(quests.Find(Reserved)==null,"dedicated escort route leaked into generic batch");
                Console.WriteLine($"MSQ MAP 144 served={world.Map(144)!=null} field={fields.IsField(144)}");
                Act(new JsonObject{["type"]="hello"});
                Ready();
            }
            catch { host.Dispose(); throw; }
        }

        public void Dispose()
        {
            try { runs.Flush(); }
            finally { host.Dispose(); }
        }

        // Every attempted objective starts from a freshly created, separately named THM.
        // The only field manipulation is an assisted placement by the same travel routine
        // as the host. No collision/zone callback is replaced by a permissive predicate.
        void Fresh(Row row,string variant="")
        {
            var actor="probe-"+row.Id+variant;
            Require(visited.Add(actor),"duplicate test character");
            var answer=Act(new JsonObject {["type"]="select",["careerId"]=actor,["name"]="Batch Tester",
                ["startTerritory"]=130,["job"]="THM"});
            Require(Id==actor && Zone==130 && !fields.Present(Id) && !host.InDuty &&
                answer.All(a=>(string?)a["type"]!="select-failed"),"select fresh THM");
            Ready();
            var old=Read();
            Require((old.ClientQuests?.Completed.Count??0)==0 && (old.ClientQuests?.Active.Count??0)==0 &&
                old.RewardedQuestIds.Count==0 && old.SelectedJobId=="THM" && old.ActiveRunId==null &&
                old.Progress["THM"] is {Level:1,Experience:0}, "nonempty synthetic role");
            Require(old.Equipment.ContainsKey("weapon"),"missing starter equipment");
            var required=Enumerable.Range(1,row.Level-1).Sum(RunService.CareerExperienceToNext);
            runs.GrantCareerExperience(Operation(),"THM",required);
            Require(Read().Progress["THM"].Level==row.Level,"level fixture");
            if(NeedsFieldGear(row) || row.Steps.Any(s=>s is {Op:"kill",Triggers.Length:3})) EquipHuntFixture(row);
            Act(new JsonObject{["type"]="command",["name"]="auto off"});
            Require(!host.Auto,"autobattle");
        }

        static bool NeedsFieldGear(Row row) => row.Steps.Any(s=>s.Op=="wild" ||
            s.Op=="kill" && (s.Triggers?.Any(t=>t.EventAction>0)==true || s.Sites.Any(t=>t.Enemy is {Human:true} or {Appearance:not null})));

        // The recommendation track stops at 50. For later field objectives,
        // resolve the main hand and armour against this host's loaded TC rows.
        // The old three-group hunt keeps its original three-piece fixture.
        Dictionary<int,int> HuntGear(Row row,HashSet<int> rewardIds)
        {
            if(!NeedsFieldGear(row))
            {
                var set=RecommendedGear.Load(Root)?.For("THM",row.Level)
                    ?? throw new InvalidDataException("missing THM hunt gear");
                return new[]{0,3,6}.ToDictionary(k=>k,k=>set.Slots[InvContainers.SlotNames[k]]);
            }
            var catalog=Field<ItemCatalog>(runs,"items");
            var look=Read().Appearance;
            var candidates=catalog.Rows.Values.Where(item=>item.IsEquipment && item.MainModel!=0 &&
                item.LevelEquip>0 && item.LevelEquip<=row.Level && item.GrandCompany==0 &&
                catalog.UsableBy(item,"THM") && catalog.CanWear(item,look.RaceId,look.Gender) &&
                !rewardIds.Contains(item.Id) && item.Blocked.All(k=>k==1)).ToArray();
            var chosen=new Dictionary<int,int>();
            foreach(int slot in new[]{0,2,3,4,6,7})
            {
                var best=candidates.Where(item=>item.Slots is [var only] && only==slot &&
                    (slot==0 ? item.Mag>0 : item.DefPhys>0 && item.DefMag>0))
                    .OrderByDescending(item=>item.ItemLevel)
                    .ThenByDescending(item=>slot==0 ? item.Mag : item.DefPhys+item.DefMag)
                    .ThenBy(item=>item.Id).FirstOrDefault()
                    ?? throw new InvalidDataException($"missing THM field gear slot {slot}");
                chosen.Add(slot,best.Id);
            }
            return chosen;
        }

        void EquipHuntFixture(Row row)
        {
            var initial=runs.GetInventorySnapshot(Operation());
            var starter=initial.Equipped.Single(e=>e.Slot==0);
            var weapon=runs.FindItem(starter.ItemId) ?? throw new InvalidDataException("unknown starter weapon");
            var rewardIds=row.Rewards.Items.Concat(row.Rewards.Optional).Select(i=>i.Id).ToHashSet();
            var chosen=HuntGear(row,rewardIds);
            foreach(var (slot,id) in chosen)
            {
                var item=runs.FindItem(id) ?? throw new InvalidDataException("unknown hunt equipment "+id);
                Require(!rewardIds.Contains(id) && item.Slots.Contains(slot) && item.LevelEquip<=row.Level &&
                    (slot==0 ? item.Mag>weapon.Mag : item.DefPhys>0 && item.DefMag>0),"invalid hunt equipment "+id);
                var grant=runs.GrantItem(Operation(),id,1);
                Require(grant.Result.Accepted,"hunt gear grant "+id+" "+grant.Result.Reason);
                var src=grant.Result.Changed.Single(c=>c.ItemId==id && c.Quantity==1);
                var current=initial.Equipped.SingleOrDefault(e=>e.Slot==slot);
                var equip=runs.InventoryOperate(Operation(),new InventoryRequest(current==null ? "move" : "exchange",
                    src.Container,src.Slot,1,id,InvContainers.Equipped,slot,current==null ? 0 : 1,current?.ItemId??0));
                Require(equip.Result.Accepted && equip.Result.EquippedChanged && equip.Job=="THM" && equip.Level==row.Level,
                    "THM cannot equip "+id+" "+equip.Result.Reason);
            }
            var worn=runs.EquippedGear(Bridge.Owner,Id).Gear;
            var role=Read();
            Require(chosen.All(k=>worn.Any(p=>p.Slot==k.Key && p.ItemId==k.Value && p.Condition>0)) &&
                role.Gil==initial.Gil && role.SelectedJobId=="THM" && role.Progress["THM"].Level==row.Level &&
                (role.ClientQuests?.Completed.Count??0)==0 && (role.ClientQuests?.Active.Count??0)==0 &&
                role.RewardedQuestIds.Count==0,"hunt preparation changed eligibility or payment");
            Console.WriteLine($"MSQ HUNT gear quest={row.Id} THM/{row.Level} slots={string.Join(',',chosen.Values)}");
        }

        void Seed(Row row, params int[] ids)
        {
            if(ids.Length==0) return;
            var allowed=row.Previous.Concat(Extras(row.Id)).ToHashSet();
            if(row.Id==69186) allowed.Add(68784);
            if(ReferenceEquals(row,rubyRow) || Environment.GetEnvironmentVariable("OF_DIVE")=="1" && row.Id is 69951 or 69304 or 69183 or 68022) allowed.Add(68020);
            Require(ids.Distinct().Count()==ids.Length && ids.All(id=>id!=row.Id && allowed.Contains(id)),
                "invalid prerequisite injection");
            runs.QuestGrant(Operation(),ids);
            var actual=Read();
            Require(ids.All(actual.ClientQuests!.Completed.Contains) &&
                !actual.ClientQuests!.Completed.Contains(row.Id) && !actual.RewardedQuestIds.Contains(row.Id),
                "fixture granted target");
        }

        static int[] Extras(int id)=>id switch
        {
            67199 => [66236],
            69307 => [66236,66031],
            _ => []
        };

        // A distinct negative role for non-standard dependencies isolates the
        // missing fact. The main role then lacks only its last declared prerequisite.
        string? QualificationControls(Row row, Evidence ev, Stage offer)
        {
            rubyRow=null;
            rubyHeight=-1;
            if(row.Id==68023 && Environment.GetEnvironmentVariable("OF_DIVE")=="1")
            {
                Require(row.Level==63 && row.Previous.SequenceEqual([68022]) && row.Clears.Length==0 &&
                    ReferenceEquals(offer,row.Steps[0]) && offer is { Seq:0, Op:"accept", Block:"",
                        Sites:[{Kind:"npc",Territory:613,Actor:1019978,Instance:6830086}] },
                    "unexpected ruby offer");
                rubyRow=row;
            }
            if(row.Id==68022 && Environment.GetEnvironmentVariable("OF_DIVE")=="1")
            {
                Require(row.Level==63 && row.Previous.SequenceEqual([68021]) &&
                    row.Steps[1] is {Seq:1,Op:"talk",Sites:[{Territory:613,Actor:1019978,Instance:6830086}]},
                    "unexpected underwater survey");
                rubyRow=row;
            }
            ev.Additional=Extras(row.Id);
            Require((row.Id==65899 && row.Clears.SequenceEqual([59,60,61])) ||
                (row.Id!=65899 && row.Clears.Length==0),"unexpected duty requirements");
            if(row.Clears.Length==0 && ev.Additional.Length==0) return null;
            if(row.Clears.Length>0)
            {
                Fresh(row,"-clear");
                Seed(row,row.Previous);
                foreach(var cfc in row.Clears[..^1]) runs.AwardDutyClear(Operation(),cfc,0,0);
                Require(Read().FirstDutyClears!.SetEquals(row.Clears[..^1]),"partial clear fixture");
                if(Place(offer.Sites.Single()) is {} problem) return problem;
                Deny(row,offer,ev,"missing-clear");
            }
            foreach(var id in ev.Additional.Except(row.Previous))
            {
                Fresh(row,"-extra-"+id);
                Seed(row,row.Previous.Concat(ev.Additional).Distinct().Where(x=>x!=id).ToArray());
                if(Place(offer.Sites.Single()) is {} problem) return problem;
                Deny(row,offer,ev,"missing-extra-"+id);
            }
            return null;
        }

        void Qualify(Row row, Evidence ev, Stage offer)
        {
            Seed(row,row.Previous[..^1].Concat(ev.Additional).Distinct().ToArray());
            if(ReferenceEquals(row,rubyRow) && row.Id==68023)
            {
                Require(rubyHeight==25 && Read().ClientQuests!.Completed.SetEquals([68020]),"ruby ability fixture");
                ev.Additional=[68020];
            }
            Deny(row,offer,ev,"missing-prerequisite");
            if(Environment.GetEnvironmentVariable("OF_DIVE")=="1" && row.Id is 69951 or 69304 or 69183 or 68022)
            {
                Seed(row,68020);
                ev.Additional=[..ev.Additional,68020];
            }
            var expected=row.Previous.Concat(ev.Additional).Distinct().ToArray();
            Seed(row,row.Previous[^1]);
            if(row.Clears.Length>0) Require(Read().FirstDutyClears!.SetEquals(row.Clears),"clear fixture");
            var current=Read();
            Require(current.ClientQuests!.Completed.SetEquals(expected) &&
                current.ClientQuests.Active.Count==0 && current.RewardedQuestIds.Count==0 &&
                current.SelectedJobId=="THM" && current.Progress["THM"].Level==row.Level,"unexpected eligibility fixture");
            ev.Seeded=expected;
            ev.CharacterReady=true;
        }

        // TerritoryMap is a reference type with a fixed collision source and pop table.
        // Cache only geometry in this Session, never a character, reply or quest state.
        readonly record struct PlacementKey(TerritoryMap Map,int Territory,string Kind,int Actor,int Instance,
            Vector3 Point,int EventAction,float Radius,float SayRadius,float HalfHeight,bool Far);
        const int PlacementLimit=512;
        readonly Dictionary<PlacementKey,(Vector3 Floor,Vector3? End)> placements=[];
        int approachHits,groundHits,placementSearches,placementHighWater;

        internal (int ApproachHits,int GroundHits,int Searches,int Entries) TakePlacementStats()
        {
            var stats=(approachHits,groundHits,placementSearches,placementHighWater);
            approachHits=groundHits=placementSearches=0;
            return stats;
        }

        // Find actual collision under the target or one of the nearest points in reach.
        // Missing geometry is an explicit open result and is never approximated.
        static float VisitRadius(Site t)=>t.SayRadius>0 ? t.SayRadius : t.Radius>0 ? t.Radius : 6f;
        Vector3? Ground(Site site,TerritoryMap map,bool far)
        {
            float limit=VisitRadius(site), minFar=(limit+1)*(limit+1);
            var radii=far ? new[]{8,10,12,16,24,32,48,(int)MathF.Ceiling(limit+2)} : new[]{0,1,2,3,4,5};
            foreach(int r in radii)
            for(int j=0;j<(r==0?1:16);j++)
            {
                var t=j*MathF.Tau/16;
                var at=site.Point + r*new Vector3(MathF.Cos(t),0,MathF.Sin(t));
                if(FieldTerritory.Stand(map.Collision,at,3,4) is not {} floor) continue;
                var d=Vector3.DistanceSquared(site.Point,floor);
                if(float.IsFinite(d) && (far?d>=minFar:d<(limit==6 ? 35.9f : limit*limit))) return floor;
            }
            if(far)
            {
                foreach(var pop in map.Pops.Values.OrderBy(p=>Vector3.DistanceSquared(p.Position,site.Point)))
                {
                    if(FieldTerritory.Stand(map.Collision,pop.Position) is {} valid &&
                        Vector3.DistanceSquared(valid,site.Point)>=minFar) return valid;
                }
                return null;
            }
            // On submerged or stacked paths, a single vertical probe can hit
            // a ceiling or a different deck. Check every intersecting 1 m slice
            // of the actual movement mesh with 0.2 m radial steps.
            var mover=map.Collision.Mover;
            for(int ring=0;ring<=30;ring++)
            for(int j=0;j<Math.Max(1,8*ring);j++)
            {
                float t=j*MathF.Tau/Math.Max(1,8*ring);
                float x=site.Point.X+ring*0.2f*MathF.Cos(t), z=site.Point.Z+ring*0.2f*MathF.Sin(t);
                for(int h=6;h> -6;h--)
                {
                    if(!mover.World.TryGetGround(x,z,site.Point.Y+h,site.Point.Y+h-1,mover.Settings.MinStandNormalY,
                        out float y,out _)) continue;
                    var at=new Vector3(x,y,z);
                    if(!(Vector3.DistanceSquared(at,site.Point)<=limit*limit) || !mover.CanStandAt(at)) continue;
                    if(fields.IsField(site.Territory) && (FieldTerritory.Stand(map.Collision,at) is not {} projected ||
                        !(Vector3.DistanceSquared(projected,site.Point)<=limit*limit))) continue;
                    return at;
                }
            }
            return null;
        }

        // Isolated fixtures only. Skip long travel but use the map's mover and
        // the real position handler for the final approach. Never force a step
        // through an obstacle. A direct placement is recorded as zero metres.
        double lastWalk;
        (Vector3 Start, Vector3 End)? Approach(Site site, TerritoryMap map)
        {
            var mover=map.Collision.Mover;
            float limit=VisitRadius(site);
            bool cylinder=site.HalfHeight>0;
            int bearings=cylinder ? 48 : 12;
            for(int i=0;i<bearings;i++)
            {
                var t=i*MathF.Tau/bearings;
                var direction=new Vector3(MathF.Cos(t),0,MathF.Sin(t));
                if(FieldTerritory.Stand(map.Collision,site.Point+direction*(limit+.6f),
                    cylinder ? site.HalfHeight : 3, cylinder ? site.HalfHeight : 4) is not {} start ||
                    !(Vector3.DistanceSquared(start,site.Point)>(limit==6 ? 40f : limit*limit)) || !mover.CanStandAt(start) ||
                    FieldTerritory.Stand(map.Collision,start) is not {} stable ||
                    !(Vector3.DistanceSquared(stable,start)<.02f)) continue;
                var end=mover.Move(start,-direction*MathF.Min(1.65f,limit+.55f)).Position;
                if(!mover.CanStandAt(end)) continue;
                // Large event cylinders use horizontal distance and absolute height.
                // Percentage margins require more than one short walk at large radii.
                if(cylinder)
                {
                    var delta=end-site.Point;
                    if(MathF.Abs(delta.Y)<=site.HalfHeight &&
                        delta.X*delta.X+delta.Z*delta.Z<(limit-.1f)*(limit-.1f)) return (start,end);
                }
                else if(Vector3.DistanceSquared(end,site.Point)<(limit==6 ? 34f : limit*limit*.98f)) return (start,end);
            }
            return null;
        }

        // Reuse the same underwater contact for a mid-quest visit and the next offer. Focus probes
        // and sessions without the explicit dive profile retain normal placement.
        Row? rubyRow;
        int rubyHeight;
        Vector3 rubyOrigin;

        string? ApproachRuby(Row row,Site site,bool far)
        {
            const int ticks=15;
            const float increment=.45f;
            var actor=Id;
            if(Environment.GetEnvironmentVariable("OF_DIVE")!="1" || !fields.IsField(613))
                return "ruby-dive-unavailable";
            // Keep the dry control compilable against older host packages.
            var probe=typeof(FieldWorlds).GetMethod("IsRubyDiving",BindingFlags.Public|BindingFlags.Instance,
                null,[typeof(string)],null);
            if(probe?.ReturnType!=typeof(bool)) return "ruby-pilot-unavailable";
            var diving=probe.CreateDelegate<Func<string,bool>>(fields);
            var map=fields.Territories[613].Map;
            var speed=TravelCatalog.DiveSpeed*ticks/Reimagined.Combat.CombatWorld.TicksPerSecond;
            bool Present()=>Id==actor && Zone==613 && !host.Auto && !host.InDuty &&
                fields.Present(actor) && !fields.InQuestBattle(actor);
            void Tick(int count)
            {
                for(int i=0;i<count;i++){host.Tick();host.Drain();}
            }
            string? Water(string mode)
            {
                long ctx=++serial;
                var reply=Act(new JsonObject {["type"]="travel-op",["ctx"]=ctx,["op"]="water",["mode"]=mode})
                    .Single(r=>(string?)r["type"]=="travel-result" && (long?)r["ctx"]==ctx);
                Require((string?)reply["op"]=="water" && (bool?)reply["accepted"]!=null,"invalid water reply");
                return (bool?)reply["accepted"]==true ? null : Reason(reply);
            }

            if(rubyHeight<0)
            {
                var initial=Read();
                bool afterOffer=row.Id==68022;
                Require(!far && actor=="probe-"+row.Id && initial.CharacterId==actor && initial.OwnerId==Bridge.Owner
                    && (afterOffer ? initial.ClientQuests is {} log && log.Completed.SetEquals([68020,68021]) &&
                        log.Active.Count==1 && log.Active.GetValueOrDefault(row.Id)?.Seq==1 :
                        (initial.ClientQuests?.Completed.Count??0)==0 && (initial.ClientQuests?.Active.Count??0)==0)
                    && initial.RewardedQuestIds.Count==0 && !host.Auto && !host.InDuty,"invalid ruby fixture");
                // Reuse the verified sloping column from WaterFocus. Only the
                // collision-derived seabed is travel-assisted, outside reach.
                if(FieldTerritory.Stand(map.Collision,site.Point+Vector3.UnitZ*.75f) is not {} floor ||
                    !map.Collision.Mover.CanStandAt(floor) || !(Vector3.DistanceSquared(site.Point,floor)>36f))
                    return "ruby-seabed-unavailable";
                if(arrive.Invoke(host,[613,(double)floor.X,(double)floor.Y,(double)floor.Z,0d,
                    "msq isolated seabed"]) is not true) return "ruby-travel-refused";
                host.Drain();
                Ready();
                Tick(1);
                rubyOrigin=Feet;
                Require(Present() && !diving(actor) && Vector3.Distance(rubyOrigin,floor)<.05f
                    && map.Collision.Mover.CanStandAt(rubyOrigin) && Vector3.DistanceSquared(rubyOrigin,site.Point)>36f,
                    "invalid ruby seabed");
                if(Water("swim") is {} swim) return "ruby-swim/"+swim;
                if(!afterOffer)
                {
                    Require(Water("dive")=="ruby-dive-locked" && !diving(actor)
                        && Read().ClientTravel is {Swimming:true,Diving:false},"unqualified ruby dive");
                    // The offer control needs the skill but still lacks its immediate prerequisite.
                    Seed(row,68020);
                }
                if(Water("dive") is {} refusal) return "ruby-dive/"+refusal;
                Require(Present() && diving(actor) && Read().ClientQuests!.Completed.SetEquals(
                    afterOffer ? new[]{68020,68021} : new[]{68020})
                    && fields.View(Read(),Field<long>(host,"tick"))?.Self is
                        {Movement:"dive",Speed:TravelCatalog.DiveSpeed},"ruby dive not confirmed");
                rubyHeight=0;
            }

            // Revisit the near and far controls by swimming the same column.
            // A second travel would discard the server's validated dive session.
            int goal=far?13:25;
            Require(Present() && diving(actor) && increment<=speed &&
                Vector3.Distance(Feet,rubyOrigin+Vector3.UnitY*(rubyHeight*increment))<.05f,"stale ruby position");
            while(rubyHeight!=goal)
            {
                Tick(ticks);
                var start=Feet;
                int direction=Math.Sign(goal-rubyHeight);
                var next=start+Vector3.UnitY*(direction*increment);
                Act(new JsonObject {["type"]="pos",["x"]=(double)next.X,["y"]=(double)next.Y,
                    ["z"]=(double)next.Z,["rot"]=0d});
                Tick(1);
                var actual=Feet;
                if(!Present() || !diving(actor) || !(Vector3.Distance(next,actual)<.005f)
                    || !(Vector3.Distance(start,actual)<=speed)) return "ruby-swim-refused";
                lastWalk+=Vector3.Distance(start,actual);
                rubyHeight+=direction;
            }
            var distance=Vector3.Distance(Feet,site.Point);
            lastWalk=Math.Round(lastWalk,3);
            Console.WriteLine($"MSQ RUBY quest={row.Id} actor={actor} zone={Zone} climb={goal} distance={distance:F3}");
            return float.IsFinite(distance) && (far?distance>6f:distance<1.5f) ? null : "ruby-position-unverified";
        }

        string? Place(Site site,bool far=false) =>
            UseWaterRoute(site) ? WaterApproach(site,far) : PlaceDry(site,far);

        string? PlaceDry(Site site,bool far=false)
        {
            lastWalk=0;
            if(rubyRow is {} row && ReferenceEquals(site,row.Steps[row.Id==68022 ? 1 : 0].Sites[0]))
                return ApproachRuby(row,site,far);
            if(world.Map(site.Territory) is not {} map) return "territory-unavailable";
            float limit=VisitRadius(site);
            bool territoryOnly=site.Kind=="arrival" && site.HalfHeight==0;
            var key=new PlacementKey(map,site.Territory,site.Kind,site.Actor,site.Instance,site.Point,
                site.EventAction,site.Radius,site.SayRadius,site.HalfHeight,far);
            // Remove until the host confirms the entire placement again. A refusal,
            // wrong distance or exception must leave no reusable entry behind.
            if(!placements.Remove(key,out var visit))
            {
                placementSearches++;
                var walk=far || territoryOnly ? null : Approach(site,map);
                var startAt=walk?.Start;
                // The journal marker for a territory event can be above a gate or in mid-air.
                if(territoryOnly && !far)
                {
                    startAt=FieldTerritory.Stand(map.Collision,site.Point);
                    if(startAt==null)
                        foreach(var p in map.Pops.Values.OrderBy(p=>Vector3.DistanceSquared(p.Position,site.Point)))
                            if(FieldTerritory.Stand(map.Collision,p.Position) is {} entry) {startAt=entry;break;}
                }
                if((startAt ?? Ground(site,map,far)) is not {} found)
                    return far ? "no-distant-floor" : "no-reachable-floor";
                visit=(found,walk?.End);
            }
            else if(visit.End.HasValue) approachHits++;
            else groundHits++;
            // Even a same-position arrival performs host resets and zone callbacks.
            var floor=visit.Floor;
            Require(!host.Auto && !host.InDuty && !fields.InQuestBattle(Id),"busy fixture");
            var actor=Id;
            if((bool)arrive.Invoke(host,[site.Territory,(double)floor.X,(double)floor.Y,(double)floor.Z,0d,
                "msq isolated position"])! == false) return "travel-refused";
            host.Drain();
            Ready();
            Require(actor==Id && Zone==site.Territory,"unexpected arrival territory");
            if(visit.End is {} end)
            {
                var start=Feet;
                if(!(Vector3.DistanceSquared(start,floor)<.09f) ||
                    !(Vector3.DistanceSquared(start,site.Point)>limit*limit)) return "approach-start";
                Act(new JsonObject {["type"]="pos",["x"]=(double)end.X,["y"]=(double)end.Y,
                    ["z"]=(double)end.Z,["rot"]=0d});
                if(actor!=Id || Zone!=site.Territory || !(Vector3.DistanceSquared(Feet,end)<.09f))
                    return "approach-refused";
                lastWalk=Math.Round(Vector3.Distance(start,Feet),3);
            }
            var delta=Feet-site.Point;
            var d=delta.LengthSquared();
            bool inside=site.HalfHeight>0
                ? MathF.Abs(delta.Y)<=site.HalfHeight && delta.X*delta.X+delta.Z*delta.Z<=limit*limit
                : territoryOnly || d<=limit*limit;
            if(!float.IsFinite(d) || inside==far) return "position-unverified";
            if(placements.Count>=PlacementLimit) placements.Clear();
            placements.Add(key,visit);
            placementHighWater=Math.Max(placementHighWater,placements.Count);
            return null;
        }
    }
}
