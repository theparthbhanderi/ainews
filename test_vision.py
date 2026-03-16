import os
import requests
from dotenv import load_dotenv

load_dotenv("backend/.env")

headers = {"Authorization": f"Bearer {os.environ.get('OPENAI_API_KEY')}"}
resp = requests.get("https://api.groq.com/openai/v1/models", headers=headers)
data = resp.json()

for m in data.get("data", []):
    if "vision" in m["id"].lower():
        print(m["id"])
