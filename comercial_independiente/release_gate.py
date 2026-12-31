"""No release until independently verified evidence exists. No uploader."""
import json
import sys
from pathlib import Path
def check(report):
    if report.get("status") != "RELEASE_APPROVED":
        raise ValueError("En cuarentena")
    # Release is intentionally disabled until a trusted signature verifier is configured.
    raise ValueError("Verificador de firma y publicación no configurados")
if __name__ == "__main__":
    check(json.loads(Path(sys.argv[1]).read_text()))
