
import os
import json
import urllib.request
import urllib.error

api_key = os.environ["GEMINI_API_KEY"]

prompt = """
Escribe un guion original para un YouTube Short
en español sobre una curiosidad científica.

Requisitos:
- Duración aproximada de 35 segundos.
- Entre 75 y 90 palabras.
- Comienza con una frase sorprendente.
- Explica un dato real y verificable.
- Utiliza un lenguaje sencillo.
- Termina con una pregunta interesante.
- Devuelve únicamente el texto narrado.
- No inventes datos científicos.
"""

url = (
    "https://generativelanguage.googleapis.com/"
    "v1beta/models/gemini-2.5-flash-lite:generateContent"
)

datos = {
    "contents": [
        {"parts": [{"text": prompt}]}
    ]
}

peticion = urllib.request.Request(
    url,
    data=json.dumps(datos).encode("utf-8"),
    headers={
        "Content-Type": "application/json",
        "x-goog-api-key": api_key
    },
    method="POST"
)

try:
    with urllib.request.urlopen(
        peticion, timeout=60
    ) as respuesta:
        resultado = json.load(respuesta)

    guion = resultado["candidates"][0]["content"]["parts"][0]["text"]

    os.makedirs("guiones", exist_ok=True)

    with open(
        "guiones/guion.txt", "w", encoding="utf-8"
    ) as archivo:
        archivo.write(guion)

    print("Guion generado correctamente:")
    print(guion)

except urllib.error.HTTPError as error:
    print("Error de Gemini:", error.code)
    print(error.read().decode("utf-8"))
    raise
