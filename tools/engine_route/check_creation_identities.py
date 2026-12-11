"""Check every TC creator identity against the real local authority and reload a legacy c0101 save."""
import argparse
import hashlib
import json
from pathlib import Path
import socket
import tempfile
from uuid import uuid4

import check_field_play as host


def remove_new_identity_fields(path):
    envelope = json.loads(path.read_text("utf-8"))
    data = json.loads(envelope["payload"])
    for career in data["careers"].values():
        for key in ("raceId","tribeId","gender"):
            career["appearance"].pop(key)
    # Only the disposable fixture is changed. Preserve the version and checksum format of a pre-identity save.
    payload = json.dumps(data,ensure_ascii=False,separators=(",",":"))
    envelope.update(payload=payload,sha256=hashlib.sha256(payload.encode()).hexdigest().upper())
    path.write_text(json.dumps(envelope,ensure_ascii=False), "utf-8")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server-dll",type=Path,default=host.DLL)
    host.DLL=parser.parse_args().server_dll.resolve()
    guide=json.loads((host.PROJECT/"config/characters/appearance.json").read_text("utf-8"))["identities"]
    menus=json.loads((host.PROJECT/"evidence/client/creation/tc-creation-identities.json").read_text("utf-8"))["menus"]
    assert len(guide)==32 and len({r["raceId"] for r in guide})==8 and len({r["tribeId"] for r in guide})==16
    assert len({r["modelRaceCode"] for r in guide})==18
    verified=[]
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        base="http://127.0.0.1:"+str(sock.getsockname()[1])
    with tempfile.TemporaryDirectory(dir=host.PROJECT/"state/test-work",prefix="creator-identities-") as directory:
        with host.serve(base,directory):
            token=host.req(base,"/api/session",{})["token"]
            def create(look, job="ARC"):
                return host.req(base,"/api/characters",{"requestId":uuid4().hex,"name":"捏角測試","jobId":job,"appearance":look},token)
            # This is the only body supported by pre-identity builds.
            old_request={"requestId":"pre-identity","name":"舊有角色","jobId":"ARC",
                         "appearance":{"modelRaceCode":"c0101","faceId":2,"hairId":3,"height":.36}}
            legacy=host.req(base,"/api/characters",old_request,token)["career"]
            assert [legacy["appearance"][key] for key in ("raceId","tribeId","gender")]==[1,1,0]
        remove_new_identity_fields(Path(directory)/"careers.json")
        with host.serve(base,directory):
            resumed=host.req(base,"/api/characters",old_request,token)["career"]
            assert resumed["characterId"]==legacy["characterId"] and resumed["appearance"]==legacy["appearance"]
            for identity,menu in zip(guide,menus):
                assert identity["sourceMenuId"]==menu["sourceMenuId"]
                face=(identity["faceIds"] or [menu["faces"][0]["id"]])[0]
                hair=next(h["id"] for h in menu["hairs"] if h["requiredFaceId"] in (0,face)
                          and (not identity["available"] or h["id"] in identity["hairIds"]))
                look={key:identity[key] for key in ("raceId","tribeId","gender","modelRaceCode")}
                look.update(faceId=face,hairId=hair)
                result=create(look)
                jobs=[]
                incompatible=0
                if identity["available"]:
                    saved=result["career"]["appearance"]
                    assert all(saved[k]==v for k,v in look.items())
                    jobs.append("ARC")
                    for job in ("THM","CNJ","MRD"):
                        career=create(look,job)["career"]
                        assert career["selectedJobId"]==job and career["appearance"]==saved
                        jobs.append(job)
                    for hair,required_face in identity["hairFaceRequirements"].items():
                        other=next((f for f in identity["faceIds"] if f!=required_face),None)
                        if other is not None:
                            assert create(dict(look,faceId=other,hairId=int(hair))).get("reason")=="appearance-asset-unavailable"
                            incompatible+=1
                else:
                    assert result.get("reason")=="appearance-asset-unavailable", (look,result)
                mismatch=dict(look,tribeId=3 if look["raceId"]==1 else 1)
                assert create(mismatch).get("reason")=="appearance-asset-unavailable"
                assert create(dict(look,gender=1-look["gender"])).get("reason")=="appearance-asset-unavailable"
                partial=dict(look)
                del partial["tribeId"]
                assert create(partial).get("reason")=="appearance-identity-incomplete"
                verified.append({"sourceMenuId":identity["sourceMenuId"],"nativeModel":look["modelRaceCode"],
                                 "selected":bool(identity["available"]),"jobs":jobs,
                                 "wrongFaceForHairRejected":incompatible,"crossRaceAndSexRejected":True})
            active=host.req(base,"/api/characters",token=token)["characters"]
            assert len(active)==sum(r["available"] for r in guide)*4+1
            saves={c["characterId"]:c["appearance"] for c in active}
        with host.serve(base,directory):
            active=host.req(base,"/api/characters",token=token)["characters"]
            assert {c["characterId"]:c["appearance"] for c in active}==saves
    report={"passed":True,"checked":verified,"legacyAppearanceAndCreateRetry":True,"allAppearancesSurvivedRestart":True,
            "available":sum(r["selected"] for r in verified),"sourceMenus":len(verified)}
    path=host.PROJECT/"evidence/client/creation/identity-authority.json"
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n","utf-8")
    print("PASS:",report["available"],"playable identities;",report["sourceMenus"],"creator menus and legacy re-entry")


if __name__=="__main__":
    main()
