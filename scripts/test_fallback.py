"""Quick test of the fallback response logic."""
import sys, logging
logging.disable(logging.WARNING)
sys.path.insert(0, ".")

from app.services.ai_service import AIService

# Test products
products = [
    {"id": 1, "name": "iPhone 15 Pro Max", "category": "Smartphones", "price": 1199.99, "stock": 5, "description": "Great phone"},
    {"id": 2, "name": "Samsung Galaxy S24", "category": "Smartphones", "price": 799.99, "stock": 10, "description": "Android phone"},
    {"id": 3, "name": "MacBook Pro 16", "category": "Laptops", "price": 3499.99, "stock": 3, "description": "Powerful laptop"},
    {"id": 4, "name": "USB-C Cable", "category": "Accessories", "price": 9.99, "stock": 50, "description": "Cable"},
]

test_cases = [
    "quiero ver los smartphones",
    "muestrame las laptops",
    "quiero un telefono barato",
    "cual es el mejor producto",
    "ver catalogo",
    "ayuda",
    "hola",
    "muestrame los celulares",
]

for msg in test_cases:
    r = AIService._fallback_response(msg, products)
    print(f"\n>> '{msg}'")
    print(f"   Action: {r['action']} | Data: {r['action_data']}")
    print(f"   Text: {r['response_text'][:80]}...")
