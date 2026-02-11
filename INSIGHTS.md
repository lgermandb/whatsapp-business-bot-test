# 📝 Insights & Lessons Learned

## Project: AI-Powered WhatsApp Bot for Electronics Store

**Date:** February 9, 2026  
**Goal:** Transform a rigid state-machine WhatsApp bot into a natural, AI-powered conversational assistant.

---

## 🔑 Key Insights

### 1. AI SDK Deprecation is Real and Breaks Things

The `google-generativeai` Python SDK was **deprecated mid-project**. It showed a `FutureWarning` that all support has ended and users should switch to `google-genai`.

**Lesson learned:** Don't depend on vendor-specific AI SDKs. **Use direct REST API calls via `httpx`** instead. This is:
- Lighter (no extra dependencies)
- More stable (no SDK version issues)
- Easier to swap providers (just change the URL and payload)

> **Before:** `import google.generativeai as genai` (deprecated SDK)  
> **After:** `httpx.AsyncClient().post(url, json=payload)` (direct REST)

---

### 2. Free-Tier API Rate Limits Are Per-Account, Not Per-Key

Creating a new API key in **the same Google account** does NOT give you a fresh quota. The rate limit is tied to the Google account/billing account, not the individual key.

**What didn't work:**
- Creating a new API key in the same Google Cloud project
- Creating a new key in a different project under the same Google account
- Both keys returned `429 ResourceExhausted`

**What works:**
- Using a completely different Google account
- Setting up billing (pay-as-you-go removes the strict free tier limits)
- Using a different provider (e.g., **Groq** with separate quotas)

---

### 3. Multi-Provider Architecture is Essential

Depending on a single AI provider is fragile. Our final architecture uses:

```
Groq (Llama 3.3 70B) → Gemini (2.0-flash) → Keyword Fallback
```

**Why Groq as primary:**
- 30 requests/minute free (vs Gemini's 15)
- 14,400 requests/day free
- Response times under 1 second (Groq runs on custom LPU hardware)
- OpenAI-compatible API (easy to swap with any OpenAI-compatible service)

---

### 4. Structured AI Output > Free-Text Parsing

Instead of trying to parse natural language AI responses, we instruct the AI to return **structured JSON**:

```json
{
    "response_text": "¡Claro! El iPhone 15 Pro está a $1,199 💰",
    "action": "show_product_detail",
    "action_data": {"product_id": 5}
}
```

This separates **what to say** from **what to do**, making the bot reliable and predictable while keeping the conversation natural.

---

### 5. Fallback Design Matters More Than You Think

When the AI is unavailable (rate limits, network issues, no API key), the bot needs to **still work**. Our fallback handles:
- Category names including Spanish aliases ("celulares" → "Smartphones")
- Price-based queries ("barato" → cheapest products)
- Product name matching
- Cart, checkout, help commands
- A friendly default that shows the catalog

> **Bad fallback:** "❌ AI unavailable. Try again later."  
> **Good fallback:** Silently uses keywords and still shows the right products.

---

### 6. WhatsApp API Quirks

- **List items** are limited to **10 rows** max and **24 characters** for titles
- **Button labels** limited to **20 characters**
- **Body text** limited to **1024 characters**
- Must verify webhook URL with a `GET` request before `POST` works
- The **Meta Business Account can get locked** — this blocks all API calls regardless of code quality

---

### 7. Product-Aware Prompting Works Well

Including the entire product catalog in the system prompt allows the AI to:
- Recommend actual products (not hallucinated ones)
- Compare prices accurately
- Know what's in stock
- Understand categories without extra database queries

**Tradeoff:** Each request sends ~2KB of catalog text. For 27 products this is fine; for 1000+ you'd need to filter or summarize first.

---

## 🏗️ Architecture Decisions

| Decision | Why |
|----------|-----|
| Direct REST API over SDK | Avoids dependency rot, easier provider swaps |
| Groq over OpenAI/Gemini | Best free tier, fastest inference |
| httpx (already a dependency) | No extra packages for AI calls |
| JSON response format | Clean separation of text vs. actions |
| Conversation history in session | No extra DB table, simple but effective |
| Dynamic rate-limit cooldown | Exponential backoff prevents wasting quota |

---

## ⚠️ Known Limitations

1. **Payment not implemented** — Stripe integration is scaffolded but not active
2. **No image support** — Product images exist in data but aren't sent via WhatsApp
3. **Catalog in prompt** — Won't scale beyond ~100 products without optimization
4. **Single DB** — SQLite is fine for dev, needs PostgreSQL for production
5. **Session not encrypted** — Cart/history stored as plain JSON in DB

---

## 🚀 Potential Next Steps

1. **Get Groq API key** and test full AI conversation
2. **Add product images** to WhatsApp messages
3. **Implement Stripe checkout** flow
4. **Add order history** tracking  
5. **Deploy to production** (Render/Railway + PostgreSQL)
6. **RAG for large catalogs** — embed products in vector DB instead of injecting all in prompt
