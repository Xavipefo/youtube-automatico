"""Download explicitly approved stock assets; no automatic rights approval."""
import hashlib
import io
import json
import sys
import urllib.request
from urllib.parse import urlparse
from pathlib import Path
from PIL import Image

HOSTS={"images.pexels.com","upload.wikimedia.org"}
LIMIT=15*1024*1024

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise ValueError("Redirect requires separate review")

def download(item, root):
    if item.get("approved") is not True or not item.get("rights_ref"):
        raise ValueError("Missing commercial rights review")
    u=urlparse(item["download_url"])
    if u.scheme!="https" or u.hostname not in HOSTS or u.username or u.password or u.port not in (None,443):
        raise ValueError("Unapproved media host")
    name=item["file"]
    if Path(name).name!=name or not name:
        raise ValueError("Invalid filename")
    opener=urllib.request.build_opener(NoRedirect())
    with opener.open(urllib.request.Request(u.geturl(),headers={"User-Agent":"CommercialMediaReview/1.0"}),timeout=30) as r:
        data=r.read(LIMIT+1)
    if len(data)>LIMIT:
        raise ValueError("Asset too large")
    with Image.open(io.BytesIO(data)) as im:
        if im.format not in ("JPEG","PNG","WEBP") or im.width*im.height>24000000:
            raise ValueError("Invalid image")
        im.verify()
    digest=hashlib.sha256(data).hexdigest()
    if item.get("sha256") and item["sha256"]!=digest:
        raise ValueError("Unexpected asset hash")
    with (root/name).open("xb") as f:
        f.write(data)
    return {**item,"sha256":digest,"reviewed":False}

if __name__=="__main__":
    items=json.loads(Path(sys.argv[1]).read_text())
    root=Path(sys.argv[2])
    root.mkdir(parents=True,exist_ok=False)
    results=[download(item,root) for item in items]
    (root/"download_manifest.json").write_text(json.dumps(results,indent=2))
