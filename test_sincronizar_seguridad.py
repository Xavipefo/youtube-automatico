import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().with_name("sincronizar_cuarentena.sh")

class Persistencia(unittest.TestCase):
    def test_persistencia_y_union(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            remoto = raiz / "remote.git"
            def git(*args, cwd=raiz):
                subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)
            git("init", "--bare", str(remoto))
            a = raiz / "a"
            git("clone", str(remoto), str(a))
            git("switch", "-c", "media-quarantine-registry", cwd=a)
            git("config", "user.name", "test", cwd=a)
            git("config", "user.email", "test@example.invalid", cwd=a)
            (a / ".media_quarantine").mkdir()
            (a / ".media_quarantine/README.md").write_text("registro")
            git("add", ".", cwd=a)
            git("commit", "-m", "init", cwd=a)
            git("push", "origin", "HEAD", cwd=a)
            b = raiz / "b"
            git("clone", "-b", "media-quarantine-registry", str(remoto), str(b))
            def sync(repo, modo):
                subprocess.run(["bash", str(SCRIPT), modo], cwd=repo, check=True,
                    env=dict(os.environ, MEDIA_QA_QUARANTINE_DIR=str(repo / "local")), capture_output=True)
            for repo, digest in ((a, "a"*64), (b, "b"*64)):
                sync(repo, "pull")
                (repo / "local" / (digest+".json")).write_text(json.dumps({"sha256":digest}))
            sync(a, "push")
            sync(b, "push")
            sync(a, "pull")
            sync(b, "pull")
            for repo in (a,b):
                self.assertEqual({p.stem for p in (repo/"local").glob("*.json")}, {"a"*64,"b"*64})

if __name__ == "__main__":
    unittest.main()
