#!/usr/bin/env bash
set -euo pipefail
modo="${1:?modo pull o push}"
registro="${MEDIA_QA_QUARANTINE_DIR:?registro obligatorio}"
ref=media-quarantine-registry
git fetch origin "refs/heads/$ref"
tmp=$(mktemp -d)
trap 'git worktree remove --force "$tmp" >/dev/null 2>&1 || true; rmdir "$tmp" 2>/dev/null || true' EXIT
git worktree add --detach "$tmp" FETCH_HEAD
mkdir -p "$registro"
python - "$modo" "$registro" "$tmp/.media_quarantine" <<'PY'
import json, re, sys
from pathlib import Path
modo, local, remoto = sys.argv[1:]
origen, destino = map(Path, (remoto, local) if modo == "pull" else (local, remoto))
if modo not in ("pull", "push") or not origen.is_dir() or not destino.is_dir():
    raise SystemExit("Registro inválido")
for p in origen.glob("*.json"):
    if p.is_symlink() or not re.fullmatch(r"[a-f0-9]{64}\.json", p.name):
        raise SystemExit("Nombre inválido")
    d = json.loads(p.read_text())
    if d.get("sha256") != p.stem:
        raise SystemExit("Hash inválido")
    q = destino / p.name
    if not q.exists():
        q.write_text(json.dumps({"sha256": p.stem, "motivo": "Bloqueo de seguridad"}, sort_keys=True))
PY
if [[ "$modo" == push ]]; then
    git -C "$tmp" add -- .media_quarantine
    if ! git -C "$tmp" diff --cached --quiet; then
        git -C "$tmp" -c user.name=media-qa -c user.email=media-qa@users.noreply.github.com commit -m "security: registrar cuarentena multimedia"
        for intento in 1 2 3 4 5; do
            if git -C "$tmp" push origin "HEAD:refs/heads/$ref"; then exit 0; fi
            git -C "$tmp" fetch origin "refs/heads/$ref"
            git -C "$tmp" rebase FETCH_HEAD
        done
        exit 1
    fi
fi
