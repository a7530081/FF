using System.Numerics;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.Runs;

public static partial class CrownProbe
{
    static QuestProgress Progress()=>Read().ClientQuests!.Active[Quest];
    static JsonObject Duty(string op,int? instance=null)
    {
        long ctx=++serial;
        var request=new JsonObject{["type"]="duty-op",["ctx"]=ctx,["op"]=op,["cfc"]=Cfc,
            ["territory"]=Arena,["instanceContentRow"]=20011};
        if(instance is {} value)request["instance"]=value;
        if(op=="commence")request["answer"]="commence";
        return Act(request).Single(x=>(string?)x["type"]=="duty-result" && (long?)x["ctx"]==ctx);
    }
    static bool Accepted(JsonObject result)=>(bool?)result["accepted"]==true;
    static void Drive(bool enabled)
    {
        Act(new JsonObject{["type"]="command",["name"]=enabled?"auto on":"auto off"});
        Must(host.Auto==enabled,"autobattle state");
    }
    static void Complete()
    {
        Must(fields.Present(actor) && fields.TerritoryOf(actor)==152 && !fields.InInstance(actor) &&
            duty.Unlocked().Contains(Cfc) && duty.CanEnterField(duty.Catalog.Duties[Cfc]) &&
            Progress() is {MoogleReturned:false,MoogleRegistration:null,MoogleInstance:0},"admission not ready");
        var register=Duty("register");
        Must(Accepted(register) && (string?)register["action"]=="ready","registration "+register["reason"]);
        var session=duty.Active??throw new InvalidDataException("no party");
        int instance=session.Instance;
        Must(session is {Phase:DutyPhase.Registered,MoogleFieldCleared:false} &&
            session.Duty is {Cfc:Cfc,Territory:Arena,InstanceContentRow:20011,TotalPlayers:8,MoogleCombat:not null}
            && DutyParty.HasFullParty(session.Party,8) && session.Launch.Territory==152 &&
            Progress().MoogleRegistration!=null && Progress().MoogleInstance==instance && instance>0,"party identity");
        var begin=Duty("commence",instance);
        Must(Accepted(begin) && (string?)begin["action"]=="enter" && host.InDutyWorld &&
            session.Phase==DutyPhase.Entered && fields.TerritoryOf(actor)==Arena && Zone==Arena,
            "entry "+begin["reason"]);
        Ready();
        var roster=fields.DirectorMobs(actor);
        Must(roster.Count==8 && roster.Count(x=>x.Held)==7 && roster.Single(x=>!x.Held) is
            {InstanceId:906614620,Dead:false,Percent:100} && fields.PartyAlive(actor)==(8,8),"initial encounter roster");
        Record(new{entered=Cfc,instance,zone=Zone,party=session.Party.Count,held=roster.Count(x=>x.Held),
            playerRole=session.Party.Single(x=>x.Player).Role,step=Step});
        // A single synthetic approach to the first member. No boss, damage or clear messages.
        Position(new Vector3(0,0,1));
        Drive(true);
        Fight(session);
        Drive(false);
        var pending=new DutyReturnReceipt(Quest,Cfc,instance,Arena,8,152);
        Must(Zone==Arena && host.InDutyWorld && Step==8 && !Progress().MoogleReturned &&
             Progress().PendingDutyReturn==pending && !Read().RewardedQuestIds.Contains(Quest),"pending return");
        var leave=Duty("leave",instance);
        Must(Accepted(leave) && (int?)leave["returnTerritory"]==152 && (string?)leave["action"]=="return" &&
            Zone==152 && duty.Active==null && !host.InDuty && fields.TerritoryOf(actor)==152 &&
            !fields.InInstance(actor) && Progress().PendingDutyReturn==pending,"departure "+leave["reason"]);
        Ready();
        Record(new{returned=Zone,instance,step=Step,unpaid=!Read().RewardedQuestIds.Contains(Quest)});
        ReturnAndReport(instance);
    }
    static void Fight(DutySession session)
    {
        int tps=CombatWorld.TicksPerSecond;
        int limit=checked(session.Duty.TimeLimitMin*60*tps);
        Must(limit>0 && limit<=180*60*tps,"invalid duty clock");
        int ticks=0,awards=0,updates=0,progress=0;
        bool combat=false;
        double lowest=double.MaxValue;
        var definitions=fields.Territories[Arena].Spawns.ToDictionary(x=>x.Id);
        var live=new HashSet<long>();
        var released=new HashSet<long>();
        var deaths=new Dictionary<long,int>();
        int[][] waves=[[14620],[14621,14623],[14622,14625],[14624,14626],[14627]];
        var firstKill=fields.KillEvents.Count;
        while(ticks<limit && host.InDutyWorld && session.Phase==DutyPhase.Entered && session.Wipes==0)
        {
            host.Tick();
            ticks++;
            combat|=host.DutyInCombat;
            if(fields.EngageFailures.Count>0)throw new InvalidDataException(fields.EngageFailures[^1]);
            foreach(string line in host.Drain())
            {
                if(!line.Contains("duty-result")&&!line.Contains("quest-update"))continue;
                var message=JsonNode.Parse(line)!;
                if((string?)message["type"]=="duty-result" && (string?)message["action"]=="award")
                {
                    Must((int?)message["cfc"]==Cfc && (int?)message["instance"]==session.Instance &&
                        (bool?)message["firstClear"]==true && (long?)message["gil"]==session.Duty.ClearGil &&
                        (long?)message["exp"]==duty.ClearExp.GetValueOrDefault(Cfc),"unexpected duty award");
                    awards++;
                }
                if((string?)message["type"]=="quest-update" && (int?)message["entry"]?["quest"]==Quest)
                {
                    Must((int?)message["entry"]?["seq"]==8,"unexpected clear update");
                    updates++;
                }
            }
            if(ticks>15*tps && !combat)throw new InvalidDataException("no engagement");
            if(ticks%5!=1 && session.Phase==DutyPhase.Entered)continue;
            var mobs=fields.DirectorMobs(actor);
            foreach(var mob in mobs.Where(x=>!x.Held && !x.Dead && x.Percent>0))
                live.Add(mob.InstanceId);
            foreach(var mob in mobs.Where(x=>!x.Held && x.Dead && x.Percent==0))
                if(deaths.TryAdd(mob.InstanceId,ticks))Must(live.Contains(mob.InstanceId),"unobserved active enemy");
            var opened=mobs.Where(x=>!x.Held && released.Add(x.InstanceId)).Select(x=>x.InstanceId).Order().ToArray();
            if(opened.Length>0)
            {
                var seats=opened.Select(x=>definitions.Values.Single(s=>s.InstanceId==x).BNpcBaseId).Order().ToArray();
                var index=Array.FindIndex(waves,w=>w.SequenceEqual(seats));
                Must(index>=0 && released.Count==waves.Take(index+1).Sum(group=>group.Length) &&
                    waves.Take(index).SelectMany(group=>group).All(id=>deaths.ContainsKey(906600000L+id)),
                    "wave opened before the previous deaths");
                Record(new{wave=index+1,ticks,bases=seats,remaining=mobs.Count(x=>!x.Held&&!x.Dead)});
            }
            var hp=mobs.Sum(x=>x.Held?100:x.Dead?0:x.Percent);
            if(hp<lowest){lowest=hp;progress=ticks;}
            if(ticks-progress>90*tps)throw new InvalidDataException($"no combat progress at {ticks} with {hp:F0} percent");
            if(ticks%(120*tps)==1)Status.WriteLine($"CFC 66 tick {ticks}, enemy sum {hp:F0}, party {fields.PartyAlive(actor)}");
        }
        var kills=fields.KillEvents.Skip(firstKill).Where(x=>x.TerritoryId==Arena).ToArray();
        // The field deliberately suppresses general kill credits for the seven courtiers.
        Must(combat && ticks<limit && kills.Length==1 && released.Count==8 && deaths.Count==8 && live.SetEquals(released) &&
            session.Phase==DutyPhase.Cleared && session.MoogleFieldCleared && session.BossesDown.Contains(725) &&
            duty.Cleared.Contains(Cfc) && session.Wipes==0 && awards==1 && updates==1,
            $"combat {ticks} ticks {kills.Length} kills {session.Phase} live={live.Count} wipes={session.Wipes} awards={awards} updates={updates}");
        var final=kills.Single();
        Must(final is {BNpcNameId:725,Level:50} && final.Tick>=session.StartedTick &&
            definitions[final.MonsterId] is {InstanceId:906614627,BNpcBaseId:14627,BNpcNameId:725},"final field identity");
        var defeats=deaths.Select(row=>
        {
            var def=definitions.Values.Single(x=>x.InstanceId==row.Key);
            Must(def.InstanceId==906600000L+def.BNpcBaseId && def.BNpcNameId==718+(def.BNpcBaseId-14620),
                "field actor identity");
            return new {observedByTick=row.Value,def.BNpcNameId,def.BNpcBaseId,def.InstanceId,def.Template.MaxHealth};
        }).ToArray();
        Must(defeats.Last().BNpcBaseId==14627,"last recorded death");
        Record(new{ticks,awards,updates,defeats,killCredits=kills.Length,final.Tick,final.Generation,
            session.MoogleFieldCleared,session.Wipes,after=Step});
    }
}
