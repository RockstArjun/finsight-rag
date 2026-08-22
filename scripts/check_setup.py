import httpx
import sys

print("\n=== FinSight Setup Check ===\n")
all_ok = True

# 1. Qdrant
try:
    r = httpx.get("http://localhost:6333/collections/finsight_filings")
    data = r.json()
    dims = data["result"]["config"]["params"]["vectors"]["size"]
    print(f"✅  Qdrant         — collection exists, vector size = {dims}")
    if dims != 1024:
        print(f"⚠️   Expected 1024 dims, got {dims} — recreate the collection")
        all_ok = False
except Exception as e:
    print(f"❌  Qdrant         — {e}")
    all_ok = False

# 2. Ollama running
try:
    r = httpx.get("http://localhost:11434/")
    print(f"✅  Ollama server  — running")
except Exception as e:
    print(f"❌  Ollama server  — {e}")
    all_ok = False

# 3. bge-m3 embedding
try:
    r = httpx.post("http://localhost:11434/api/embed",
                   json={"model": "bge-m3", "input": "test"},
                   timeout=30)
    dims = len(r.json()["embeddings"][0])
    print(f"✅  bge-m3         — embedding works, output dims = {dims}")
except Exception as e:
    print(f"❌  bge-m3         — {e}")
    all_ok = False

# 4. Generation model
try:
    r = httpx.post("http://localhost:11434/api/generate",
                   json={"model": "gemma4:12b-mlx", "prompt": "say hi", "stream": False},
                   timeout=60)
    reply = r.json()["response"][:40]
    print(f"✅  gemma4:12b-mlx — responds: '{reply}...'")
except Exception as e:
    print(f"❌  gemma4:12b-mlx — {e}")
    all_ok = False

# 5. data/raw folder
import os
raw_files = os.listdir("data/raw") if os.path.exists("data/raw") else []
pdfs = [f for f in raw_files if f.endswith(".pdf")]
html = [f for f in raw_files if f.endswith(".html")]
if pdfs:
    print(f"✅  data/raw/      — {len(pdfs)} PDF(s): {pdfs}")
elif html:
    print(f"✅  data/raw/      — {len(html)} PDF(s): {html}")
else:
    print(f"⚠️   data/raw/      — empty, add an Apple 10-K PDF here before ingestion")

print(f"\n{'✅  All systems go — ready to implement' if all_ok else '❌  Fix the errors above first'}\n")
