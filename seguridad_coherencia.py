"""Evaluación semántica local, conservadora; requiere calibración antes de producción."""
import math

class Coherencia:
    def __init__(self):
        from sentence_transformers import SentenceTransformer
        self.visual = SentenceTransformer("sentence-transformers/clip-ViT-B-32")
        self.texto = SentenceTransformer("sentence-transformers/clip-ViT-B-32-multilingual-v1")

    def evaluar(self, imagen, narracion):
        if not isinstance(narracion, str) or not narracion.strip():
            raise ValueError("Narración de escena ausente")
        from PIL import Image
        with Image.open(imagen) as im:
            a = self.visual.encode(im.convert("RGB"), normalize_embeddings=True)
        b = self.texto.encode(narracion, normalize_embeddings=True)
        score = float(a @ b)
        if not math.isfinite(score) or not -1.00001 <= score <= 1.00001:
            raise ValueError("Similitud inválida")
        return {"similitud": score, "relevante_para_narracion": score >= 0.30,
                "requiere_revision_humana": True}
