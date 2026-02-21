"""AI-driven conversation flow handler using Google Gemini."""

from typing import Optional, List, Dict, Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.conversation.state_manager import StateManager
from app.services.ai_service import AIService
from app.services.conversation_log_service import ConversationLogService
from app.services.product_service import ProductService
from app.cart.cart_manager import CartManager
from app.whatsapp.client import WhatsAppClient
from app.utils.logger import setup_logger

logger = setup_logger(__name__)


class AIFlowHandler:
    """
    AI-powered conversation handler.
    
    Uses Google Gemini to understand user intent and generate natural responses,
    while executing structured actions (show catalog, recommend products, etc.)
    through the WhatsApp API.
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.wa = WhatsAppClient()
    
    async def handle_message(
        self,
        phone_number: str,
        message_text: Optional[str] = None,
        button_reply: Optional[str] = None,
        list_reply: Optional[str] = None,
    ) -> None:
        """
        Handle an incoming message using AI.
        
        Args:
            phone_number: User's phone number
            message_text: Text message content
            button_reply: Button reply ID
            list_reply: List reply ID and title
        """
        try:
            # Get or create session
            session = await StateManager.get_session(self.db, phone_number)
            
            # Determine the user's input text
            user_input = self._extract_user_input(message_text, button_reply, list_reply)
            if not user_input:
                logger.warning(f"No user input extracted for {phone_number}")
                return
            
            logger.info(f"Processing message from {phone_number}: {user_input[:100]}")
            
            # Check for special commands
            if user_input.lower().strip() in ("start over", "reiniciar", "reset"):
                await StateManager.reset_session(self.db, session)
                await self.wa.send_text(
                    phone_number,
                    "🔄 ¡Listo! He reiniciado nuestra conversación.\n\n"
                    "¡Hola! 👋 Soy TechBot, tu asistente de electrónica.\n"
                    "¿En qué puedo ayudarte hoy?"
                )
                return
            
            # Load product catalog for AI context
            products = await self._get_all_products_as_dicts()
            
            # Load conversation history
            history = StateManager.get_history(session)
            
            # Build cart info string
            cart = StateManager.get_cart(session)
            cart_info = CartManager.format_cart(cart)
            
            # Generate AI response
            ai_result = await AIService.generate_response(
                user_message=user_input,
                conversation_history=history,
                products=products,
                cart_info=cart_info,
            )
            
            response_text = ai_result.get("response_text", "")
            action = ai_result.get("action", "none")
            action_data = ai_result.get("action_data", {})
            
            # Save user message to history
            session = await StateManager.append_to_history(
                self.db, session, "user", user_input
            )
            
            # Execute the action (this sends WhatsApp messages)
            await self._execute_action(
                session, phone_number, response_text, action, action_data
            )
            
            # Save bot response to history
            await StateManager.append_to_history(
                self.db, session, "assistant", response_text
            )
            
            # Log bot response to conversation_messages table
            await ConversationLogService.log_bot_response(
                db=self.db,
                phone_number=phone_number,
                response_text=response_text,
                ai_action=action,
                ai_action_data=action_data,
            )
            
        except Exception as e:
            logger.error(f"Error handling message for {phone_number}: {e}", exc_info=True)
            await self.wa.send_text(
                phone_number,
                "😅 ¡Ups! Algo salió mal. Por favor, intenta de nuevo."
            )
    
    def _extract_user_input(
        self,
        message_text: Optional[str],
        button_reply: Optional[str],
        list_reply: Optional[str],
    ) -> Optional[str]:
        """Extract a text representation of the user's input."""
        if message_text:
            return message_text
        if button_reply:
            return button_reply
        if list_reply:
            return list_reply
        return None
    
    async def _get_all_products_as_dicts(self) -> List[Dict[str, Any]]:
        """Get all products from the database as dictionaries."""
        try:
            from sqlalchemy import select
            from app.models.product import Product
            
            result = await self.db.execute(select(Product).where(Product.stock > 0))
            products = result.scalars().all()
            return [p.to_dict() for p in products]
        except Exception as e:
            logger.error(f"Error fetching products for AI context: {e}")
            return []
    
    async def _execute_action(
        self,
        session,
        phone_number: str,
        response_text: str,
        action: str,
        action_data: Dict[str, Any],
    ) -> None:
        """Execute the AI-chosen action and send appropriate WhatsApp messages."""
        
        try:
            if action == "show_categories":
                # Send the AI's text first, then the category list
                if response_text:
                    await self.wa.send_text(phone_number, response_text)
                await self._send_categories(phone_number)
            
            elif action == "show_products":
                category = action_data.get("category", "")
                if response_text:
                    await self.wa.send_text(phone_number, response_text)
                if category:
                    await self._send_products_in_category(phone_number, category)
            
            elif action == "show_product_detail":
                product_id = action_data.get("product_id")
                if product_id:
                    await self._send_product_detail(phone_number, product_id, response_text)
                elif response_text:
                    await self.wa.send_text(phone_number, response_text)
            
            elif action == "recommend_products":
                product_ids = action_data.get("product_ids", [])
                title = action_data.get("title", "Recommendations")
                if response_text:
                    await self.wa.send_text(phone_number, response_text)
                if product_ids:
                    await self._send_product_recommendations(phone_number, product_ids, title)
            
            elif action == "add_to_cart":
                product_id = action_data.get("product_id")
                if product_id:
                    await self._add_to_cart(session, phone_number, product_id, response_text)
                elif response_text:
                    await self.wa.send_text(phone_number, response_text)
            
            elif action == "show_cart":
                await self._send_cart(session, phone_number, response_text)
            
            elif action == "checkout":
                if response_text:
                    await self.wa.send_text(phone_number, response_text)
                # Checkout logic can be expanded later
            
            else:
                # action == "none" or unknown — just send the text
                if response_text:
                    await self.wa.send_text(phone_number, response_text)
        
        except Exception as e:
            logger.error(f"Error executing action '{action}': {e}", exc_info=True)
            if response_text:
                await self.wa.send_text(phone_number, response_text)
    
    # ─── Action implementations ──────────────────────────────────────────
    
    async def _send_categories(self, phone_number: str) -> None:
        """Send product categories as a WhatsApp list."""
        categories = await ProductService.get_all_categories(self.db)
        
        if not categories:
            await self.wa.send_text(phone_number, "No hay categorías disponibles por el momento.")
            return
        
        rows = []
        for cat in categories:
            rows.append({
                "id": f"cat_{cat}",
                "title": cat[:24],
                "description": f"Ver productos de {cat}"[:72],
            })
        
        sections = [{"title": "Categorías", "rows": rows}]
        
        await self.wa.send_list(
            to=phone_number,
            body_text="Elige una categoría para ver los productos disponibles:",
            button_text="Ver categorías",
            sections=sections,
            header="📂 Catálogo",
            footer="Selecciona una categoría",
        )
    
    async def _send_products_in_category(self, phone_number: str, category: str) -> None:
        """Send products in a category as a WhatsApp list."""
        products = await ProductService.get_products_by_category(self.db, category)
        
        if not products:
            await self.wa.send_text(phone_number, f"No encontré productos en la categoría '{category}'.")
            return
        
        rows = []
        for product in products[:10]:
            rows.append({
                "id": f"prod_{product.id}",
                "title": product.name[:24],
                "description": f"${product.price:,.2f} - {product.description[:48]}"[:72],
            })
        
        sections = [{"title": category, "rows": rows}]
        
        await self.wa.send_list(
            to=phone_number,
            body_text=f"Estos son nuestros productos en *{category}*:",
            button_text="Ver productos",
            sections=sections,
            header=f"📱 {category}",
            footer="Selecciona un producto para más detalles",
        )
    
    async def _send_product_detail(self, phone_number: str, product_id: int, ai_text: str = "") -> None:
        """Send product details with an Add to Cart button."""
        product = await ProductService.get_product_by_id(self.db, product_id)
        
        if not product:
            text = ai_text or f"No encontré el producto con ID {product_id}."
            await self.wa.send_text(phone_number, text)
            return
        
        detail_text = ProductService.format_product_detail(product)
        if ai_text:
            detail_text = f"{ai_text}\n\n{detail_text}"
        
        buttons = [
            {"id": f"add_{product.id}", "title": "🛒 Agregar"},
            {"id": "show_cart", "title": "📋 Ver carrito"},
            {"id": "show_catalog", "title": "📂 Catálogo"},
        ]
        
        await self.wa.send_buttons(
            to=phone_number,
            body_text=detail_text,
            buttons=buttons,
            footer="Toca un botón para continuar",
        )
    
    async def _send_product_recommendations(
        self, phone_number: str, product_ids: List[int], title: str
    ) -> None:
        """Send recommended products as a WhatsApp list."""
        rows = []
        for pid in product_ids[:10]:
            product = await ProductService.get_product_by_id(self.db, pid)
            if product:
                rows.append({
                    "id": f"prod_{product.id}",
                    "title": product.name[:24],
                    "description": f"${product.price:,.2f} - {product.description[:48]}"[:72],
                })
        
        if not rows:
            return
        
        sections = [{"title": title[:24], "rows": rows}]
        
        await self.wa.send_list(
            to=phone_number,
            body_text="Aquí tienes mis recomendaciones. Toca una para ver los detalles:",
            button_text="Ver opciones",
            sections=sections,
            header=f"⭐ {title}"[:60],
            footer="Selecciona un producto para más detalles",
        )
    
    async def _add_to_cart(
        self, session, phone_number: str, product_id: int, ai_text: str = ""
    ) -> None:
        """Add a product to the cart."""
        product = await ProductService.get_product_by_id(self.db, product_id)
        
        if not product:
            text = ai_text or "No encontré ese producto."
            await self.wa.send_text(phone_number, text)
            return
        
        cart = StateManager.get_cart(session)
        cart = CartManager.add_item(cart, product)
        await StateManager.update_context(self.db, session, {"cart": cart})
        
        item_count = CartManager.get_item_count(cart)
        total = CartManager.calculate_total(cart)
        
        text = ai_text or f"✅ *{product.name}* agregado al carrito."
        text += f"\n\n🛒 Carrito: {item_count} artículo(s) | Total: ${total:,.2f}"
        
        buttons = [
            {"id": "show_cart", "title": "📋 Ver carrito"},
            {"id": "show_catalog", "title": "📂 Seguir comprando"},
        ]
        
        await self.wa.send_buttons(
            to=phone_number,
            body_text=text,
            buttons=buttons,
        )
    
    async def _send_cart(self, session, phone_number: str, ai_text: str = "") -> None:
        """Send the current cart contents."""
        cart = StateManager.get_cart(session)
        cart_text = CartManager.format_cart(cart)
        
        if ai_text:
            cart_text = f"{ai_text}\n\n{cart_text}"
        
        if CartManager.is_empty(cart):
            buttons = [
                {"id": "show_catalog", "title": "📂 Ver catálogo"},
            ]
        else:
            buttons = [
                {"id": "checkout_start", "title": "✅ Pagar"},
                {"id": "show_catalog", "title": "📂 Seguir comprando"},
                {"id": "clear_cart", "title": "🗑️ Vaciar carrito"},
            ]
        
        await self.wa.send_buttons(
            to=phone_number,
            body_text=cart_text,
            buttons=buttons,
        )
