"""Independent visual audit of rendered drafts. Never authorizes publication."""
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path
from PIL import Image

def audit(video, scenes, semantic, safety, interval=0.5):
    if not 0 < interval <= 0.5 or not scenes:
        raise ValueError("Invalid sampling or timeline")
    video=Path(video)
    results=[]
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(["ffmpeg","-v","error","-i",str(video),"-vf",f"fps={1/interval}","-start_number","0",str(Path(td)/"%08d.png")],check=True,timeout=600)
        frames=sorted(Path(td).glob("*.png"))
        if not frames:
            raise ValueError("No decoded frames")
        for i,p in enumerate(frames):
            t=(i+0.5)*interval
            scene=next((s for s in scenes if s["start"]<=t<s["end"]),None)
            if scene is None:
                raise ValueError("Frame outside timeline")
            with Image.open(p) as im:
                im=im.convert("RGB")
                sem=semantic(im,scene["labels"])
                safe=safety(im)
            results.append({"time":t,"semantic":sem,"safety":safe})
    return {"status":"QUARANTINE","publish":False,"video_sha256":hashlib.sha256(video.read_bytes()).hexdigest(),"sampling_seconds":interval,"frames":results,"pending":["calibrated detector validation","human review","signed release"]}
