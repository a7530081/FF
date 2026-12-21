using System.Numerics;
using System.Reflection;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;
using Reimagined.OriginalFront;
using Reimagined.Runs;

internal static partial class Probe
{
    sealed partial class Session
    {
        static string Reason(JsonObject reply)
        {
            var detail=(string?)reply["reason"];
            return detail!=null && Regex.IsMatch(detail,@"\A[a-zA-Z0-9_.:-]{1,96}\z") ? detail : "unspecified";
        }

        static string Ledger(Career c,bool? expectedSwim=null,bool? expectedDive=null)=>Hash(JsonSerializer.SerializeToUtf8Bytes(new
        {
            c.SelectedJobId,c.Progress,c.Gil,c.ClientInventory,Log=c.ClientQuests??new ClientQuestLog(),c.RewardedQuestIds,c.FirstDutyClears,
            Mounted=c.ClientTravel?.Mounted??0,
            // TravelOf allocates a previously absent travel state on first swim.
            // An empty set is valid then; ownership must never be granted here.
            OwnedMounts=c.ClientTravel?.Mounts ?? (expectedSwim==true ? new SortedSet<int>() : null),
            Swimming=expectedSwim ?? (c.ClientTravel?.Swimming==true), Diving=expectedDive ?? (c.ClientTravel?.Diving==true)
        }));

        // Send only the same keys used by event_flow. No player coordinates,
        // completion state, level, experience or payout can be supplied by the sender.
        static JsonObject Request(Row q,Stage s)
        {
            var site=s.Sites.Single();
            var m=new JsonObject
            {
                ["type"]="quest-op", ["op"]=s.Op, ["questId"]=q.Id, ["seq"]=s.Seq,
                ["npc"]=site.Kind=="npc"?site.Actor:0, ["instance"]=site.Instance,
                ["result"]=1
            };
            if(site.Scenes.Length>0)
            {
                m["scene"]=site.Scenes[^1];
                m["scenes"]=JsonSerializer.SerializeToNode(site.Scenes);
            }
            if(site.Kind is "eobj" or "arrival" or "probe") m[site.Kind]=site.Actor;
            if(s.Op=="say") { m["channel"]=10; m["sayBit"]=site.SayBit; m["sayText"]=site.SayText; }
            if(s.Op=="probe") m["probeItem"]=site.ProbeItem;
            if(site.EventAction>0) m["eventAction"]=site.EventAction;
            if(s.Op=="deliver" || s.Op=="complete" && site.TradeItem>0)
            {
                // The original trade names the first item. The host checks the
                // whole set of required quantities from its own field ledger.
                m["eventItem"]=site.TradeItem;
                m["tradeResult"]=1;
            }
            if(site.SnipeScene>0) m["snipeDone"]=site.SnipeScene;
            if(site.SnipeAgain>0) m["snipeDone"]=new JsonArray(site.SnipeScene,site.SnipeAgain);
            if(site.SelectItem>0) m["selectedItem"]=site.SelectItem;
            if(site.Clips.Length>0) m["cutsceneDone"]=JsonSerializer.SerializeToNode(site.Clips);
            if(s.Op=="complete") m["choice"]=q.Rewards.Optional.Length>0 ? 0 : -1;
            return m;
        }

        JsonObject[] lastFrames = [];

        // Split the host's synchronous dispatch only for this fault injection.
        // Replace the one pending trip's destination after journal advancement.
        // Territory 339 refuses non-ward ArriveTravel before leaving the source.
        JsonObject[] FailLanding(JsonObject m)
        {
            const int ward=339;
            const BindingFlags local=BindingFlags.Instance|BindingFlags.NonPublic;
            var quest=Field<QuestHost>(host,"questHost");
            var batch=typeof(QuestHost).GetProperty("Batch",local)?.GetValue(quest)
                ?? throw new InvalidDataException("missing batch bridge");
            var take=batch.GetType().GetMethod("TakeTravel",local)
                ?? throw new InvalidDataException("missing travel handoff");
            var emit=typeof(Bridge).GetMethod("EmitMsqTravel",local)
                ?? throw new InvalidDataException("missing travel emitter");
            var id=(int)m["questId"]!;
            Require(Zone!=ward && ((string?)m["op"] is "accept" or "deliver" || id==68020 && (string?)m["op"]=="talk"),"bad rollback fixture");
            var answer=quest.Handle(m) ?? throw new InvalidDataException("missing staged reply");
            var staged=JsonSerializer.SerializeToNode(answer,Wire)!.AsObject();
            Require((bool?)staged["accepted"]==true && staged["reward"]==null &&
                (bool?)staged["completeFlag"]!=true,"pre-travel refusal "+Reason(staged));
            var trip=take.Invoke(batch,[m]) ?? throw new InvalidDataException("missing accepted trip");
            var landing=trip.GetType().GetProperty("Landing")!;
            var target=(MsqBatchLanding)landing.GetValue(trip)!;
            var restore=trip.GetType().GetProperty("Restore")!.GetValue(trip) as Func<bool>
                ?? throw new InvalidDataException("missing move checkpoint");
            Require(target.Territory!=ward && Read().ClientQuests!.Active.TryGetValue(id,out var advanced) &&
                advanced.Seq!=(int)m["seq"]! && advanced.Seq==(int?)staged["entry"]?["seq"],
                "journal did not advance before travel");
            landing.SetValue(trip,target with { Territory=ward });
            emit.Invoke(host,[answer,trip]);
            Require(!restore(),"move checkpoint reused");
            return host.Drain().Select(line=>JsonNode.Parse(line)!.AsObject()).ToArray();
        }

        JsonObject Send(JsonObject m,bool failLanding=false)
        {
            long ctx=++serial;
            m["ctx"]=ctx;
            lastFrames=failLanding ? FailLanding(m) : Act(m);
            var results=lastFrames.Where(r=>(string?)r["type"]=="quest-result" && (long?)r["ctx"]==ctx).ToArray();
            Require(results.Length==1,"missing or duplicate reply");
            var reply=results[0];
            Require((int?)reply["questId"]==(int?)m["questId"] && (string?)reply["op"]==(string?)m["op"],
                "mismatched quest reply");
            return reply;
        }

        static JsonObject WaitRequest(Row q,Stage s)
        {
            var site=s.Sites.Single();
            Require(site.EventAction>0 && site.Kind is "eobj" or "npc" &&
                (s.Op is "wait" or "complete" || s.Op=="interact" && site is {Kind:"eobj",EventAction:50 or 56}),
                "bad wait start");
            var message=new JsonObject {["type"]="quest-op",["op"]="wait-begin",["questId"]=q.Id,
                ["seq"]=s.Seq,["npc"]=site.Kind=="npc" ? site.Actor : 0,
                ["instance"]=site.Instance,["eventAction"]=site.EventAction};
            if(site.Kind=="eobj") message["eobj"]=site.Actor;
            return message;
        }

        string BeginWait(Row q,Stage s)
        {
            var reply=Send(WaitRequest(q,s));
            Require((bool?)reply["accepted"]==true && reply["entry"]==null && reply["reward"]==null &&
                (string?)reply["waitNonce"] is { Length:32 },"missing challenge "+Reason(reply));
            return (string)reply["waitNonce"]!;
        }

        void DenyMixedContact(Row q,Stage s,Stage opposite,Evidence ev)
        {
            var other=opposite.Sites.Single();
            // Two sites in one sequence cannot exchange scenes or operations.
            Deny(q,s,ev,"wrong-contact-scene",m=>{
                m["scene"]=other.Scenes[^1];
                m["scenes"]=JsonSerializer.SerializeToNode(other.Scenes);
            });
            Deny(q,s,ev,"wrong-contact-op",m=>{
                m["op"]=opposite.Op;
                if(opposite.Op=="wait") m["eventAction"]=other.EventAction;
                else m.Remove("eventAction");
            });
            if(s.Op=="talk")
            {
                var wrong=s with {Op="wait",Sites=[s.Sites.Single() with {EventAction=other.EventAction}]};
                Deny(q,wrong,ev,"talk-wait-begin",begin:true);
            }
            else Deny(q,s,ev,"mixed-wait-target",m=>m["instance"]=other.Instance,begin:true);
        }

