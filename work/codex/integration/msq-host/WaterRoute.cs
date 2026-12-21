using System.Numerics;
using System.Reflection;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.Runs;
using Reimagined.Server;

internal static partial class Probe
{
    sealed partial class Session
    {
        void CheckLessonSync(bool expected)
        {
            var state=Act(new JsonObject {["type"]="travel-sync",["requestId"]=41})
                .Single(f=>(string?)f["type"]=="travel-state" && (int?)f["requestId"]==41);
            Require((bool?)state["diveUnlocked"]==expected && Read().ClientTravel?.Mounts.Contains(118)!=true,
                "dive skill or mount ownership at login");
        }

        void CheckRayReply(JsonObject reply,bool diving)
        {
            var mount=lastFrames.Single(r=>(string?)r["type"]=="travel-result" && (string?)r["op"]=="mount");
            var travel=Read().ClientTravel;
            int landing=Array.FindIndex(lastFrames,r=>(string?)r["type"]=="zone" &&
                (string?)r["waterMode"]=="zone" && (string?)r["waterState"]=="dive");
            Require((bool?)mount["accepted"]==true && (int?)mount["territory"]==613 &&
                (long?)mount["ctx"]==(long?)reply["ctx"] && (string?)mount["characterId"]==Id &&
                (string?)mount["waterMode"]=="loan" && (string?)mount["waterState"]==(diving ? "dive":"foot") &&
                (bool?)mount["diving"]==diving && travel is {Mounted:118} && travel.Diving==diving &&
                travel.Swimming==diving && !travel.Mounts.Contains(118) && fields.IsRubyDiving(Id)==diving &&
                (diving ? landing>Array.IndexOf(lastFrames,reply) && Array.IndexOf(lastFrames,mount)>landing
                        : landing<0 && Array.IndexOf(lastFrames,mount)>Array.IndexOf(lastFrames,reply)),
                "wrong quest loan order, rider or mode");
            CheckLoanFrame(lastFrames,118);
        }

