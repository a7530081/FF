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
        bool UseWaterRoute(Site site) =>
            (site is {Territory:957,Instance:8952283 or 8952284 or 8952288} && Id=="probe-69951" ||
             site is {Territory:813,Instance:8260365 or 8260366 or 8260367 or 7937220} && Id=="probe-69304") &&
            Environment.GetEnvironmentVariable("OF_DIVE")=="1";

        // Only the ground legs are assisted. Never stage a submerged objective
        // or replace a rejected swimming step with a new position fixture.
        string? WaterApproach(Site site,bool far)
        {
            if(!UseWaterRoute(site) || far) return "water-unexpected-approach";
            int zone=site.Territory, quest=zone==957 ? 69951 : 69304;
            string prefix=$"water{zone}-";
            var actor=Id;
            var character=Read();
            if(character.ClientQuests is not {} log || !log.Active.TryGetValue(quest,out var entry))
                return prefix+"quest-inactive";
            var seq=entry.Seq;
            if(site.Instance==7937220 && seq==2) return PlaceDry(site,far);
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
                        if(!(Vector3.Distance(actual,next)<.005f)) return prefix+$"step-refused/{i}";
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
                if(!Mode(true) || Ledger(Read())!=ledger) return prefix+"dive-side-effect";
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
                if(Ledger(Read())!=ledger) return prefix+"exit-changed-ledger";

                // Exclude the vertical transition, shore snap and overland
                // placement from the distance covered by position reports.
                Console.WriteLine($"MSQ WATER quest={quest} seq={seq} shore={Feet} assisted-land-to={site.Instance}");
                if(PlaceDry(site,far) is {} dry) return prefix+"land/"+dry;
                lastWalk=Math.Round(lastWalk+metres,3);
                return null;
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

                // Visits reverses the three seq 3 contacts. The first arrival
                // is on the surveyed dry ramp, never above an underwater EObj.
                switch(seq,site.Instance)
                {
                    case (3,8260367):
                        if(diving(actor) || character.ClientTravel is {Swimming:true} or {Diving:true} ||
                            !mover.CanStandAt(bank)) return prefix+"invalid-entry";
                        if(arrive.Invoke(host,[813,(double)bank.X,(double)bank.Y,(double)bank.Z,0d,
                            "msq isolated island bank"]) is not true) return prefix+"bank-travel-refused";
                        host.Drain();
                        Ready();
                        Tick(1);
                        if(!Present() || !At(bank,.05f) || !mover.CanStandAt(Feet)) return prefix+"invalid-bank";
                        Console.WriteLine($"MSQ WATER quest={quest} seq=3 assisted-land-to-bank={Feet}");
                        if(Water("swim") is {} swim) return swim;
                        if(!At(ramp)) return prefix+"invalid-ramp";
                        if(Swim(false,corner,opening) is {} approach) return approach;
                        if(Water("dive") is {} dive) return dive;
                        if(!At(deep)) return prefix+"invalid-dive";
                        return Swim(true,c) ?? Submerged(1.88f);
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
