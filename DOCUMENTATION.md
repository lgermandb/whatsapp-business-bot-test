# 🤖 WhatsApp AI Chatbot — Project Documentation

## Overview

An AI-powered WhatsApp chatbot for an electronics store built with **FastAPI**, **WhatsApp Cloud API**, and **multi-provider AI** (Groq + Gemini). The bot acts as a virtual salesperson — conversational, product-aware, and multilingual.

---

## Architecture

```mermaid
flowchart TB
    subgraph WhatsApp["WhatsApp Cloud API"]
        WH[Incoming Webhook]
        WA[Outgoing Messages]
    end

    subgraph Server["FastAPI Server (main.py)"]
        EP["/webhook endpoint"]
        LF["Lifespan: DB init + seed"]
    end

    subgraph AI["AI Layer"]
        AFH["AIFlowHandler"]
        AIS["AIService"]
        GROQ["Groq API (Llama 3.3 70B)"]
        GEM["Gemini API (2.0-flash)"]
        FB["Keyword Fallback"]
    end

    subgraph Data["Data Layer"]
        SM["StateManager"]
        PS["ProductService"]
        CM["CartManager"]
        DB[(SQLite DB)]
    end

    WH --> EP --> AFH
    AFH --> AIS
    AIS --> GROQ
    AIS -.->|"if Groq fails"| GEM
    AIS -.->|"if all AI fails"| FB
    AFH --> SM & PS & CM
    SM & PS & CM --> DB
    AFH --> WA
```

---

## Project Structure

```
whatsapp-business-bot-test-main/
├── main.py                         # FastAPI app, webhooks, lifespan
├── requirements.txt                # Dependencies (no AI SDKs!)
├── .env                            # API keys and configuration
├── app/
│   ├── config.py                   # Pydantic settings
│   ├── database.py                 # SQLAlchemy async engine
│   ├── conversation/
│   │   ├── ai_flow_handler.py      # ★ AI-driven message handler
│   │   ├── flow_handler.py         # (old) state-machine handler
│   │   ├── state_manager.py        # Session, history, cart state
│   │   ├── states.py               # Conversation state enum
│   │   └── intent_handler.py       # (old) regex intent matching
│   ├── services/
│   │   ├── ai_service.py           # ★ Multi-provider AI (Groq + Gemini)
│   │   ├── product_service.py      # Product CRUD & formatting
│   │   └── session_service.py      # Session persistence
│   ├── models/
│   │   ├── product.py              # Product SQLAlchemy model
│   │   └── session.py              # Session SQLAlchemy model
│   ├── cart/
│   │   └── cart_manager.py         # Cart operations
│   ├── catalog/
│   │   └── mock_data.py            # 27 products, 7 categories
│   └── whatsapp/
│       └── client.py               # WhatsApp Cloud API client
└── scripts/
    ├── seed_products.py            # Database seeder
    └── check_db.py                 # DB verification utility
```

---

## Key Components

### 1. AIService (`app/services/ai_service.py`)

Multi-provider AI service that makes direct REST calls via **httpx** — no AI SDKs needed.

| Feature | Detail |
|---------|--------|
| **Primary provider** | Groq (Llama 3.3 70B) — 30 req/min free |
| **Fallback provider** | Google Gemini (2.0-flash → 1.5-flash) |
| **Last resort** | Smart keyword fallback with category/product matching |
| **Rate limit handling** | Dynamic exponential cooldown |
| **Response format** | Structured JSON: `{response_text, action, action_data}` |

### 2. AIFlowHandler (`app/conversation/ai_flow_handler.py`)

Orchestrates the conversation flow:
1. Receives message → loads session, product catalog, cart, history
2. Sends everything to AIService → gets response + action
3. Executes action (show products, add to cart, etc.)
4. Saves conversation history for continuity

**Available actions:** `show_categories`, `show_products`, `show_product_detail`, `recommend_products`, `add_to_cart`, `show_cart`, `checkout`

### 3. StateManager (`app/conversation/state_manager.py`)

Manages per-user state:
- **Session persistence** — SQLite via SQLAlchemy async
- **Conversation history** — last 20 messages stored in session context
- **Cart state** — persisted between messages

---

## Configuration

### Required Environment Variables

```env
# WhatsApp Cloud API
VERIFY_TOKEN=mytoken
WHATSAPP_TOKEN=EAAU...
PHONE_NUMBER_ID=106693...
BUSINESS_ACCOUNT_ID=305035...

# AI — at least one required for natural conversation
GROQ_API_KEY=gsk_...          # Get free: https://console.groq.com/keys
GEMINI_API_KEY=AIzaSy...      # Get free: https://aistudio.google.com/apikey

# Database
DATABASE_URL=sqlite+aiosqlite:///./data/whatsapp_bot.db

# Webhook
WEBHOOK_URL=https://your-ngrok-url.ngrok-free.dev
```

### AI Provider Priority

```
1. Groq (if GROQ_API_KEY is set) → fastest, most reliable free tier
2. Gemini (if GEMINI_API_KEY is set) → fallback, more restrictive free tier
3. Keyword fallback → works offline, handles categories/products/price queries
```

---

## How to Run

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure .env (copy from .env.example)
cp .env.example .env
# Edit .env with your API keys

# 3. Start the server
python main.py

# 4. Expose with ngrok (separate terminal)
ngrok http 8000

# 5. Set the ngrok URL as webhook in Meta Developer Console
```

---

## AI System Prompt Design

The AI is instructed to behave as **TechBot** — a warm, knowledgeable electronics salesperson. Key prompt characteristics:

- **Natural language** — talks like a human, not a robot
- **Multilingual** — responds in the user's language automatically
- **Product-aware** — full catalog injected in each request
- **Structured output** — returns JSON with `response_text` + `action` + `action_data`
- **Context-aware** — receives cart state and conversation history

---

## Product Catalog

27 products across 7 categories, seeded from `app/catalog/mock_data.py`:

| Category | Count | Price Range |
|----------|-------|-------------|
| Smartphones | 5 | $299 - $1,199 |
| Laptops | 4 | $999 - $3,499 |
| Tablets | 4 | $329 - $1,099 |
| Smartwatches | 3 | $249 - $799 |
| Accessories | 5 | $9.99 - $349 |
| Monitors | 3 | $299 - $1,499 |
| Audio | 3 | $199 - $549 |