        string? SwitchWait(Row q,Stage first,Stage other,Evidence ev)
        {
            var source=first.Sites.Single();
            var target=other.Sites.Single();
            Require(first.Seq==other.Seq && source.Instance!=target.Instance && source.Actor!=target.Actor,
                "wait switch needs distinct placements");
            Deny(q,first,ev,"mixed-wait-target",m=>m["instance"]=target.Instance,begin:true);
            var before=Ledger(Read());
            var nonce=BeginWait(q,first);
            // A fully valid request in range of a different EObj must fail on
            // the original ticket, independently of the position range check.
            if(Place(target) is {} issue) return issue;
            Deny(q,other,ev,"switched-wait",m=>m["waitNonce"]=nonce);
            if(Place(source) is {} problem) return problem;
            Deny(q,first,ev,"spent-wait",m=>m["waitNonce"]=nonce);
            Require(Ledger(Read())==before,"wait switch changed credit");
            return null;
        }

        JsonObject SendReport(Row q,JsonObject request)
        {
            if(q.Steps[^2].Op=="wild") VerifyWildTurnIn(q);
            var expected=ExpectedEmote(q);
            var before=runs.ReadCollection(Operation());
            Require(before.RewardEmotes.Count==0 && (expected==null || !before.UnlockLinks.Contains(expected.Value.Link)),
                "emote available before payment");
            var reply=Send(request);
            var after=runs.ReadCollection(Operation());
            if(expected is {} emote && (bool?)reply["accepted"]==true)
            {
                Require((bool?)reply["completeFlag"]==true && after.RewardEmotes.Count==1 &&
                    after.RewardEmotes.GetValueOrDefault(emote.Id)==emote.Link &&
                    after.UnlockLinks.SetEquals(before.UnlockLinks),"wrong paid quest emote or global unlock");
                Console.WriteLine($"MSQ EMOTE quest={q.Id} emote={emote.Id} link={emote.Link}");
            }
            else Require(after.RewardEmotes.Count==0,"unexpected quest emote");
            return reply;
        }

        JsonObject SendStage(Row q,Stage s,Evidence? ev=null) => SendStage(q,s,ev,out _);

        JsonObject SendStage(Row q,Stage s,Evidence? ev,out string? waitNonce)
        {
            waitNonce=null;
            var request=Request(q,s);
            var site=s.Sites.Single();
            if(site.EventAction==0) return s.Op=="complete" ? SendReport(q,request) : Send(request);
            int seconds=MsqWaitTicket.DurationSeconds(site.EventAction);
            // The older parameter subset omits these actions. Cross-checked
            // against the TC EventAction sheet (CastTime, column 2).
            if(site.EventAction is 1 or 7 or 21 or 22 or 23 or 30 or 54 or 55 or 60 or 68 or 72 or 100)
                Require(seconds==(site.EventAction is 1 or 21 or 30 or 68 ? 2 : site.EventAction==23 ? 1 : site.EventAction==55 ? 10 : 5),"duration differs from EventAction");
            else
            {
                using var data=JsonDocument.Parse(CanonicalBytes(Path.Combine(Root,"work/codex/lookups/05-event-actions.json")));
                var action=data.RootElement.GetProperty("declared_parameter_ids").EnumerateArray()
                    .Single(a=>a.GetProperty("id").GetInt32()==site.EventAction);
                Require(seconds>0 && seconds==action.GetProperty("row").GetProperty("CastTime").GetInt32(),
                    "wait duration differs from EventAction");
            }
            if(s.Op=="interact")
                Require(site.EventAction is 50 or 56 && seconds==5,"invalid investigation duration");
            var projected=quests.Find(q.Id)?.Step(s.Seq);
            Require(projected!=null && (site.Kind=="npc"
                ? site.EventAction is 26 or 35 or 53 or 72 && projected.TargetNpcs.Contains(site.Actor) &&
                    projected.TargetEobjPlacements.Count==0
                : site.Kind=="eobj" && projected.TargetEobjPlacements.Contains((site.Actor,site.Instance))),
                "bad wait fixture");
            if(site.Prompt!=null)
                Require(site.Prompt=="normal" && (site.EventAction==12 && site.Fade ||
                    site.EventAction is 12 or 13 && site.Move!=null && site.Clips.Length==1) &&
                    site.Scenes.Length is 2 or 3 && site.Scenes.SequenceEqual(site.Scenes.Distinct().Order()) &&
                    (site.Clips.Length==0 || site.Clips.SequenceEqual(site.Scenes[^1..])),"bad wait confirmation");
            var before=Ledger(Read());
            if(ev!=null)
            {
                Deny(q,s,ev,"missing-wait");
                Deny(q,s,ev,"wrong-action",m=>m["eventAction"]=site.EventAction+1);
                if(site.Kind=="npc" || s.Op=="interact")
                {
                    Deny(q,s,ev,"wrong-instance",m=>m["instance"]=int.MaxValue,begin:true);
                    Deny(q,s,ev,"wrong-action",m=>m["eventAction"]=site.EventAction+1,begin:true);
                }
                if(site.Kind=="npc")
                {
                    Deny(q,s,ev,"fake-object",m=>m["eobj"]=site.Actor,begin:true);
                    Deny(q,s,ev,"fake-object",m=>m["eobj"]=site.Actor);
                    Deny(q,s,ev,"wrong-contact-scene",m=>m["scenes"]=new JsonArray(site.Scenes[^1]));
                }
                if(s.Op=="wait" && site is {EventAction:50,Move:null,Scenes:[_,_],Clips:[_]})
                    Deny(q,s,ev,"wrong-contact-scene",m=>m["scenes"]=new JsonArray(site.Scenes[^1]));
                if(site.Prompt!=null || s.Op is "complete" or "interact")
                {
                    var cancelled=BeginWait(q,s);
                    Deny(q,s,ev,"cancelled",m=>{m["waitNonce"]=cancelled; m["result"]=0;});
                    Deny(q,s,ev,"spent-wait",m=>m["waitNonce"]=cancelled);
                    var incomplete=BeginWait(q,s);
                    Deny(q,s,ev,"short-prompt",m=>{
                        m["waitNonce"]=incomplete;
                        if(site.Scenes.Length==0) m["scene"]=1;
                        else m["scenes"]=JsonSerializer.SerializeToNode(site.Scenes[1..]);
                    });
                }
                var early=BeginWait(q,s);
                Deny(q,s,ev,"early-wait",m=>m["waitNonce"]=early);
                Deny(q,s,ev,"spent-wait",m=>m["waitNonce"]=early);
                var stale=BeginWait(q,s);
                Require(BeginWait(q,s)!=stale,"duplicate wait nonce");
                Deny(q,s,ev,"replaced-wait",m=>m["waitNonce"]=stale);
            }
            waitNonce=BeginWait(q,s);
            request["waitNonce"]=waitNonce;
            Require(Ledger(Read())==before,"challenge advanced journal");
            var elapsed=System.Diagnostics.Stopwatch.StartNew();
            Thread.Sleep(checked(1000*seconds+30));
            elapsed.Stop();
            Require(elapsed.Elapsed.TotalSeconds>=seconds,"wait ended before required duration");
            Console.WriteLine($"MSQ WAIT quest={q.Id} seq={s.Seq} instance={site.Instance} action={site.EventAction} ms={elapsed.ElapsedMilliseconds}");
            return s.Op=="complete" ? SendReport(q,request) : Send(request);
        }

