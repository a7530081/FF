"""Measure original and packed field imports in fresh Godot rendering processes."""
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import subprocess
import time
from PIL import Image

from prepare_job_trials import PROJECT,ENGINE


class ProcessMemoryCounters(ctypes.Structure):
    _fields_=[("cb",wintypes.DWORD),("pageFaultCount",wintypes.DWORD),
              ("peakWorkingSet",ctypes.c_size_t),("workingSet",ctypes.c_size_t),
              ("quotaPeakPaged",ctypes.c_size_t),("quotaPaged",ctypes.c_size_t),
              ("quotaPeakNonPaged",ctypes.c_size_t),("quotaNonPaged",ctypes.c_size_t),
              ("pagefile",ctypes.c_size_t),("peakPagefile",ctypes.c_size_t)]


def main():
    output=PROJECT/"state/test-work/packed-fields"
    output.mkdir(parents=True,exist_ok=True)
    get_memory=ctypes.WinDLL("psapi").GetProcessMemoryInfo
    get_memory.argtypes=[wintypes.HANDLE,ctypes.POINTER(ProcessMemoryCounters),wintypes.DWORD]
    entries=[]
    for zone in (134,140,148):
        cache=PROJECT/"state/conversion-cache/field-hunts"/str(zone)
        cfg=json.loads((cache/"field-build.json").read_text("utf-8"))
        result={"zone":zone,"placements":cfg["instanceCount"],"sourceModels":cfg["uniqueModels"],
                "surfaceTextures":cfg["uniqueTextures"],"nativeTextureResolution":cfg["textureLimit"] is None,
                "riverMaterials":len(cfg["rivers"]),"packedBytes":(cache/"field.scn").stat().st_size}
        for mode in ("raw","packed"):
            prefix=output/f"{zone}-{mode}"
            cli=[ENGINE/"godot/Godot_v4.7.2-stable_win64.exe","--path",PROJECT/"src/Reimagined.Client",
                 "--resolution","960x600","--position","-1800,-800","--audio-driver","Dummy","--log-file",
                 prefix.with_suffix(".log"),"--script",Path(__file__).with_name("check_packed_field.gd"),
                 "--",str(zone),mode,prefix]
            options={**os.environ,"APPDATA":str(ENGINE.parent/"client-user")}
            with subprocess.Popen(cli,env=options,creationflags=subprocess.CREATE_NO_WINDOW) as process:
                peak=0
                while process.poll() is None:
                    counters=ProcessMemoryCounters()
                    counters.cb=ctypes.sizeof(counters)
                    if get_memory(process._handle,ctypes.byref(counters),counters.cb):
                        peak=max(peak,counters.peakWorkingSet)
                    time.sleep(.045)
                if process.returncode:
                    raise RuntimeError(prefix.with_suffix(".log").read_text("utf-8",errors="replace")[-1800:])
            row=json.loads(prefix.with_suffix(".json").read_text("utf-8-sig"))
            assert row["instances"]==result["placements"] and row["reportedTextureBytes"]>0 and peak>100_000_000
            row["peakResidentBytes"]=peak
            result[mode]=row
            print(zone,mode,round(row["firstFrameMs"]),round(peak/1024**2),flush=True)
        entries.append(result)
    dest=PROJECT/"evidence/client/field"
    dest.mkdir(parents=True,exist_ok=True)
    sheet=Image.new("RGB",(1440,600))
    for i,zone in enumerate((134,140,148)):
        for j,mode in enumerate(("raw","packed")):
            with Image.open(output/f"{zone}-{mode}.png") as img:
                sheet.paste(img.resize((480,300),Image.Resampling.LANCZOS),(i*480,j*300))
    sheet.save(dest/"packed-landscapes.jpg",quality=90)
    report={"environment":"960x600 OpenGL compatibility on the reported GPU. One map per fresh process. OS disk cache was retained.",
            "measurement":"Wall clock from geometry load to first drawn frame. Process peak working set comes from the actual Windows renderer. Texture memory is the renderer-reported increment.",
            "contactSheet":"Upper row uses individual original model imports; lower row uses the packed map. Columns are 134, 140 and 148.",
            "areas":entries}
    (dest/"packed-landscapes.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n","utf-8")


if __name__=="__main__":
    main()
