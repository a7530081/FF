"""Exercise copy and join between two regular Godot processes after the HTTP promotion trials."""
import concurrent.futures
import contextlib
import ctypes
import json
import os
from pathlib import Path
import subprocess
import tempfile


@contextlib.contextmanager
def preserve_clipboard(directory):
    # Retain the pre-existing Windows data object, including nontext formats.
    # Leave a later user edit intact if our test code is no longer on the clipboard.
    ole = ctypes.windll.ole32
    user = ctypes.windll.user32
    kernel = ctypes.windll.kernel32
    data = ctypes.c_void_p()
    assert ole.OleInitialize(None) >= 0
    try:
        if user.CountClipboardFormats():
            assert ole.OleGetClipboard(ctypes.byref(data)) == 0
        yield
    finally:
        marker = directory/"copied"
        matches = False
        if marker.exists() and user.OpenClipboard(None):
            try:
                user.GetClipboardData.restype=ctypes.c_void_p
                kernel.GlobalLock.argtypes=[ctypes.c_void_p]
                kernel.GlobalLock.restype=ctypes.c_void_p
                kernel.GlobalUnlock.argtypes=[ctypes.c_void_p]
                handle=user.GetClipboardData(13)
                ptr=kernel.GlobalLock(handle) if handle else None
                if ptr:
                    matches=ctypes.wstring_at(ptr)==marker.read_text("utf-8").strip()
                    kernel.GlobalUnlock(handle)
            finally:
                user.CloseClipboard()
        if matches:
            assert ole.OleSetClipboard(data)==0
            if data: ole.OleFlushClipboard()
        if data:
            table=ctypes.cast(data,ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
            ctypes.WINFUNCTYPE(ctypes.c_ulong,ctypes.c_void_p)(table[2])(data)
        ole.OleUninitialize()


def run_clients(project, url, prepared):
    engine=project.parents[1]/"work/engine_route"
    exe=next((engine/"godot").glob("*console.exe"))
    script=Path(__file__).with_suffix(".gd").resolve()
    evidence=project/"evidence/client/party-invitation"
    evidence.mkdir(parents=True,exist_ok=True)
    jobs={job:(token,cid) for token,cid,_,job,_ in prepared}
    with tempfile.TemporaryDirectory(dir=project/"state/test-work",prefix="two-party-clients-") as tmp:
        directory=Path(tmp)
        def play(role,job):
            token,cid=jobs[job]
            setup=directory/(role+".json")
            setup.write_text(json.dumps(dict(token=token,id=cid,url=url,role=role,job=job,directory=str(directory),evidence=str(evidence))),"utf-8")
            appdata=engine.parent/"pi-ui"/role
            (appdata/"Godot/app_userdata/FFXIV Reimagined/shader_cache").mkdir(parents=True,exist_ok=True)
            result=subprocess.run([exe,"--windowed","--position","-1750,-960","--resolution","1440x900","--max-fps","50",
                "--audio-driver","Dummy","--path",project/"src/Reimagined.Client","--log-file",project/f"state/test-work/party-invite-{role}.log",
                "--script",script,"--",setup], env={**os.environ,"APPDATA":str(appdata)},
                creationflags=subprocess.CREATE_NO_WINDOW,capture_output=True,timeout=130)
            log=(result.stdout+result.stderr).decode("utf-8",errors="replace")
            assert result.returncode==0 and "ERROR:" not in log,(role,result.returncode,log[-2400:])
            return json.loads((directory/(role+".result")).read_text("utf-8"))
        with preserve_clipboard(directory),concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            futures=[pool.submit(play,"leader","WAR"),pool.submit(play,"guest","WHM")]
            leader,guest=[f.result() for f in futures]
        assert leader["partyId"]==guest["partyId"] and leader["realMembers"]==guest["realMembers"]==["WAR","WHM"]
        assert leader["characterId"]!=guest["characterId"] and leader["build"]=="war.foundation" and guest["build"]=="whm.foundation"
        (evidence/"check.json").write_text(json.dumps({"passed":True,"clients":[leader,guest]},ensure_ascii=False,indent=2),"utf-8")