        // Exercise the new transitions, rather than staging Lyse at the end of a
        // journey or waiting on the wall clock. The normal pos handler, world
        // ticks, gate shapes, quest transaction and dismount all run unchanged.
        void VerifyRubyLoan(Row q,Stage report,Evidence ev)
        {
            var actor=Id;
            var target=report.Sites.Single();
            var renew=new Stage(255,"remount",[new Site("npc",1021614,6873400,613,
                [321.492f,-120.42f,-299.764f],[9],[],false)],"");
            var npc=renew.Sites.Single();
            var mover=fields.Territories[613].Map.Collision.Mover;
            void Check(bool wet,int mount,int leg)
            {
                var c=Read();
                Require(Id==actor && Zone==613 && !host.InDuty && !host.Auto && fields.IsRubyDiving(actor)==wet &&
                    c.ClientTravel is {Flying:false} t && t.Swimming==wet && t.Diving==wet &&
                    t.Mounted==mount && !t.Mounts.Contains(118) && c.ClientQuests is {} journal &&
                    !journal.Completed.Contains(q.Id) && journal.Active[q.Id] is {Seq:255,BatchVersion:1} p &&
                    p.BatchRideLeg==leg && !c.RewardedQuestIds.Contains(q.Id),"wrong water state or receipt");
            }
            void Off()
            {
                long id=++serial;
                var frames=Act(new JsonObject {["type"]="travel-op",["op"]="dismount",["ctx"]=id,["onGround"]=true});
                Require(frames.Any(f=>(string?)f["type"]=="travel-result" && (long?)f["ctx"]==id &&
                    (bool?)f["accepted"]==true && (int?)f["mounted"]==0),"ray dismount refused");
            }
            void Tick(int count)
            {
                for(int i=0;i<count;i++){host.Tick();host.Drain();}
            }
            JsonObject? Move(Vector3 p)
            {
                var frames=Act(new JsonObject {["type"]="pos",["x"]=(double)p.X,["y"]=(double)p.Y,
                    ["z"]=(double)p.Z,["rot"]=0d});
                return frames.SingleOrDefault(f=>(string?)f["type"]=="warp");
            }
            void Gate(JsonObject? f,int pop,int mount,bool wet)
            {
                Vector3 expected=pop switch
                {
                    6903735=>new(337.0081f,-120.3756f,-296.0493f),
                    6903734=>new(308.9224f,-103.0847f,-331.1247f),
                    6904136=>new(5.989514f,-198.1291f,-144.6089f),
                    6904135=>new(46.56159f,-178.3859f,-172.2894f),
                    _=>throw new InvalidDataException("unknown local water exit")
                };
                Require(f!=null && (string?)f["waterMode"]=="gate" && (string?)f["waterState"]==(wet?"dive":"foot") &&
                    (string?)f["characterId"]==actor && (int?)f["territory"]==613 && (int?)f["mounted"]==mount &&
                    Vector3.Distance(Feet,expected)<.025f &&
                    Vector3.Distance(Feet,new((float)(double)f["x"]!,(float)(double)f["y"]!,(float)(double)f["z"]!))<.003f,
                    $"gate missing or incorrect {pop}");
                ev.Travel.Add(new(255,wet?"dive":"shore",613,613,pop,"warp",Math.Round(Feet.Y-expected.Y,4)));
                Check(wet,mount,pop==6904136?2:1);
            }
            int reports=0;
            void Swim(Vector3 end,int mount,int gate=0)
            {
                var from=Feet;
                var stride=mount==118 ? 2.85f : .45f;
                var steps=(int)Math.Ceiling(Vector3.Distance(from,end)/stride);
                var speed=mount==118 ? TravelCatalog.MountedSpeed : TravelCatalog.DiveSpeed;
                var ticks=(int)Math.Ceiling(stride*CombatWorld.TicksPerSecond/speed)+1;
                for(int i=1;i<=steps;i++)
                {
                    Tick(ticks);
                    var next=Vector3.Lerp(from,end,(float)i/steps);
                    var frame=Move(next);
                    reports++;
                    if(frame!=null){Require(gate!=0,"early passage"); Gate(frame,gate,mount,false);return;}
                    Require(Vector3.Distance(Feet,next)<.005f,$"water report rejected {reports} to {gate}/{i}");
                }
                Require(gate==0,$"missed wet exit {gate}");
                Check(true,mount,1);
            }
            void Walk(Vector3 end,int mount,int gate=0)
            {
                for(int i=0;i<140;i++)
                {
                    var before=Feet;
                    var delta=end-before;
                    delta.Y=0;
                    if(gate==0 && delta.Length()<2.3f) return;
                    Require(delta.Length()>.01f,"walk missed exit");
                    var next=mover.Move(before,Vector3.Normalize(delta)*Math.Min(.3f,delta.Length())).Position;
                    var f=Move(next);
                    if(f!=null){Require(gate!=0,"early shore exit");Gate(f,gate,mount,true);return;}
                    Require(Vector3.Distance(Feet,next)<.005f && Vector3.Distance(Feet,before)>.05f,
                        $"dry approach failed {gate}/{i}");
                    lastWalk+=Math.Round(Vector3.Distance(before,Feet),3);
                }
                throw new InvalidDataException("dry approach exhausted");
            }

            lastWalk=0;
            Check(true,118,1);
            var origin=Feet;
            Tick(CombatWorld.TicksPerSecond/2);
            Require(Move(target.Point)==null && Feet==origin,"jumped straight to receiver");
            Deny(q,report,ev,"outside-range");
            Off();
            Check(true,0,1);
            Swim(new(322.1335f,-117.6378f,-314.0269f),0,6903735);
            Walk(npc.Point,0);
            Deny(q,q.Steps[1],ev,"repeat-stage");
            Deny(q,renew,ev,"cancelled",m=>m["result"]=0);
            Deny(q,renew,ev,"forged-ride",m=>m["mount"]=118);
            var before=Read();
            var reply=Send(Request(q,renew));
            var fresh=Read();
            Require((bool?)reply["accepted"]==true && (int?)reply["entry"]?["seq"]==255 && reply["reward"]==null &&
                (bool?)reply["completeFlag"]!=true && fresh.Gil==before.Gil && Lifetime(fresh)==Lifetime(before) &&
                System.Text.Json.JsonSerializer.Serialize(fresh.ClientQuests)==System.Text.Json.JsonSerializer.Serialize(before.ClientQuests),
                "replacement ray changed the journal");
            CheckRayReply(reply,false);
            Deny(q,renew,ev,"already-mounted");
            Walk(new(324.0054f,-120.30563f,-310.02284f),118,6903734);
            Swim(new(306.763f,-78f,-332.427f),118);
            Swim(new(19.73443f,-120.6992f,-180.5364f),118);
            Swim(new(-5.137339f,-146.760830f,-155.571912f),118,6904136);
            Walk(target.Point,118);
            Deny(q,report,ev,"report-mounted");
            Off();
            Check(false,0,2);
            Console.WriteLine($"MSQ LESSON quest={q.Id} waterReports={reports} contact=6873400 dryWalk={lastWalk:F2} leg=2");
        }

