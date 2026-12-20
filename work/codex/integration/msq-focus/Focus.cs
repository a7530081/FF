using System.Diagnostics;
using System.Globalization;
using System.Numerics;
using System.Reflection;
using System.Text.Json;
using Reimagined.OriginalFront;
using Reimagined.Runs;

internal static class FocusLauncher
{
    public static int Main(string[] args)=>args switch
    {
        [var stage,"jobs"] => Probe.CheckJobs(stage),
        [var stage,"travel"] => Probe.TravelMain(stage),
        [var stage,"travel-pops"] => Probe.TravelMain(stage,true),
        [var stage,"travel-hw"] => Probe.TravelMain(stage,true,true),
        [var stage,"map-index"] => Probe.TravelMain(stage,index:true),
        [var stage,"chapter-hw"] => Probe.TravelMain(stage,false,true),
        _ => Probe.FocusMain(args)
    };
}

internal static partial class Probe
{
    sealed class Observation
    {
        public string Status {get;set;}="error";
        public string? Source {get;set;}
        public string? Code {get;set;}
        public int? Seq {get;set;}
        public int? Journal {get;set;}
        public int? LastSuccess {get;set;}
        public int? Zone {get;set;}
        public int? Instance {get;set;}
        public int? Actor {get;set;}
        public double? Distance {get;set;}
        public Evidence? Detail {get;set;}
        public void Stop(string status,string source,string code)
        {
            Status=status; Source=source; Code=code;
            if(Detail is {} e)
            {
                e.StoppedAt=Seq; e.StoppedZone=Zone;
                if(status=="open") e.Blocker=source+"/"+code;
                if(status=="error") e.Fault=code;
            }
        }
    }

    sealed partial class Session
    {
        public void Inspect(Row row,int? target,Observation status)
        {
            int id=row.Id;
            var ev=status.Detail=new Evidence(row);
            var def=quests.Find(id);
            var marker=typeof(QuestDef).GetProperty("BatchRoute",BindingFlags.Instance|BindingFlags.NonPublic|BindingFlags.Public);
            if(def==null || !def.IsTrial || marker?.GetValue(def) is not true || def.Level!=row.Level ||
                !def.Previous.SequenceEqual(row.Previous) || !def.Steps.Select(s=>s.Seq).SequenceEqual(row.Steps.Select(s=>s.Seq)))
            {
                status.Stop("open","registration","missing-or-mismatched-route"); return;
            }
            ev.Registered=true;
            row=Visits(row);
            ev.OfferMapServed=row.Steps[0].Sites.SingleOrDefault() is {} start && world.Map(start.Territory)!=null;
            Fresh(row);
            var actor=Id;
            ev.Additional=Extras(id);
            ev.Seeded=row.Previous.Concat(ev.Additional).Distinct().ToArray();
            Require((id==65899 && row.Clears.SequenceEqual([59,60,61])) || (id!=65899 && row.Clears.Length==0),
                "unknown-prerequisite");
            foreach(var duty in row.Clears) runs.AwardDutyClear(Operation(),duty,0,0);
            Seed(row,ev.Seeded);
            var initial=Read();
            Require(!ev.Seeded.Contains(id) && initial.ClientQuests!.Completed.SetEquals(ev.Seeded) &&
                initial.ClientQuests.Active.Count==0 && initial.RewardedQuestIds.Count==0 &&
                (initial.FirstDutyClears?.SetEquals(row.Clears)??row.Clears.Length==0),
                "invalid-fixture");
            ev.CharacterReady=true;
            for(int i=0;i<row.Steps.Length;i++)
            {
                var s=row.Steps[i];
                var site=s.Sites.SingleOrDefault();
                status.Seq=s.Seq;
                status.Zone=site?.Territory;status.Instance=site?.Instance;status.Actor=site?.Actor;
                status.Distance=null;
                var log=Read().ClientQuests!;
                status.Journal=log.Active.GetValueOrDefault(id)?.Seq;
                Require(Id==actor && !log.Completed.Contains(id) && status.Journal==(i==0?null:(int?)s.Seq),
                    "unexpected-sequence");
                if(s.Op=="blocked") {status.Stop("open","manifest",s.Block);return;}
                if(site==null) {status.Stop("open","manifest","missing-site");return;}
                // A passage must be observed from its real host-selected landing.
                if((s.Departure!=null ? FromContact(row,s,ev) : Place(site)) is {} issue)
                {status.Stop("open","placement",issue);return;}
                var feet=Feet;
                status.Distance=Math.Round(Vector3.Distance(site.Point,feet),3);
                if(s.Op=="complete" && id==69186)
                {
                    Seed(row,68784);
                    ev.Seeded=ev.Seeded.Append(68784).ToArray();
                }
                var before=Read();
                Require(Id==actor && before.ClientQuests!.Active.GetValueOrDefault(id)?.Seq==status.Journal &&
                    !before.ClientQuests.Completed.Contains(id) && !before.RewardedQuestIds.Contains(id),"unexpected-position-effect");

                // A requested sequence is only an observation point. Do not post its
                // operation, including a report at 255 or acceptance at 0.
                if(target==s.Seq) {status.Status="observed";return;}
                if(s.Op is not ("accept" or "talk" or "interact" or "complete" or "wait" or "arrival" or "deliver"))
                {
                    status.Stop("open","fixture","unimplemented-operation");return;
                }
                if(id==68069 && s.Op=="complete")
                {
                    var currents=runs.ReadFlightProgress(Bridge.Owner,Id,612);
                    Require(currents is { SetRow:7, VerifiedMainQuests:0 } && !currents.VerifiedQuestIds.Contains(id),
                        "current-before-payment");
                }
                var answer=SendStage(row,s);
                var after=Read();
                if((bool?)answer["accepted"]!=true)
                {
                    Require((bool?)answer["accepted"]==false && answer["reward"]==null && Ledger(before)==Ledger(after),
                        "refusal-changed-journal");
                    status.Stop("open","host",Reason(answer));return;
                }
                int? next=i+1==row.Steps.Length ? null : row.Steps[i+1].Seq;
                status.Journal=after.ClientQuests!.Active.GetValueOrDefault(id)?.Seq;
                if(next!=null)
                {
                    Require(status.Journal==next && (int?)answer["entry"]?["seq"]==next &&
                        answer["reward"]==null && (bool?)answer["completeFlag"]!=true &&
                        !after.ClientQuests.Completed.Contains(id) && !after.RewardedQuestIds.Contains(id)
                        && after.Gil==before.Gil && Lifetime(after)==Lifetime(before),"bad-step-receipt");
                    if(i==0) ev.Accepted=true;
                }
                else
                {
                    Require(s is {Seq:255,Op:"complete"} && target==null,"unexpected-report");
                    Payout(row,ev,answer,before,after);
                }
                if(site.Move!=null) VerifyLanding(s,ev);
                status.LastSuccess=s.Seq;
                ev.Progress.Add(new(s.Seq,s.Op,site.Territory,site.Instance,next,status.Distance.Value,site.Scenes,
                    [feet.X,feet.Y,feet.Z]));
            }
            Require(ev.Paid,"report-incomplete");
            status.Status="paid";
        }
    }

