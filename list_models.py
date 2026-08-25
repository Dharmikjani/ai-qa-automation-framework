import os
import requests
from dotenv import load_dotenv

load_dotenv("c:\\Users\\Dell\\Downloads\\AIQA\\.env")

print("Checking Groq Models...")
groq_key = os.getenv("GROQ_API_KEY_1") or os.getenv("GROQ_API_KEY_2")
if groq_key:
    headers = {"Authorization": f"Bearer {groq_key}"}
    response = requests.get("https://api.groq.com/openai/v1/models", headers=headers)
    if response.status_code == 200:
        models = response.json().get("data", [])
        print("Available Groq Models:")
        for m in models:
            print(f"- {m['id']}")
    else:
        print(f"Groq API Error: {response.status_code} - {response.text}")
else:
    print("No Groq keys found.")

print("\nChecking Gemini Models...")
gemini_key = os.getenv("GEMINI_API_KEY_1") or os.getenv("GEMINI_API_KEY_2")
if gemini_key:
    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={gemini_key}"
    response = requests.get(url)
    if response.status_code == 200:
        models = response.json().get("models", [])
        print("Available Gemini Embedding Models:")
        for m in models:
            if "embedContent" in m.get("supportedGenerationMethods", []):
                print(f"- {m['name']} (Supports embedContent)")
    else:
        print(f"Gemini API Error: {response.status_code} - {response.text}")
else:
    print("No Gemini keys found.")
