import json
import sys
from pathlib import Path
from datetime import date
from urllib.parse import urlparse

def require(ok, message):
    if not ok:
        raise ValueError(message)

def https(value):
    p = urlparse(value)
    return p.scheme == "https" and bool(p.hostname) and not p.username and not p.password

def plan(c):
    require(c["channel"] in ("PF", "DN", "AB"), "Canal inválido")
    require(c["format"] in ("short", "long"), "Formato inválido")
    require(c["approved"] is True and bool(c["approval_ref"]), "Campaña no autorizada")
    require(date.fromisoformat(c["expires"]) >= date.today(), "Permiso caducado")
    require(all(c["permissions"].get(k) is True for k in ("youtube", c["format"], "synthetic_voice", "affiliate", "product_assets")), "Permisos incompletos")
    require(https(c["affiliate_url"]), "Enlace inválido")
    require(bool(c["brand"].strip()) and bool(c["topic"].strip()), "Tema o marca vacíos")
    require(len(c["assets"]) >= 2, "Faltan recursos reales del producto")
    for a in c["assets"]:
        require(a["brand"] == c["brand"] and a["approved"] is True and https(a["source"]) and bool(a["rights_ref"]), "Recurso no autorizado")
    require(len(c["tips"]) >= 2 and all(isinstance(t,str) and t.strip() for t in c["tips"]), "Falta valor educativo")
    require(bool(c["claim_source"]) and https(c["claim_source"]), "Falta fuente de afirmaciones")
    require(bool(c["product_claim"].strip()), "Falta afirmación verificada")
    require(c.get("editorial_review") is True, "Falta revisión editorial")
    disclosure = "Publicidad. Este contenido incluye un enlace de afiliado; podemos recibir una comisión."
    cta = ("Consulta la información y las condiciones en el enlace de la descripción." if c["format"] == "long" else "Consulta el enlace de afiliado en el perfil del canal.")
    if c["format"] == "short":
        require(c.get("profile_link_verified") is True, "Enlace del perfil sin verificar")
    scenes = [{"type":"hook","narration":c["topic"],"visual":"contexto educativo"},{"type":"disclosure","narration":disclosure,"visual":"aviso visible"}]
    scenes += [{"type":"tip","narration":t,"visual":"ilustración contextual"} for t in c["tips"]]
    scenes += [{"type":"product","narration":c["brand"] + ": " + c["product_claim"],"visual":c["assets"][0]["source"]},{"type":"cta","narration":cta,"visual":c["assets"][1]["source"]}]
    return {"status":"editorial_only_not_publishable","channel":c["channel"],"format":c["format"],"title":c["topic"],"scenes":scenes,"description":disclosure+"\n"+c["affiliate_url"]+"\n"+c["topic"],"claim_source":c["claim_source"],"assets":c["assets"],"requires_paid_promotion_review":True,"publish":False}

if __name__ == "__main__":
    result = plan(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))
    Path(sys.argv[2]).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