    public static int TravelMain(string stage,bool review=false,bool heavensward=false,bool index=false)
    {
        CheckRoot();
        Require(stage != "source", "unbound-stage");
        CheckModules(stage);
        Configure();
        ReadRows();
        using var log = new StreamWriter(new FileStream(Path.Combine(Output,"travel.log"),
            FileMode.CreateNew,FileAccess.Write,FileShare.Read)) { AutoFlush=true };
        Console.SetOut(log);
        var reports = new List<object>();
        string[] groups = ["628,635,759","819,820","962,963","1185,1186","612,613,614","620,621,622",
            "813,814,815,816","817,818","956,957,958","959,960,961","1187,1188,1189","1190,1191,1192"];
        try
        {
            if (index)
            {
                using var sample = new Session();
                var coverage = sample.MapCoverage();
                CheckModules(stage);
                using var report=new FileStream(Path.Combine(Output,"map-index.json"),FileMode.CreateNew,FileAccess.Write,FileShare.Read);
                JsonSerializer.Serialize(report,new {schema=1,stage,release,modules,profile=Profile,
                    profileHash,catalogHash,liveClient=false,coverage},Wire);
                return 0;
            }
            if (review)
            {
                using var sample = new Session();
                Progress.WriteLine(JsonSerializer.Serialize(sample.ReviewTravelPops(heavensward),Wire));
                CheckModules(stage);
                return 0;
            }
            string[] hw = ["418,419,478","397,398,400","401,402"];
            groups = heavensward ? hw : [..hw, ..groups];
            foreach(var group in groups)
            {
                Environment.SetEnvironmentVariable("MSQ_TRAVEL_ZONES",group);
                reports.Add(TravelGroup());
                Progress.WriteLine("Checked "+group);
                GC.Collect();
                GC.WaitForPendingFinalizers();
            }
            CheckModules(stage);
            using var output = new FileStream(Path.Combine(Output,"travel.json"),FileMode.CreateNew,FileAccess.Write,FileShare.Read);
            JsonSerializer.Serialize(output,new {schema=1,mode="chapter-travel",stage,release,modules,profile=Profile,
                profileHash,catalogHash,liveClient=false,assistedPlacement=true,groups,reports},Wire);
            return 0;
        }
        catch(Exception error)
        {
            log.WriteLine(error);
            Progress.WriteLine("Failed "+error.GetBaseException().GetType().Name);
            return 1;
        }
        finally
        {
            Console.SetOut(Progress);
            Environment.SetEnvironmentVariable("MSQ_TRAVEL_ZONES",null);
        }
    }

