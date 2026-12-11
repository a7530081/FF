"""Hunt the second resident in every starter field through a disposable HTTP world."""
from concurrent.futures import ThreadPoolExecutor
import json
import math
from pathlib import Path
import socket
from tempfile import TemporaryDirectory
import time
from uuid import uuid4

from check_field_play import PROJECT,req,serve


def main():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1",0))
        url=f"http://127.0.0.1:{listener.getsockname()[1]}"
    with TemporaryDirectory(prefix="wildlife-",dir=PROJECT/"state/test-work") as folder, serve(url,folder):
        def hunt(spec):
            job,zone,name=spec
            token=req(url,"/api/session",{})["token"]
            cid=req(url,"/api/characters",{"jobId":job,"name":name,"requestId":uuid4().hex},token)["career"]["characterId"]
            def command(kind,args):
                reply=req(url,"/api/command",{"kind":kind,"characterId":cid,"requestId":uuid4().hex,"args":args},token)
                assert reply.get("accepted"),(kind,reply.get("reason"))
                return reply["state"]
            catalog=req(url,"/api/catalog",token=token)
            build=next(b["id"] for b in catalog["builds"] if job in b["jobIds"])
            local=command("field-enter",{"zoneId":zone})["field"]
            target=local["targets"][1]
            assert target["speciesIndex"]==1
            for _ in range(60):
                visitor=next(v for v in local["people"] if v["id"]==cid)
                dx,dz=target["x"]-visitor["x"],target["z"]-visitor["z"]
                distance=math.hypot(dx,dz)
                if distance<5.5: break
                local=command("field-move",{"x":dx/distance,"z":dz/distance})["field"]
                time.sleep(.1)
            command("field-move",{"x":0,"z":0})
            scene=command("field-hunt",{"index":1,"buildId":build})
            mob=scene["combat"]["enemies"][0]
            assert mob["name"]==name
            command("autocast",{"enabled":True})
            for _ in range(130):
                state=req(url,"/api/state?characterId="+cid,token=token)
                if state["character"]["run"]["phase"]!="active":break
                time.sleep(.15)
            assert state["character"]["run"]["phase"]=="completed"
            run_id=state["character"]["run"]["id"]
            returned=command("settle",{"runId":run_id})
            inventory=returned["character"]["career"]["inventory"]
            assert returned["location"]=="field" and inventory["item.5291"]==1
            assert command("settle",{"runId":run_id})["character"]["career"]["inventory"]==inventory
            material=next(i for i in catalog["nativeItems"] if i["id"]=="item.5291")
            assert material["name"]=="柔軟的粗皮" and material["iconId"]>0
            print(zone,name,"item.5291",flush=True)
            return {"zone":zone,"enemy":name,"model":mob["nativeModelPath"],"variant":mob["nativeMaterialVariant"],
                    "route":state["character"]["run"]["dungeonId"],"inventory":inventory,"materialIcon":material["iconId"],
                    "respawnBlocked":not returned["field"]["targets"][1]["available"]}

        with ThreadPoolExecutor(max_workers=3) as pool:
            proof=list(pool.map(hunt,[("MRD",134,"碼頭溝鼠"),("THM",140,"星點栗鼠"),("CNJ",148,"松鼠")]))
        (PROJECT/"evidence/client/field/wildlife-drops.json").write_text(json.dumps(proof,ensure_ascii=False,indent=2)+"\n","utf-8")


if __name__=="__main__":
    main()
