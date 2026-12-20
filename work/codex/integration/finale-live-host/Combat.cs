using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.Runs;
using Reimagined.Server;
using Reimagined.OriginalFront;

internal static partial class Finale
{
    // Do not let the self-test driver's auto-engage pull unrelated open-world
    // monsters between duties. Keep the same actor and all server-owned stats.
    static void Drive(bool inCombat)
    {
        Act(new JsonObject {["type"]="command",["name"]=inCombat ? "auto on" : "auto off"});
        Must(host.Auto==inCombat,"auto-engage toggle");
    }
    static void FinishRoute()
    {
        Battle(15,69409,2,255,147,[66977,77022,108500]);
        Report(69409,1006657,13);
        Accept(70058,1006657,1);
        Must(!Ok(Duty(16,"register")), "CFC 16 before briefing");
        Talk(70058,1,1006668,2,2);
        Must(!Ok(Duty(830,"register")), "CFC 830 before CFC 16");
        Battle(16,70058,2,3,1053,[62291,75000,94000]);
        Must(!Ok(Duty(830,"register")), "CFC 830 before scene 10");
        Arrival(3,10,4,1053);
        Battle(830,70058,4,5,1053,[262421,244634]);
        Arrival(5,19,6,1053);
        Solo();
        Arrival(7,30,255,212);
        Stand(1006693);
        var before=Snapshot(Read());
        Must(!Ok(Quest("accept",66711,0,1006693)) && Snapshot(Read())==before, "2.1 before finale report");
        Report(70058,1006692,36);
        Accept(66711,1006693,1);
        Checkpoint("dawn",66711,1);
        int i=0;
        foreach (var npc in new[] {1007533,1007534,1007531,1007530,1007478})
        {
            i++;
            Talk(66711,1,npc,i+1,i==5 ? 255 : 1);
            Must(!Ok(Quest("talk",66711,1,npc,i+1)), "duplicate interview");
        }
        Report(66711,1007722,8);
        var end=Read();
        int[] paid=fromArchon ? [66573,66711,69408,69409,70057,70058] : [66573,66711,69408,69409,70058];
        int[] seeded=fromArchon ? [66058,66236] : [70057];
        Must(duty.Cleared.SetEquals([15,16,830]) && end.RewardedQuestIds.Order().SequenceEqual(paid) &&
             end.ClientQuests!.Completed.Order().SequenceEqual(seeded.Concat(paid).Order()) &&
             end.ClientQuests.Active.Count==0,"final ledger");
    }
    static void Arrival(int seq,int scene,int next,int area)
    {
        Must(Zone==area && Step(70058)==seq, "room stage");
        var stale=scene==10 ? 19 : 10;
        var before=Snapshot(Read());
        Must(!Ok(Quest("room-arrival",70058,seq,scene:stale)) && Snapshot(Read())==before,
             "stale scene");
        Must(Ok(Quest("room-arrival",70058,seq,scene:scene)) && Step(70058)==next, "arrival "+scene);
        var after=Snapshot(Read());
        Must(!Ok(Quest("room-arrival",70058,seq,scene:scene)) && Snapshot(Read())==after, "duplicate arrival");
        Checkpoint("scene-"+scene,70058,next);
    }
    static void Battle(int cfc,int quest,int start,int after,int returned,int[] expectedHp)
    {
        Must(Step(quest)==start && !host.InDuty && Equipped()==gear, "start "+cfc);
        int launch=Zone;
        var register=Duty(cfc,"register");
        Must(Ok(register), $"register {cfc}: {register["reason"]}");
        var confirm=Duty(cfc,"commence");
        Must(Ok(confirm) && host.InDutyWorld, $"enter {cfc}: {confirm["reason"]}");
        Ready();
        Drive(true);
        var session=duty.Active!;
        var targets=session.Duty.Bosses.Select(b=>b.RequiredSpawn!.Value.Instance).ToArray();
        var hp=targets.Select(id=>fields.Territories[session.Duty.Territory].Spawns
            .Single(s=>s.InstanceId==id).Template.MaxHealth).ToArray();
        Must(hp.SequenceEqual(expectedHp),$"model mismatch {cfc} {string.Join(',',hp)}");
        var live=new HashSet<long>();
        var dead=new HashSet<long>();
        int awards=0, updates=0, jumps=0, assists=0, ticks=0;
        int tps=CombatWorld.TicksPerSecond;
        bool combat=false;
        // The production item sync reduces damage. Use the real duty clock,
        // with a stricter progress check to catch a stalled fight promptly.
        int limit=checked(session.Duty.TimeLimitMin*60*tps);
        Must(limit>0 && limit<=180*60*tps, "duty clock "+cfc);
        int progress=0;
        Dictionary<long,double> lowest=[];
        for (; ticks<limit && host.InDutyWorld && session.Phase!=DutyPhase.Cleared && session.Wipes==0; ticks++)
        {
            if (!host.DutyInCombat && ticks%(10*tps)==0)
            {
                host.Handle(new JsonObject {["type"]="command",["name"]="duty next bosses"});
                assists++;
            }
            host.Tick();
            combat|=host.DutyInCombat;
            foreach (var line in host.Drain())
            {
                if (!line.Contains("duty-result") && !line.Contains("quest-update") && !line.Contains("ultima phase two")) continue;
                var msg=JsonNode.Parse(line)!;
                if ((string?)msg["type"]=="duty-result" && (string?)msg["action"]=="award")
                {
                    Must((int?)msg["cfc"]==cfc && (bool?)msg["firstClear"]==true &&
                         (long?)msg["gil"]==session.Duty.ClearGil && (long?)msg["exp"]==duty.ClearExp.GetValueOrDefault(cfc),
                         "wrong duty award");
                    awards++;
                }
                if ((string?)msg["type"]=="quest-update") updates++;
                if ((string?)msg["reason"]=="ultima phase two") jumps++;
            }
            if (ticks%30!=0 && session.Phase!=DutyPhase.Cleared) continue;
            var mobs=fields.DirectorMobs(actor).Where(m=>!m.Held && targets.Contains(m.InstanceId)).ToArray();
            foreach (var m in mobs)
            {
                if (!lowest.TryGetValue(m.InstanceId,out var previous) || m.Percent<previous)
                {
                    lowest[m.InstanceId]=m.Percent;
                    progress=ticks;
                }
                if (!m.Dead && m.Percent>0) live.Add(m.InstanceId);
                if (m.Dead && live.Contains(m.InstanceId)) dead.Add(m.InstanceId);
            }
            if (ticks-progress>=90*tps) throw new InvalidDataException($"no target progress for 90s in CFC {cfc}");
            if (ticks%(120*tps)==0)
                Status.WriteLine($"CFC {cfc} t={ticks/tps}s {dead.Count}/{targets.Length} targets defeated");
        }
        Must(session.Phase==DutyPhase.Cleared && combat && live.SetEquals(targets) && dead.SetEquals(targets) &&
             session.Wipes==0 && awards==1 && updates==1 && Step(quest)==after && jumps==(cfc==830 ? 1 : 0),
             $"combat {cfc}: {session.Phase} {dead.Count}/{targets.Length}, wipes {session.Wipes}, awards {awards}, updates {updates}");
        var exit=Duty(cfc,"leave");
        Must(Ok(exit) && (int?)exit["returnTerritory"]==returned && Zone==returned && duty.Cleared.Contains(cfc),
             $"exit {cfc} to {Zone}: {exit["reason"]}");
        Drive(false);
        Ready();
        var paid=Snapshot(Read());
        Must(!Ok(Duty(cfc,"leave")) && Snapshot(Read())==paid, "duplicate exit "+cfc);
        Proof.Add(new {cfc,quest,start,after,launch,returned,targets,hp,dead=dead.Order().ToArray(),
            awards,updates,jumps,assists,ticks,session.Wipes,session.Duty.TimeLimitMin});
        Checkpoint("cfc-"+cfc,quest,after);
    }
    static void Solo()
    {
        var battle=Get<QuestBattleInstanceHost>(host,"qbInstance");
        Stand(1039201);
        JsonObject Prompt(string op,int placement)
        {
            long ctx=++index;
            var all=Act(new JsonObject {["type"]="quest-op",["ctx"]=ctx,["op"]=op,["questId"]=70058,
                ["questBattleId"]=5061,["seq"]=6,["scene"]=24,["instance"]=placement,["npc"]=1039201,["kind"]=11,["result"]=1});
            var reply=all.Single(m=>(long?)m["ctx"]==ctx && (string?)m["type"]=="quest-result");
            var entry=all.Where(m=>(string?)m["type"]=="quest-battle-enter").ToArray();
            if (op=="battle-enter" && Ok(reply))
                Must(entry.Length==1 && Array.IndexOf(all,reply)<Array.IndexOf(all,entry[0]) &&
                     (int?)entry[0]["territory"]==1052 && (int?)entry[0]["questBattleId"]==5061,"entry signal");
            else Must(entry.Length==0, "unconfirmed entry");
            return reply;
        }
        Must(!Ok(Prompt("battle-check",9164248)) && Ok(Prompt("battle-check",9164247)) && battle.Current==null,
             "5061 check");
        Must(Ok(Prompt("battle-enter",9164247)) && fields.InQuestBattle(actor) && Zone==1052, "5061 entry");
        Ready(); Drive(true); host.Tick();
        Must(fields.QuestBattleEnemiesAlive(actor)==1 && Step(70058)==6 && !Ok(Prompt("battle-enter",9164247)),
             "missing target or duplicate entry");
        Must(fields.WaitQuestBattleRoutes(actor,TimeSpan.FromSeconds(10)).Missing.Count==0, "5061 routes");
        const string target="qb5061.legacy4305720";
        host.Handle(new JsonObject {["type"]="player-target",["target"]=target});
        int won=0,credits=0,returned=0,arrived=0,ticks=0;
        for (;ticks<180*CombatWorld.TicksPerSecond && battle.Current!=null;ticks++)
        {
            host.Tick();
            foreach (var line in host.Drain())
            {
                if (!line.Contains("quest-battle") && !line.Contains("quest-result") && !line.Contains("\"zone\"")) continue;
                var msg=JsonNode.Parse(line)!;
                switch ((string?)msg["type"])
                {
                    case "quest-battle-state" when (int?)msg["questBattleId"]==5061:
                        var v=fields.View(Read(),Get<long>(host,"tick"));
                        Must((string?)msg["outcome"]=="won" && fields.QuestBattleEnemiesAlive(actor)==0 &&
                             v?.QuestBattle?.Enemies is [{MonsterId:target,State:"dead"}], "5061 target not killed");
                        won++;
                        break;
                    case "quest-result" when (bool?)msg["accepted"]==true && (int?)msg["questId"]==70058:
                        Must(won==1 && (long?)msg["ctx"]==0 && (string?)msg["op"]=="battle-result" &&
                             (int?)msg["entry"]?["seq"]==7, "5061 journal");
                        credits++;
                        break;
                    case "duty-result" when (string?)msg["kind"]=="quest-battle":
                        Must(credits==1 && (string?)msg["outcome"]=="won" && (int?)msg["questBattleId"]==5061 &&
                             (int?)msg["returnTerritory"]==1053, "5061 return hint");
                        returned++;
                        break;
                    case "zone":
                        Must(returned==1 && (int?)msg["territory"]==212 && (string?)msg["characterId"]==actor,
                             "5061 return zone");
                        arrived++;
                        break;
                }
            }
        }
        Must(won==1 && credits==1 && returned==1 && arrived==1 && Zone==212 && Step(70058)==7 &&
             battle.Current==null && !fields.InQuestBattle(actor),"5061 end state");
        Drive(false);
        Ready();
        Proof.Add(new {battle=5061,target,won,credits,returned,arrived,ticks,destination=Zone});
        Checkpoint("qb-5061",70058,7);
    }
}
