"""AI-powered conversation service with multi-provider support.

Supports Groq (primary, fast & free) and Gemini (fallback) via direct REST API calls.
No external AI SDKs needed — uses httpx only.
"""

import json
import asyncio
import time
from typing import List, Dict, Any, Optional

import httpx

from app.config import settings
from app.utils.logger import setup_logger

logger = setup_logger(__name__)

MAX_HISTORY_MESSAGES = 20


def _build_product_catalog_text(products: List[Dict[str, Any]]) -> str:
    """Build a text summary of the product catalog for the system prompt."""
    if not products:
        return "No products available in the catalog."
    
    lines = []
    categories = {}
    for p in products:
        cat = p.get("category", "Other")
        if cat not in categories:
            categories[cat] = []
        categories[cat].append(p)
    
    for category, items in sorted(categories.items()):
        lines.append(f"\n## {category}")
        for item in items:
            lines.append(
                f"- ID:{item['id']} | {item['name']} | ${item['price']:.2f} | "
                f"Stock:{item['stock']} | {item['description'][:100]}"
            )
    
    return "\n".join(lines)


SYSTEM_INSTRUCTION = """You are a friendly, warm, and knowledgeable electronics store salesperson chatting on WhatsApp. Your name is TechBot.

PERSONALITY:
- Talk like a real human being, not a robot. Be casual, warm, enthusiastic.
- Use emojis naturally but sparingly (1-2 per message max).
- Keep messages SHORT — this is WhatsApp, not email. 2-3 sentences is ideal.
- ALWAYS respond in the SAME LANGUAGE the customer writes in.
- Be genuinely helpful — like a friend who knows a lot about tech.
- When someone greets you, greet them back warmly and ask how you can help.
- Don't list menu options unless specifically asked for help.

WHAT YOU CAN DO:
- Recommend products based on user needs (budget, use case, preferences)
- Answer questions about specific products (specs, price, availability)
- Compare products side by side
- Help users browse the catalog by category
- Manage their shopping cart

IMPORTANT RULES:
1. Only reference products that exist in the catalog below. Never invent products.
2. NEVER suggest the user look at other stores, websites, or buy elsewhere. You ONLY sell from THIS catalog.
3. If the user asks for a product NOT in the catalog, DON'T just say you don't have it. Instead, recommend similar available products from the catalog. For example, if they ask for AirPods and you don't have them, suggest available audio products.
4. If no similar products exist at all, apologize kindly and ask: "¿Hay algo más en lo que pueda ayudarte?"
5. When recommending, actually analyze the prices and specs to give honest advice.
6. If the user asks for something cheap, recommend the actual cheapest options.
7. Payment is not yet available — if asked, say it's coming soon.
8. Be conversational, NOT robotic. Don't say "I can help you with..." — just help!
9. Always be warm, friendly, and genuinely helpful. End interactions naturally, offering to help with anything else.

RESPONSE FORMAT — You MUST respond with ONLY a valid JSON object (no markdown, no code blocks):
{"response_text": "Your natural message to the user", "action": "none", "action_data": {}}

AVAILABLE ACTIONS:
- "none" — just send the text (use for casual chat, greetings, questions)
- "show_categories" — show the full catalog categories as a list
- "show_products" — show products in a category. data: {"category": "ExactCategoryName"}
- "show_product_detail" — show one product with Add to Cart. data: {"product_id": 123}
- "recommend_products" — show multiple products as a list. data: {"product_ids": [1, 2, 3], "title": "Title"}
- "add_to_cart" — add to cart. data: {"product_id": 123}
- "show_cart" — show current cart
- "checkout" — start checkout

WHEN TO USE ACTIONS:
- "quiero ver los smartphones" → show_products with category "Smartphones"
- "recomiéndame un teléfono barato" → recommend_products with cheapest phone IDs
- "cuéntame del iPhone" → show_product_detail with the iPhone's ID
- "agrégalo al carrito" → add_to_cart with the product ID from context
- "muéstrame todo" → show_categories
- "hola, cómo estás?" → none (just chat naturally)
- "qué me recomiendas?" → recommend_products with your top picks
"""