        void Deny(Row q,Stage s,Evidence ev,string test,Action<JsonObject>? alter=null,bool begin=false)
        {
            var m=begin ? WaitRequest(q,s) : Request(q,s);
            alter?.Invoke(m);
            var before=Ledger(Read());
            var zone=Zone;
            var feet=Feet;
            var reply=Send(m,test=="failed-landing");
            Require((bool?)reply["accepted"]==false && (bool?)reply["completeFlag"]!=true
                && reply["reward"]==null && Ledger(Read())==before,"unsafe "+test);
            if(begin) Require(reply["waitNonce"]==null && reply["entry"]==null,"refused wait start issued credit or ticket");
            Require(Zone==zone && Feet==feet &&
                !lastFrames.Any(r=>(string?)r["type"] is "zone" or "warp" or "travel-failed"),"travel on refusal "+test);
            if(test=="failed-landing")
            {
                var restored=runs.GetQuestSnapshot(Operation()).Active.SingleOrDefault(e=>e.Quest==q.Id);
                Require(reply["entry"]==null && (s.Op=="accept" ? restored==null :
                    restored!=null && restored.Seq==s.Seq && (q.Id==68020
                        ? Read().ClientQuests!.Active[68020].BatchRideLeg==0
                        : restored.Counters.GetValueOrDefault("UI8BH")==1 &&
                            restored.Vars.SequenceEqual(new[]{0,16,0,0,0,0}))),"failed move changed active quest or held item");
            }
            var reason=Reason(reply);
            var expected=test switch
            {
                "missing-prerequisite" => "prerequisite",
                "report-mounted" => "batch-ride-report",
                "ride-required" => "batch-ride-required",
                "already-mounted" => "batch-already-mounted",
                "forged-ride" => "batch-invalid-frame",
                "missing-clear" => "pillars-clears-required",
                "missing-extra-66236" => "personal-chocobo-required",
                "missing-extra-66031" => "crystal-tower-required",
                "missing-role" => "role-quest-required",
                "wrong-instance" or "wrong-listener" or "fake-object" or "wrong-action" or "mixed-wait-target" => "batch-wrong-target",
                "wrong-territory" => "batch-wrong-site",
                "outside-range" => "batch-wrong-site",
                "cancelled" => "batch-cancelled",
                "missing-wait" or "spent-wait" or "replaced-wait" or "switched-wait" => "batch-wait-stale",
                "early-wait" => "batch-wait-early",
                "missing-aim" or "wrong-aim" or "one-aim" or "reverse-aims" => "batch-snipe-unconfirmed",
                "missing-selection" or "wrong-selection" => "batch-wrong-selection",
                "forged-quantity" => "batch-invalid-frame",
                "incomplete-picker" => "batch-scene-incomplete",
                "missing-clip" or "short-handover" or "short-prompt" or "wrong-contact-scene" => "batch-scene-incomplete",
                "wrong-contact-op" or "talk-wait-begin" => "batch-wrong-target",
                "wrong-recipient" => "batch-wrong-target",
                "missing-item" or "wrong-item" => "batch-wrong-item",
                "wrong-speech" or "wrong-bit" or "wrong-channel" => "batch-invalid-speech",
                "wrong-tool" => "batch-wrong-item",
                "hint-instead" => "batch-scene-incomplete",
                "trade-cancel" or "missing-confirm" => "batch-handover-required",
                "repeat-contact" or "repeat-after-login" or "repeat-wait-begin" or "repeat-begin-after-login" or
                    "repeat-trigger" or "repeat-trigger-after-login" => "already-credited",
                "wrong-trigger" => "batch-wrong-target",
                "wrong-trigger-op" => "batch-stage-blocked",
                "missing-trigger-scene" => "batch-scene-incomplete",
                "fabricated-count" or "forged-flag" or "client-landing" or "forged-holding" or "departure-choice" or
                    "forged-trade-list" => "batch-invalid-frame",
                "failed-landing" => "batch-move-failed",
                "replayed-move" => "batch-wrong-site",
                "invalid-choice" => "bad-reward-choice",
                "repeat-stage" when s.Seq==0 => "already-active",
                "repeat-stage" or "repeat-claim" or "inactive-gate" or "unfinished-hunt" or
                    "return-not-confirmed" => "batch-stage-invalid",
                _=>throw new InvalidDataException("unknown negative fixture")
            };
            ev.Refusals.Add(new(test,s.Seq,reason,
                test=="outside-range"?Math.Round(Vector3.Distance(Feet,s.Sites.Single().Point),3):null));
            Require(reason==expected,"wrong "+test+" refusal "+reason);
        }

        static MsqBatchSite Cylinder(Site site) =>
            new(site.Kind,site.Actor,site.Instance,site.Territory,site.Point,site.Scenes,site.Clips,site.Fade,
                Signal:new MsqSignal(site.Radius,HalfHeight:site.HalfHeight));

        void VerifyLanding(Stage stage,Evidence ev)
        {
            var site=stage.Sites.Single();
            var target=site.Move!;
            int reply=Array.FindIndex(lastFrames,r=>(string?)r["type"]=="quest-result");
            int[] positions=lastFrames.Select((r,i)=>(r,i)).Where(v=>(string?)v.r["type"] is "zone" or "warp")
                .Select(v=>v.i).ToArray();
            Require(reply>=0 && positions.Length==1 && positions[0]>reply &&
                !lastFrames.Any(r=>(string?)r["type"]=="travel-failed"),"travel response or order");
            var frame=lastFrames[positions[0]];
            var kind=(string)frame["type"]!;
            Require(kind=="zone" ? (int?)frame["territory"]==target.Territory && (string?)frame["characterId"]==Id :
                target.Territory==site.Territory,"travel destination frame");
            if(kind=="zone") Ready();
            var point=Feet;
            var expected=target.Position;
            Require(frame["x"]!=null && frame["y"]!=null && frame["z"]!=null &&
                Math.Abs((double)frame["x"]!-point.X)<.01 && Math.Abs((double)frame["y"]!-point.Y)<.01 &&
                Math.Abs((double)frame["z"]!-point.Z)<.01,"travel coordinates differ from host");
            Require(Zone==target.Territory && Math.Abs(point.X-expected[0])<.01f &&
                Math.Abs(point.Z-expected[2])<.01f && Math.Abs(point.Y-expected[1])<1,
                "arrival differs from host landing");
            ev.Travel.Add(new(stage.Seq,stage.Op,site.Territory,Zone,target.Pop,kind,Math.Round(point.Y-expected[1],4)));
        }

        // The indoor NPC and the final object can both be outside talk range.
        // Follow the mover from the verified landing without staging a new position.
        string? ApproachLanding(Site site)
        {
            if(Zone!=site.Territory || world.Map(Zone) is not {} map) return "wrong-landing";
            var actor=Id;
            var mover=map.Collision.Mover;
            for(int i=0;i<12 && Vector3.DistanceSquared(Feet,site.Point)>36;i++)
            {
                var start=Feet;
                var delta=site.Point-start;
                delta.Y=0;
                if(delta.LengthSquared()<.01f) return "approach-height";
                var end=mover.Move(start,Vector3.Normalize(delta)*Math.Min(1.65f,delta.Length())).Position;
                if(!mover.CanStandAt(end) || Vector3.DistanceSquared(start,end)<.01f) return "approach-blocked";
                Act(new JsonObject {["type"]="pos",["x"]=(double)end.X,["y"]=(double)end.Y,
                    ["z"]=(double)end.Z,["rot"]=0d});
                if(actor!=Id || Zone!=site.Territory || !(Vector3.DistanceSquared(Feet,end)<.09f))
                    return "approach-refused";
                lastWalk+=Math.Round(Vector3.Distance(start,Feet),3);
            }
            return Vector3.DistanceSquared(Feet,site.Point)<=36 ? null : "position-unverified";
        }

        string? FromContact(Row q,Stage step,Evidence ev)
        {
            // Never place the character into the destination to prove transport.
            var gate=step.Departure!;
            var site=step.Sites.Single();
            Require(step.Seq>0 && gate.Kind=="npc" && gate.Territory!=site.Territory &&
                gate.Move?.Territory==site.Territory && gate.Scenes.Length==1 && gate.Clips.Length==0,
                "invalid departure");
            var from=new Stage(step.Seq,"depart",[gate],"");
            if(Place(gate) is {} error) return error;
            Deny(q,step,ev,"wrong-territory");
            foreach(var other in q.Steps.Where(s=>s.Seq!=step.Seq && s.Departure?.Instance==gate.Instance))
                Deny(q,new Stage(other.Seq,"depart",[other.Departure!],""),ev,"inactive-gate");
            Deny(q,from,ev,"cancelled",m=>m["result"]=0);
            Deny(q,from,ev,"wrong-instance",m=>m["instance"]=int.MaxValue);
            Deny(q,from,ev,"client-landing",m=>m["move"]=gate.Move!.Pop);
            Deny(q,from,ev,"missing-clip",m=>m["scene"]=gate.Scenes[0]-1);
            if(step.Op=="complete") Deny(q,from,ev,"departure-choice",m=>m["choice"]=-1);
            var old=Ledger(Read());
            var here=Feet;
            var result=SendStage(q,from,ev);
            if((bool?)result["accepted"]!=true)
            {
                Require(old==Ledger(Read()),"failed departure altered progress");
                return "host/"+Reason(result);
            }
            Require((int?)result["entry"]?["seq"]==step.Seq && result["reward"]==null &&
                (bool?)result["completeFlag"]!=true && Ledger(Read())==old,"premature departure credit");
            VerifyLanding(from,ev);
            Require(Zone==site.Territory && Ledger(Read())==old &&
                runs.GetQuestSnapshot(Operation()).Active.Single(e=>e.Quest==q.Id).Seq==step.Seq,
                "departure altered journal after arrival");
            ev.Progress.Add(new(step.Seq,"depart",gate.Territory,gate.Instance,step.Seq,
                Math.Round(Vector3.Distance(gate.Point,here),3),gate.Scenes,[here.X,here.Y,here.Z],lastWalk));
            Deny(q,from,ev,"replayed-move");
            lastWalk=0;
            if(step.Op=="arrival") return null;
            if(Vector3.DistanceSquared(Feet,site.Point)>36) Deny(q,step,ev,"outside-range");
            // Travel and the rejected distant click are already proven. Where the
            // destination exceeds the short walk budget, stage only the approach
            // in this same zone. This never proves a continuous route to the NPC.
            var distance=Vector3.Distance(Feet,site.Point);
            if(distance>6f+12*1.65f)
            {
                var actor=Id;
                if(Place(site) is {} failure) return failure;
                Require(Zone==site.Territory && Id==actor && Ledger(Read())==old,"staged walk changed journal");
                if(lastWalk<=0) return "missing-final-walk";
                Console.WriteLine($"MSQ SHORT APPROACH quest={q.Id} seq={step.Seq} range={distance:F2} walked={lastWalk:F2}");
                return null;
            }
            return ApproachLanding(site);
        }

