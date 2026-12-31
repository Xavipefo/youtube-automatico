"""Real model integration smoke test with benign synthetic fixture."""
import subprocess
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw
from detectors import Detectors
from visual_audit import audit
from report_auth import sign, verify

with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    im=Image.new("RGB",(360,640),"white")
    ImageDraw.Draw(im).rectangle((90,180,270,460),fill="blue")
    im.save(root/"fixture.png")
    subprocess.run(["piper","--model","voz/es_ES-sharvard-medium.onnx","--output_file",str(root/"voice.wav")],input="Prueba técnica de narración y seguridad visual.",text=True,check=True,timeout=180)
    subprocess.run(["ffmpeg","-v","error","-loop","1","-i",str(root/"fixture.png"),"-i",str(root/"voice.wav"),"-t","2","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac",str(root/"draft.mp4")],check=True)
    d=Detectors()
    report=audit(root/"draft.mp4",[{"start":0,"end":2,"labels":["a blue rectangle on a white background"]}],d.semantic,d.safety)
    assert len(report["frames"])==4
    assert report["status"]=="QUARANTINE" and report["publish"] is False
    assert verify(sign(report,root/"draft.mp4",b"fixture-key-not-for-production!!123"),root/"draft.mp4",b"fixture-key-not-for-production!!123")
    print("Real model integration smoke passed; no safety certification.")