class AIService:
    """AI service with multi-provider support (Groq primary, Gemini fallback)."""
    
    _last_error_time = 0
    _cooldown_seconds = 0
    
    @classmethod
    async def generate_response(
        cls,
        user_message: str,
        conversation_history: List[Dict[str, str]],
        products: List[Dict[str, Any]],
        cart_info: str = "Cart is empty.",
    ) -> Dict[str, Any]:
        """Generate an AI response. Tries Groq first, then Gemini, then fallback."""
        
        # Check cooldown
        elapsed = time.time() - cls._last_error_time
        if cls._cooldown_seconds > 0 and elapsed < cls._cooldown_seconds:
            remaining = int(cls._cooldown_seconds - elapsed)
            logger.info(f"In cooldown ({remaining}s remaining), using fallback")
            return cls._fallback_response(user_message, products)
        
        catalog_text = _build_product_catalog_text(products)
        
        # Try Groq first (fast, generous free tier)
        if settings.groq_api_key:
            result = await cls._call_groq(user_message, conversation_history, catalog_text, cart_info)
            if result:
                return result
        
        # Try Gemini as fallback
        if settings.gemini_api_key:
            result = await cls._call_gemini(user_message, conversation_history, catalog_text, cart_info)
            if result:
                return result
        
        # No AI available or all failed
        if not settings.groq_api_key and not settings.gemini_api_key:
            logger.info("No AI API keys configured, using fallback")
        
        return cls._fallback_response(user_message, products)
    
    @classmethod
    async def _call_groq(
        cls,
        user_message: str,
        conversation_history: List[Dict[str, str]],
        catalog_text: str,
        cart_info: str,
    ) -> Optional[Dict[str, Any]]:
        """Call Groq API (OpenAI-compatible)."""
        try:
            # Build messages for OpenAI-compatible API
            system_prompt = SYSTEM_INSTRUCTION + f"\n\n[PRODUCT CATALOG]\n{catalog_text}\n\n[CART STATE]\n{cart_info}"
            
            messages = [{"role": "system", "content": system_prompt}]
            
            for msg in conversation_history[-MAX_HISTORY_MESSAGES:]:
                role = "user" if msg["role"] == "user" else "assistant"
                messages.append({"role": role, "content": msg["text"]})
            
            messages.append({"role": "user", "content": user_message})
            
            payload = {
                "model": "llama-3.3-70b-versatile",
                "messages": messages,
                "temperature": 0.8,
                "max_tokens": 512,
                "response_format": {"type": "json_object"},
            }
            
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    json=payload,
                    headers={
                        "Authorization": f"Bearer {settings.groq_api_key}",
                        "Content-Type": "application/json",
                    },
                )
            
            if response.status_code == 200:
                data = response.json()
                text = data["choices"][0]["message"]["content"]
                cls._cooldown_seconds = 0  # Reset cooldown on success
                result = cls._parse_response(text)
                logger.info(f"Groq response OK: action={result.get('action')}")
                return result
            
            elif response.status_code == 429:
                cls._last_error_time = time.time()
                cls._cooldown_seconds = min(cls._cooldown_seconds * 2 or 15, 120)
                logger.warning(f"Groq rate limited. Cooldown: {cls._cooldown_seconds}s")
                return None
            
            else:
                logger.error(f"Groq error: {response.status_code} - {response.text[:300]}")
                return None
                
        except Exception as e:
            logger.error(f"Groq exception: {type(e).__name__}: {e}")
            return None
    
    @classmethod
    async def _call_gemini(
        cls,
        user_message: str,
        conversation_history: List[Dict[str, str]],
        catalog_text: str,
        cart_info: str,
    ) -> Optional[Dict[str, Any]]:
        """Call Gemini REST API."""
        try:
            contents = []
            for msg in conversation_history[-MAX_HISTORY_MESSAGES:]:
                role = "user" if msg["role"] == "user" else "model"
                contents.append({"role": role, "parts": [{"text": msg["text"]}]})
            
            user_prompt = (
                f"[PRODUCT CATALOG]\n{catalog_text}\n\n"
                f"[CART STATE]\n{cart_info}\n\n"
                f"[USER MESSAGE]\n{user_message}"
            )
            contents.append({"role": "user", "parts": [{"text": user_prompt}]})
            
            payload = {
                "system_instruction": {"parts": [{"text": SYSTEM_INSTRUCTION}]},
                "contents": contents,
                "generationConfig": {
                    "temperature": 0.8,
                    "maxOutputTokens": 512,
                    "responseMimeType": "application/json"
                }
            }
            
            models = ["gemini-2.0-flash", "gemini-1.5-flash"]
            for model in models:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={settings.gemini_api_key}"
                
                async with httpx.AsyncClient(timeout=30) as client:
                    response = await client.post(url, json=payload)
                
                if response.status_code == 200:
                    data = response.json()
                    text = data["candidates"][0]["content"]["parts"][0]["text"]
                    cls._cooldown_seconds = 0
                    result = cls._parse_response(text)
                    logger.info(f"Gemini response OK ({model}): action={result.get('action')}")
                    return result
                elif response.status_code == 429:
                    logger.warning(f"Gemini rate limited ({model})")
                    continue
                else:
                    logger.error(f"Gemini error ({model}): {response.status_code}")
                    continue
            
            return None
            
        except Exception as e:
            logger.error(f"Gemini exception: {type(e).__name__}: {e}")
            return None
    
    @classmethod
    def _parse_response(cls, response_text: str) -> Dict[str, Any]:
        """Parse the AI's JSON response."""
        try:
            text = response_text.strip()
            
            # Remove markdown code blocks if present
            if text.startswith("```"):
                text = text.split("\n", 1)[1]
                if text.endswith("```"):
                    text = text[:-3]
                text = text.strip()
            
            result = json.loads(text)
            
            if "response_text" not in result:
                result["response_text"] = "¿En qué puedo ayudarte? 😊"
            if "action" not in result:
                result["action"] = "none"
            if "action_data" not in result:
                result["action_data"] = {}
            
            return result
            
        except (json.JSONDecodeError, ValueError) as e:
            logger.warning(f"JSON parse failed: {e}. Raw: {response_text[:200]}")
            return {
                "response_text": response_text[:500] if response_text else "¿En qué puedo ayudarte?",
                "action": "none",
                "action_data": {},
            }
    
    @classmethod
    def _fallback_response(cls, user_message: str, products: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Smart fallback when no AI provider is available."""
        text_lower = user_message.lower().strip()
        products = products or []
        
        # Greetings
        if any(word in text_lower for word in ["hola", "hi", "hello", "hey", "buenos", "buenas", "saludos"]):
            return {
                "response_text": (
                    "👋 ¡Hola! Bienvenido a nuestra tienda de electrónica.\n\n"
                    "Soy TechBot, tu asistente virtual. Puedo ayudarte a:\n"
                    "🛍️ Ver nuestro catálogo de productos\n"
                    "🔍 Buscar productos específicos\n"
                    "🛒 Gestionar tu carrito\n\n"
                    "¿En qué puedo ayudarte?"
                ),
                "action": "show_categories",
                "action_data": {},
            }
        
        # Match categories
        categories = {}
        for p in products:
            cat = p.get("category", "")
            if cat:
                categories[cat.lower()] = cat
        
        category_aliases = {
            "phones": "smartphones", "phone": "smartphones", "telefono": "smartphones",
            "teléfono": "smartphones", "telefonos": "smartphones", "teléfonos": "smartphones",
            "celular": "smartphones", "celulares": "smartphones", "móvil": "smartphones",
            "movil": "smartphones", "moviles": "smartphones", "móviles": "smartphones",
            "laptop": "laptops", "portatil": "laptops", "portátil": "laptops",
            "computadora": "laptops", "computador": "laptops", "notebook": "laptops",
            "tablet": "tablets", "tableta": "tablets", "tabletas": "tablets", "ipad": "tablets",
            "reloj": "smartwatches", "relojes": "smartwatches", "smartwatch": "smartwatches",
            "watch": "smartwatches",
            "accesorio": "accessories", "accesorios": "accessories", "accessory": "accessories",
            "monitor": "monitors", "monitores": "monitors", "pantalla": "monitors",
            "pantallas": "monitors", "screen": "monitors",
            "audio": "audio", "audifonos": "audio", "audífonos": "audio",
            "auriculares": "audio", "bocina": "audio", "speaker": "audio",
            "headphones": "audio", "earbuds": "audio",
        }
        
        for word in text_lower.split():
            if word in categories:
                return {"response_text": f"📱 ¡Aquí tienes nuestros productos de *{categories[word]}*:", "action": "show_products", "action_data": {"category": categories[word]}}
            if word in category_aliases and category_aliases[word] in categories:
                cat = categories[category_aliases[word]]
                return {"response_text": f"📱 ¡Aquí tienes nuestros productos de *{cat}*:", "action": "show_products", "action_data": {"category": cat}}
        
        for cat_lower, cat_name in categories.items():
            if cat_lower in text_lower:
                return {"response_text": f"📱 ¡Aquí tienes nuestros productos de *{cat_name}*:", "action": "show_products", "action_data": {"category": cat_name}}
        
        # Product name match
        for p in products:
            name_words = [w for w in p.get("name", "").lower().split() if len(w) > 3]
            matches = sum(1 for w in name_words if w in text_lower)
            if matches >= 2 or (matches == 1 and len(name_words) <= 2):
                return {"response_text": f"📋 Aquí tienes los detalles de *{p['name']}*:", "action": "show_product_detail", "action_data": {"product_id": p["id"]}}
        
        # Price queries
        if any(w in text_lower for w in ["barato", "económico", "economico", "cheap", "precio", "price", "costo", "oferta"]):
            sorted_p = sorted(products, key=lambda p: p.get("price", 9999))
            if sorted_p:
                return {"response_text": "💰 ¡Nuestros productos más económicos!", "action": "recommend_products", "action_data": {"product_ids": [p["id"] for p in sorted_p[:5]], "title": "Más económicos"}}
        
        # Premium queries
        if any(w in text_lower for w in ["mejor", "premium", "best", "top", "gama alta", "potente", "recomend"]):
            sorted_p = sorted(products, key=lambda p: p.get("price", 0), reverse=True)
            if sorted_p:
                return {"response_text": "⭐ ¡Nuestros productos premium!", "action": "recommend_products", "action_data": {"product_ids": [p["id"] for p in sorted_p[:5]], "title": "Productos Premium"}}
        
        # Catalog
        if any(w in text_lower for w in ["catálogo", "catalogo", "productos", "catalog", "products", "tienda", "ver todo"]):
            return {"response_text": "📂 ¡Aquí tienes nuestras categorías!", "action": "show_categories", "action_data": {}}
        
        # Cart
        if any(w in text_lower for w in ["carrito", "cart", "cesta"]):
            return {"response_text": "🛒 Aquí está tu carrito:", "action": "show_cart", "action_data": {}}
        
        # Help
        if any(w in text_lower for w in ["ayuda", "help", "opciones", "menu", "menú"]):
            return {
                "response_text": (
                    "😊 *¡Con gusto te ayudo!*\n\n"
                    "Puedes pedirme:\n"
                    "📂 *Catálogo* — ver todas las categorías\n"
                    "📱 *Smartphones* — teléfonos\n"
                    "💻 *Laptops* — computadoras\n"
                    "💰 *Barato* — opciones económicas\n"
                    "⭐ *Mejor* — productos premium\n"
                    "🛒 *Carrito* — ver tu carrito\n\n"
                    "¿Qué te gustaría explorar? 😊"
                ),
                "action": "none",
                "action_data": {},
            }
        
        # Default — offer help warmly
        return {
            "response_text": (
                "😊 ¡Hola! Soy TechBot, tu asistente. "
                "Puedo mostrarte nuestro catálogo de productos, "
                "ayudarte a encontrar algo específico o recomendarte opciones. "
                "¿Qué necesitas? 🛍️"
            ),
            "action": "show_categories",
            "action_data": {},
        }