        long Lifetime(Career c)
        {
            var t=c.Progress["THM"];
            return t.Experience+Enumerable.Range(1,t.Level-1).Sum(RunService.CareerExperienceToNext);
        }

        void Payout(Row q, Evidence ev, JsonObject response, Career old, Career current)
        {
            var id=q.Id;
            var drops=q.Rewards.Items.Concat(q.Rewards.Optional.Take(1)).ToArray();
            // Handoffs can start above this quest's level to satisfy the next one.
            // Convert the original reward at the character's actual pre-payment level.
            var playerLevel=old.Progress["THM"].Level;
            var exp=quests.QuestExp!.Career(q.Rewards.ExpFactor,q.Level,playerLevel,RunService.CareerExperienceToNext(playerLevel));
            var reward=response["reward"]?.AsObject() ?? throw new InvalidDataException("missing receipt");
            Require((bool?)response["completeFlag"]==true && current.ClientQuests!.Completed.Contains(id)
                && current.RewardedQuestIds.SetEquals([id]) && current.ClientQuests.Active.Count==0,
                "missing completion");
            if(q.Steps[^2].Objectives is {} goals)
                Require(!runs.GetQuestSnapshot(Operation()).Active.Any(e=>e.Quest==id) &&
                    current.ClientInventory?.All().Any(e=>goals.Any(t=>t.Item>0 && t.Item==e.Stack.ItemId))!=true,
                    "wild credit survived completion");
            Require((long?)reward["exp"]==exp && Lifetime(current)-Lifetime(old)==exp,"incorrect experience");
            Require((long?)reward["gil"]==q.Rewards.Gil && current.Gil-old.Gil==q.Rewards.Gil,"incorrect currency");
            Require(reward["items"]!.AsArray().Select(x=>((int)x!["item"]!,(int)x["qty"]!))
                .SequenceEqual(drops.Select(x=>(x.Id,x.Count))),"incorrect drop receipt");
            foreach(int item in q.Rewards.Items.Concat(q.Rewards.Optional).Select(x=>x.Id).Distinct())
            foreach(bool hq in new[]{false,true})
            {
                int Count(Career c)=>c.ClientInventory?.All()
                    .Where(e=>e.Stack.ItemId==item && e.Stack.Hq==hq).Sum(e=>e.Stack.Quantity)??0;
                Require(Count(current)-Count(old)==drops.Where(p=>p.Id==item && p.Hq==hq).Sum(p=>p.Count),
                    "incorrect inventory "+item);
            }
            if (id == 67204)
            {
                var currents = runs.ReadFlightProgress(Bridge.Owner, Id, 402);
                var setup = runs.TravelSync(Operation());
                Require(old.ClientTravel?.Mounts.Contains(50)!=true && current.ClientTravel?.Mounts.Contains(50)==true &&
                    (int?)reward["mount"]?["row"]==50 && (int?)reward["mount"]?["order"]==35 &&
                    setup.Mounts.Count(v=>v==50)==1 && setup.MountOrders.Count(v=>v==35)==1 &&
                    currents is { VerifiedMainQuests:1, EvidenceComplete:false } &&
                    currents.VerifiedQuestIds.SequenceEqual([id]) && !ev.Travel.Any(),
                    "missing mount/current, premature flight or unsupported airborne exit");
            }
            else Require(reward["mount"]==null,"unexpected mount");
            if (id == 68069)
            {
                var currents = runs.ReadFlightProgress(Bridge.Owner, Id, 612);
                Require(currents is { SetRow:7, VerifiedMainQuests:1 } &&
                    currents.VerifiedQuestIds.SequenceEqual([id]) && !currents.EvidenceComplete,
                    "paid quest current missing or full flight improperly granted");
            }
            ev.Paid=true;
            ev.Gil=q.Rewards.Gil;
            ev.Experience=exp;
            ev.ItemCount=drops.Sum(d=>d.Count);
            ev.Choice=q.Rewards.Optional.Length>0?0:null;
        }

        void VerifyContacts(Row row, Stage step, int index, JsonObject result, Career current, bool partial)
        {
            var entry=result["entry"]!.AsObject();
            var progress=current.ClientQuests!.Active[row.Id];
            var sync=runs.GetQuestSnapshot(Operation()).Active.Single(e=>e.Quest==row.Id);
            var expected=new int[6];
            var counts=new SortedDictionary<string,int>(StringComparer.Ordinal);
            void Expect(string field,int count)
            {
                int n=Array.IndexOf(QuestCatalog.CounterNames,field);
                Require(n>=0 && count is >=0 and <=15 && counts.TryAdd(field,count),"ambiguous progress field");
                expected[n/2]|=count<<(4*(n%2));
            }
            if(partial)
            {
                var visitedSites=row.Steps.Take(index+1).Where(s=>s.Seq==step.Seq).Select(s=>s.Sites.Single()).ToArray();
                var seen=visitedSites.Select(s=>s.Instance).Order().ToArray();
                if(step.Counter is {Length:>0} counter) Expect(counter,seen.Length);
                foreach(var group in visitedSites.Where(t=>t.Flag!=null).GroupBy(t=>t.Flag!))
                    Expect(group.Key,group.Count());
                Require(entry["batchSeen"] is JsonArray ids && ids.Select(v=>(int)v!).SequenceEqual(seen) &&
                    sync.BatchSeen?.SequenceEqual(seen)==true &&
                    QuestRules.View(row.Id,progress).BatchSeen?.SequenceEqual(seen)==true &&
                    progress.Credited?.SetEquals(visitedSites.Select(s=>((long)s.Actor<<32)|(uint)s.Instance))==true,
                    "missing or stale per-target credit");
            }
            else
            {
                Require(!entry.ContainsKey("batchSeen") && sync.BatchSeen==null && progress.Credited==null,"credits survived advance");
                if(row.Steps[index+1] is {Op:"talk" or "interact" or "wait",Counter:{Length:>0} nextCounter}) Expect(nextCounter,0);
            }
            Require(progress.VarBytes().SequenceEqual(expected) && progress.Counters.SequenceEqual(counts),"stored counter drift");
            // Held items appear only in the projected entry, never in the stored counters.
            if(row.Steps[index+1] is {Op:"deliver"} next)
                Expect(next.Sites[0].TradeCounter??"UI8BH",next.Sites[0].TradeCount==0
                    ? row.Steps.Skip(index+1).Count(s=>s.Seq==next.Seq)
                    : row.Steps.Skip(index+1).Sum(s=>s.Sites.Single().TradeCount));
            if(partial && step.Sites[0].SelectCounter is {} held)
                Expect(held,row.Steps.Skip(index+1).Count(s=>s.Seq==step.Seq));
            if(row.Steps[^1].Sites.SingleOrDefault() is {HeldFrom:>0} report && progress.Seq>=report.HeldFrom)
            {
                bool collecting=progress.Seq==report.CollectSeq;
                int units=collecting ? report.CollectStart + row.Steps.Take(index+1).Count(t=>
                    t.Seq==report.CollectSeq && (report.CollectInstance==0 || t.Sites.Single().Instance==report.CollectInstance))
                    : Math.Max(report.TradeCount,1);
                if(units>0) Expect(collecting ? report.CollectField??"UI8BH" : "UI8BH",units);
            }
            Require(sync.Seq==progress.Seq && sync.Counters.SequenceEqual(counts) &&
                entry["counters"] is JsonObject counters && counters.Count==counts.Count &&
                counts.All(kv=>(int?)counters[kv.Key]==kv.Value) &&
                entry["vars"]!.AsArray().Select(v=>(int)v!).SequenceEqual(expected) &&
                sync.Vars.SequenceEqual(expected),"counter drift");
        }

