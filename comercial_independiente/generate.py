"""Orchestrate a private campaign into a quarantined review package."""
import base64
import json
import os
import sys
from pathlib import Path
from render import render
from detectors import inspect
from report_auth import sign

def main():
    campaign=Path(sys.argv[1])
    root=Path(sys.argv[2])
    out=Path(sys.argv[3]).resolve()
    c=json.loads(campaign.read_text())
    c["voice_model"]="voz/es_ES-sharvard-medium.onnx"
    c["test_fixture"]=False
    key=base64.b64decode(os.environ["COMMERCIAL_REPORT_KEY"],validate=True)
    if len(key)<32:
        raise ValueError("Invalid report key")
    render(c,root,out)
    # Derive timeline from actual rendered subtitle timestamps.
    def seconds(s):
        h,m,s=s.replace(",",".").split(":")
        return int(h)*3600+int(m)*60+float(s)
    blocks=(out/"subtitles.srt").read_text().strip().split("\n\n")
    labels=c["scene_labels"]
    if len(blocks)!=len(labels) or any(not isinstance(x,list) or not x for x in labels):
        raise ValueError("Missing scene labels")
    scenes=[]
    for b,l in zip(blocks,labels):
        a,z=b.splitlines()[1].split(" --> ")
        scenes.append({"start":seconds(a),"end":seconds(z),"labels":l})
    report=inspect(out/"draft.mp4",scenes)
    (out/"visual_report_authenticated.json").write_text(json.dumps(sign(report,out/"draft.mp4",key),ensure_ascii=False,indent=2))
if __name__=="__main__":
    main()
