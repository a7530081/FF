// In-process continuation of the existing host probe. A brand-new synthetic THM
// starts 70058 at seq 2 once. Session results come only from Tick + combat.
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

internal static partial class Survey
{
    static int CheckFinaleRelay()
    {
        const int quest=70058;
        Flags(true);
        foreach(var flag in new[]{"HP_REFERENCE","HP_ESTIMATES","HP_HISTORICAL","CAST_TRIAL","COMPANION_DODGE"})
            Environment.SetEnvironmentVariable("OF_DUTY_"+flag,"1");
        var dir=Path.Combine(Work,"of-selftest-"+Guid.NewGuid().ToString("N"));
        Need(!Directory.Exists(dir),"expected private finale fixture");
        Directory.CreateDirectory(dir);
        var saved=Console.Out;
        using var log=new StreamWriter(Path.Combine(Work,"finale-relay.log")) {AutoFlush=true};
        Console.SetOut(log);
        try
        {
            var launch=new Reimagined.OriginalFront.Args(Root,dir,0,147,true,0,true,"FinaleRelay",false,
                TestCareerLevel:50,ClientTimed:false,NativeMove:false);
            using var h=new Bridge(launch) {QuestTrialIds=QuestTrial.FromEnvironment(),StationSwitches=StationTrial.FromEnvironment()};
            h.Load();
            void Ready()=>h.Handle(new JsonObject{["type"]="ready"});
            h.Handle(new JsonObject{["type"]="hello"});
            Ready();
            var runs=Field<RunService>(h,"runs");
            var duty=Field<DutyHost>(h,"dutyHost");
            var actor=h.CharacterId;
            Equip(h,115);
            Stage(h,quest,2);
            var gear=UnmodifiedGear(h);
            var checkpoints=new List<object>();
            JsonObject QuestOp(string op,int seq,int scene=0,int cfc=0)
            {
                var ctx=++serial;
                h.Handle(new JsonObject{["type"]="quest-op",["ctx"]=ctx,["op"]=op,["questId"]=quest,
                    ["seq"]=seq,["scene"]=scene,["cfcId"]=cfc});
                return h.Drain().Select(x=>JsonNode.Parse(x)!.AsObject()).Single(x=>
                    (long?)x["ctx"]==ctx && (string?)x["type"]=="quest-result");
            }
            void Reopen(int expected,int territory=1053)
            {
                bool reported=expected==0;
                bool Journal(Career c)=>c.ClientQuests!.Completed.Contains(quest)==reported &&
                    c.RewardedQuestIds.Contains(quest)==reported && (reported ? !c.ClientQuests.Active.ContainsKey(quest)
                    : c.ClientQuests.Active[quest].Seq==expected);
                Need(h.CharacterId==actor && !h.InDuty && !h.InDutyWorld && duty.Active==null &&
                    Field<int>(h,"territory")==territory,
                    $"host return at {expected}");
                var current=runs.GetCharacter(Bridge.Owner,actor).Career;
                Need(current.TownLocation?.TerritoryId==territory && Journal(current) &&
                    UnmodifiedGear(h)==gear,"staging location or inventory changed");
                runs.Flush();
                // A live Deferred store owns its exclusive writer lock. Probe a
                // post-flush snapshot in the same synthetic directory instead.
                var snapshot=Path.Combine(dir,$"stage-{expected}.json");
                File.Copy(Path.Combine(dir,"careers.json"),snapshot);
                using var copy=new RunService(runs.Catalog,snapshot);
                var persisted=copy.GetCharacter(Bridge.Owner,actor).Career;
                Need(persisted.TownLocation==current.TownLocation && persisted.Gil==current.Gil &&
                    Journal(persisted) && JsonSerializer.Serialize(persisted.ClientInventory)==JsonSerializer.Serialize(current.ClientInventory) &&
                    JsonSerializer.Serialize(persisted.Progress)==JsonSerializer.Serialize(current.Progress),
                    $"reopen stage {expected}");
                checkpoints.Add(new {seq=reported?(int?)null:expected,territory,reopened=true,paidQuest=reported});
            }
            Refused(Send(h,830,"register"),"duty-locked");
            Need(!Ok(QuestOp("room-arrival",3,10)) && Step(h,quest)==2,"early staging");
            foreach(var (cfc,zone,seq,scene) in new[]{(16,147,2,10),(830,1053,4,19)})
            {
                Need(Field<int>(h,"territory")==zone && Step(h,quest)==seq && !h.InDuty &&
                    UnmodifiedGear(h)==gear,"handoff start "+cfc);
                Need(PlayLoadedCombat(h,cfc,zone,true,null,false,saved),"combat did not clear "+cfc);
                Ready();
                Reopen(seq+1);
                Need(duty.Cleared.Contains(cfc) && (cfc==830)==duty.Cleared.Contains(830),"wrong duty recorded");
                if(cfc==16) Refused(Send(h,830,"register"),"duty-locked");
                var state=FundsAndQuests(h);
                Need(!Ok(QuestOp("duty-cleared",seq,cfc:cfc)) && !Ok(Send(h,cfc,"leave")) &&
                    state==FundsAndQuests(h),"stale clear or exit");
                Need(!Ok(QuestOp("room-arrival",seq+1,scene==10?19:10)) &&
                    !Ok(QuestOp("room-arrival",seq==2?5:3,scene==10?19:10)) &&
                    !Ok(QuestOp("room-arrival",0)) && Step(h,quest)==seq+1 && state==FundsAndQuests(h),
                    "stale or incomplete arrival advanced the other visit to 1053");
                // The front's scene return is a synthetic input. Arrival and progression are host-owned.
                Need(Ok(QuestOp("room-arrival",seq+1,scene)),"staging scene "+scene);
                state=FundsAndQuests(h);
                Need(!Ok(QuestOp("room-arrival",seq+1,scene)) && !Ok(QuestOp("duty-cleared",seq,cfc:cfc)) &&
                    state==FundsAndQuests(h),"duplicate staging");
                Reopen(seq+2);
                Need(duty.Unlocked().Contains(830),"Ultima did not unlock");
            }
            Need(Report.Count==2 && checkpoints.Count==4 && duty.Cleared.SetEquals([16,830]),"missing relay outcome");
            var fields=Field<Reimagined.Server.FieldWorlds>(h,"fields");
            var battle=Field<QuestBattleInstanceHost>(h,"qbInstance");
            StandAtFinaleContact(h,1053,1039201,9164247);
            JsonObject Prompt(string op,int placement)
            {
                var ctx=++serial;
                h.Handle(new JsonObject{["type"]="quest-op",["ctx"]=ctx,["op"]=op,["questId"]=quest,
                    ["questBattleId"]=5061,["seq"]=6,["scene"]=24,["instance"]=placement,["npc"]=1039201,["kind"]=11,["result"]=1});
                var messages=h.Drain().Select(line=>JsonNode.Parse(line)!.AsObject()).ToList();
                var reply=messages.Single(m=>(long?)m["ctx"]==ctx && (string?)m["type"]=="quest-result");
                var enters=messages.Where(m=>(string?)m["type"]=="quest-battle-enter").ToArray();
                if(op=="battle-enter" && Ok(reply))
                    Need(enters.Length==1 && messages.IndexOf(reply)<messages.IndexOf(enters[0]) &&
                        (int?)enters[0]["territory"]==1052 && (int?)enters[0]["questBattleId"]==5061,"scene before entry");
                else Need(enters.Length==0,"unconfirmed entry");
                return reply;
            }
            var finale=Field<QuestCatalog>(h,"quests").Find(quest)!;
            Need(!Ok(Prompt("battle-check",9164248)) && Ok(Prompt("battle-check",9164247)) &&
                battle.Current==null && Step(h,quest)==6,"5061 confirmation");
            var accepted=Prompt("battle-enter",9164247);
            Need(Ok(accepted) && battle.Current?.Def.QuestBattleId==5061 && fields.InQuestBattle(actor) &&
                Field<int>(h,"territory")==1052,"5061 host entry "+accepted["reason"]);
            Ready();
            h.Tick();
            Need(fields.QuestBattleEnemiesAlive(actor)==1 && Step(h,quest)==6,"5061 initial actor");
            var active=battle.Current;
            Need(!Ok(Prompt("battle-enter",9164247)) && ReferenceEquals(active,battle.Current) &&
                Step(h,quest)==6 && fields.QuestBattleEnemiesAlive(actor)==1,"running entry accepted twice");
            var path=fields.WaitQuestBattleRoutes(actor,TimeSpan.FromSeconds(10));
            Need(path.Missing.Count==0,"solo actor path");
            h.Handle(new JsonObject{["type"]="player-target",["target"]="qb5061.legacy4305720"});
            int won=0,returns=0,arrivals=0,credits=0,soloTicks=0;
            int? returnHint=null;
            bool replayedWhileWon=false;
            for(;soloTicks<180*Reimagined.Combat.CombatWorld.TicksPerSecond && battle.Current!=null;soloTicks++)
            {
                h.Tick();
                foreach(var line in h.Drain())
                {
                    if(!line.Contains("quest-battle") && !line.Contains("quest-result") && !line.Contains("\"zone\"")) continue;
                    var msg=JsonNode.Parse(line)!;
                    switch((string?)msg["type"])
                    {
                        case "quest-battle-state" when (int?)msg["questBattleId"]==5061:
                            var view=fields.View(runs.GetCharacter(Bridge.Owner,actor).Career,Field<long>(h,"tick"));
                            Need((string?)msg["outcome"]=="won" && (int?)msg["questSeq"]==7 &&
                                fields.QuestBattleEnemiesAlive(actor)==0 &&
                                view?.QuestBattle?.Enemies is [{MonsterId:"qb5061.legacy4305720",State:"dead"}],
                                "5061 actual field outcome "+msg["outcome"]);
                            won++;
                            break;
                        case "quest-result" when (bool?)msg["accepted"]==true && (int?)msg["questId"]==quest:
                            Need(won==1 && (long?)msg["ctx"]==0 && (string?)msg["op"]=="battle-result" &&
                                (int?)msg["entry"]?["seq"]==7,"solo journal receipt");
                            credits++;
                            break;
                        case "duty-result" when (string?)msg["kind"]=="quest-battle":
                            Need(won==1 && (string?)msg["outcome"]=="won" && (int?)msg["questBattleId"]==5061,"solo exit before victory");
                            returnHint=(int?)msg["returnTerritory"];
                            Need(returnHint==1053 && credits==1,"solo return must identify the launch location");
                            returns++;
                            break;
                        case "zone":
                            Need(returns==1 && (int?)msg["territory"]==212 && (string?)msg["characterId"]==actor,"Sands arrival");
                            arrivals++;
                            break;
                    }
                }
                if (!replayedWhileWon && won==1 && returns==0)
                {
                    Need(!Ok(Prompt("battle-enter",9164247)) && ReferenceEquals(active,battle.Current) &&
                        Step(h,quest)==7,"re-entered during result delay");
                    replayedWhileWon=true;
                }
            }
            Need(won==1 && replayedWhileWon && returns==1 && arrivals==1 && credits==1 && battle.Current==null &&
                !fields.InQuestBattle(actor) && Step(h,quest)==7,
                $"5061 won {won} returns {returns} arrivals {arrivals} credits {credits} ticks {soloTicks}");
            Ready();
            Reopen(7,212);
            Need(!Ok(Prompt("battle-enter",9164247)) && battle.Current==null &&
                !Ok(QuestOp("room-arrival",7,19)) && Step(h,quest)==7,"stale prompt or scene after exit");
            Need(!Finish(h,finale,7,212) && Ok(QuestOp("room-arrival",7,30)) &&
                !Ok(QuestOp("room-arrival",7,30)) && Step(h,quest)==255,"one final arrival");
            Reopen(255,212);
            Need(Finish(h,finale,255,212),"final turn-in");
            Reopen(0,212);
            var solo=new {battle=5061,won,credits,returns,returnHint,arrivals,soloTicks,destination=212,
                dead="qb5061.legacy4305720",replayedWhileWon};
            saved.WriteLine($"PASS 5061 combat, scene 30, zone 212, one final turn-in. Return hint {returnHint}.");
            File.WriteAllText(Path.Combine(Work,"finale-relay.json"),JsonSerializer.Serialize(
                new {checks,kind="offline-one-host-thm50-il115-boss-positioning-aid",quest,start=2,completed=true,
                    missions=Report,checkpoints,solo,questReceipts=Receipts},new JsonSerializerOptions{WriteIndented=true})+"\n");
            saved.WriteLine($"PASS {checks} checks, one host 70058 seq 2 -> 3 -> 4 -> 5 -> 6 -> 7 -> 255 -> paid, 7 snapshot reads.");
            return 0;
        }
        finally { Console.SetOut(saved); }
    }
}