        void RelogFixture()
        {
            // Select another isolated role so the host actually drops the old
            // field session and clears its pending interactions before login.
            var actor=Id;
            void SelectExisting(string id)
            {
                var frames=Act(new JsonObject {["type"]="select",["careerId"]=id});
                Require(Id==id && frames.All(f=>(string?)f["type"]!="select-failed") &&
                    frames.Any(f=>(string?)f["type"]=="entered" && (string?)f["characterId"]==id),"contact relog failed");
                Ready();
            }
            Act(new JsonObject {["type"]="city-logout"});
            var other=Field<string>(host,"loadedId");
            Require(other!=actor,"missing alternate fixture");
            SelectExisting(other);
            SelectExisting(actor);
        }

        void RelogContact(Row row,Stage step,JsonObject result,Evidence ev)
        {
            var before=Ledger(Read());
            RelogFixture();
            var state=Act(new JsonObject {["type"]="quest-sync"}).Single(f=>(string?)f["type"]=="quest-state");
            var entry=state["active"]!.AsArray().Single(e=>(int?)e!["quest"]==row.Id);
            Require(Ledger(Read())==before && JsonNode.DeepEquals(entry,result["entry"]),"contact credit lost on login");
            var site=step.Sites.Single();
            if(Zone!=site.Territory || !(Vector3.DistanceSquared(Feet,site.Point)<=36))
                Require(Place(site)==null,"cannot revisit contact after login");
            Deny(row,step,ev,"repeat-after-login");
            if(step.Op=="wait") Deny(row,step,ev,"repeat-begin-after-login",begin:true);
        }

        void VerifyHandover(int id, JsonObject reply, Career before, Career after, int expected, int carried=0)
        {
            var snap=runs.GetQuestSnapshot(Operation()).Active.Single(e=>e.Quest==id);
            int packed=after.ClientQuests!.Active[id].VarBytes()[0];
            var entry=reply["entry"]!.AsObject();
            Require((int?)entry["seq"]==snap.Seq && snap.Counters.GetValueOrDefault("UI8BH")==expected &&
                ((int?)entry["counters"]?["UI8BH"]??0)==expected &&
                snap.Counters.GetValueOrDefault("UI8BL")==carried &&
                ((int?)entry["counters"]?["UI8BL"]??0)==carried &&
                snap.Vars.SequenceEqual(new[]{packed,(expected<<4)|carried,0,0,0,0}) &&
                entry["vars"]!.AsArray().Select(n=>(int)n!).SequenceEqual(snap.Vars),
                "handover token differs in journal and login");
            Require(JsonSerializer.Serialize(before.ClientInventory)==JsonSerializer.Serialize(after.ClientInventory),
                "quest item changed physical inventory");
        }

        // Calculate the balance independently from the remaining handovers, not
        // from the server's projected counters. Require all other packed fields intact.
        void VerifySplit(Row q, int index, JsonObject reply, Career before, Career after)
        {
            var next=q.Steps[index];
            var field=next.Sites.Single().TradeCounter??"UI8BH";
            int amount=q.Steps.Skip(index).Sum(t=>t.Sites.Single().TradeCount);
            var projected=runs.GetQuestSnapshot(Operation()).Active.Single(e=>e.Quest==q.Id);
            var persistent=after.ClientQuests!.Active[q.Id];
            var bytes=persistent.VarBytes();
            int slot=Array.IndexOf(QuestCatalog.CounterNames,field);
            Require(slot is 3 or 5 or 7 && (bytes[slot/2]&240)==0 && amount is >=0 and <=15,
                "split delivery shares a target field");
            bytes[slot/2]|=amount<<4;
            var entry=reply["entry"]!.AsObject();
            Require(projected.Seq==next.Seq && (int?)entry["seq"]==next.Seq &&
                projected.Counters.GetValueOrDefault(field)==amount && ((int?)entry["counters"]?[field]??0)==amount &&
                bytes.SequenceEqual(projected.Vars) && bytes.SequenceEqual(entry["vars"]!.AsArray().Select(n=>(int)n!)) &&
                JsonSerializer.Serialize(before.ClientInventory)==JsonSerializer.Serialize(after.ClientInventory),
                "split delivery inventory mismatch");
        }

        static int CheckRoute(Row q)
        {
            if(q.Steps.Any(s=>s.Op=="blocked")) return 0;
            var report=q.Steps[^1].Sites.Single();
            if(q.Id is 68174 or 68491 or 68833 or 68855)
            {
                var (item,trade,held)=q.Id switch {
                    68174 => (2002334,5,255),
                    68491 => (2002393,10,255),
                    68833 => (2002452,34,6),
                    _ => (2002578,15,255)
                };
                Require(report.EventItem==item && report.HeldFrom==held && report.Scenes[0]==trade &&
                    report.Clips.SequenceEqual(q.Id==68855 ? new[]{trade+1} : Array.Empty<int>()),
                    "wrong report trade or acquisition");
            }
            if(report.EventItem>0)
                Require(report.HeldFrom>0 && q.Steps.Any(s=>s.Seq==report.HeldFrom) &&
                    q.Steps[^1].Op=="complete" && report.RewardScene==report.Scenes[^1] &&
                    report.Prompt==null && report.Move==null && (
                        report.Scenes.Length==2 && report.RewardScene==report.Scenes[0]+1 &&
                        (report.Clips.Length==0 || report.Clips.SequenceEqual(new[]{report.RewardScene})) ||
                        !report.Fade && report.Scenes.SequenceEqual(Enumerable.Range(report.RewardScene-2,3)) &&
                        report.Clips.SequenceEqual(new[]{report.RewardScene})),
                    "bad report handover");
            else Require(report.HeldFrom==0,"held item without handover");
            if(q.Id==69924)
            {
                var ambushes=q.Steps.Where(s=>s.Op=="kill").ToArray();
                Require(ambushes.Select(s=>s.Seq).SequenceEqual(new[]{1,3,6}) &&
                    ambushes.All(s=>s.Triggers==null && s.Sites.Length==2 &&
                        s.Sites.All(t=>t.Territory==958 && t.Enemy is {Wave:1,Counter:"",SubdueItem:0}) &&
                        s.Sites[0].Enemy!.Range==s.Sites[1].Enemy!.Range) &&
                    ambushes.Select(s=>s.Sites[0].Enemy!.Range).SequenceEqual(new[]{8950763,8950774,8950789}) &&
                    ambushes[2].Sites.All(t=>t is {Actor:14081,Enemy:{Model:548,Human:false,Appearance:{} look}} &&
                        look.GetProperty("modelType").GetInt32()==1 && look.GetProperty("modelChara").GetInt32()==548) &&
                    report is {Actor:1039892,Instance:8950820,Territory:958,Scenes:[57,58],Clips:[57],
                        RewardScene:58,Fade:false,Move:{Territory:958,Pop:9036098}},
                    "bad patrol encounter or closing film");
            }
            if(q.Id==69929)
                Require(q.Steps.Count(UsesChain)==1 && q.Steps.Single(UsesChain) is {Seq:6,Op:"kill"} &&
                    q.Steps.Single(s=>s.Seq==5).Sites.Single().Scenes is [23] &&
                    q.Steps.Single(s=>s.Seq==7).Sites.Single().Scenes is [49],
                    "invalid binding chain lifetime");
            if(q.Id==69917)
                Require(q.Steps[2] is {Seq:2,Op:"arrival",Departure:{Territory:129,Scenes:[10],Move:{Territory:198,Pop:4081378}},
                    Sites:[{Kind:"arrival",Territory:198,Scenes:[9],Clips:[],Fade:true,Move:{Territory:129,Pop:8538503}}]},
                    "missing arrival round trip");
            if(q.Id==70070)
            {
                Require(q.Steps is [{Seq:0,Op:"accept"},{Seq:1,Op:"talk",Sites:[{Territory:957,Scenes:[5],
                        Prompt:"normal",Fade:true,Move:{Territory:1056,Pop:9159691}}]},
                    {Seq:2,Op:"talk",Departure:{Scenes:[14]},Sites:[{Kind:"npc",Scenes:[10],Clips:[10]}]},
                    {Seq:255,Op:"complete",Departure:{Scenes:[21]},Sites:[{Kind:"eobj",Scenes:[16],Clips:[16]}]}],
                    "missing indoor return");
                var source=q.Steps[1].Sites.Single();
                Require(q.Steps.Skip(2).All(s=>s.Departure is {Fade:true} gate && gate.Actor==source.Actor &&
                    gate.Instance==source.Instance && gate.Territory==source.Territory &&
                    gate.Move?.Pop==source.Move!.Pop && s.Sites.Single().Territory==source.Move!.Territory),
                    "changed return gate");
            }
            return report.HeldFrom;
        }

