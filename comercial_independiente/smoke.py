"""Synthetic fixtures only, no commercial campaign or external calls."""
import hashlib
import tempfile
from pathlib import Path
from PIL import Image
from test_plan import Tests
from render import render
with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    c=Tests().campaign()
    c["render_authorized"]=True
    c["test_fixture"]=True
    c["scene_assets"]=[]
    for i in range(6):
        f=root/f"{i}.png"
        Image.new("RGB",(640,360),(20+i*20,50,100)).save(f)
        a=dict(file=f.name,sha256=hashlib.sha256(f.read_bytes()).hexdigest(),approved=True,reviewed=True,rights_ref="TEST",brand="FICTICIO",source="https://example.com/"+str(max(0,i-4)))
        c["scene_assets"].append(a)
    render(c,root,root/"out")
    assert (root/"out/draft.mp4").stat().st_size>0
    assert (root/"out/report.json").exists()
