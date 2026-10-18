
import os
import json
import urllib.request

api_key = os.environ["GEMINI_API_KEY"]

url = "https://generativelanguage.googleapis.com/v1beta/models"

request = urllib.request.Request(
    url,
    headers={"x-goog-api-key": api_key}
)

with urllib.request.urlopen(request, timeout=30) as response:
    data = json.load(response)

for model in data.get("models", []):
    methods = model.get("supportedGenerationMethods", [])
    if "generateContent" in methods:
        print(model["name"])