        bool UseWaterRoute(Site site) =>
            (site is {Territory:613,Instance:6980248 or 6830082 or 6830086} &&
                rubyRow is {Id:68022} survey && !ReferenceEquals(site,survey.Steps[1].Sites[0]) ||
             site is {Territory:957,Instance:8952283 or 8952284 or 8952288} && Id=="probe-69951" ||
             site is {Territory:813,Instance:8260365 or 8260366 or 8260367 or 7937220} && Id=="probe-69304" ||
             site is {Territory:813,Instance:7950477 or 7950474 or 7937220} && Id=="probe-69183") &&
            Environment.GetEnvironmentVariable("OF_DIVE")=="1";

        // Only the ground legs are assisted. Never stage a submerged objective
        // or replace a rejected swimming step with a new position fixture.
        string? WaterApproach(Site site,bool far)
        {
            if(!UseWaterRoute(site) || far && site.Kind!="probe") return "water-unexpected-approach";
            int zone=site.Territory, quest=zone switch {613=>68022,957=>69951,813 when Id=="probe-69183"=>69183,_=>69304};
            string prefix=$"water{zone}-";
            var actor=Id;
            var character=Read();
            if(character.ClientQuests is not {} log || !log.Active.TryGetValue(quest,out var entry))
                return prefix+"quest-inactive";
            var seq=entry.Seq;
            // Arrival validation rechecks the departure NPC after the swim has ended.
            if(site.Instance==7937220 && ((quest==69304 && seq==2) || (quest==69183 && seq==4)))
                return PlaceDry(site,far);
            if(!log.Completed.Contains(68020)) return prefix+"missing-skill";
            bool Present()=>Id==actor && Zone==zone && fields.Present(actor) && !host.Auto &&
                !host.InDuty && !fields.InQuestBattle(actor);
            if(!Present()) return prefix+"field-unavailable";
            var mover=fields.Territories[zone].Map.Collision.Mover;

            // Preserve compilation of unrelated dry probes against older packages.
            var probe=typeof(FieldWorlds).GetMethod("IsRubyDiving",BindingFlags.Public|BindingFlags.Instance,
                null,[typeof(string)],null);
            if(probe?.ReturnType!=typeof(bool)) return prefix+"pilot-unavailable";
            var diving=probe.CreateDelegate<Func<string,bool>>(fields);
            bool Mode(bool below,bool swimming=true)=>Present() && diving(actor)==below &&
                Read().ClientTravel is {Flying:false,Mounted:0} travel &&
                travel.Diving==below && travel.Swimming==swimming;
            bool At(Vector3 p,float tolerance=.005f)=>Vector3.Distance(Feet,p)<tolerance;
            var ledger=Ledger(character);
            var underwaterLedger=Ledger(character,true,true);
            var ashoreLedger=Ledger(character,false,false);
            void Tick(int count)
            {
                for(int i=0;i<count;i++){host.Tick();host.Drain();}
            }
            void Report(Vector3 p,double facing=0d)=>Act(new JsonObject {["type"]="pos",["x"]=(double)p.X,
                ["y"]=(double)p.Y,["z"]=(double)p.Z,["rot"]=facing});
            string? Water(string mode,bool expectBlocked=false)
            {
                var before=Feet;
                long ctx=++serial;
                var replies=Act(new JsonObject {["type"]="travel-op",["ctx"]=ctx,["op"]="water",["mode"]=mode})
                    .Where(r=>(string?)r["type"]=="travel-result" && (long?)r["ctx"]==ctx).ToArray();
                if(replies.Length!=1 || (string?)replies[0]["op"]!="water" || (bool?)replies[0]["accepted"]==null)
                    return prefix+"invalid-reply/"+mode;
                bool accepted=(bool?)replies[0]["accepted"]==true;
                if(expectBlocked)
                {
                    if(accepted || Reason(replies[0])!="water-no-column") return prefix+"unexpected-surface-reply";
                    if(Feet!=before || !Mode(true) || Ledger(Read())!=ledger) return prefix+"surface-refusal-side-effect";
                    Console.WriteLine($"MSQ WATER quest={quest} seq={seq} instance={site.Instance} surface-refused=water-no-column");
                    return null;
                }
                if(!accepted) return prefix+mode+"/"+Reason(replies[0]);
                if((bool?)replies[0]["diving"]!=(mode=="dive")) return prefix+"wrong-mode/"+mode;
                // FieldWorlds.View rounds feet to three decimals and heading to four.
                // Compare before the next tick so a stale town position cannot pass.
                bool Matches(string key,double expected,int digits=3) =>
                    (double?)replies[0][key] is double value && double.IsFinite(value) &&
                    Math.Round(value,digits)==expected;
                if((int?)replies[0]["territory"]!=zone ||
                    fields.View(Read(),Field<long>(host,"tick"))?.Self is not {} actual ||
                    !Matches("x",actual.X) || !Matches("y",actual.Y) || !Matches("z",actual.Z) ||
                    !Matches("rot",actual.Facing,4)) return prefix+"reply-position/"+mode;
                Tick(1);
                if(!Mode(mode=="dive",mode!="shore")) return prefix+"unconfirmed/"+mode;
                return null;
            }

            double metres=0;
            string? Swim(bool below,params Vector3[] route)
            {
                var step=below ? .4f : .45f;
                var speed=below ? TravelCatalog.DiveSpeed : TravelCatalog.SwimSpeed;
                // One extra tick avoids granting a position rounding allowance.
                int ticks=(int)Math.Ceiling(step*CombatWorld.TicksPerSecond/speed)+1;
                double budget=speed*ticks/CombatWorld.TicksPerSecond;
                foreach(var goal in route)
                {
                    var start=Feet;
                    var delta=goal-start;
                    int count=(int)Math.Ceiling(delta.Length()/step);
                    if(count<=0 || !Mode(below)) return prefix+"invalid-leg";
                    var direction=Vector3.Normalize(delta);
                    var facing=Math.Atan2(direction.X,direction.Z);
                    var previous=start;
                    for(int i=1;i<=count;i++)
                    {
                        Tick(ticks);
                        if(!At(previous,.001f)) return prefix+$"drift/{i}";
                        var next=i==count ? goal : start+direction*(step*i);
                        Report(next,facing);
                        Tick(1);
                        var actual=Feet;
                        var distance=Vector3.Distance(previous,actual);
                        if(!Mode(below)) return prefix+$"mode-lost/{i}";
                        if(!(Vector3.Distance(actual,next)<.005f)) return prefix+$"step-refused/{i}/{previous}->{next}";
                        if(!(distance>0 && distance<=budget)) return prefix+$"speed/{i}";
                        metres+=distance;
                        previous=actual;
                    }
                    Console.WriteLine($"MSQ WATER quest={quest} seq={seq} dive={below} steps={count} total={metres:F3} feet={previous}");
                }
                return null;
            }

            string? Submerged(float expected)
            {
                var distance=Vector3.Distance(Feet,site.Point);
                if(!(Math.Abs(distance-expected)<.02f)) return prefix+"site-distance";
                if(!Mode(true)) return prefix+"dive-mode-changed";
                if(Ledger(Read())!=underwaterLedger) return prefix+"dive-side-effect";
                lastWalk=Math.Round(metres,3);
                return null;
            }

            string? LeaveWater(Vector3 bank,params Vector3[] route)
            {
                var column=Feet with {Y=route[0].Y};
                if(Water("surface") is {} surface) return surface;
                if(!At(column)) return prefix+"invalid-surface";
                if(Swim(false,route) is {} crossing) return crossing;
                if(Water("shore") is {} shore) return shore;
                if(!At(bank,.05f) || !mover.CanStandAt(Feet)) return prefix+"invalid-shore";
                if(!Mode(false,false) || Ledger(Read())!=ashoreLedger) return prefix+"exit-changed-ledger";

                // Exclude the vertical transition, shore snap and overland
                // placement from the distance covered by position reports.
                Console.WriteLine($"MSQ WATER quest={quest} seq={seq} shore={Feet} assisted-land-to={site.Instance}");
                if(PlaceDry(site,far) is {} dry) return prefix+"land/"+dry;
                lastWalk=Math.Round(lastWalk+metres,3);
                return null;
            }

            var map=fields.Territories[zone].Map;
            var method=typeof(FieldWorlds).Assembly.GetType("Reimagined.Server.RubyDiveVolume")?
                .GetMethod("Clearance",BindingFlags.NonPublic|BindingFlags.Static);
            if(method?.ReturnType!=typeof(bool)) return prefix+"no-clearance";
            var clear=method.CreateDelegate<Func<TerritoryMap,Vector3,Vector3,bool>>();
            bool Pass(Vector3 start,Vector3 goal)
            {
                var delta=goal-start;
                int count=(int)Math.Ceiling(delta.Length()/.4f);
                if(count==0) return false;
                var direction=Vector3.Normalize(delta);
                var previous=start;
                for(int i=1;i<=count;i++)
                {
                    var next=i==count ? goal : start+direction*(.4f*i);
                    if(!clear(map,previous,next)) return false;
                    previous=next;
                }
                return true;
            }
            bool Both(Vector3 x,Vector3 y)=>Pass(x,y) && Pass(y,x);

            if(zone==613)
            {
                if(!Mode(true) || rubyRow is not {Id:68022} task || rubyHeight!=25)
                    return prefix+"unconfirmed-dive";
                var origin=rubyOrigin+Vector3.UnitY*(rubyHeight*.45f);
                var stone=task.Steps[2].Sites.Single().Point;
                var over=stone with {Y=origin.Y};
                var near=stone+Vector3.UnitY*4;
                // Preflight a short corridor against the packaged server's own swept
                // body, water-column and floor checks. A failed leg is never teleported.
                // Both directions are required: the report is back at the same NPC.
                Vector3[]? SurveyPath()
                {
                    if(!clear(map,origin,origin) || !clear(map,near,near))
                    {
                        Console.WriteLine($"MSQ SURVEY unavailable start={origin} target={near} startClear={clear(map,origin,origin)} targetClear={clear(map,near,near)}");
                        return null;
                    }
                    foreach(int rise in new[]{0,4,8,16,24,36,48})
                    {
                        var start=origin+rise*Vector3.UnitY;
                        var end=over+rise*Vector3.UnitY;
                        if(!(rise==0 || Both(origin,start)) || !Both(end,near) || !Both(start,end)) continue;
                        Console.WriteLine($"MSQ SURVEY clearance=both rise={rise} entry={origin} target={near}");
                        return rise==0 ? [origin,end,near] : [origin,start,end,near];
                    }
                    return null;
                }
                switch(seq,site.Instance)
                {
                    case (2,6980248):
                        if(!At(origin) || !(Vector3.Distance(origin,stone)>9)) return prefix+"wrong-search-origin";
                        if(far) return null;
                        // A request to jump straight onto the pickup must not move the player.
                        Tick(CombatWorld.TicksPerSecond/2);
                        Report(near);
                        Tick(1);
                        if(!At(origin) || !Mode(true) || Ledger(Read())!=ledger) return prefix+"jump-accepted";
                        if(SurveyPath() is not {} path) return prefix+"no-verified-route";
                        return Swim(true,path[1..]) ?? Submerged(4);
                    case (3,6830082):
                        if(!At(near) || site.Point!=stone) return prefix+"pickup-origin";
                        return Submerged(4);
                    case (255,6830086):
                        if(!At(near)) return prefix+"report-origin";
                        if(SurveyPath() is not {} back) return prefix+"no-return-route";
                        return Swim(true,back.Reverse().Skip(1).ToArray()) ?? Submerged(Vector3.Distance(origin,site.Point));
                    default: return prefix+"wrong-stage";
                }
            }

            if(zone==813)
            {
                const float y=-1.374393f;
                var bank=new Vector3(-574.64f,-1.295942f,804.73f);
                var ramp=new Vector3(-573.87f,y,804);
                var corner=new Vector3(-573,y,737);
                var opening=new Vector3(-645,y,730);
                var deep=opening with {Y=-26};
                var a=new Vector3(-655.5f,-38,741.25f);
                var b=new Vector3(-628,-29,750);
                var c=new Vector3(-663,-26,737);
                var bend=new Vector3(-645,-26,740);

                var eastRock=new Vector3(-610.46f,-26.37f,764.9f);
                Vector3[]? WesternApproach()
                {
                    // Survey a reversible lane above the reef before moving the actor.
                    var rock=new Vector3(-687.8006f,-40.2964f,729.3782f);
                    var queue=new PriorityQueue<Vector3,float>();
                    var parent=new Dictionary<Vector3,Vector3>{{a,a}};
                    var blocked=new HashSet<Vector3>();
                    queue.Enqueue(a,0);
                    float best=float.PositiveInfinity;
                    Vector3 closest=a;
                    while(queue.TryDequeue(out var here,out _) && parent.Count<5000)
                    {
                        float distance=Vector3.Distance(here,rock);
                        if(distance<best) {best=distance;closest=here;}
                        if(distance<=5.95f)
                        {
                            var path=new List<Vector3>{here};
                            while(path[^1]!=a) path.Add(parent[path[^1]]);
                            path.Reverse();
                            return path.ToArray();
                        }
                        foreach(var axis in new[]{-Vector3.UnitX,-Vector3.UnitZ,Vector3.UnitY,-Vector3.UnitY,Vector3.UnitZ,Vector3.UnitX})
                        {
                            var next=here+axis;
                            if(parent.ContainsKey(next) || blocked.Contains(next) || next.X>a.X+1 ||
                                next.Y< -45 || next.Y> -24 || Math.Abs(next.Z-a.Z-(next.X-a.X)*.37f)>4) continue;
                            if(!clear(map,next,next)){blocked.Add(next);continue;}
                            if(!Both(here,next)) continue;
                            parent.Add(next,here);
                            queue.Enqueue(next,Vector3.Distance(next,rock));
                        }
                    }
                    Console.WriteLine($"MSQ west closest={closest} d={best} seen={parent.Count} blocked={blocked.Count}");
                    return null;
                }

                // Visits reverses both sets of contacts. The first arrival
                // is on the surveyed dry ramp, never above an underwater EObj.
                switch(seq,site.Instance)
                {
                    case (2,7950477):
                    case (3,8260367):
                        if(diving(actor) || character.ClientTravel is {Swimming:true} or {Diving:true} ||
                            !mover.CanStandAt(bank)) return prefix+"invalid-entry";
                        if(arrive.Invoke(host,[813,(double)bank.X,(double)bank.Y,(double)bank.Z,0d,
                            "msq isolated island bank"]) is not true) return prefix+"bank-travel-refused";
                        host.Drain();
                        Ready();
                        Tick(1);
                        if(!Present() || !At(bank,.05f) || !mover.CanStandAt(Feet)) return prefix+"invalid-bank";
                        Console.WriteLine($"MSQ WATER quest={quest} seq={seq} assisted-land-to-bank={Feet}");
                        if(Water("swim") is {} swim) return swim;
                        if(!At(ramp)) return prefix+"invalid-ramp";
                        if(Swim(false,corner,opening) is {} approach) return approach;
                        if(Water("dive") is {} dive) return dive;
                        if(!At(deep)) return prefix+"invalid-dive";
                        if(quest==69183) return Swim(true,bend,b,eastRock) ?? Submerged(5.79f);
                        return Swim(true,c) ?? Submerged(1.88f);
                    case (2,7950474):
                        if(!At(eastRock) || !Mode(true)) return prefix+"lost-east-rock";
                        if(WesternApproach() is not {} pathWest) return prefix+"western-path";
                        return Swim(true,[b,..pathWest]) ?? Submerged(Vector3.Distance(pathWest[^1],site.Point));
                    case (3,7937220):
                        if(WesternApproach() is not {} backWest || !At(backWest[^1]) || !Mode(true)) return prefix+"lost-west-rock";
                        return Swim(true,[..backWest.Reverse().Skip(1),deep]) ?? LeaveWater(bank,corner,ramp);
                    case (3,8260366):
                        if(!At(c) || !Mode(true)) return prefix+"lost-first-contact";
                        if(Swim(true,bend,b) is {} middle) return middle;
                        // This position has no approved vertical passage.
                        return Water("surface",expectBlocked:true) ?? Submerged(3.61f);
                    case (3,8260365):
                        if(!At(b) || !Mode(true)) return prefix+"lost-second-contact";
                        return Swim(true,a) ?? Submerged(3.03f);
                    case (4,7937220):
                        if(!At(a) || !Mode(true)) return prefix+"lost-third-contact";
                        return Swim(true,deep) ?? LeaveWater(bank,corner,ramp);
                    default: return prefix+"wrong-stage";
                }
            }

            // At 957 scene 5 must already have established the dive. The land
            // NPC's replay at seq 255 requires no second water exit.
            if(site.Instance==8952288 && seq==255)
                return Mode(false,false) ? PlaceDry(site,far) : prefix+"replay-still-wet";
            if(seq!=(site.Instance switch {8952283=>2,8952284=>3,_=>4})) return prefix+"wrong-stage";
            if(!Mode(true)) return prefix+"dive-not-active";
            var landing=new Vector3(188.159f,-24.995f,140.678f);
            var npc=new Vector3(153.351f,-35.599f,141.269f);
            var aboveObject=new Vector3(163.817f,-57.442f,133.259f);
            if(!At(seq switch {2=>landing,3=>npc,_=>aboveObject},.01f)) return prefix+"wrong-origin";
            if(seq==2)
            {
                // Allow the full half-second speed budget. A position report has
                // no acknowledgement, so check the host now and one tick later.
                var before=Feet;
                Tick(CombatWorld.TicksPerSecond/2);
                if(Feet!=before || !Mode(true)) return prefix+"unstable-landing";
                Report(npc);
                if(Feet!=before) return prefix+"jump-accepted";
                Tick(1);
                if(Feet!=before || !Mode(true) || Ledger(Read())!=ledger) return prefix+"jump-side-effect";
                Console.WriteLine("MSQ WATER quest=69951 seq=2 long-jump-rejected");
                return Swim(true,npc) ?? Submerged(0);
            }
            if(seq==3) return Swim(true,aboveObject) ?? Submerged(3);
            return LeaveWater(new Vector3(250.92f,.191843f,150.41f),new Vector3(250.70f,0,149.50f));
        }
    }
}
