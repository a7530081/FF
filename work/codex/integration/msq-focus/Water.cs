#if MSQ_WATER_PROBE
using System.Diagnostics;
using System.Globalization;
using System.Numerics;
using System.Reflection;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

internal static class WaterLauncher
{
    public static int Main(string[] args)=>Probe.WaterMain(args);
}

internal static partial class Probe
{
    sealed class WaterResult
    {
        public string Status { get; set; }="error";
        public string? Code { get; set; }
        public int? LastSuccess { get; set; }
        public int? JournalSeq { get; set; }
        public int? AtSeq { get; set; }
        public int? Instance { get; set; }
        public bool HasPilot { get; set; }
        public bool OffDenied { get; set; }
        public string? OffWaterCode { get; set; }
        public bool Qualified { get; set; }
        public bool Grounded { get; set; }
        public bool CrossFloorRejected { get; set; }
        public bool OutsideDenied { get; set; }
        public bool Accepted { get; set; }
        public int ClimbSteps { get; set; }
        public double? GroundDistance { get; set; }
        public double? FarDistance { get; set; }
        public double? FinalDistance { get; set; }
        public double? Rise { get; set; }
        public float[]? Floor { get; set; }
        public List<double[]> Observed { get; }=[];
        public List<string> Transitions { get; }=[];
        public Evidence? Evidence { get; set; }
        public string? NextBlock { get; set; }
        public void Open(string reason) {Status="open"; Code=reason;}
    }

