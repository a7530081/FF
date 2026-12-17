using System.Reflection;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

internal static partial class Survey
{
    const int EndgameCap=60;
    static readonly List<object> SyncCases=[];
    // Read the actual combat actor, not just the preview or configured cap. The public
    // snapshot includes HP but omits output, mitigation and speed.
    sealed record Applied(string Job,bool Leader,int MaxHp,double Output,double Physical,double Magical,double Speed);
    static Applied ReadActor(CombatWorld world,ActorSnapshot actor,PlayerStatsResult expected,bool player)
    {
        object state=typeof(CombatWorld).GetMethod("RequireActor",Private)!.Invoke(world,[actor.Id])!;
        double Value(string property)=>(double)state.GetType().GetProperty(property)!.GetValue(state)!;
        double weapon=Value("BaseWeaponMultiplier"), armor=Value("ArmorMultiplier"),magic=Value("MagicArmorMultiplier");
        double output=Value("StatScale"),physical=Value("PhysicalTaken"),magical=Value("MagicalTaken"),speed=Value("SpeedFactor");
        static bool Near(double x,double y)=>Math.Abs(x-y)<1e-8;
        Need(actor.Health>0 && actor.MaxHealth==expected.MaxHp,
            $"actual {actor.JobId} HP {actor.MaxHealth} expected {expected.MaxHp}");
        Need(Near(output,Math.Clamp(expected.OutputScale/Math.Max(0.01,weapon),0.1,5)) &&
            Near(physical,Math.Clamp(expected.PhysicalTaken/Math.Max(0.01,armor),0.1,2)) &&
            Near(magical,Math.Clamp(expected.MagicalTaken/Math.Max(0.01,magic),0.1,2)) &&
            Near(speed,Math.Clamp(expected.GcdFactor,0.5,1.5)),$"actual {actor.JobId} output, defense or speed");
        return new Applied(actor.JobId,player,actor.MaxHealth,Math.Round(output*weapon,6),
            Math.Round(physical*armor,6),Math.Round(magical*magic,6),speed);
    }

    sealed class SyncAudit
    {
        readonly PlayerStatPipeline stats=PlayerStatPipeline.Load(Root)!;
        readonly RecommendedGear recommended=RecommendedGear.Load(Root)!;
        readonly ItemLevelSync ceiling=ItemLevelSync.Create(ItemCatalog.Load(Path.Combine(Root,"data/original-client/items/items.json")),EndgameCap)!;
        static readonly MethodInfo HostSync=typeof(Bridge).GetMethod("CurrentItemSync",Private)!;
        static readonly MethodInfo StatsNow=typeof(Bridge).GetMethod("CurrentStats",Private)!;
        static readonly MethodInfo AllyLevel=typeof(FieldWorlds).GetMethod("CompanionRunLevel",Private)!;

        public static int? Limit(Bridge h)=>((ItemLevelSync?)HostSync.Invoke(h,null))?.Limit;

        public static void CheckIdentity(DutyHost host,DutyDef def,bool on)
        {
            var resolve=(Func<DutyDef,int>?)typeof(DutyHost).GetProperty("EquipmentSyncLimit",Private)!.GetValue(host);
            Need((resolve!=null)==on && resolve?.Invoke(def)==(on?(int?)EndgameCap:null),"sync option");
            if (resolve==null) return;
            foreach(var wrong in new[] {def with {Cfc=def.Cfc==16?15:16},def with {Territory=def.Territory+1},
                def with {InstanceContentRow=def.InstanceContentRow+1},def with {LevelSync=49},def with {UnlockQuest=0},
                def with {TotalPlayers=8},def with {TimeLimitMin=1}})
                Need(resolve(wrong)==0,"different identity received a ceiling");
            Need(resolve(host.Catalog.Duties[4])==0,"uncapped duty should not resolve an item ceiling");
        }

