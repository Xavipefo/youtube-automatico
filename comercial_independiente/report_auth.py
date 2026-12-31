"""Authenticated quarantine reports; never grants release permission."""
import hashlib
import hmac
import json
from pathlib import Path

def canonical(report):
    return json.dumps(report,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode("utf-8")

def digest(video):
    with Path(video).open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def sign(report, video, key):
    if len(key)<32:
        raise ValueError("Signing key must contain at least 32 bytes")
    if report.get("status")!="QUARANTINE" or report.get("publish") is not False:
        raise ValueError("Only quarantine reports may be signed")
    if report.get("video_sha256")!=digest(video):
        raise ValueError("Video hash mismatch")
    return {"report":report,"algorithm":"HMAC-SHA256","signature":hmac.new(key,canonical(report),hashlib.sha256).hexdigest()}

def verify(envelope, video, key):
    expected=sign(envelope["report"],video,key)
    if envelope.get("algorithm")!=expected["algorithm"] or not hmac.compare_digest(envelope["signature"],expected["signature"]):
        raise ValueError("Invalid report authentication")
    return True
