using System.Text.Json.Nodes;

internal static partial class Probe
{
    sealed partial class Session
    {
        static void CheckLoanFrame(JsonObject[] frames,int mount)
        {
            var riding=frames.Where(f=>(string?)f["type"] is "travel-result" or "travel-update").ToArray();
            Require(riding.Length==1 && (int?)riding[0]["mounted"]==mount &&
                (mount==0 ? (string?)riding[0]["type"]=="travel-update" :
                    (string?)riding[0]["op"]=="mount" && (bool?)riding[0]["accepted"]==true &&
                    (int?)riding[0]["order"]==-1 && (int?)riding[0]["unlockedMount"]==0),
                "missing or permanent mount update");
        }

        void AfterLoan(Stage stage)
        {
            var now=Read();
            int riding=stage.Seq is 1 or 2 ? 198 : 0;
            int leg=stage.Seq switch {1=>1,2=>2,3 or 4=>3,_=>0};
            Require((now.ClientTravel?.Mounted??0)==riding && now.ClientTravel?.Mounts.Contains(198)!=true &&
                (now.ClientQuests!.Active.GetValueOrDefault(68840)?.BatchRideLeg??0)==leg,
                "loan or delivery history mismatch");
            if(stage.Seq is 1 or 3) CheckLoanFrame(lastFrames,riding);
            if(stage.Seq is 2 or 3) Require(lastWalk>0,"riding range needs a real approach");
        }

        void CheckLender(Row q,Stage stage,Evidence ev)
        {
            var range=stage.Sites.Single();
            var issuer=stage.Seq==2 ? q.Steps[1].Sites.Single() with {Scenes=[5]} :
                new Site("npc",1028946,7921384,813,[-165.09f,5.762f,-80.53f],[12],[],false);
            var renew=new Stage(stage.Seq,"remount",[issuer],"");
            var before=Read();
            Require(before.ClientTravel?.Mounted==198 && before.ClientQuests!.Active[q.Id].Seq==stage.Seq,
                "loan lost before test");
            long ctx=++serial;
            var off=Act(new JsonObject {["type"]="travel-op",["ctx"]=ctx,["op"]="dismount",["onGround"]=true});
            Require(off.Any(r=>(string?)r["type"]=="travel-result" && (long?)r["ctx"]==ctx &&
                (bool?)r["accepted"]==true && (int?)r["mounted"]==0) && Read().ClientTravel?.Mounted==0,
                "dismount refused");
            Deny(q,stage,ev,"ride-required");
            Deny(q,stage,ev,"forged-ride",m=>m["mount"]=198);
            Require(Place(issuer,true)==null,"cannot stage distant lender");
            Deny(q,renew,ev,"outside-range");
            Require(Place(issuer)==null,"unreachable lender");
            Deny(q,renew,ev,"cancelled",m=>m["result"]=0);
            Deny(q,renew,ev,"wrong-instance",m=>m["instance"]=int.MaxValue);
            Deny(q,renew,ev,"wrong-contact-scene",m=>m["scene"]=0);
            var ack=Send(Request(q,renew));
            var fresh=Read();
            Require((bool?)ack["accepted"]==true && (int?)ack["entry"]?["seq"]==stage.Seq &&
                ack["reward"]==null && (bool?)ack["completeFlag"]!=true &&
                Ledger(before)==Ledger(fresh) && fresh.ClientTravel?.Mounted==198,
                "remount advanced, paid or changed the ledger");
            CheckLoanFrame(lastFrames,198);
            Deny(q,renew,ev,"already-mounted");
            Require(Place(range)==null && lastWalk>0 && Read().ClientTravel?.Mounted==198,
                "return to riding range failed");
            Console.WriteLine($"MSQ LOAN quest={q.Id} seq={stage.Seq} lender={issuer.Instance} "+
                $"scene={issuer.Scenes[0]} ledger=unchanged mount=198 walk={lastWalk:F3}");
        }
    }
}
