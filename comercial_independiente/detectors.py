"""Commercial detector adapters. Experimental; not a release certificate."""
import math
import tempfile
from pathlib import Path

class Detectors:
    def __init__(self):
        from auditoria_semantica_bv115 import Siglip, revisar
        from nudenet import NudeDetector
        self.semantic_model = Siglip()
        self.semantic_review = revisar
        self.nude = NudeDetector()

    def semantic(self, image, labels):
        return self.semantic_review(image, labels, self.semantic_model)

    def safety(self, image):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "frame.png"
            image.convert("RGB").save(p)
            detections = self.nude.detect(str(p))
        if not isinstance(detections, list):
            raise ValueError("Invalid detector output")
        for d in detections:
            if not isinstance(d.get("class"), str) or not math.isfinite(float(d["score"])) or not 0 <= float(d["score"]) <= 1:
                raise ValueError("Invalid detection")
        return {"detections": detections, "review_required": True, "certifies_safety": False}

def inspect(video, scenes):
    from visual_audit import audit
    detectors = Detectors()
    return audit(video, scenes, detectors.semantic, detectors.safety)