    [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
    static object TravelGroup()
    {
        using var session = new Session();
        return session.ChapterTravelProbe();
    }

    public static int FocusMain(string[] args)
    {
        var clock=Stopwatch.StartNew();
        try
        {
            CheckRoot();
            Require(args.Length==4,"invalid-request");
            var stage=args[0];
            int id=int.Parse(args[1],CultureInfo.InvariantCulture);
            int? target=args[2]=="-"?null:int.Parse(args[2],CultureInfo.InvariantCulture);
            long buildMs=long.Parse(args[3],CultureInfo.InvariantCulture);
            Require(stage!="source" && id is >=65536 and <=99999 && target is null or >=0 and <=255,"invalid-request");
            using var log=new StreamWriter(new FileStream(Path.Combine(Output,"focus.log"),
                FileMode.CreateNew,FileAccess.Write,FileShare.Read)){AutoFlush=true};
            Console.SetOut(log);
            var state=new Observation();
            int loads=0;
            long loadMs=0;
            string phase="profile";
            try
            {
                CheckModules(stage);
                Configure();
                phase="manifest";
                var row=ReadRows().SingleOrDefault(q=>q.Id==id);
                if(row==null) state.Stop("invalid","manifest",id==Reserved?"reserved-escort":"unknown-quest");
                else if(target.HasValue && !row.Steps.Any(s=>s.Seq==target))
                    state.Stop("invalid","manifest","unknown-sequence");
                else
                {
                    phase="host-load";
                    var at=clock.ElapsedMilliseconds;
                    ++loads;
                    using var session=new Session();
                    loadMs=clock.ElapsedMilliseconds-at;
                    phase="session";
                    session.Inspect(row,target,state);
                }
                phase="package";
                CheckModules(stage);
            }
            catch(Exception error)
            {
                Console.WriteLine(error);
                var cause=error.GetBaseException();
                string code=cause is RuleException rule ? rule.Code : cause is InvalidDataException &&
                    System.Text.RegularExpressions.Regex.IsMatch(cause.Message,@"\A[a-z0-9-]{1,80}\z")
                    ? cause.Message : cause.GetType().Name;
                state.Stop("error",phase,code);
            }
            finally {Console.SetOut(Progress);}
            var result=new
            {
                schema=1,mode="focus",stage,release,quest=id,requestedSeq=target,
                state.Status,atSeq=state.Seq,journalSeq=state.Journal,lastSuccess=state.LastSuccess,
                firstGap=state.Status=="open"?state.Seq:null,state.Source,state.Code,
                hostCode=state.Source=="host"?state.Code:null,state.Zone,state.Instance,state.Actor,state.Distance,
                accepted=state.Detail?.Accepted??false,paid=state.Detail?.Paid??false,
                operations=state.Detail?.Progress.Count??0,loads,loadMs,totalMs=clock.ElapsedMilliseconds+buildMs,
                result=Path.GetFileName(Output)
            };
            using(var output=new FileStream(Path.Combine(Output,"focus.json"),FileMode.CreateNew,FileAccess.Write,FileShare.Read))
                JsonSerializer.Serialize(output,new{result,modules,profile=Profile,catalogHash,profileHash,liveClient=false,
                    assistedPlacement=true,syntheticPriorCompletions=true,syntheticSceneReturns=true,role="THM",
                    replayTested=false,steps=state.Detail},Wire);
            Progress.WriteLine(JsonSerializer.Serialize(result,Wire));
            return state.Status=="error"?1:0;
        }
        catch(Exception err)
        {
            Console.Error.WriteLine("Focus setup failed "+err.GetBaseException().GetType().Name);
            return 1;
        }
    }
}
