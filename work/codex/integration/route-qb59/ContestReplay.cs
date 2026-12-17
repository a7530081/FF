using System.Numerics;
using System.Text.Json;
using Reimagined.Combat;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

/// <summary>Test-only bridge for the focused probe, the listed-quest walk, and the long ARR replay.
/// No health edits, forced outcome, enemy removal, or quest credit injection.</summary>
internal static class ContestReplay
{
    // The focused walk seeds only level, weapon and the immediate prerequisite.
    // Completion must survive a fresh service, including in the full listed-quest check.
    internal static bool RunSeeded(string root, string path, SkillCatalog skills, ItemCatalog items,
        StarterData starter, QuestCatalog quests, TerritoryCatalog maps, string job)
    {
        int seq=0;
        Operation Op()=>new($"race-{job}-{++seq}","local","runner");
        RunService Open()
        {
            var service=new RunService(skills,path,CombatCapabilities.Supports,saveMode:SaveMode.Deferred)
                { OriginalKitRuns=true, QuestLockInterim=false };
            service.AttachItems(items,starter);
            service.AttachQuests(quests);
            return service;
        }
        using (var race=Open())
        {
            race.CreateCharacter(Op(),job);
            race.GrantCareerExperience(Op(),job,Enumerable.Range(1,29).Sum(RunService.CareerExperienceToNext));
            var weapon=skills.NativeItems.Where(x=>x.Slot=="weapon" && x.RequiredLevel<=30 &&
                x.ItemLevel<=30 && x.AllowedJobs.Contains(job)).OrderByDescending(x=>x.ItemLevel).ThenBy(x=>x.SourceItemId).First();
            race.GrantEquipment(Op(),weapon.Id);
            race.Equip(Op(),weapon.AsEquipment());
            race.QuestGrant(Op(),[66346]);
            Run(root,race,skills,maps,Op,job);
        }
        using var reopened=Open();
        var snapshot=reopened.GetQuestSnapshot(Op());
        return snapshot.Completed.Contains(QuestContest.Quest) && snapshot.Active.All(e=>e.Quest!=QuestContest.Quest);
    }