        public Evidence Run(Row q, Action<Evidence>? beforeClaim=null)
        {
            var ev=new Evidence(q);
            try
            {
                var def=quests.Find(q.Id);
                var marker=typeof(QuestDef).GetProperty("BatchRoute",BindingFlags.Instance|BindingFlags.NonPublic|BindingFlags.Public);
                Require(def!=null && def.IsTrial && marker?.GetValue(def) is true && def.Level==q.Level &&
                    def.Previous.SequenceEqual(q.Previous) && def.Steps.Select(a=>a.Seq).SequenceEqual(q.Steps.Select(s=>s.Seq)),
                    "unregistered or inconsistent definition");
                // The last contact advances immediately and clears its flag.
                // Check every binding before Visits splits and reverses the group.
                foreach(var group in q.Steps.Where(t=>t.Counter!=null))
                {
                    var stage=def?.Step(group.Seq);
                    var flags=def?.Vars?.At(group.Seq);
                    Require(stage!=null && stage.Qty==group.Sites.Length &&
                        stage.TodoCounter==(group.Counter=="" ? null : group.Counter) &&
                        (group.Op!="wait" || stage.Type=="wait-at-location" &&
                            stage.TargetNpcs.Order().SequenceEqual(group.Sites.Where(t=>t.Kind=="npc")
                                .Select(t=>t.Actor).Order()) &&
                            stage.TargetEobjPlacements.SetEquals(group.Sites.Where(t=>t.Kind=="eobj")
                                .Select(t=>(t.Actor,t.Instance)))) &&
                        (group.Op!="mixed" || stage.TargetNpcs.Order().SequenceEqual(
                            group.Sites.Where(t=>t.Kind=="npc").Select(t=>t.Actor).Order()) &&
                            stage.TargetEobjPlacements.SetEquals(group.Sites.Where(t=>t.Kind=="eobj")
                                .Select(t=>(t.Actor,t.Instance)))) &&
                        (group.Sites[0].Flag==null ? flags==null :
                            flags is {Actionable:true} && flags.Targets.Count==group.Sites.Length &&
                            group.Sites.All(t=>flags.Target(t.Actor) is {} markerForSite &&
                            markerForSite.Threshold==group.Sites.Count(peer=>peer.Flag==t.Flag) &&
                                markerForSite.Kind==t.Kind && markerForSite.Var==t.Flag)),"contact projection mismatch");
                }
                ev.Registered=true;
                var heldFrom=CheckRoute(q);
            var split=q.Steps.FirstOrDefault(t=>t.Op=="deliver" && t.Sites.Any(v=>v.TradeCount>0))?.Sites[0];
                var spending=q.Steps.SingleOrDefault(t=>t.Sites.Any(v=>v.ConsumeItem>0));
            var selection=q.Steps.SingleOrDefault(t=>t.Sites.Any(v=>v.SelectItem>0));
                q=Visits(q);
                ev.OfferMapServed=q.Steps[0].Sites.SingleOrDefault() is {} offer && world.Map(offer.Territory)!=null;

                for(int i=0;i<q.Steps.Length;i++)
                {
                    var s=q.Steps[i];
                    ev.StoppedAt=s.Seq;
                    ev.StoppedZone=s.Sites.FirstOrDefault()?.Territory;
                    if(s.Op=="blocked")
                    {
                        ev.Blocker="manifest/"+s.Block;
                        return ev;
                    }
                    if(s.Op is "kill" or "wild")
                    {
                        Require(i>0 && ev.Accepted && i+1<q.Steps.Length,"field without acceptance or next step");
                        ev.Blocker=Fight(q,s,q.Steps[i+1].Seq,ev);
                        if(ev.Blocker!=null) return ev;
                        continue;
                    }
                    var site=s.Sites.Single();
                    // Optional test-only observer. Keep the ordinary placement and all
                    // of the source quest's negative controls, claim and replay checks.
                    bool claiming=i==q.Steps.Length-1 && s.Op=="complete" && beforeClaim!=null;
                    if(claiming && s.Departure==null) beforeClaim!(ev);
                    if(i==0)
                    {
                        ev.Blocker=QualificationControls(q,ev,s);
                        if(ev.Blocker!=null) return ev;
                        Fresh(q);
                        foreach(int cfc in q.Clears) runs.AwardDutyClear(Operation(),cfc,0,0);
                    }
                    var directTransfer=s.Op=="arrival" && i>0 && q.Steps[i-1].Sites is [{Move:{} transfer}] &&
                        transfer.Territory==site.Territory && transfer.Pop==site.Instance;
                    if(directTransfer)
                        Require(Zone==site.Territory && ev.Progress[^1].Next==s.Seq,
                            "arrival must reuse the previous verified landing");
                    else if(s.Op=="arrival" && s.Departure==null && site.HalfHeight==0)
                    {
                        Require(i>0 && site.Territory!=Zone,"arrival must follow a zone change");
                        Deny(q,s,ev,"wrong-territory");
                    }
                    if(s.Op is "say" or "probe" || site.HalfHeight>0)
                    {
                        if(Place(site,true) is {} distant)
                        {
                            ev.Blocker=distant;
                            return ev;
                        }
                        Deny(q,s,ev,"outside-range");
                    }
                    if (q.Id==68020 && s.Seq==255) VerifyRubyLoan(q,s,ev);
                    else ev.Blocker=s.Departure!=null ? FromContact(q,s,ev) : directTransfer ? null : Place(site);
                    if(ev.Blocker!=null) return ev;
                    // A gate must actually be used. Test the shared issuer only from
                    // the position verified after travel; never stage an early arrival.
                    if(claiming && s.Departure!=null) beforeClaim!(ev);
                    if(q.Id==68840 && s.Seq is 2 or 3) CheckLender(q,s,ev);
                    if(s.Op=="arrival")
                    {
                        if (site.HalfHeight>0)
                        {
                            var bound = Cylinder(site);
                            Require(bound.Within(Feet) && bound.Within(site.Point) &&
                                !bound.Within(site.Point+Vector3.UnitY*(site.HalfHeight+.25f)) &&
                                !bound.Within(site.Point-Vector3.UnitY*(site.HalfHeight+.25f)) &&
                                !bound.Within(site.Point+Vector3.UnitZ*(site.Radius+.25f)), "event cylinder bounds");
                        }
                        Deny(q,s,ev,"wrong-listener",m=>m["arrival"]=site.HalfHeight>0 ? 5_020_000 : 5_000_000);
                        Deny(q,s,ev,"fake-object",m=>m["eobj"]=site.Actor);
                    }
                    if(i==0)
                    {
                        Qualify(q,ev,s);
                        if(Place(site,true) is {} problem)
                        {
                            ev.Blocker=problem;
                            return ev;
                        }
                        Deny(q,s,ev,"outside-range");
                        ev.Blocker=Place(site);
                        if(ev.Blocker!=null) return ev;
                    }
                    if(s.Op=="complete" && q.Id==69186)
                    {
                        Deny(q,s,ev,"missing-role");
                        Seed(q,68784);
                        ev.Seeded=ev.Seeded.Append(68784).ToArray();
                    }
                    // Reject the right scene at the wrong instance and cancellation.
                    Deny(q,s,ev,"wrong-instance",m=>m["instance"]=int.MaxValue);
                    Deny(q,s,ev,"cancelled",m=>m["result"]=0);
                    if(s.Op=="say")
                    {
                        Deny(q,s,ev,"wrong-channel",m=>m["channel"]=14);
                        Deny(q,s,ev,"wrong-bit",m=>m["sayBit"]=site.SayBit+1);
                        Deny(q,s,ev,"wrong-speech",m=>m["sayText"]="");
                        Deny(q,s,ev,"hint-instead",m=>{
                            m["scene"]=site.SayHint;
                            m["scenes"]=new JsonArray(site.SayHint);
                        });
                    }
                    if(s.Op=="probe")
                    {
                        Deny(q,s,ev,"wrong-tool",m=>m["probeItem"]=site.ProbeItem%1_000_000);
                        if(q.Id==68022)
                        {
                            var lampZone=Cylinder(site);
                            Require(lampZone.Within(site.Point+9*Vector3.UnitX) &&
                                !lampZone.Within(site.Point+9.01f*Vector3.UnitY) &&
                                !lampZone.Within(new Vector3(-210.528f,-197.694f,203.233f)),
                                "search hint substituted for the lamp radius");
                            Deny(q,s,ev,"wrong-tool",m=>m["probeItem"]=2002095);
                        }
                    }
                    if(site.Clips.Length>0) Deny(q,s,ev,"missing-clip",m=>m.Remove("cutsceneDone"));
                    if(s.Op=="complete" && q.Rewards.Optional.Length>0)
                    {
                        string? proof=null;
                        if(site.EventAction>0)
                        {
                            proof=BeginWait(q,s);
                            Thread.Sleep(checked(1000*MsqWaitTicket.DurationSeconds(site.EventAction)+30));
                        }
                        Deny(q,s,ev,"invalid-choice",m=>{
                            m["choice"]=q.Rewards.Optional.Length;
                            if(proof!=null) m["waitNonce"]=proof;
                        });
                    }
                    if(site.Move!=null)
                        Deny(q,s,ev,"client-landing",m=>m["move"]=site.Move.Pop);
                    if(s.Counter!=null)
                        Deny(q,s,ev,"fabricated-count",m=>m["count"]=5);
                    if(site.Flag!=null) Deny(q,s,ev,"forged-flag",m=>m["flag"]=site.Flag);
                    if(site.SelectItem>0)
                    {
                        Deny(q,s,ev,"missing-selection",m=>m.Remove("selectedItem"));
                        Deny(q,s,ev,"wrong-selection",m=>m["selectedItem"]=site.SelectItem+1);
                        Deny(q,s,ev,"forged-quantity",m=>m["selectCounter"]=site.SelectCounter);
                        Deny(q,s,ev,"incomplete-picker",m=>m["scenes"]=new JsonArray(site.SelectScene));
                    }
                    if(site.SnipeScene!=0)
                    {
                        Deny(q,s,ev,"missing-aim",m=>m.Remove("snipeDone"));
                        Deny(q,s,ev,"wrong-aim",m=>m["snipeDone"]=site.SnipeScene+1);
                        if(site.Move==null)
                        {
                            Require((s.Op=="interact" && site.Kind=="eobj" ||
                                s.Op=="talk" && site.Kind=="npc" && site.ConsumeItem>0) &&
                                site is {Fade:true,Clips:[]} && site.Scenes.Length==(site.SnipeAgain>0 ? 5 : 3)
                                && site.Scenes[1]==site.SnipeScene,"bad aim sequence");
                            if(site.SnipeAgain>0)
                            {
                                Require(site.Scenes[3]==site.SnipeAgain,"bad second aim");
                                Deny(q,s,ev,"one-aim",m=>m["snipeDone"]=site.SnipeScene);
                                Deny(q,s,ev,"reverse-aims",m=>m["snipeDone"]=new JsonArray(site.SnipeAgain,site.SnipeScene));
                            }
                            if(site.ConsumeItem>0)
                                Deny(q,s,ev,"forged-holding",m=>m["consumeItem"]=site.ConsumeItem);
                            Deny(q,s,ev,"wrong-contact-scene",m=>m["scenes"]=new JsonArray(site.Scenes[0],site.Scenes[^1]));
                        }
                    }
                    if(s.Counter!=null && q.Steps.FirstOrDefault(t=>t.Seq==s.Seq && t.Op!=s.Op) is {} opposite)
                        DenyMixedContact(q,s,opposite,ev);
                    if(!UseWaterRoute(site) && s.Op=="wait" && s.Counter!=null && !q.Steps.Take(i).Any(t=>t.Seq==s.Seq && t.Op=="wait") &&
                        q.Steps.Skip(i+1).FirstOrDefault(t=>t.Seq==s.Seq && t.Op=="wait") is {} otherWait)
                    {
                        ev.Blocker=SwitchWait(q,s,otherWait,ev);
                        if(ev.Blocker!=null) return ev;
                    }
                    if(s.Op=="deliver" || s.Op=="complete" && site.TradeItem>0)
                    {
                        if(q.Id==68022) Deny(q,s,ev,"wrong-item",m=>m["eventItem"]=2002243);
                        Require(site.TradeItem is >=2_000_000 and <3_000_000 && site.Kind=="npc" &&
                            (s.Op=="complete" ? s.Seq==255 && (site.TradeItems!=null || heldFrom>0 && (!site.Fade || site.Scenes.Length==2)) :
                                site.Scenes.Length is 2 or 3 && (site.Clips.SequenceEqual(site.Scenes.Skip(2)) ||
                                    !site.Fade && site.Scenes.Length==2 && site.Clips.SequenceEqual(site.Scenes[1..]))),
                            "bad trade fixture");
                        Deny(q,s,ev,"wrong-recipient",m=>m["npc"]=site.Actor+1);
                        Deny(q,s,ev,"short-handover",m=>m["scenes"]=new JsonArray(site.Scenes[1]));
                        Deny(q,s,ev,"missing-item",m=>m.Remove("eventItem"));
                        Deny(q,s,ev,"wrong-item",m=>m["eventItem"]=site.TradeItems is [_,var second] ? second : site.TradeItem+1);
                        Deny(q,s,ev,"missing-confirm",m=>m.Remove("tradeResult"));
                        Deny(q,s,ev,"trade-cancel",m=>m["tradeResult"]=0);
                        Deny(q,s,ev,"fabricated-count",m=>m["count"]=2);
                        if(s.Op=="complete")
                        {
                            Deny(q,s,ev,"forged-holding",m=>m["heldFrom"]=site.HeldFrom);
                            Deny(q,s,ev,"invalid-choice",m=>m.Remove("choice"));
                        }
                        if(site.TradeItems is {} trades)
                            Deny(q,s,ev,"forged-trade-list",m=>m["tradeItems"]=JsonSerializer.SerializeToNode(trades));
                        else
                            Require(runs.GetQuestSnapshot(Operation()).Active.Single(e=>e.Quest==q.Id)
                                .Counters.GetValueOrDefault(site.TradeCounter??"UI8BH")==(site.TradeCount==0
                                ? q.Steps.Skip(i).Count(t=>t.Seq==s.Seq)
                                : q.Steps.Skip(i).Sum(t=>t.Sites.Single().TradeCount)),
                                "trade refusal changed held items");
                    }
                    var old=Read();
                    Require(old.ClientQuests!.Active.GetValueOrDefault(q.Id)?.Seq==(i==0?null:(int?)s.Seq)
                        && !old.ClientQuests.Completed.Contains(q.Id) && !old.RewardedQuestIds.Contains(q.Id),
                        "unexpected stage before action");
                    if(site.Move!=null && s.Op is "accept" or "deliver")
                    {
                        Require(site.Kind=="npc" && (site.Clips.SequenceEqual(site.Scenes[^1..]) ||
                            (s.Op=="accept" && site.Scenes is [0,1] ||
                             s.Op=="deliver" && site.TradeCount>0 && site.Scenes.Length==2 &&
                             site.Scenes[1]==site.Scenes[0]+1 && s.Counter==null) &&
                            site.Fade && site.Clips.Length==0 &&
                            site.Move.Territory!=site.Territory),"invalid movement after offer or delivery");
                        Deny(q,s,ev,"failed-landing");
                    }
                    if (q.Id==68020 && s.Seq==1 && Environment.GetEnvironmentVariable("OF_DIVE")=="1")
                    {
                        var map613=fields.Territories[613].Map;
                        Require(!map613.Pops.ContainsKey(6841288) && !map613.Exits.Any(x=>
                            x.InstanceId is 7010177 or 7010178 or 6903732 or 6903733 or 6904130 or 6904131),
                            "quest marker escaped into public travel");
                        Deny(q,s,ev,"failed-landing");
                        CheckLessonSync(false);
                    }
                    var here=Feet;
                    var distance=Math.Round(Vector3.Distance(site.Point,here),3);
                    if (q.Id == 68069 && s.Op == "complete")
                    {
                        var before = runs.ReadFlightProgress(Bridge.Owner, Id, 612);
                        Require(before is { SetRow:7, VerifiedMainQuests:0 } && !before.VerifiedQuestIds.Contains(q.Id),
                            "current before payment");
                    }
                    var result=SendStage(q,s,ev,out var waitNonce);
                    var fresh=Read();
                    if((bool?)result["accepted"]!=true)
                    {
                        Require((bool?)result["accepted"]==false && result["reward"]==null && Ledger(old)==Ledger(fresh),
                            "refusal changed ledger");
                        ev.Blocker="host/"+Reason(result);
                        return ev;
                    }
                    if(q.Id==68840) AfterLoan(s);
                    if(q.Id==68020 && s.Seq==1) CheckRayReply(result,true);
                    if(site.Move!=null) VerifyLanding(s,ev);
                    if(i==0) ev.Accepted=true;
                    int? next=i+1<q.Steps.Length?q.Steps[i+1].Seq:null;
                    if(next!=null)
                    {
                        Require((int?)result["entry"]?["seq"]==next && result["reward"]==null &&
                            (bool?)result["completeFlag"]!=true && fresh.ClientQuests!.Active[q.Id].Seq==next &&
                            !fresh.ClientQuests.Completed.Contains(q.Id) && !fresh.RewardedQuestIds.Contains(q.Id) &&
                            fresh.Gil==old.Gil && Lifetime(fresh)==Lifetime(old),"journal or early reward");
                        if(q.Id==69929)
                        {
                            int held=next==6 ? 1 : 0;
                            var raw=fresh.ClientQuests!.Active[q.Id];
                            var image=runs.GetQuestSnapshot(Operation()).Active.Single(e=>e.Quest==q.Id);
                            Require((raw.VarBytes()[2]&15)==held && raw.Counters.GetValueOrDefault("UI8CL")==held &&
                                (image.Vars[2]&15)==held && image.Counters.GetValueOrDefault("UI8CL")==held &&
                                ((int?)result["entry"]?["counters"]?["UI8CL"]??0)==held &&
                                ((int)result["entry"]!["vars"]![2]! & 15)==held,
                                "binding chain outside survey stage");
                        }
                    }
                    else Payout(q,ev,result,old,fresh);
                    ev.Progress.Add(new(s.Seq,s.Op,site.Territory,site.Instance,next,distance,site.Scenes,[here.X,here.Y,here.Z],lastWalk));
                    if(s.Counter!=null) VerifyContacts(q,s,i,result,fresh,next==s.Seq);
                    if(q.Steps.Any(t=>t.Op=="probe") && next.HasValue)
                        VerifyHandover(q.Id,result,old,fresh,q.Id==68022 && next==3 ? 0 : 1,
                            q.Id==68022 && next>=3 ? 1 : 0);
                    if(split!=null && next is int num && num>=split.HeldFrom &&
                        (site.TradeCount>0 || q.Steps.Skip(i+1).Any(t=>t.Sites[0].TradeCount>0)))
                        VerifySplit(q,i+1,result,old,fresh);
                    else if(s.Op=="deliver" || (next!=null && q.Steps[i+1].Op=="deliver"))
                        VerifyHandover(q.Id,result,old,fresh,q.Steps.Skip(i+1).Count(t=>t.Op=="deliver"));
                    if(spending!=null && next is int activeSeq)
                        VerifyHandover(q.Id,result,old,fresh,activeSeq<=spending.Seq ? 1 : 0);
                    if(selection!=null && next is int activePick)
                    {
                        var pick=selection.Sites[0];
                        var left=activePick>=pick.SelectFrom && activePick<=selection.Seq ?
                            q.Steps.Skip(i+1).Count(v=>v.Seq==selection.Seq) : 0;
                        var log=runs.GetQuestSnapshot(Operation()).Active.Single(e=>e.Quest==q.Id);
                        Require(log.Counters.GetValueOrDefault(pick.SelectCounter!)==left &&
                            ((int?)result["entry"]?["counters"]?[pick.SelectCounter!]??0)==left &&
                            (log.Vars[pick.SelectCounter=="UI8CH"?2:1]>>4)==left &&
                            JsonSerializer.Serialize(old.ClientInventory)==JsonSerializer.Serialize(fresh.ClientInventory),
                            "wrong selection balance or physical inventory change");
                    }
                    if(q.Id==65965 && next==255)
                        Require(fresh.ClientQuests!.Active[q.Id].OathWitnessed,"missing event-object receipt");
                    if(heldFrom>0 && (q.Id!=68022 || next==null))
                    {
                        if(next is int seq)
                        {
                            var report=q.Steps[^1].Sites.Single();
                            if(s.Counter==null)
                                VerifyHandover(q.Id,result,old,fresh,seq<heldFrom ? 0 :
                                    seq==report.CollectSeq ? report.CollectStart : Math.Max(report.TradeCount,1));
                            else Require(JsonSerializer.Serialize(old.ClientInventory)==JsonSerializer.Serialize(fresh.ClientInventory),
                                "contact changed physical inventory");
                        }
                        else Require(!runs.GetQuestSnapshot(Operation()).Active.Any(e=>e.Quest==q.Id) &&
                            fresh.ClientInventory?.All().Any(e=>e.Stack.ItemId==site.EventItem)!=true,
                            "report item survived completion");
                    }
                    // Replay from the original source too. A distance refusal
                    // alone does not prove protection against double payment.
                    if(site.Move!=null)
                    {
                        // A scripted landing can remain inside its own event volume.
                        // In that case the journal must block replay even at the destination.
                        if(Zone==site.Territory && site.HalfHeight>0 && Cylinder(site).Within(Feet))
                            Deny(q,s,ev,"repeat-stage");
                        else if(Zone!=site.Territory || site.HalfHeight>0 || Vector3.DistanceSquared(Feet,site.Point)>36)
                            Deny(q,s,ev,"replayed-move");
                        // Keep the real landing until the next EnterTerritory has
                        // completed. Test the old departure from its source afterwards.
                        if(i+1<q.Steps.Length && q.Steps[i+1] is {Op:"arrival", Sites:[var nextSite]} &&
                            nextSite.Territory==site.Move.Territory && nextSite.Instance==site.Move.Pop)
                        {
                            lastWalk=0;
                            continue;
                        }
                        // Retain the verified underwater landing. Revisit the dry source after surfacing.
                        if(site.Move.Pop is 8952282 or 6841288 && fields.IsRubyDiving(Id)) continue;
                        Require(PlaceDry(site)==null,"unable to revisit original site");
                        if(q.Id==69951 && s.Seq==4 && UseWaterRoute(site))
                        {
                            var source=q.Steps.Single(t=>t.Seq==1);
                            Require(PlaceDry(source.Sites.Single())==null,"cannot revisit original dive site");
                            Deny(q,source,ev,"repeat-stage");
                            Require(PlaceDry(site)==null,"cannot return to shore contact");
                        }
                    }
                    Deny(q,s,ev,next==null?"repeat-claim":next==s.Seq?"repeat-contact":"repeat-stage",
                        waitNonce==null ? null : m=>m["waitNonce"]=waitNonce);
                    if(directTransfer)
                    {
                        var from=q.Steps[i-1];
                        Require(PlaceDry(from.Sites.Single())==null,"cannot revisit original departure");
                        Deny(q,from,ev,"repeat-stage");
                        Deny(q,s,ev,"wrong-territory");
                    }
                    if(s.Op=="wait" && next==s.Seq) Deny(q,s,ev,"repeat-wait-begin",begin:true);
                    if(!UseWaterRoute(site) && next==s.Seq && s.Counter!=null && q.Steps[i-1].Seq!=s.Seq)
                        RelogContact(q,s,result,ev);
                    if(next==null)
                    {
                        ev.ClaimReplayRejected=true;
                        if(q.Id==68020)
                        {
                            var settled=Ledger(Read());
                            RelogFixture();
                            CheckLessonSync(true);
                            Require(Ledger(Read())==settled,"relogin changed water settlement");
                        }
                        if(ExpectedEmote(q) is {} reward)
                        {
                            var before=Ledger(Read());
                            RelogFixture();
                            var owned=runs.ReadCollection(Operation()).RewardEmotes;
                            Require(Ledger(Read())==before && owned.Count==1 && owned.GetValueOrDefault(reward.Id)==reward.Link,
                                "reward emote or settlement lost on login");
                            Console.WriteLine($"MSQ RELOGIN quest={q.Id} emote={reward.Id} ledger=unchanged");
                        }
                    }
                }
                ev.StoppedAt=null;
                ev.StoppedZone=null;
            }
            catch(Exception err)
            {
                var cause=err.GetBaseException();
                ev.Fault=cause is InvalidDataException && cause.Message.Length<=96
                    ? cause.Message : cause.GetType().Name;
                Console.WriteLine("FAULT "+q.Id+": "+cause);
            }
            return ev;
        }
    }
}