        public Applied[] Observe(Bridge h,bool limited,int count=4)
        {
            var fields=Field<FieldWorlds>(h,"fields");
            var runs=Field<RunService>(h,"runs");
            var w=(CombatWorld)typeof(FieldWorlds).GetMethod("WorldOf",Private)!.Invoke(fields,[h.CharacterId])!;
            var actors=w.Snapshot().Actors;
            Need(actors.Count==count && actors.Count(a=>a.Id==h.CharacterId)==1,$"unexpected world roster {actors.Count}");
            var use=limited?ceiling:null;
            Need(Limit(h)==use?.Limit,"unexpected live ceiling");
            var now=(PlayerStatsResult)StatsNow.Invoke(h,[Field<long>(h,"tick")])!;
            var result=new List<Applied>();
            foreach(var actor in actors)
            {
                bool leader=actor.Id==h.CharacterId;
                PlayerStatsResult expected;
                if (leader)
                {
                    var equipped=runs.EquippedGear(Bridge.Owner,h.CharacterId);
                    var rows=equipped.Gear.Where(g=>g.Condition>0).Select(g=>(runs.FindItem(g.ItemId)!,g.Hq)).ToList();
                    Need(rows.Count==11 && actor.JobId=="THM","player gear drift");
                    expected=stats.Compute(actor.JobId,50,equipped.Tribe,rows,null,use);
                    Need(now.Level==50 && now.Key==expected.Key && now.WeaponDamage==expected.WeaponDamage &&
                        now.Values.OrderBy(x=>x.Key).SequenceEqual(expected.Values.OrderBy(x=>x.Key)),
                        "host stat rows disagree with equipped slots");
                }
                else
                {
                    int? active=(int?)AllyLevel.Invoke(fields,[h.CharacterId,actor.Id,actor.JobId,w,actor.RunId]);
                    Need(active==50,$"companion {actor.JobId} level {active}");
                    expected=recommended.Stats(stats,actor.JobId,50,runs.FindItem,use)!;
                }
                result.Add(ReadActor(w,actor,expected,leader));
            }
            return result.OrderBy(v=>v.Job).ToArray();
        }
    }

    static string UnmodifiedGear(Bridge h)
    {
        var runs=Field<RunService>(h,"runs");
        var who=runs.GetCharacter(Bridge.Owner,h.CharacterId).Career;
        var profile=runs.EquippedGear(Bridge.Owner,h.CharacterId);
        return JsonSerializer.Serialize(new {gear=profile.Gear.OrderBy(g=>g.Slot),who.Equipment,who.PreferredWeapons,
            equipped=who.ClientInventory!.Containers[InvContainers.Equipped],level=runs.ReadDutyDifficulty(Bridge.Owner,h.CharacterId).ItemLevel});
    }
    static void Settle(Bridge h)
    {
        for(int i=0;i<60;i++) {h.Tick();_=h.Drain().ToArray();}
    }

    // Exactly one piece is at the ceiling. The other ten are below it. A single
    // legal exchange leaves an average item level of 43, above the minimum of 42.
    static void CapBoundary(Bridge h)
    {
        var runs=Field<RunService>(h,"runs");
        Operation Op()=>new($"edge-{++serial}",Bridge.Owner,h.CharacterId);
        Need(runs.GrantItem(Op(),2824,1).Result.Accepted,"grant test head");
        var piece=runs.GetInventorySnapshot(Op()).Slots.Single(x=>x.ItemId==2824 && x.Quantity==1 && InvContainers.Movable(x.Container));
        var request=new InventoryRequest("exchange",piece.Container,piece.Slot,SrcItem:2824,
            DstContainer:InvContainers.Equipped,DstSlot:2,DstItem:2702);
        Need(runs.InventoryOperate(Op(),request).Result.Accepted,"equip level 60 head");
        var gear=runs.EquippedGear(Bridge.Owner,h.CharacterId).Gear;
        Need(gear.Max(g=>runs.FindItem(g.ItemId)!.ItemLevel)==EndgameCap &&
            runs.ReadDutyDifficulty(Bridge.Owner,h.CharacterId).ItemLevel==43,"boundary gear");
    }

