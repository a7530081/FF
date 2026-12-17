using System.Numerics;
using System.Reflection;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

internal sealed partial class SaucerArcadePracticeActivity
{
    private sealed class Clock : TimeProvider
    {
        public long Milliseconds { get; set; } = 100;
        public override long TimestampFrequency => 1000;
        public override long GetTimestamp() => Milliseconds;
    }

    public static int Main(string[] args)
    {
        if (args.Length is <2 or >3 || (args.Length==3 && args[2] is not ("base" or "terrain"))) return 2;
        var flags = new[]{"OF_SAUCER","OF_SAUCER_GAMES",Switch};
        var old=flags.ToDictionary(k=>k,Environment.GetEnvironmentVariable);
        var checks = 0;
        void Expect(bool pass,string description)
        {
            Interlocked.Increment(ref checks);
            if (!pass) throw new InvalidOperationException(description);
        }
        try
        {
            var project=Path.GetFullPath(args[0]);
            var output=Path.GetFullPath(args[1]);
            var basePath=Path.Combine(project,"work","e27","suite","results");
            const string prefix="arcade-practice-";
            var tag=Path.GetFileName(output);
            if (!string.Equals(Path.GetDirectoryName(output),basePath,StringComparison.OrdinalIgnoreCase) ||
                !tag.StartsWith(prefix,StringComparison.Ordinal) || !Guid.TryParseExact(tag[prefix.Length..],"N",out _) ||
                !Directory.Exists(output) || File.GetAttributes(output).HasFlag(FileAttributes.ReparsePoint) ||
                Path.Exists(Path.Combine(output,"work")) || Path.Exists(Path.Combine(output,"summary.json")))
                throw new InvalidDataException("Expected a new isolated practice build.");
            var clock=new Clock();
            const string owner="synthetic-owner", role="synthetic-role";
            string hostOwner=owner,hostRole=role;
            var actor=new Career { CharacterId=role, OwnerId=owner, Gil=1234,
                ClientQuests=new(), ClientSaucer=new(){Balance=51,Revision=127} };
            actor.ClientQuests.Completed.Add(65970);
            actor.RewardedQuestIds.Add(65970);
            string original=JsonSerializer.Serialize(actor);
            var unlocks=new HashSet<int>{65970};
            var here=new RoomWarpState(144, Vector3.Zero, false,false,false,false,false,unlocks);
            var logs=new List<string>();
            // Deliberately no Runs port, character storage or real-time clock in this replay.
            var context=new ActivityContext(project,null!,label=>new(label,hostOwner,hostRole),
                ()=>actor,()=>here,()=>DateTimeOffset.UnixEpoch,logs.Add);
            for(int mask=0;mask<8;mask++)
            {
                for(int i=0;i<3;i++)
                    Environment.SetEnvironmentVariable(flags[i],(mask&(1<<i))!=0 ? "1" : null);
                Expect((Attach(context)!=null)==(mask==7),"three-flag opt-in "+mask);
            }
            Expect(Attach(context with {Project=output})==null,"missing evidence");
            string Evidence(string folder) => Path.Combine(output,PracticeDirectory,folder,"verified.json");
            var file=Evidence("round25-event");
            Directory.CreateDirectory(Path.GetDirectoryName(file)!);
            File.WriteAllText(file,"{}");
            Expect(Attach(context with {Project=output})==null,"changed event evidence");
            var main=File.ReadAllText(Path.Combine(project,PracticeDirectory,"round25-event","verified.json"));
            File.WriteAllText(file,main.ReplaceLineEndings("\r\n"));
            file=Evidence("round25-challenge");
            Directory.CreateDirectory(Path.GetDirectoryName(file)!);
            File.WriteAllText(file,"{}");
            Expect(Attach(context with {Project=output})==null,"changed challenge evidence");
            var extra=File.ReadAllText(Path.Combine(project,PracticeDirectory,"round25-challenge","verified.json"));
            File.WriteAllText(file,extra.ReplaceLineEndings("\n"));
            Expect(Attach(context with {Project=output})!=null,"CRLF and LF normalize");
            Expect(logs.Count==3,"three source errors");
            int nextTarget=500;
            var service=new SaucerArcadePracticeActivity(context,clock,()=>nextTarget);
            var router=new ActivityRouter();
            router.Register(service);
            Expect(router.Routes.SequenceEqual(["saucer-practice-op"]),"registration");
            Expect(!router.TryHandle("saucer-games-op",new(),_=>throw new InvalidOperationException()),"other games unaffected");
            Expect(service.stations.Length==12 && service.stations.Select(x=>x.Placement).Distinct().Count()==12 &&
                service.stations.Count(x=>x.Zone==144)==8 && service.stations.Count(x=>x.Zone==388)==4,"12 distinct placements");

            Reply Call(string operation,string? ticket=null,int? tier=null,Action<JsonObject>? inject=null)
            {
                var request=new JsonObject {["type"]=service.MessageType,["ctx"]=17,["op"]=operation};
                if (ticket!=null) request["ticket"]=ticket;
                if (tier!=null) request["difficulty"]=tier;
                inject?.Invoke(request);
                Reply? reply=null;
                Expect(router.TryHandle(service.MessageType,request,r=>reply=(Reply)r),"routed");
                Expect(reply is {type:"saucer-practice-result",practice:true},"typed practice response");
                return reply!;
            }
            JsonObject Data(Reply reply)
            {
                Expect(reply is {accepted:true,ctx:17,reason:null,data:not null},"expected success "+reply.op+" ("+reply.reason+")");
                var data=JsonSerializer.SerializeToNode(reply.data)!.AsObject();
                Expect(!data.Any(p=>p.Key is "trade" or "fee" or "amount" or "balance" or "reward" or
                    "settle" or "revision" or "actor" or "owner" or "paid" or "mgp"),"no payout or role information");
                return data;
            }
            void Reject(Reply reply,string reason) =>
                Expect(!reply.accepted && reply.reason==reason,"expected "+reason+" got "+reply.reason+" ("+reply.op+")");
            string Ticket(JsonObject data)
            {
                var ticket=data["ticket"]!.GetValue<string>();
                Expect(Guid.TryParseExact(ticket,"N",out _),"server ticket shape");
                return ticket;
            }
            JsonObject Status() => Data(Call("status"));
            int NumberAt(JsonObject data,string field) => data[field]!.GetValue<int>();
            string Field(JsonObject data,string field) => data[field]!.GetValue<string>();
            Station Find(int machine) => service.stations.First(x=>x.Machine==machine);
            void Move(Station s) => here=here with {Territory=s.Zone,Feet=s.Point};
            string Begin(Station s,int? difficulty=null)
            {
                Move(s);
                var status=Status();
                Expect(Field(status,"phase")=="offer" && NumberAt(status,"placement")==s.Placement &&
                    NumberAt(status,"machine")==s.Machine && NumberAt(status,"objectId")==s.ObjectId,"position-selected offer");
                var offer=Ticket(status);
                var response=Data(Call("start",offer,difficulty));
                var ticket=Ticket(response);
                Expect(ticket!=offer && NumberAt(response,"leftMs")==s.Duration,"round starts only on acceptance");
                Reject(Call("start",offer,difficulty),"stale-ticket");
                return ticket;
            }
            JsonObject HitAfter(string ticket,int ms)
            {
                clock.Milliseconds+=ms;
                var shot=Data(Call("hit",ticket));
                Reject(Call("hit",ticket),"stale-ticket");
                return shot;
            }
            void Leave(string t)
            {
                Expect(Field(Data(Call("leave",t)),"phase")=="left","leave");
                Reject(Call("leave",t),"stale-ticket");
            }

            // Differential checks call only the existing static pure classifiers, never the wallet.
            const BindingFlags hidden=BindingFlags.Static|BindingFlags.NonPublic;
            var selection=typeof(RunService).GetMethod("SaucerMachine",hidden)!;
            var grading=typeof(RunService).GetMethod("ArcadeAward",hidden)!;
            int Score(int machine,SaucerArcadeResult grade,int points=0) =>
                (int)grading.Invoke(null,[machine,grade,points])!;
            foreach (var s in service.stations)
            {
                if (s.Zone==144)
                {
                    Expect((bool)selection.Invoke(null,[s.Machine,s.ObjectId,s.Placement])!,"same approved placement");
                    Expect(!(bool)selection.Invoke(null,[s.Machine,s.ObjectId,s.Placement+100])!,"unapproved placement");
                }
                Move(s);
                here=here with {Feet=s.Point+new Vector3(0f,4.001f,0f)};
                Reject(Call("status"),"unique-station-required");
                Move(s);
                var offered=Ticket(Status());
                Reject(Call("hit",offered),"not-started");
                if (s.Challenge)
                {
                    Reject(Call("start",offered),"bad-difficulty");
                    Reject(Call("start",offered,-1),"bad-difficulty");
                    Reject(Call("start",offered,3),"bad-difficulty");
                }
                else Reject(Call("start",offered,1),"bad-difficulty");
                Leave(offered);
                var t=Begin(s,s.Challenge ? 0 : null);
                Reject(Call("start",t),"round-running");
                Reject(Call("hit",t),"too-soon");
                Expect(Ticket(Status())==t,"inspecting does not rotate");
                Leave(t);
            }
            var basket=Find(Basket);
            var crane=Find(Crane);
            var high=Find(High);
            var centre=Find(Centre);
            var mining=Find(Mining);
            var logging=Find(Logging);
            foreach(var s in service.stations.Where(s=>s.Machine==Basket))
            {
                foreach (int made in new[]{0,1,2,3,4,5,6})
                {
                    var ticket=Begin(s);
                    for (int i=0;i<made;i++)
                    {
                        var row=HitAfter(ticket,500);
                        Expect(NumberAt(row,"points")==i+1 && Field(row,"grade")=="Basket","one point per shot");
                        ticket=Ticket(row);
                    }
                    var miss=HitAfter(ticket,850);
                    Expect(NumberAt(miss,"points")==made && Field(miss,"grade")=="Miss","miss never counts");
                    var last=Ticket(miss);
                    clock.Milliseconds+=30_000-made*500-850;
                    var final=Status();
                    int band=NumberAt(final,"band");
                    Expect(Field(final,"phase")=="ended" && NumberAt(final,"points")==made &&
                        !final.ContainsKey("ticket"),"deadline final without a live ticket");
                    Expect(made==0 ? band==0 : new[]{0,20,30,50}[band]==Score(Basket,SaucerArcadeResult.Basket,made),
                        "existing score band "+made);
                    Reject(Call("hit",last),"stale-ticket");
                }
            }
            nextTarget=200;
            var a=Begin(basket);
            nextTarget=800;
            var b=HitAfter(a,200);
            Expect(NumberAt(b,"points")==1 && NumberAt(b,"target")==800,"next target server-selected");
            var c=HitAfter(Ticket(b),200);
            Expect(NumberAt(c,"points")==1 && Field(c,"grade")=="Miss","previous target cannot be reused");
            Leave(Ticket(c));
            nextTarget=500;

            foreach (var s in service.stations.Where(s=>s.Machine is High or Centre))
            {
                foreach (var (ms,expected) in s.Machine==High
                    ? new[]{(719,"Miss"),(720,"Good"),(810,"Fine"),(868,"Fine"),(869,"Excellent"),(900,"Excellent"),(1080,"Good")}
                    : new[]{(254,"Miss"),(255,"Good"),(340,"Fine"),(395,"Fine"),(396,"Excellent"),(425,"Excellent"),(1275,"Excellent")})
                {
                    var d=HitAfter(Begin(s),ms);
                    var result=Field(d,"grade");
                    Expect(result==expected && Field(d,"phase")=="ended","meter "+s.Placement+" "+ms);
                    if (expected!="Miss")
                        Expect(Score(s.Machine,Enum.Parse<SaucerArcadeResult>(result))==
                            (expected=="Excellent"?25:expected=="Fine"?15:10),"existing meter classifier");
                }
            }
            foreach (var s in service.stations.Where(s=>s.Machine==Crane))
            {
                foreach (var (x,y,want) in new[]{(600,1400,"LargeBall"),(1520,700,"SmallBall"),
                    (1660,700,"SmallBall"),(1662,700,"Miss"),(600,1690,"LargeBall"),(600,1692,"Miss"),(4000,900,"Miss")})
                {
                    var horizontal=HitAfter(Begin(s),x);
                    Expect(Field(horizontal,"phase")=="y" && NumberAt(horizontal,"previous")==Math.Min(x/2,1000),"axis one");
                    var done=HitAfter(Ticket(horizontal),y);
                    string grade=Field(done,"grade");
                    Expect(grade==want && Field(done,"phase")=="ended","two axis capture");
                    if (grade!="Miss") Expect(Score(Crane,Enum.Parse<SaucerArcadeResult>(grade))==
                        (grade=="LargeBall"?10:25),"existing ball classifier");
                }
            }

            foreach (var s in service.stations.Where(s=>s.Challenge))
            {
                for (int tier=0;tier<3;tier++)
                {
                    var ticket=Begin(s,tier);
                    var round=Status();
                    int count=s.Machine==Mining ? 4+tier : 10;
                    int speed=s.Machine==Mining ? 1100 : new[]{580,900,1350}[tier];
                    Expect(NumberAt(round,"attemptsLeft")==count && NumberAt(round,"sweepMs")==speed &&
                        round["target"]==null && NumberAt(round,"gauge")==100,"difficulty governs count or speed; target hidden");
                    for (int i=0;i<count;i++)
                    {
                        var row=HitAfter(ticket,speed);
                        Expect(Field(row,"grade")=="Miss" && NumberAt(row,"gauge")==100,"empty swing");
                        if (i+1==count)
                            Expect(!row["cleared"]!.GetValue<bool>() && Field(row,"phase")=="ended","attempt limit ends practice");
                        else
                        {
                            Expect(NumberAt(row,"attemptsLeft")==count-i-1 && row["target"]==null,"remaining attempts");
                            ticket=Ticket(row);
                        }
                    }
                    var done=HitAfter(Begin(s,tier),speed/2);
                    Expect(done["cleared"]!.GetValue<bool>() && NumberAt(done,"gauge")==0 &&
                        Field(done,"phase")=="ended" && Field(done,"grade")=="Excellent","only an empty gauge clears");
                    Reject(Call("claim"),"bad-message");
                }
            }
            var swing=HitAfter(Begin(mining,0),440);
            Expect(NumberAt(swing,"gauge")==60 && Field(swing,"grade")=="Fine","first estimate");
            swing=HitAfter(Ticket(swing),2200);
            Expect(NumberAt(swing,"gauge")==20,"second estimate");
            swing=HitAfter(Ticket(swing),2200);
            Expect(NumberAt(swing,"gauge")==0 && swing["cleared"]!.GetValue<bool>(),"gauge floor");
            var partial=HitAfter(Begin(logging,1),300);
            Expect(NumberAt(partial,"gauge")==85 && Field(partial,"grade")=="Good","weak estimate");
            clock.Milliseconds+=59_700;
            var end=Status();
            Expect(!end["cleared"]!.GetValue<bool>() && NumberAt(end,"gauge")==85 && Field(end,"end")=="timeout","timer independent of gauge");
            var late=Begin(centre);
            clock.Milliseconds+=15_000;
            var timed=Call("hit",late);
            Reject(timed,"expired-round");
            Expect(Field(JsonSerializer.SerializeToNode(timed.data)!.AsObject(),"grade")=="Miss","late hit never scored");
            Reject(Call("hit",late),"stale-ticket");
            var slow=HitAfter(Begin(crane),600);
            clock.Milliseconds+=14_400;
            Reject(Call("hit",Ticket(slow)),"expired-round");
            var first=Ticket(Status());
            clock.Milliseconds+=10_000;
            Reject(Call("start",first),"expired-offer");
            Reject(Call("start",first),"stale-ticket");

            var secure=Begin(high);
            foreach (var field in new[]{"score","points","hits","result","time","elapsed","hit","tier","fee","award","prize",
                "owner","actor","territory","placement","machine","x","y","position","grade","outcome","gauge","difficulty",
                "target","charge","mode","seed","timestamp","multiplier","payout","receipt","revision","balance","MGP"})
                Reject(Call("hit",secure,inject:m=>m[field]=100),"bad-message");
            foreach (var op in new[]{"finish","cancel","award","pay","claim","leave\n","start ","status ","replay","confirm","exchange","hit  "})
                Reject(Call(op,secure),"bad-message");
            foreach (var bad in new object?[]{true,false,-1,17.5,"17",null,new int[]{17}})
                Reject(Call("hit",secure,inject:m=>m["ctx"]=JsonSerializer.SerializeToNode(bad)),"bad-message");
            Reject(Call("hit",secure,inject:m=>m["type"]="saucer-op"),"bad-message");
            Reject(Call("hit",secure,inject:m=>m["ticket"]=null),"bad-message");
            Reject(Call("hit",new string('0',32)),"stale-ticket");
            Reject(Call("hit"),"bad-message");
            Reject(Call("status",secure),"bad-message");
            Reject(Call("start",secure,1,m=>m["fee"]=0),"bad-message");
            Expect(Ticket(Status())==secure && NumberAt(Status(),"attempts")==0,"invalid requests do not rotate or score");
            clock.Milliseconds+=179;
            Reject(Call("hit",secure),"too-soon");
            Expect(Field(HitAfter(secure,1),"grade")=="Miss","cadence boundary");

            foreach(var change in new Func<RoomWarpState,RoomWarpState>[]
            {
                x=>x with{ZonePending=true}, x=>x with{DeathReturning=true}, x=>x with{InCombat=true},
                x=>x with{InDuty=true}, x=>x with{Mounted=true}, x=>x with{Territory=388},
                x=>x with{Feet=x.Feet+new Vector3(0,4.01f,0)}, x=>x with{Feet=new(float.NaN,0,0)},
                x=>x with{Feet=new(0,float.PositiveInfinity,0)}, x=>x with{Territory=135}
            })
            {
                string token=Begin(high);
                var before=here;
                here=change(here);
                Expect(!Call("hit",token).accepted,"changed server context");
                here=before;
                Reject(Call("hit",token),"stale-ticket");
            }

            void Interrupt(Action change,Action undo,string reason)
            {
                var token=Begin(high);
                change();
                Reject(Call("hit",token),reason);
                undo();
                Reject(Call("hit",token),"stale-ticket");
            }
            Interrupt(()=>hostRole="other",()=>hostRole=role,"character-changed");
            Interrupt(()=>hostOwner="other",()=>hostOwner=owner,"character-changed");
            Interrupt(()=>actor.CharacterId=hostRole="other",()=>actor.CharacterId=hostRole=role,"character-changed");
            Interrupt(()=>actor.OwnerId=hostOwner="other",()=>actor.OwnerId=hostOwner=owner,"character-changed");
            Interrupt(()=>actor.ActiveRunId="run",()=>actor.ActiveRunId=null,"saucer-busy");
            Interrupt(()=>actor.ClientSaucer.TicketId="paid",()=>actor.ClientSaucer.TicketId=null,"saucer-busy");
            Interrupt(()=>actor.ClientSaucer.Arcade=new("paid",Basket,2004804,5038690,1),()=>actor.ClientSaucer.Arcade=null,"saucer-busy");
            Interrupt(()=>actor.ClientQuests.Completed.Remove(65970),()=>actor.ClientQuests.Completed.Add(65970),"saucer-locked");
            Interrupt(()=>actor.RewardedQuestIds.Remove(65970),()=>actor.RewardedQuestIds.Add(65970),"saucer-locked");
            Interrupt(()=>unlocks.Remove(65970),()=>unlocks.Add(65970),"saucer-locked");
            Interrupt(()=>clock.Milliseconds--,()=>clock.Milliseconds++,"clock-reversed");
            foreach(var flag in flags)
                Interrupt(()=>Environment.SetEnvironmentVariable(flag,"0"),()=>Environment.SetEnvironmentVariable(flag,"1"),"saucer-practice-disabled");
            var movement=Begin(high);
            router.Moved(high.Zone,high.Point);
            Expect(Ticket(Status())==movement,"standing still preserves round");
            router.Moved(high.Zone,high.Point+Vector3.UnitY*4.01f);
            router.Moved(high.Zone,high.Point);
            Reject(Call("hit",movement),"stale-ticket");
            var offerMove=Ticket(Status());
            router.Moved(388,high.Point);
            Reject(Call("start",offerMove),"stale-ticket");
            var disconnect=Begin(high);
            router.ResetSession();
            Reject(Call("hit",disconnect),"stale-ticket");
            // A repeated input must have a single winner even if neither caller waited for the other.
            for (int trial=0;trial<8;trial++)
            {
                var ticket=Begin(basket);
                clock.Milliseconds+=500;
                var replies=new Reply[8];
                Parallel.For(0,8,new ParallelOptions{MaxDegreeOfParallelism=2},i=>replies[i]=Call("hit",ticket));
                Expect(replies.Count(r=>r.accepted)==1 && replies.Count(r=>r.reason=="stale-ticket")==7,"duplicate hit contention");
                var fresh=Status();
                Expect(NumberAt(fresh,"points")==1 && NumberAt(fresh,"attempts")==1,"exactly one score");
                Leave(Ticket(fresh));
            }
            // A real Attach uses the runtime monotonic clock. No wall-clock sleeps are required.
            Move(high);
            var primary=Attach(context)!;
            Reply Query(SaucerArcadePracticeActivity host,string op,string? key=null)
            {
                var request=new JsonObject {["type"]=host.MessageType,["ctx"]=17,["op"]=op};
                if (key!=null) request["ticket"]=key;
                return (Reply)host.Handle(request);
            }
            var currentOffer=Ticket(Data(Query(primary,"status")));
            var inFlight=Ticket(Data(Query(primary,"start",currentOffer)));
            var relaunched=Attach(context)!;
            Reject(Query(relaunched,"hit",inFlight),"stale-ticket");
            primary.ResetSession();
            Reject(Query(primary,"hit",inFlight),"stale-ticket");
            var realTicket=Ticket(Data(Query(relaunched,"status")));
            Expect(realTicket!=currentOffer && realTicket!=inFlight,"new host does not adopt an old ticket");
            Data(Query(relaunched,"leave",realTicket));
            // A newly built offer cannot inherit the old one's deadline, score or ticket.
            var oldGame=Begin(basket);
            clock.Milliseconds+=29_999;
            var beforeDeadline=Data(Call("hit",oldGame));
            Expect(NumberAt(beforeDeadline,"leftMs")==1 && NumberAt(beforeDeadline,"attempts")==1,"last millisecond valid");
            clock.Milliseconds++;
            var stale=Ticket(beforeDeadline);
            Reject(Call("hit",stale),"expired-round");
            var reset=Status();
            Expect(NumberAt(reset,"leftMs")==OfferMs && reset["points"]==null && Ticket(reset)!=stale,"fresh offer");
            var offerTicket=Ticket(reset);
            var arrivals=new Reply[8];
            Parallel.For(0,8,new ParallelOptions{MaxDegreeOfParallelism=2},i=>arrivals[i]=Call("start",offerTicket));
            Expect(arrivals.Count(x=>x.accepted)==1 && arrivals.Count(x=>x.reason=="stale-ticket")==7,"concurrent start only once");
            var successful=Ticket(Data(arrivals.Single(x=>x.accepted)));
            Move(service.stations.Last(x=>x.Machine==Basket));
            Reject(Call("hit",successful),"left-station");
            Move(basket);
            Reject(Call("hit",successful),"stale-ticket");
            here=here with {Feet=basket.Point+new Vector3(4,0,0)};
            Leave(Ticket(Status()));
            // All planted hit windows on the exercise scale use a deterministic inclusive boundary.
            foreach (var (ms,expected) in new[]{(434,0),(435,1),(565,1),(566,0),(1435,1),(1565,1),(1566,0)})
            {
                var shot=HitAfter(Begin(basket),ms);
                Expect(NumberAt(shot,"points")==expected,"inclusive shot window "+ms);
                Leave(Ticket(shot));
            }
            var resetPractice=Begin(mining,0);
            router.ResetSession();
            Reject(Call("hit",resetPractice),"stale-ticket");
            var sameStation=Begin(mining,2);
            Reject(Call("hit",resetPractice),"stale-ticket");
            Expect(Ticket(Status())==sameStation && NumberAt(Status(),"attemptsLeft")==6,"old difficulty cannot affect a new round");
            Leave(sameStation);
            foreach (var badTier in new object?[]{null,"0",1.25,new int[]{0},true,4294967296L})
            {
                var prepared=Ticket(Status());
                Reject(Call("start",prepared,inject:m=>m["difficulty"]=JsonSerializer.SerializeToNode(badTier)),"bad-difficulty");
                Leave(prepared);
            }
            Expect(original==JsonSerializer.Serialize(actor),"no currency, inventory, quests or character changes");
            Expect(logs.Count==3,"no unexpected errors");
            int hostChecks=0, tableChecks=0;
#if ARCADE_BRIDGE_CHECK
            var previousChecks=checks;
            SaucerGamesActivity.SelfTest(project,output,Expect);
            tableChecks=checks-previousChecks;
            previousChecks=checks;
            CheckBridge(project, output, service.stations, Expect, args.Length==3 && args[2]=="terrain");
            hostChecks=checks-previousChecks;
#endif
            var totals = new {checks,hostChecks,tableChecks,stations=service.stations.Length,machines=service.stations.Select(s=>s.Machine).Distinct().Count(),
                duplicateHits=64,scoredOnce=8, paid=false, syntheticStorage=hostChecks!=0,
                realMaps = hostChecks>0 && args.Length==3 && args[2]=="terrain" ? new[]{144,388} : Array.Empty<int>(),
                travel = hostChecks>0 && args.Length==3 && args[2]=="terrain"
                    ? new {routes=8,free=6,paid=2,syntheticGilSpent=240,counterReads=2} : null,
                network=false, live=false };
            var json=JsonSerializer.Serialize(totals);
            File.WriteAllText(Path.Combine(output,"summary.json"),json+"\n");
            Console.WriteLine(json);
            return 0;
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine("FAIL after "+checks+" checks: "+ex.GetType().Name+" "+ex.Message);
            return 1;
        }
        finally { foreach(var entry in old) Environment.SetEnvironmentVariable(entry.Key,entry.Value); }
    }
}
