using Reimagined.Runs;
using Reimagined.OriginalFront;
using System.Text.Json;
using System.Text.Json.Nodes;

// Both suites supply their own existing synthetic character and operation sequence.
internal static class CampReplay
{
    private static void Need(bool ok,string reason)
    {
        if(!ok) throw new InvalidDataException(reason);
    }

    internal static void ExchangeRun(string job,int index,Func<RunService> reopen,Func<Operation> Op,
        string root,Reimagined.Server.TerritoryCatalog manorMaps)
    {
        const int q=65808,desk=1005116,artisan=1001425;
        Environment.SetEnvironmentVariable("OF_QUEST_EXCHANGE","1");
        var s=reopen();
        var rooms=RoomWarpHost.Load(root,true);
        int zone=212;
        System.Numerics.Vector3 report=new(39.3147f,1.2148f,.823f), shop=new(115.156f,31.9f,-392.182f);
        var feet=report;
        QuestHost Bind()=>new(s,_=>Op(),Console.WriteLine){CurrentTerritory=()=>zone,FieldPosition=()=>feet};
        var host=Bind();
        void Reload(){s=reopen();host=Bind();}
        void Door(int row,int dest)
        {
            var door=rooms.Records.Single(x=>x.WarpRow==row);
            var state=new RoomWarpState(zone,door.Position,false,false,false,false,false,s.GetQuestSnapshot(Op()).Completed.ToHashSet());
            RoomWarpDecision Go(RoomWarpState st)=>rooms.Resolve(st,row,door.InstanceId,manorMaps);
            Need(!Go(state with {InCombat=true}).Ok,"combat door");
            if(row==131090) Need(!Go(state with {CompletedQuests=new HashSet<int>()}).Ok,"inner room gate");
            var result=Go(state);
            Need(result.Ok && result.Record!.DestTerritory==dest,"room "+row+" "+result.Reason);
            feet=door.Dest;
            zone=dest;
        }
        void Check(int seq,int outgoing,int returned,int confirmed)
        {
            var entry=JsonSerializer.SerializeToNode(host.Sync())!["active"]!.AsArray().Single(e=>(int)e!["quest"]! ==q)!;
            Need((int)entry["seq"]! ==seq && (int)entry["vars"]![1]! ==16*outgoing+returned &&
                (int?)entry["reportTradeConfirmed"]==confirmed,"exchange sync "+entry.ToJsonString());
        }
        JsonNode? reward=null;
        bool Send(int scene,int? item=null,int count=1,bool cancelled=false,int result=1,int? place=null,int choice=-1,int? play=null,int? extra=null)
        {
            var m=new JsonObject{["type"]="quest-op",["op"]=scene switch {0=>"accept",4=>"complete",_=>"hand-over"},
                ["questId"]=q,["seq"]=scene switch {0=>0,1=>1,_=>255},["npc"]=scene==1?artisan:desk,
                ["instance"]=place??(scene==1?2465082:4170055),["scene"]=play??scene,["cancelled"]=cancelled};
            if(scene==4) m["choice"]=choice;
            if(scene is 1 or 3)
            {
                m["raw"]=new JsonArray(result);
                if(extra.HasValue) m["result"]=extra.Value;
                m["items"]=new JsonArray(new JsonObject{["eventItemId"]=item??(scene==1?2000461:2000462),["count"]=count});
            }
            var reply=JsonSerializer.SerializeToNode(host.Handle(m));
            reward=reply?["reward"];
            return (bool?)reply?["accepted"]==true;
        }
        if(index==0)
        {
            foreach(var key in new[]{"OF_SCENES_NEW","OF_QUEST_REPORT_TRADE","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_VARS","OF_QUEST_VARS_SEED"})
            {
                Environment.SetEnvironmentVariable(key,key=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(!Send(0),"missing exchange requirement "+key);
                Environment.SetEnvironmentVariable(key,"1");
            }
        }
        Need(!Send(0,cancelled:true) && !Send(0,place:2465082) && Send(0) && !Send(0),"exchange accept");
        Reload();
        Check(1,1,0,0);
        Need(!Send(3) && !Send(4),"premature return");
        Door(131091,212);
        Door(131089,140);
        feet=shop;
        Need(!Send(1),"wrong territory");
        zone=141;
        feet=shop+new System.Numerics.Vector3(9,0,0);
        Need(!Send(1),"too far");
        feet=shop;
        Need(!Send(1,2000462) && !Send(1,count:2) && !Send(1,play:2) && !Send(1,result:0) &&
            !Send(1,extra:0) && !Send(1,cancelled:true),"refuse wrong exchange");
        Check(1,1,0,0);
        Need(Send(1) && !Send(1),"first handover once");
        Reload();
        Check(255,0,1,0);
        zone=140;
        Door(131088,212);
        Door(131090,212);
        feet=report;
        Need(!Send(4) && !Send(3,2000461) && !Send(3,count:2) && !Send(3,play:4) &&
            !Send(3,result:0) && !Send(3,cancelled:true),"refuse wrong return");
        Check(255,0,1,0);
        Need(Send(3) && !Send(3) && !Send(4,cancelled:true),"return once cancel reward");
        Reload();
        Check(255,0,0,desk);
        Need(!Send(3) && !Send(4,play:3) && !Send(4,choice:0),"no second turn-in or bogus choice");
        if(index%2==0) Reload();
        int Boxes()=>s.GetInventorySnapshot(Op()).Slots.Where(x=>x.ItemId==31329).Sum(x=>x.Quantity);
        int before=Boxes();
        long gilBefore=s.GetInventorySnapshot(Op()).Gil;
        Need(Send(4) && (long?)reward?["gil"]==215 && Boxes()==before+1,"exchange reward "+job);
        Reload();
        Need(!Send(4) && !Send(0) && Boxes()==before+1 && s.GetQuestSnapshot(Op()).Completed.Contains(q),"paid once");
        Need(s.GetInventorySnapshot(Op()).Gil==gilBefore+215,"exchange gil persisted "+job);
        Console.WriteLine($"PASS exchange {job} 2000461 -> 2000462, room gates, cancel, reload, 215 gil and 31329");
    }

    internal static void DisguiseRun(string job,int index,Func<RunService> reopen,Func<Operation> Op)
    {
        const int id=66110;
        var s=reopen();
        int zone=145;
        (int npc,int site,int seq,int scene,System.Numerics.Vector3 point)[] stops=[
            (1003929,3967311,0,0,new(-378.6526f,-55.7717f,106.7979f)),
            (1003947,3994670,1,2,new(-369.192f,-57.08f,140.0703f)),
            (1004325,4102245,1,5,new(-402.4567f,-57.0841f,131.8226f)),
            (1004327,4102248,1,8,new(-412.0263f,-48.1727f,102.6255f)),
            (1004506,4091628,1,11,new(-416.6237f,-54.1543f,96.4339f)),
            (1004556,4092796,1,14,new(-394.8577f,-57.3001f,173.3271f)),
            (1004324,4102241,2,19,new(-377.6485f,-55.7541f,108.1974f)),
            (1004330,4102255,3,20,new(-221.4508f,-30.0727f,200.1641f)),
            (1005116,4170055,255,24,new(39.3147f,1.2148f,.823f))];
        var feet=stops[0].point;
        QuestHost Bind()
        {
            s.EnableDisguiseTrial();
            return new QuestHost(s,_=>Op(),Console.WriteLine){DisguiseTrial=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet};
        }
        var host=Bind();
        void Reload(){s=reopen();host=Bind();}
        QuestEntry Active()=>s.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==id);
        JsonNode? reward=null;
        bool Send(int n,int? scene=null,bool cancel=false,int? site=null,int choice=-1)
        {
            var p=stops[n];
            var msg=new JsonObject{["type"]="quest-op",["op"]=n==0?"accept":n==8?"complete":"talk",["questId"]=id,
                ["seq"]=p.seq,["npc"]=p.npc,["instance"]=site??p.site,["scene"]=scene??p.scene,["choice"]=choice,["cancelled"]=cancel};
            var result=JsonSerializer.SerializeToNode(host.Handle(msg));
            reward=result?["reward"];
            return (bool?)result?["accepted"]==true;
        }
        SlotChange Find(int item)=>s.GetInventorySnapshot(Op()).Slots.Single(x=>x.ItemId==item);
        void Wear(int item,int slot)
        {
            var src=Find(item);
            var worn=s.GetInventorySnapshot(Op()).Slots.SingleOrDefault(x=>x.Container==1000 && x.Slot==slot)?.ItemId ?? 0;
            var move=s.InventoryOperate(Op(),new InventoryRequest(worn==0 ? "move" : "exchange",src.Container,src.Slot,
                SrcItem:item,DstContainer:1000,DstSlot:slot,DstItem:worn));
            Need(move.Result.Accepted,"wear outfit: "+move.Result.Reason);
        }
        void VerifyEquipmentReload()
        {
            var before=s.GetInventorySnapshot(Op());
            var progress=Active();
            Reload();
            var after=s.GetInventorySnapshot(Op());
            var saved=Active();
            Need(before.Gil==after.Gil && before.ItemLevel==after.ItemLevel &&
                before.Slots.OrderBy(x=>(x.Container,x.Slot)).SequenceEqual(after.Slots.OrderBy(x=>(x.Container,x.Slot))) &&
                progress.Seq==saved.Seq && progress.Counters.OrderBy(x=>x.Key).SequenceEqual(saved.Counters.OrderBy(x=>x.Key)),
                "equipment reload "+job);
        }
        void RemoveShirt()
        {
            var used=s.GetInventorySnapshot(Op()).Slots.Where(x=>x.ItemId!=0).Select(x=>(x.Container,x.Slot)).ToHashSet();
            var empty=InvContainers.Bags.SelectMany(bag=>Enumerable.Range(0,InvContainers.BagSize).Select(i=>(bag,i)))
                .First(cell=>!used.Contains(cell));
            Need(s.InventoryOperate(Op(),new InventoryRequest("move",1000,3,SrcItem:2995,
                DstContainer:empty.bag,DstSlot:empty.i)).Result.Accepted,"remove disguise");
        }
        Need(!Send(0,cancel:true) && !Send(0,site:4102241) && Send(0),"accept disguise");
        Need(reward?["loot"]?["changed"]?.AsArray().Select(x=>(int)x!["item"]!).Order().SequenceEqual([2995,3306])==true,
            "two inventory changes");
        Reload();
        Need(!Send(0) && Active().Seq==1 && Find(2995).Quantity==1 && Find(3306).Quantity==1,"no reissue");
        var order=Enumerable.Range(0,5).Select(i=>1+(4+index+i*(index%4+1))%5).ToArray();
        feet=stops[order[0]].point;
        Need(!Send(order[0]),"outfit only owned");
        Wear(2995,3);
        VerifyEquipmentReload();
        Need(!Send(order[0]),"no trousers");
        Wear(3306,6);
        VerifyEquipmentReload();
        int mask=0;
        for(int i=0;i<5;i++)
        {
            int n=order[i];
            feet=stops[n].point+new System.Numerics.Vector3(8,0,0);
            Need(!Send(n),"far interview");
            feet=stops[n].point;
            if(i==2)
            {
                RemoveShirt();
                VerifyEquipmentReload();
                Need(!Send(n),"shirt removed after reload");
                Wear(2995,3);
            }
            Need(!Send(n,stops[n].scene+2) && !Send(n,cancel:true) && Send(n),"interview "+n);
            mask|=1<<(n-1);
            if(i==1) Reload();
            Need(!Send(n),"repeat interview");
            var e=Active();
            Need(i==4 ? e.Seq==2 : e.Seq==1 && e.Counters["UI8AL"]==i+1 && e.Counters["campTalkMask"]==mask,"interview credit");
        }
        RemoveShirt();
        feet=stops[6].point;
        Need(Send(6),"briefing does not require outfit");
        feet=stops[7].point;
        Need(!Send(7,22) && !Send(7),"second meeting needs outfit");
        Wear(2995,3);
        Need(!Send(7,22) && !Send(7,cancel:true) && Send(7) && Active().Seq==255,"meeting");
        Reload();
        feet=stops[8].point;
        Need(!Send(8),"wrong territory");
        zone=212;
        long wallet=s.GetInventorySnapshot(Op()).Gil;
        Need(!Send(8,choice:0) && !Send(8,cancel:true) && Send(8) && (long?)reward?["gil"]==453,"report");
        Reload();
        Need(!Send(8) && s.GetQuestSnapshot(Op()).Completed.Contains(id),"one report");
        Reload();
        Need(s.GetInventorySnapshot(Op()).Gil==wallet+453 && Find(2995).Container==1000 &&
            Find(3306).Container==1000,"persisted payout and equipment "+job);
        Console.WriteLine($"PASS disguise {job} order={string.Join(",",order)} reload, outfit, interviews, report");
    }
}
