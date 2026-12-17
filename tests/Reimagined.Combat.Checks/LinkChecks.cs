using Reimagined.Combat;
using Reimagined.Runs;

internal static class LinkChecks
{
    public static void Run(SkillCatalog catalog, Action<string, Action> check)
    {
        static void Need(bool ok,string message)
        {
            if (!ok) throw new InvalidOperationException(message);
        }
        static EnemyDefinition Mob(string id) => new(id,"same",new CombatPoint(id=="c"?3:0,4),
            MaxHealth:id=="c"?10000:1,Attacks:id=="c" ?
            [new EnemyAttackDefinition("pulse",Shape:"single",TelegraphSeconds:.2,Radius:12,
                Damage:10,RecoverySeconds:.5)] : []);
        static EncounterDefinition Encounter() => new("fixture","fixture",[Mob("a"),Mob("b"),Mob("c")]);
        static void Engage(CombatWorld w)
        {
            foreach (var id in new[]{"a","b","c"}) w.AddEnmity(id,"actor",1);
        }
        CombatWorld World()
        {
            var w=new CombatWorld(catalog,Encounter());
            var run=new RunState { Id="sample",CharacterId="actor",JobId="THM",BuildId="thm.foundation",
                PermanentLevelAtEntry=1 };
            run.Abilities["thm.blizzard"]=1;
            w.AddActor("actor",run,new(0,0));
            w.SetAutoCast("actor",false);
            Engage(w);
            return w;
        }
        static int Hp(CombatWorld w,string id) => w.Snapshot().Enemies.Single(e=>e.Id==id).Health;
        static void Hit(CombatWorld w,string id)
        {
            int before=Hp(w,id);
            Need(w.RequestAbility("actor","thm.blizzard",id).Accepted,"fixture cast");
            w.Advance(240);
            Need(Hp(w,id)<before,"fixture damage");
        }
        static void CheckHits(CombatWorld w,int expected)
        {
            long start=w.Tick;
            w.Advance(180);
            var hits=w.Snapshot().Events.Where(e=>e.Tick>start && e.Kind=="enemy-hit" && e.ActorId=="c").ToArray();
            Need(hits.Length>0 && hits.All(e=>e.Amount==expected),"expected "+expected+" got "+string.Join(",",hits.Select(e=>e.Amount)));
        }

        check("enemy_link_independent_sources_and_no_stacking",()=>
        {
            var w=World();
            Hit(w,"c");
            int hp=Hp(w,"c");
            Need(w.TryLinkEnemies("a","c",1,maxDistance:3),"inclusive range");
            Need(!w.TryLinkEnemies("a","c",1) && !w.TryLinkEnemies("b","c",1,3),"duplicate or partial grant");
            Need(w.TryLinkEnemies("b","c",damageMultiplier:2),"distinct effects");
            Need(!w.TryLinkEnemies("a","c",damageMultiplier:2),"duplicate power");
            w.Advance(59);
            Need(Hp(w,"c")==hp,"early healing");
            w.Advance();
            Need(Hp(w,"c")==hp+1,"wrong healing cadence");
            CheckHits(w,20);
            Hit(w,"a");
            Need(Hp(w,"a")==0,"source survived");
            int stopped=Hp(w,"c");
            CheckHits(w,20);
            Need(Hp(w,"c")==stopped && !w.UnlinkEnemy("c","a"),"dead source still active");
            Need(w.UnlinkEnemy("c","b"),"power missing");
            CheckHits(w,10);
        });
        check("enemy_link_selective_unlink_heal_cap_and_recipient_death",()=>
        {
            var w=World();
            Hit(w,"c");
            int missing=10000-Hp(w,"c");
            Need(w.TryLinkEnemies("a","c",int.MaxValue) && w.TryLinkEnemies("b","c",damageMultiplier:2),"link");
            Need(w.UnlinkEnemy("c","b") && !w.UnlinkEnemy("c","b"),"selective removal");
            CheckHits(w,10);
            Need(Hp(w,"c")==10000 && w.Snapshot().Events.Single(e=>e.Kind=="enemy-link-heal").Amount==missing,
                "overheal or incorrect effective amount");
            Need(w.TryLinkEnemies("b","a",int.MaxValue),"link fragile recipient");
            Hit(w,"a");
            w.Advance(60);
            Need(Hp(w,"a")==0 && !w.TryLinkEnemies("b","a",10),"revival");
        });
        check("enemy_link_identity_disengagement_and_encounter_reset",()=>
        {
            var w=World();
            Need(w.TryLinkEnemies("b","c",1,2),"dual effect");
            Need(w.RemoveEnemy("b","leash"),"despawn");
            w.AddEnemy(Mob("b"),"actor");
            CheckHits(w,10);
            Need(!w.UnlinkEnemy("c"),"reused id inherited a link");
            Need(w.TryLinkEnemies("b","c",1,2),"relink");
            w.RemoveActor("actor");
            w.Advance();
            Need(!w.UnlinkEnemy("c") && !w.TryLinkEnemies("b","c",1),"unengaged link");
            w=World();
            Need(w.TryLinkEnemies("b","c",1,2) && w.UnlinkEnemy("c") &&
                w.TryLinkEnemies("a","c",1,2),"remove all");
            w.SpawnEncounter(Encounter());
            Need(!w.UnlinkEnemy("c"),"link persisted across reset");
            Engage(w);
            CheckHits(w,10);
        });
        void AddTestActor(CombatWorld w,string id)
        {
            var run=new RunState { Id="run-"+id,CharacterId=id,JobId="THM",BuildId="thm.foundation",
                PermanentLevelAtEntry=1 };
            run.Abilities["thm.blizzard"]=1;
            w.AddActor(id,run,new(0,0));
            w.SetAutoCast(id,false);
        }
        check("enemy_link_power_snapshot_survives_first_victim_death",()=>
        {
            foreach(bool reverse in new[]{false,true})
            {
                var pulse=new EnemyAttackDefinition("pulse",TelegraphSeconds:.2,Radius:12,Damage:10,RecoverySeconds:30);
                var w=new CombatWorld(catalog,new EncounterDefinition("fixture","fixture",
                    [Mob("a"),Mob("c") with {Attacks=[pulse]}]));
                AddTestActor(w,reverse?"other":"fragile");
                AddTestActor(w,reverse?"fragile":"other");
                Need(w.SetRealMaxHealth("fragile",1,1000),"fragile HP");
                w.AddEnmity("a","fragile",1);
                w.AddEnmity("c","other",1);
                Need(w.TryLinkEnemies("a","c",damageMultiplier:2),"power");
                w.Advance(180);
                var actors=w.Snapshot().Actors;
                Need(actors.Single(x=>x.Id=="fragile").Health==0 &&
                    actors.Single(x=>x.Id=="other").Health==980,"same impact changed with actor order");
            }
        });
        check("enemy_link_saturates_after_real_health_scaling",()=>
        {
            var w=World();
            Need(w.SetRealMaxHealth("actor",2000),"real HP");
            Need(w.TryLinkEnemies("b","c",damageMultiplier:double.MaxValue),"high multiplier");
            w.Advance(180);
            Need(w.Snapshot().Actors.Single().Health==0 &&
                w.Snapshot().Events.Any(e=>e.Kind=="enemy-hit" && e.Amount==int.MaxValue),"overflow after mitigation");
        });
        check("enemy_phase_new_skill_clock_and_shared_once",()=>
        {
            foreach(bool reuseKey in new[]{false,true})
            {
                var opener=new EnemyAttackDefinition("open",TelegraphSeconds:.1,Radius:12,Damage:1,
                    RecoverySeconds:.2,ActionId:101,FirstUseSeconds:.1) { Once=true };
                var next=opener with {Id=reuseKey?"open":"new",ActionId=102,FirstUseSeconds=4};
                EnemyAttackDefinition[] kit=reuseKey ? [next] : [opener,next with {AfterResolved="open"}];
                var boss=Mob("c") with {Attacks=[opener],Phases=[new EnemyPhaseDefinition("switch",.99999,[],kit)]};
                var w=new CombatWorld(catalog,new EncounterDefinition("fixture","fixture",[boss]));
                AddTestActor(w,"actor");
                w.AddEnmity("c","actor",1);
                w.Advance(180);
                Need(w.Snapshot().Events.Any(e=>e.Kind=="enemy-attack-resolved"),"opener missing");
                Hit(w,"c");
                w.Advance(300);
                var events=w.Snapshot().Events;
                var phase=events.Single(e=>e.Kind=="enemy-phase");
                var casts=events.Where(e=>e.Kind=="enemy-telegraph").ToArray();
                Need(casts.Length==2 && casts[1].AbilityId==next.Id && casts[1].Tick>=phase.Tick+240,
                    "new phase repeated shared opener, skipped new action or ignored first-use delay");
            }
        });
        check("enemy_link_invalid_parameters",()=>
        {
            var w=World();
            Need(!w.TryLinkEnemies("a","a",1) && !w.TryLinkEnemies("x","c",1) &&
                !w.TryLinkEnemies("a","c") && !w.TryLinkEnemies("a","c",-1) &&
                !w.TryLinkEnemies("a","c",1,maxDistance:2.99),"invalid identity, effect or distance");
            foreach (double d in new[]{double.NaN,double.PositiveInfinity,double.NegativeInfinity,0d,-1d})
                Need(!w.TryLinkEnemies("a","c",1,d) && !w.TryLinkEnemies("a","c",1,maxDistance:d),"invalid number");
            Need(!w.UnlinkEnemy("c"),"invalid request mutated links");
        });
    }
}
