using System.Numerics;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.Runs;

public static partial class TidalProbe
{
    const long Head=907202663,Tail=907202694;
    static QuestProgress Progress()=>Read().ClientQuests!.Active[Quest];
    static bool Accepted(JsonObject m)=>(bool?)m["accepted"]==true;
    static JsonObject Duty(string op,int? instance=null)
    {
        long ctx=++serial;
        var msg=new JsonObject{["type"]="duty-op",["ctx"]=ctx,["op"]=op,["cfc"]=Cfc,
            ["territory"]=Arena,["instanceContentRow"]=20017};
        if(instance is {} v)msg["instance"]=v;
        if(op=="commence")msg["answer"]="commence";
        if(op=="event"){msg["kind"]="boss-down";msg["bnpcName"]=2550;}
        return Act(msg).Single(x=>(string?)x["type"]=="duty-result" && (long?)x["ctx"]==ctx);
    }
    static void Drive(bool on)
    {
        Act(new JsonObject{["type"]="command",["name"]=on?"auto on":"auto off"});
        Must(host.Auto==on,"automatic rotation");
    }
    static void Complete()
    {
        AcceptQuest();
        Must(fields.Present(actor) && fields.TerritoryOf(actor)==135 && !fields.InInstance(actor) &&
             duty.Unlocked().Contains(Cfc) && duty.CanEnterField(duty.Catalog.Duties[Cfc]) &&
             Progress() is {Seq:1,LeviathanRoute:true,LeviathanRegistration:null,LeviathanInstance:0,
                 LeviathanCleared:false,LeviathanReturned:false,PendingDutyReturn:null},"admission not ready");
        var registered=Duty("register");
        Must(Accepted(registered) && (string?)registered["action"]=="ready","registration "+registered["reason"]);
        var session=duty.Active??throw new InvalidDataException("no party");
        int instance=session.Instance;
        Must(session is {Phase:DutyPhase.Registered,LeviathanFieldCleared:false} &&
            session.Duty is {Cfc:Cfc,Territory:Arena,InstanceContentRow:20017,TotalPlayers:8,LevelSync:50,
                LeviathanCombat:{Placement:Head},LeviathanTail:{Placement:Tail}} &&
            DutyParty.HasFullParty(session.Party,8) && session.Launch.Territory==135 &&
            Progress().LeviathanRegistration!=null && Progress().LeviathanInstance==instance && instance>0 &&
            (int?)registered["instance"]==instance,"party identity");
        Refusal("wrong-instance",()=>Duty("commence",instance+1),"duty-registration-mismatch");
        Must(duty.Active==session && session.Phase==DutyPhase.Registered && Zone==135,"ticket lost");
        var begin=Duty("commence",instance);
        Must(Accepted(begin) && (string?)begin["action"]=="enter" && host.InDutyWorld &&
            session.Phase==DutyPhase.Entered && fields.TerritoryOf(actor)==Arena && Zone==Arena,"entry "+begin["reason"]);
        Ready();
        var roster=fields.DirectorMobs(actor);
        Must(roster.Count==2 && roster.All(x=>!x.Held&&!x.Dead&&!x.Engaged&&x.Percent==100) &&
            roster.Select(x=>x.InstanceId).Order().SequenceEqual([Head,Tail]) && fields.PartyAlive(actor)==(8,8),
            "initial encounter roster");
        // A challenge to the public interface must never be a source of victory.
        Refusal("client-boss-down",()=>Duty("event",instance),"duty-field-event-required");
        Must(!session.LeviathanFieldCleared && !duty.Cleared.Contains(Cfc) && Step==1 &&
            session.Phase==DutyPhase.Entered,"false battle completion");
        Record(new{entered=Cfc,instance,zone=Zone,party=session.Party.Count,
            playerRole=session.Party.Single(x=>x.Player).Role,step=Step});
        // Exactly one approach, near the tail and outside the head's 10 m aggro.
        var approach=roster.Single(x=>x.InstanceId==Tail).Position+new Vector3(0,0,2);
        Must(Vector3.Distance(approach,roster.Single(x=>x.InstanceId==Head).Position)>10,"ambiguous approach");
        Position(approach);
        Drive(true);
        Fight(session);
        Drive(false);
        Must(Zone==Arena && host.InDutyWorld && Step==255 && QuestRules.LeviathanWon(Progress()) &&
            !Progress().LeviathanReturned && Progress().LeviathanInstance==instance &&
            !Read().RewardedQuestIds.Contains(Quest),"premature quest payment or return");
        Refusal("report-in-arena",()=>Scene(true));
        var leave=Duty("leave",instance);
        Must(Accepted(leave) && (int?)leave["returnTerritory"]==135 && (string?)leave["action"]=="return" &&
            Zone==135 && duty.Active==null && !host.InDuty && fields.TerritoryOf(actor)==135 &&
            !fields.InInstance(actor),"departure "+leave["reason"]);
        Ready();
        Must(QuestRules.LeviathanWon(Progress()) && Progress().LeviathanReturned &&
            Progress().LeviathanInstance==instance && !duty.Unlocked().Contains(Cfc) &&
            !Read().RewardedQuestIds.Contains(Quest),"missing physical return");
        Record(new{returned=Zone,instance,step=Step,unpaid=true});
        ReturnAndReport();
    }
    static void Fight(DutySession session)
    {
        int tps=CombatWorld.TicksPerSecond,limit=checked(session.Duty.TimeLimitMin*60*tps);
        Must(limit==3600*tps,"duty timer");
        int ticks=0,awards=0,updates=0,progress=0,samples=0,death=0;
        bool combat=false;
        double lowest=100;
        var definitions=fields.Territories[Arena].Spawns.ToDictionary(x=>x.Id);
        var head=definitions.Values.Single(x=>x.InstanceId==Head);
        var tail=definitions.Values.Single(x=>x.InstanceId==Tail);
        Must(head is {BNpcNameId:2550,BNpcBaseId:2663,Template.MaxHealth:349520} &&
             tail is {BNpcNameId:2551,BNpcBaseId:2694,Template.MaxHealth:349520},"local pair contract");
        int[] attacks=[0,0],targets=[0,0];
        int firstKill=fields.KillEvents.Count;
        while(ticks<limit && host.InDutyWorld && session.Phase==DutyPhase.Entered && session.Wipes==0)
        {
            host.Tick();
            ticks++;
            combat|=host.DutyInCombat;
            if(fields.EngageFailures.Count>0)throw new InvalidDataException(fields.EngageFailures[^1]);
            foreach(string line in host.Drain())
            {
                if(!line.Contains("duty-result")&&!line.Contains("quest-update")&&!line.Contains("\"effect\""))continue;
                var m=JsonNode.Parse(line)!;
                if((string?)m["type"]=="effect")
                {
                    if((string?)m["source"]==head.Id && (int?)m["actionId"]==1853)attacks[0]++;
                    if((string?)m["source"]==tail.Id && (int?)m["actionId"]==1857)attacks[1]++;
                    if((string?)m["target"]==head.Id && (int?)m["amount"]>0)targets[0]++;
                    if((string?)m["target"]==tail.Id && (int?)m["amount"]>0)targets[1]++;
                }
                if((string?)m["type"]=="duty-result" && (string?)m["action"]=="award")
                {
                    Must((int?)m["cfc"]==Cfc && (int?)m["instance"]==session.Instance &&
                        (bool?)m["firstClear"]==true && (long?)m["gil"]==session.Duty.ClearGil &&
                        (long?)m["exp"]==duty.ClearExp.GetValueOrDefault(Cfc),"unexpected duty award");
                    awards++;
                }
                if((string?)m["type"]=="quest-update" && (int?)m["entry"]?["quest"]==Quest)
                {
                    Must((int?)m["entry"]?["seq"]==255,"unexpected clear update");
                    updates++;
                }
            }
            if(ticks>15*tps && !combat)throw new InvalidDataException("no engagement");
            var roster=fields.DirectorMobs(actor);
            var headState=roster.Single(x=>x.InstanceId==Head);
            var tailState=roster.Single(x=>x.InstanceId==Tail);
            if(roster.Count!=2 || headState.Dead!=tailState.Dead || headState.Percent!=tailState.Percent ||
                headState.Engaged!=tailState.Engaged || headState.Held || tailState.Held)
                throw new InvalidDataException($"pair diverged at {ticks}: {headState} / {tailState}");
            if(headState.Dead && death==0)death=ticks;
            double hp=headState.Percent;
            if(hp>0 && hp<100 && headState.Engaged)samples++;
            if(hp<lowest){lowest=hp;progress=ticks;}
            if(ticks-progress>90*tps)throw new InvalidDataException($"combat stalled {ticks} at {hp:F2}%");
            if(ticks%(120*tps)==1)Status.WriteLine($"CFC {Cfc} tick {ticks}, head and tail {hp:F2}%, party {fields.PartyAlive(actor)}");
        }
        var kills=fields.KillEvents.Skip(firstKill).Where(x=>x.TerritoryId==Arena).ToArray();
        Must(combat && ticks<limit && samples>0 && death>0 && lowest==0 && kills.Length==1 &&
            session.Phase==DutyPhase.Cleared && session.LeviathanFieldCleared && session.BossesDown.SequenceEqual([2550]) &&
            duty.Cleared.Contains(Cfc) && session.Wipes==0 && awards==1 && updates==1 &&
            !fields.HumanDown(actor) && attacks.All(x=>x>0) && targets.Sum()>0,
            $"combat ticks={ticks} kills={kills.Length} phase={session.Phase} wipes={session.Wipes} awards={awards} updates={updates} attacks={string.Join(',',attacks)} targets={string.Join(',',targets)} samples={samples} death={death}");
        var final=kills.Single();
        Must(final is {BNpcNameId:2550,Level:50} && final.Tick>=session.StartedTick &&
            definitions[final.MonsterId]==head,"primary field credit");
        Record(new{ticks,awards,updates,pairedSamples=samples,death,actions=new[]{1853,1857},attacks,targets,
            estimatedSharedHealth=head.Template.MaxHealth,killCredits=kills.Length,final.BNpcNameId,final.Tick,
            final.Generation,session.LeviathanFieldCleared,session.Wipes,after=Step});
    }
}
