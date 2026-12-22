"""Tests each chat model with ONE tiny request and prints which work on your
free key. Ends with a ready-to-paste MODELS= line."""
import os, re, time
from dotenv import load_dotenv
from groq import Groq

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))
SKIP = ("whisper", "tts", "guard", "orpheus", "embed", "compound", "safeguard", "playai")

ids = [m.id for m in client.models.list().data if not any(w in m.id.lower() for w in SKIP)]
ids.sort(key=lambda n: not ("instant" in n or "8b" in n))
print(f"Testing {len(ids)} models...\n")
working = []
for n in ids:
    try:
        client.chat.completions.create(
            model=n, max_tokens=5,
            messages=[{"role": "user", "content": "Reply with the word OK"}])
        print(f"WORKS   {n}")
        working.append(n)
    except Exception as e:
        print(f"FAILS   {n}  ->  {re.sub(chr(10), ' ', str(e))[:140]}")
    time.sleep(2)
print()
if working:
    print("Paste this line into your .env file:\n\nMODELS=" + ",".join(working[:4]))
else:
    print("Nothing worked. Read the reasons above.")
