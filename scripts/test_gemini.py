"""Minimal test — no JSON mode, simplest possible call."""
import httpx

API_KEY = "AIzaSyCeUDxgfNKjTikmGua83UwLoxBFrm6R1_Q"

# Try the absolute simplest call possible
url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={API_KEY}"
payload = {
    "contents": [{"parts": [{"text": "Say hi"}]}]
}

print("Simplest possible test (gemini-1.5-flash, no JSON mode)...")
resp = httpx.post(url, json=payload, timeout=30)
print(f"Status: {resp.status_code}")
print(f"Response: {resp.text[:500]}")

# Also try gemini-2.0-flash-lite which has higher free limits
print("\n\n--- gemini-2.0-flash-lite ---")
url2 = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-lite:generateContent?key={API_KEY}"
resp2 = httpx.post(url2, json=payload, timeout=30)
print(f"Status: {resp2.status_code}")
print(f"Response: {resp2.text[:500]}")
