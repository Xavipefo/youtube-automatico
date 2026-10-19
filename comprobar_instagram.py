
import os
import requests

TOKEN = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "").strip()

if not TOKEN:
    raise RuntimeError(
        "No se ha encontrado INSTAGRAM_ACCESS_TOKEN."
    )

url = "https://graph.instagram.com/me"

respuesta = requests.get(
    url,
    params={
        "fields": "id,username,account_type",
        "access_token": TOKEN,
    },
    timeout=30,
)

datos = respuesta.json()

if not respuesta.ok:
    print("Error al consultar la cuenta de Instagram.")
    print(datos)
    raise RuntimeError("No se pudo verificar Instagram.")

print("Conexion con Instagram correcta.")
print("ID de Instagram:", datos.get("id"))
print("Usuario:", datos.get("username"))
print("Tipo de cuenta:", datos.get("account_type"))