    internal static void Run(string root, RunService service, SkillCatalog skills, TerritoryCatalog maps,
        Func<Operation> operation, string job)
    {
        const int id = QuestContest.Quest;
        var flags = new Dictionary<string,string?>
        {
            ["OF_DUTY"]="1", ["OF_DUTY_COMBAT"]="1", ["OF_QB_PROMPT"]="1", ["OF_SCENES_NEW"]="1",
            ["OF_QB59_CONTEST"]="1", ["OF_QUEST_BATTLE"]="instance", ["OF_QB_WIRE"]=null,
            ["OF_QB_PROMPT_WIRE"]=null, ["OF_QB_BIND"]=null
        };
        var saved=flags.Keys.ToDictionary(k=>k, Environment.GetEnvironmentVariable);
        var who=operation();
        string actor=who.CharacterId;
        void Need(bool ok, string reason)
        {
            if (!ok) throw new InvalidDataException($"QB59 {job} {reason}");
        }
        Career Career()=>service.GetCharacter(who.OwnerId,actor).Career;
        int Stage()=>service.GetQuestSnapshot(operation()).Active.Single(x=>x.Quest==id).Seq;
        try
        {
            foreach (var (key,value) in flags) Environment.SetEnvironmentVariable(key,value);
            var source=Path.Combine(root,"data/original-client/quests/playable.json");
            var quests=QuestCatalog.Load(source);
            service.AttachQuests(quests);
            var def=QuestBattleInstanceDef.Load(QuestBattlePrompt.Discover(source)!)[id];
            var story=QuestBattleInstanceHost.Story(def,"bound");
            var host=maps.QuestBattleHost(id,59,307,135) ?? throw new InvalidDataException("QB59 host map");
            var pos=FieldTerritory.Stand(host.Collision, new Vector3(703.529f,65.783f,-288.749f))
                ?? throw new InvalidDataException("QB59 keeper surface");
            var launch=new TownLocation(135,pos.X,pos.Y,pos.Z,0);
            Need(service.GetQuestSnapshot(operation()).Completed.Contains(66346) && service.QuestContestReady,
                "missing prerequisite or contest unavailable");
            Need(service.QuestAccept(operation(),id,1006264).Accepted && Stage()==1,"offer");
            Need(!service.QuestTalk(operation(),id,1006265).Accepted && Stage()==1,"keeper talk bypass");
            service.SaveTownLocation(who.OwnerId,actor,launch);
            var attempt=service.BeginQuestContest(operation(),135,1006265,4259892)
                ?? throw new InvalidDataException($"QB59 {job} admission");
            var travel=new FieldTravel([],new RideBook([],0),"",[],FieldFlight.Load(Path.Combine(root,"config/travel/flight.json")));
            var fields=new FieldWorlds(maps,service,skills,travel,
                skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment()).ToDictionary(x=>x.Id),[])
                { ClientLoadingHold=false, AutoAttacks=true, OriginalCastMovement=true, SpecRotations=true,
                  LegacyFieldLoot=false, EngageSameGround=true, NonceSource=()=>"qb59-"+job };
            fields.LevelSync[307]=def.LevelSync;
            long tick=0;
            var career=Career();
            fields.StartQuestContest(career,story,host,launch,++tick,attempt);
            var combat=fields.WorldOf(actor);
            combat.SetAutoCast(actor,false);
            fields.Tick(++tick);
            string large="qb59."+story.Enemies.Single(e=>e.LevelId==4295470).Param;
            Need(combat.TargetOf(actor)==large && fields.QuestBattleOutcome(actor)==null,"opening target");
            var rock=fields.MonsterPosition(actor,large) ?? throw new InvalidDataException("QB59 large rock");
            void Move(float x,float z) => Need(fields.Command(career,operation(),"field-move",
                JsonSerializer.SerializeToElement(new { x,y=0,z }),tick,out _),"move");
            int steps=0;
            if (job is not ("ARC" or "ACN" or "THM" or "CNJ"))
            {
                while (tick<10*CombatWorld.TicksPerSecond)
                {
                    var delta=rock-fields.Inspect(actor).Feet;
                    delta.Y=0;
                    if (delta.LengthSquared()<=4) break;
                    var dir=Vector3.Normalize(delta);
                    Move(dir.X,dir.Z);
                    steps++;
                    for (int n=0;n<6;n++) fields.Tick(++tick);
                }
                Move(0,0);
                Need(steps>0 && tick<10*CombatWorld.TicksPerSecond,"melee approach");
            }
            combat.SetAutoCast(actor,true);
            while (fields.QuestBattleOutcome(actor)==null && tick<80*CombatWorld.TicksPerSecond)
                fields.Tick(++tick);
            List<CombatEvent> events=[];
            combat.EventsSince(0,events);
            Need(fields.QuestBattleOutcome(actor)=="won" &&
                events.Count(e=>e.Kind=="enemy-defeated" && e.TargetId==large && e.ActorId==actor)==1,
                $"race {fields.QuestBattleOutcome(actor)} at {tick}; target={combat.TargetOf(actor)} "+
                $"reason={fields.View(Career(),tick)?.QuestBattle?.OutcomeReason}");
            var proof=fields.TakeQuestContestVictory(actor);
            Need(proof?.Attempt==attempt && fields.TakeQuestContestVictory(actor)==null && Stage()==1,"single-use victory");
            fields.Leave(actor,"return",++tick,launch);
            Need(Stage()==1,"advance before return");
            fields.EnterAt(Career(),135,pos,0,++tick);
            Need(service.ReturnQuestContest(operation(),proof,135).Accepted && Stage()==255 &&
                !service.ReturnQuestContest(operation(),proof,135).Accepted,"verified return");
            fields.Leave(actor,"done",++tick,launch);
            Need(service.QuestComplete(operation(),id,1006266,-1).Accepted &&
                !service.QuestComplete(operation(),id,1006266,-1).Accepted,"report once");
            Console.WriteLine($"QB59 {job} offline race PASS steps={steps} ticks={tick}");
        }
        finally
        {
            foreach (var (key,value) in saved) Environment.SetEnvironmentVariable(key,value);
        }
    }
}