    sealed partial class Session
    {
        public void WaterFocus(Row row,bool dive,WaterResult status)
        {
            int q=row.Id;
            int index=q==68022?1:0;
            var step=row.Steps[index];
            var site=step.Sites.Single();
            var target=site.Point;
            status.Instance=site.Instance;
            Require(q is 68022 or 68023 && row.Level==63 && row.Previous.SequenceEqual([q-1])
                && row.Clears.Length==0 && step.Seq==index && step.Op==(index==0?"accept":"talk")
                && site is {Kind:"npc",Territory:613,Actor:1019978,Instance:6830086},
                "unexpected-ruby-route");
            var ev=status.Evidence=new Evidence(row);
            ev.Registered=quests.Find(q) is {IsTrial:true} def && def.Level==row.Level && def.Previous.SequenceEqual(row.Previous);
            ev.OfferMapServed=world.Map(613)!=null && fields.IsField(613);
            if(!ev.Registered || !ev.OfferMapServed){status.Open("ruby-map-or-route-unavailable");return;}
            var map=fields.Territories[613].Map;
            // Ask only the public API. Old packages can still perform the dry
            // control. Presence of the method alone never proves a dive.
            var pilot=typeof(FieldWorlds).GetMethod("IsRubyDiving",BindingFlags.Public|BindingFlags.Instance,
                null,[typeof(string)],null);
            status.HasPilot=pilot?.ReturnType==typeof(bool);
            bool Diving()=>status.HasPilot && pilot!.Invoke(fields,[Id]) is true;
            double Distance()=>Math.Round(Vector3.Distance(Feet,target),3);
            void Tick(int count)
            {
                for(int i=0;i<count;i++){host.Tick();host.Drain();}
            }
            void Position(Vector3 at)
            {
                Act(new JsonObject{["type"]="pos",["x"]=(double)at.X,["y"]=(double)at.Y,
                    ["z"]=(double)at.Z,["rot"]=0d});
            }
            string? Water(string mode)
            {
                long ctx=++serial;
                // Neither a dive entitlement nor a resulting height comes from the sender.
                var reply=Act(new JsonObject{["type"]="travel-op",["ctx"]=ctx,["op"]="water",["mode"]=mode})
                    .Single(r=>(string?)r["type"]=="travel-result" && (long?)r["ctx"]==ctx);
                var reason=(bool?)reply["accepted"]==true?null:Reason(reply);
                status.Transitions.Add(mode+"="+(reason??"ok"));
                return reason;
            }
            void Advance(int i)
            {
                var s=row.Steps[i];
                var spot=s.Sites.Single();
                var current=Read();
                var at=Feet;
                Require(s.Op is "accept" or "talk" && s.Block=="" && Vector3.DistanceSquared(spot.Point,at)<=36 &&
                    current.ClientQuests!.Active.GetValueOrDefault(q)?.Seq==(i==0?null:(int?)s.Seq)
                    && !current.ClientQuests.Completed.Contains(q),"unexpected-before-step");
                var result=Send(Request(row,s));
                var actual=Read();
                if((bool?)result["accepted"]!=true)
                {
                    Require((bool?)result["accepted"]==false && result["reward"]==null && Ledger(current)==Ledger(actual),
                        "refusal-mutated-journal");
                    status.Open("host/"+Reason(result));return;
                }
                int next=row.Steps[i+1].Seq;
                Require(actual.ClientQuests!.Active[q].Seq==next && (int?)result["entry"]?["seq"]==next
                    && result["reward"]==null && (bool?)result["completeFlag"]!=true &&
                    actual.RewardedQuestIds.Count==0 && actual.ClientQuests.Completed.SetEquals(ev.Seeded) &&
                    current.Gil==actual.Gil && Lifetime(current)==Lifetime(actual),"unexpected-journal");
                status.LastSuccess=s.Seq;
                status.JournalSeq=next;
                if(i==0) ev.Accepted=true;
                ev.Progress.Add(new(s.Seq,s.Op,spot.Territory,spot.Instance,next,Math.Round(Vector3.Distance(spot.Point,at),3),
                    spot.Scenes,[at.X,at.Y,at.Z]));
            }

            Fresh(row,"-ruby");
            var actor=Id;
            Seed(row,row.Previous);
            // 68020 is the candidate's capability prerequisite. These two
            // independent fixtures never grant either current objective.
            runs.QuestGrant(Operation(),[68020]);
            ev.Additional=[68020];ev.Seeded=[68020,q-1];
            var initial=Read();
            Require(initial.ClientQuests!.Completed.SetEquals(ev.Seeded) && !initial.ClientQuests.Completed.Contains(q)
                && initial.ClientQuests.Active.Count==0 && initial.RewardedQuestIds.Count==0,"unearned-ruby-quest");
            ev.CharacterReady=status.Qualified=true;

            if(index==1)
            {
                status.AtSeq=0;
                if(Place(row.Steps[0].Sites.Single()) is {} issue){status.Open(issue);return;}
                Advance(0);
                if(status.Status=="open") return;
            }
            status.AtSeq=step.Seq;
            // The centre projection is on a sloping lip. Request the verified
            // side column and derive its height from the actual collision mesh.
            if(FieldTerritory.Stand(map.Collision,target+Vector3.UnitZ*.75f) is not {} bottom ||
                !map.Collision.Mover.CanStandAt(bottom)) {status.Open("no-seabed");return;}
            if(arrive.Invoke(host,[613,(double)bottom.X,(double)bottom.Y,(double)bottom.Z,0d,
                "ruby focus seabed"]) is not true){status.Open("seabed-travel-refused");return;}
            host.Drain();
            Ready();
            Tick(1);
            var origin=Feet;
            Require(Id==actor && Zone==613 && fields.Present(Id) && !Diving() && !host.InDuty &&
                Vector3.Distance(origin,bottom)<.05f && map.Collision.Mover.CanStandAt(origin)
                && Distance()>6,"bad-seabed");
            status.Grounded=true;
            status.Floor=[origin.X,origin.Y,origin.Z];status.GroundDistance=Distance();
            // The ordinary swim transition may still be available. Do not
            // supply diveAllowed or trust an immediate position echo.
            if(Water("swim") is {} offSwim)
                status.OffWaterCode=offSwim;
            else
            {
                status.OffWaterCode=Water("dive");
                Require(status.OffWaterCode!=null,"legacy-dive-not-gated");
                Require(Water("shore")==null,"legacy-swim-reset");
            }
            Tick(1);
            Require(!Diving() && Distance()>6 && map.Collision.Mover.CanStandAt(Feet),"dry-guard-lost");
            Deny(row,step,ev,"outside-range");
            status.OffDenied=true;
            if(!dive){status.Status="off-denied";status.Code="batch-wrong-site";return;}
            if(!status.HasPilot){status.Open("ruby-pilot-unavailable");return;}

            Environment.SetEnvironmentVariable("OF_DIVE","1");
            if(Water("swim") is {} swim){status.Open("swim/"+swim);return;}
            if(Water("dive") is {} error){status.Open("dive/"+error);return;}
            Require(Diving() && fields.View(Read(),Field<long>(host,"tick"))?.Self is
                {Movement:"dive",Speed:TravelCatalog.DiveSpeed},"no-host-dive");
            Tick(15);
            // Within the speed budget, but below the solid floor. Reject it
            // independently of the quest's normal six metre distance check.
            Position(origin-Vector3.UnitY*.4f);
            Tick(1);
            Require(Diving() && Vector3.Distance(Feet,origin)<.01f,"crossed-seabed");
            status.CrossFloorRejected=true;
            const int interval=15;
            const float dy=.45f;
            Require(dy<=TravelCatalog.DiveSpeed*interval/CombatWorld.TicksPerSecond,"unsafe-step-speed");
            for(int i=1;i<=25;i++)
            {
                Tick(interval);
                var prior=Feet;
                var desired=prior+Vector3.UnitY*dy;
                Position(desired);
                // Verify the server view after a world tick, rather than the
                // immediate echo of a position submission.
                Tick(1);
                var actual=Feet;
                if(!Diving() || Vector3.Distance(desired,actual)>.005f)
                { status.Open("water-column-refused");return; }
                Require(Id==actor && Zone==613 && !host.InDuty &&
                    Vector3.Distance(actual,prior)<=TravelCatalog.DiveSpeed*interval/CombatWorld.TicksPerSecond,
                    "unexpected-water-step");
                status.ClimbSteps=i;status.Rise=Math.Round(actual.Y-origin.Y,3);
                status.Observed.Add([i,actual.X,actual.Y,actual.Z,Distance()]);
                if(i==13)
                {
                    status.FarDistance=Distance();
                    Require(status.FarDistance>6,"missing-far-control");
                    Deny(row,step,ev,"outside-range");
                    status.OutsideDenied=true;
                }
            }
            status.FinalDistance=Distance();
            Require(status.OutsideDenied && status.FinalDistance<1.5d && Diving(),"out-of-reach");
            Deny(row,step,ev,"wrong-instance",m=>m["instance"]=int.MaxValue);
            Advance(index);
            if(status.Status=="open") return;
            status.Accepted=true;
            status.Status="advanced";
            status.NextBlock=row.Steps[index+1].Op=="blocked"?row.Steps[index+1].Block:null;
            Require(Id==actor && !ev.Paid && Read().RewardedQuestIds.Count==0 && Read().ClientQuests!.Completed.SetEquals(ev.Seeded),
                "unexpected-water-award");
        }
    }