    static void SyncVisits(SyncAudit audit,bool on,bool above)
    {
        Flags(true);
        Environment.SetEnvironmentVariable("OF_DUTY_DIFFICULTY",null);
        if (on) Environment.SetEnvironmentVariable("OF_DUTY_ITEM_SYNC","1");
        var scratch=Path.Combine(Work,"of-selftest-"+Guid.NewGuid().ToString("N"));
        Need(!Directory.Exists(scratch),"scratch exists");
        Directory.CreateDirectory(scratch);
        var saved=Console.Out;
        using var log=new StreamWriter(Path.Combine(Work,$"sync-{on}-{above}.log")) {AutoFlush=true};
        Console.SetOut(log);
        try
        {
            var start=new Reimagined.OriginalFront.Args(Root,scratch,0,139,false,0,true,"SyncVisit",false,
                TestCareerLevel:50,ClientTimed:false,NativeMove:false);
            using var h=new Bridge(start) {QuestTrialIds=QuestTrial.FromEnvironment(),StationSwitches=StationTrial.FromEnvironment()};
            h.Load();
            void Ready()=>h.Handle(new JsonObject{["type"]="ready"});
            void Recruit()=>h.Handle(new JsonObject{["type"]="command",["name"]="recruit GLA CNJ ARC"});
            h.Handle(new JsonObject{["type"]="hello"});
            Ready();
            var host=Field<DutyHost>(h,"dutyHost");
            var fields=Field<FieldWorlds>(h,"fields");
            Equip(h,above?115:42);
            if (!above) CapBoundary(h);
            var original=UnmodifiedGear(h);
            Recruit();
            Settle(h);
            foreach(var id in new[]{15,16,830})
            {
                var (_,quest,step)=Results.Single(d=>d.Cfc==id);
                Stage(h,quest,step);
                var def=host.Catalog.Duties[id];
                SyncAudit.CheckIdentity(host,def,on);
                var before=audit.Observe(h,false);
                Need(Ok(Send(h,id,"register")) && !h.InDuty && SyncAudit.Limit(h)==null,"sync during registration");
                Settle(h);
                Need(audit.Observe(h,false).SequenceEqual(before),"queue changed stats");
                Need(Ok(Send(h,id,"commence")) && h.InDutyWorld && fields.TerritoryOf(h.CharacterId)==def.Territory,
                    $"sync enter {id}");
                Ready();
                Settle(h);
                var inside=audit.Observe(h,on);
                Need(UnmodifiedGear(h)==original,"gear changed in duty");
                var pairs=before.Zip(inside).ToArray();
                Need(pairs.All(x=>x.First.Job==x.Second.Job),"different jobs");
                foreach(var (prior,current) in pairs)
                {
                    bool reduced=on && (!prior.Leader || above);
                    Need(reduced ? current.MaxHp<prior.MaxHp : prior==current,$"ceiling effect {id} {current.Job}");
                }
                var exit=Send(h,id,"abandon");
                Need(Ok(exit) && !h.InDuty && !h.InDutyWorld && fields.TerritoryOf(h.CharacterId)==139 &&
                    SyncAudit.Limit(h)==null,"sync retained after return");
                Ready();
                Settle(h);
                var solo=audit.Observe(h,false,1);
                Need(solo.Single()==before.Single(m=>m.Leader),"player stats not restored");
                Recruit();
                Settle(h);
                var after=audit.Observe(h,false);
                Need(after.SequenceEqual(before) && Step(h,quest)==step && UnmodifiedGear(h)==original,"post-duty stats or gear drift");
                SyncCases.Add(new {cfc=id,enabled=on,maximumPiece=above?115:60,level=above?115:43,before,inside,after,gearUnchanged=true});
                saved.WriteLine($"SYNC {id} enabled={on} maxItem={(above?115:60)} "+
                    string.Join(" ",pairs.Select(x=>$"{x.First.Job}={x.First.MaxHp}/{x.Second.MaxHp}/{x.First.MaxHp}")));
            }
        }
        finally { Console.SetOut(saved); }
    }

    static int CheckItemSync()
    {
        var audit=new SyncAudit();
        SyncVisits(audit,true,true);
        SyncVisits(audit,true,false);
        SyncVisits(audit,false,true);
        Need(SyncCases.Count==9,"sync coverage");
        Need(Combat(830,false,audit),"sync combat");
        File.WriteAllText(Path.Combine(Work,"synced.json"),JsonSerializer.Serialize(
            new {checks,kind="offline-equipped-actor-sync",cases=SyncCases,combat=Report},new JsonSerializerOptions{WriteIndented=true})+"\n");
        Console.WriteLine($"SYNC {checks} assertions. Nine visits and one combat.");
        return 0;
    }
}