    public static int WaterMain(string[] args)
    {
        try
        {
            CheckRoot();
            Require(args.Length==4 && args[2] is "dive" or "off","invalid-mode");
            var stage=args[0];
            int quest=int.Parse(args[1],CultureInfo.InvariantCulture);
            Require(quest is 68022 or 68023,"invalid-water-quest");
            long buildMs=long.Parse(args[3],CultureInfo.InvariantCulture);
            var watch=Stopwatch.StartNew();
            var state=new WaterResult();
            using var log=new StreamWriter(new FileStream(Path.Combine(Output,"water.log"),
                FileMode.CreateNew,FileAccess.Write,FileShare.Read)){AutoFlush=true};
            Console.SetOut(log);
            var dive=Environment.GetEnvironmentVariable("OF_DIVE")=="1";
            try
            {
                Require(dive==(args[2]=="dive"),"water-profile-mismatch");
                CheckModules(stage); Configure();
                Require(Environment.GetEnvironmentVariable("OF_DIVE")!="1" &&
                    Environment.GetEnvironmentVariable("OF_NO_TRAVEL")!="1" &&
                    Environment.GetEnvironmentVariable("OF_NO_QUESTS")!="1","invalid-water-overlay");
                Environment.SetEnvironmentVariable("OF_DIVE",null);
                var row=ReadRows().Single(r=>r.Id==quest);
                using(var session=new Session()) session.WaterFocus(row,dive,state);
                CheckModules(stage);
            }
            catch(Exception ex)
            {
                Console.WriteLine(ex);
                var cause=ex.GetBaseException();
                state.Status="error";
                state.Code=cause is RuleException rule ? rule.Code : cause is InvalidDataException &&
                    System.Text.RegularExpressions.Regex.IsMatch(cause.Message,@"\A[a-zA-Z0-9 /-]{1,88}\z")
                    ? cause.Message:cause.GetType().Name;
            }
            finally {Environment.SetEnvironmentVariable("OF_DIVE",null);Console.SetOut(Progress);}
            var result=new
            {
                schema=1,mode="water",stage,release,quest,dive,zone=613,state.Instance,state.Status,state.Code,
                state.AtSeq,state.LastSuccess,state.JournalSeq,state.HasPilot,state.Grounded,state.OffDenied,state.OffWaterCode,
                state.CrossFloorRejected,state.ClimbSteps,state.Rise,state.GroundDistance,state.FarDistance,
                state.OutsideDenied,state.FinalDistance,offerAccepted=state.Evidence?.Accepted??false,
                stepAccepted=state.Accepted,state.NextBlock,paid=state.Evidence?.Paid??false,
                totalMs=buildMs+watch.ElapsedMilliseconds,result=Path.GetFileName(Output)
            };
            using(var output=new FileStream(Path.Combine(Output,"water.json"),FileMode.CreateNew,FileAccess.Write,FileShare.Read))
                JsonSerializer.Serialize(output,new{result,modules,catalogHash,profileHash,profile=Profile,liveClient=false,
                    assistedSeabed=true,syntheticScenes=true,syntheticPriorCompletions=true,state},Wire);
            Progress.WriteLine(JsonSerializer.Serialize(result,Wire));
            return state.Status=="error"?1:0;
        }
        catch(Exception ex)
        {
            Console.Error.WriteLine("Water setup failed "+ex.GetBaseException().GetType().Name);
            return 1;
        }
    }
}
#endif
