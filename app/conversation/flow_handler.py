"""Main conversation flow handler - Routes messages based on state."""

from typing import Dict, Any, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.conversation.states import ConversationState
from app.conversation.state_manager import StateManager
from app.conversation.intent_handler import IntentHandler
from app.services.product_service import ProductService
from app.services.order_service import OrderService
from app.services.payment_service import PaymentService
from app.cart.cart_manager import CartManager
from app.whatsapp.client import WhatsAppClient
from app.models.session import Session
from app.utils.logger import setup_logger

logger = setup_logger(__name__)


class FlowHandler:
    """Handles conversation flow and message routing."""
    
    def __init__(self, db: AsyncSession, whatsapp_client: WhatsAppClient):
        """
        Initialize flow handler.
        
        Args:
            db: Database session
            whatsapp_client: WhatsApp client instance
        """
        self.db = db
        self.wa = whatsapp_client
    
    async def handle_message(
        self,
        phone_number: str,
        message_text: Optional[str] = None,
        button_reply: Optional[str] = None,
        list_reply: Optional[str] = None
    ) -> None:
        """
        Main message handler - routes to appropriate flow.
        
        Args:
            phone_number: User's phone number
            message_text: Text message content
            button_reply: Button reply ID
            list_reply: List reply ID
        """
        try:
            # Get or create session
            session = await StateManager.get_session(self.db, phone_number)
            current_state = StateManager.get_current_state(session)
            
            logger.info(f"Handling message from {phone_number} in state {current_state}")
            
            # Check for global commands
            if message_text:
                intent = IntentHandler.recognize_intent(message_text)
                
                # Handle restart/cancel
                if intent in ["start_over", "cancel"]:
                    await self._handle_start(session)
                    return
                
                # Handle help
                if intent == "help":
                    await self._send_help(phone_number)
                    return
            
            # Route based on current state
            if current_state == ConversationState.START:
                await self._handle_start(session)
            
            elif current_state == ConversationState.GREETING:
                await self._handle_greeting(session, message_text, button_reply)
            
            elif current_state == ConversationState.MAIN_MENU:
                await self._handle_main_menu(session, message_text, button_reply)
            
            elif current_state == ConversationState.BROWSE_CATEGORIES:
                await self._handle_browse_categories(session, list_reply)
            
            elif current_state == ConversationState.VIEW_PRODUCTS:
                await self._handle_view_products(session, list_reply)
            
            elif current_state == ConversationState.VIEW_PRODUCT_DETAIL:
                await self._handle_product_detail(session, button_reply)
            
            elif current_state == ConversationState.VIEW_CART:
                await self._handle_cart(session, button_reply)
            
            elif current_state == ConversationState.CHECKOUT_NAME:
                await self._handle_checkout_name(session, message_text)
            
            elif current_state == ConversationState.CHECKOUT_CONFIRM:
                await self._handle_checkout_confirm(session, button_reply)
            
            else:
                # Unknown state, reset
                logger.warning(f"Unknown state {current_state}, resetting")
                await self._handle_start(session)
                
        except Exception as e:
            logger.error(f"Error handling message: {e}", exc_info=True)
            await self.wa.send_text(
                phone_number,
                "Sorry, something went wrong. Please try again or type 'help' for assistance."
            )
    
    async def _handle_start(self, session: Session) -> None:
        """Send welcome message and show main menu."""
        await StateManager.transition_to(self.db, session, ConversationState.GREETING)
        
        welcome_text = (
            f"👋 *Welcome to Our Electronics Store!*\n\n"
            f"I'm your virtual shopping assistant. I can help you:\n\n"
            f"🛍️ Browse our product catalog\n"
            f"🔍 Search for specific items  \n"
            f"🛒 Manage your shopping cart\n"
            f"💳 Complete your purchase\n\n"
            f"What would you like to do?"
        )
        
        buttons = [
            {"id": "browse", "title": "Browse Products"},
            {"id": "cart", "title": "View Cart"},
            {"id": "help", "title": "Help"},
        ]
        
        await self.wa.send_buttons(
            session.phone_number,
            welcome_text,
            buttons,
            footer="Reply with a button or type your message"
        )
    
    async def _handle_greeting(
        self,
        session: Session,
        message_text: Optional[str],
        button_reply: Optional[str]
    ) -> None:
        """Handle user response to greeting."""
        action = button_reply or ""
        
        if button_reply == "browse":
            await self._show_categories(session)
        elif button_reply == "cart":
            await self._show_cart(session)
        elif button_reply == "help":
            await self._send_help(session.phone_number)
        elif message_text:
            # Check intent from text
            intent = IntentHandler.recognize_intent(message_text)
            if intent == "browse":
                await self._show_categories(session)
            elif intent == "cart":
                await self._show_cart(session)
            elif intent == "search":
                query = IntentHandler.extract_search_query(message_text)
                if query:
                    await self._search_products(session, query)
                else:
                    await self._show_categories(session)
            else:
                # Default to categories
                await self._show_categories(session)
        else:
            # Show main menu again
            await self._handle_start(session)
    
    async def _handle_main_menu(
        self,
        session: Session,
        message_text: Optional[str],
        button_reply: Optional[str]
    ) -> None:
        """Handle main menu selection."""
        if button_reply == "browse":
            await self._show_categories(session)
        elif button_reply == "cart":
            await self._show_cart(session)
        elif message_text:
            intent = IntentHandler.recognize_intent(message_text)
            if intent == "browse":
                await self._show_categories(session)
            elif intent == "cart":
                await self._show_cart(session)
            else:
                await self._handle_start(session)
        else:
            await self._handle_start(session)
    
    async def _show_categories(self, session: Session) -> None:
        """Show product categories."""
        categories = await ProductService.get_all_categories(self.db)
        
        if not categories:
            await self.wa.send_text(
                session.phone_number,
                "Sorry, no products available at the moment. Please check back later!"
            )
            return
        
        # Build list sections
        rows = [
            {"id": f"cat_{i}", "title": cat[:24], "description": f"Browse {cat}"}
            for i, cat in enumerate(categories)
        ]
        
        sections = [{
            "title": "Product Categories",
            "rows": rows
        }]
        
        await StateManager.transition_to(
            self.db,
            session,
            ConversationState.BROWSE_CATEGORIES
        )
        
        await self.wa.send_list(
            session.phone_number,
            "📂 *Choose a category to browse:*\n\nSelect from the categories below to see our products.",
            "View Categories",
            sections,
            header="Product Catalog"
        )
    
    async def _handle_browse_categories(
        self,
        session: Session,
        list_reply: Optional[str]
    ) -> None:
        """Handle category selection."""
        if not list_reply or not list_reply.startswith("cat_"):
            await self._show_categories(session)
            return
        
        # Get category from reply
        categories = await ProductService.get_all_categories(self.db)
        try:
            cat_index = int(list_reply.split("_")[1])
            if cat_index >= len(categories):
                await self._show_categories(session)
                return
            
            selected_category = categories[cat_index]
            
            # Store category in context and show products
            await StateManager.update_context(
                self.db,
                session,
                {"selected_category": selected_category}
            )
            
            await self._show_products_in_category(session, selected_category)
            
        except (ValueError, IndexError):
            await self._show_categories(session)
    
    async def _show_products_in_category(
        self,
        session: Session,
        category: str
    ) -> None:
        """Show products in selected category."""
        products = await ProductService.get_products_by_category(self.db, category, limit=10)
        
        if not products:
            await self.wa.send_text(
                session.phone_number,
                f"No products found in {category} category."
            )
            await self._show_categories(session)
            return
        
        # Build product list
        rows = [
            {
                "id": f"prod_{p.id}",
                "title": p.name[:24],
                "description": f"{p.format_price()} - {p.stock} left"[:72]
            }
            for p in products
        ]
        
        sections = [{
            "title": f"{category} Products",
            "rows": rows
        }]
        
        await StateManager.transition_to(
            self.db,
            session,
            ConversationState.VIEW_PRODUCTS
        )
        
        await self.wa.send_list(
            session.phone_number,
            f"🏷️ *{category} Products*\n\nSelect a product to view details.",
            "View Products",
            sections,
            footer="Tap to select a product"
        )
    
    async def _handle_view_products(
        self,
        session: Session,
        list_reply: Optional[str]
    ) -> None:
        """Handle product selection."""
        if not list_reply or not list_reply.startswith("prod_"):
            category = StateManager.get_context_value(session, "selected_category")
            if category:
                await self._show_products_in_category(session, category)
            else:
                await self._show_categories(session)
            return
        
        try:
            product_id = int(list_reply.split("_")[1])
            product = await ProductService.get_product_by_id(self.db, product_id)
            
            if not product:
                await self.wa.send_text(session.phone_number, "Product not found.")
                await self._show_categories(session)
                return
            
            # Store product and show details
            await StateManager.update_context(
                self.db,
                session,
                {"selected_product_id": product_id}
            )
            
            await self._show_product_details(session, product)
            
        except (ValueError, IndexError):
            await self._show_categories(session)
    
    async def _show_product_details(self, session: Session, product) -> None:
        """Show detailed product information with action buttons."""
        detail_text = ProductService.format_product_detail(product)
        
        buttons = [
            {"id": "add_to_cart", "title": "Add to Cart"},
            {"id": "back_to_products", "title": "Back to Products"},
            {"id": "view_cart", "title": "View Cart"},
        ]
        
        if not product.in_stock:
            buttons = [{"id": "back_to_products", "title": "Back to Products"}]
        
        await StateManager.transition_to(
            self.db,
            session,
            ConversationState.VIEW_PRODUCT_DETAIL
        )
        
        await self.wa.send_buttons(
            session.phone_number,
            detail_text,
            buttons
        )
    
    async def _handle_product_detail(
        self,
        session: Session,
        button_reply: Optional[str]
    ) -> None:
        """Handle product detail actions."""
        if button_reply == "add_to_cart":
            await self._add_to_cart(session)
        elif button_reply == "back_to_products":
            category = StateManager.get_context_value(session, "selected_category")
            if category:
                await self._show_products_in_category(session, category)
            else:
                await self._show_categories(session)
        elif button_reply == "view_cart":
            await self._show_cart(session)
        else:
            # Re-show product details
            product_id = StateManager.get_context_value(session, "selected_product_id")
            if product_id:
                product = await ProductService.get_product_by_id(self.db, product_id)
                if product:
                    await self._show_product_details(session, product)
                else:
                    await self._show_categories(session)
            else:
                await self._show_categories(session)
    
    async def _add_to_cart(self, session: Session) -> None:
        """Add selected product to cart."""
        product_id = StateManager.get_context_value(session, "selected_product_id")
        if not product_id:
            await self.wa.send_text(session.phone_number, "Error: No product selected.")
            return
        
        product = await ProductService.get_product_by_id(self.db, product_id)
        if not product or not product.in_stock:
            await self.wa.send_text(session.phone_number, "Sorry, this product is not available.")
            return
        
        # Get cart and add product
        cart = StateManager.get_cart(session)
        cart = CartManager.add_item(cart, product, quantity=1)
        
        # Update cart in context
        await StateManager.update_context(self.db, session, {"cart": cart})
        
        item_count = CartManager.get_item_count(cart)
        
        success_text = (
            f"✅ *Added to cart!*\n\n"
            f"{product.name} has been added to your cart.\n\n"
            f"🛒 Cart: {item_count} item(s)\n\n"
            f"What would you like to do next?"
        )
        
        buttons = [
            {"id": "continue_shopping", "title": "Continue Shopping"},
            {"id": "view_cart", "title": "View Cart"},
            {"id": "checkout", "title": "Checkout"},
        ]
        
        await self.wa.send_buttons(session.phone_number, success_text, buttons)
        await StateManager.transition_to(self.db, session, ConversationState.GREETING)
    
    async def _show_cart(self, session: Session) -> None:
        """Show shopping cart."""
        cart = StateManager.get_cart(session)
        cart_text = CartManager.format_cart(cart)
        
        if CartManager.is_empty(cart):
            buttons = [
                {"id": "browse", "title": "Browse Products"},
            ]
            await self.wa.send_buttons(session.phone_number, cart_text, buttons)
            await StateManager.transition_to(self.db, session, ConversationState.GREETING)
            return
        
        buttons = [
            {"id": "checkout", "title": "Proceed to Checkout"},
            {"id": "continue_shopping", "title": "Continue Shopping"},
            {"id": "clear_cart", "title": "Clear Cart"},
        ]
        
        await StateManager.transition_to(self.db, session, ConversationState.VIEW_CART)
        await self.wa.send_buttons(session.phone_number, cart_text, buttons)
    
    async def _handle_cart(self, session: Session, button_reply: Optional[str]) -> None:
        """Handle cart actions."""
        if button_reply == "checkout":
            await self._start_checkout(session)
        elif button_reply == "continue_shopping":
            await self._show_categories(session)
        elif button_reply == "clear_cart":
            await StateManager.clear_cart(self.db, session)
            await self.wa.send_text(session.phone_number, "🛒 Your cart has been cleared.")
            await self._handle_start(session)
        else:
            await self._show_cart(session)
    
    async def _start_checkout(self, session: Session) -> None:
        """Start checkout process."""
        cart = StateManager.get_cart(session)
        
        if CartManager.is_empty(cart):
            await self.wa.send_text(session.phone_number, "Your cart is empty!")
            await self._handle_start(session)
            return
        
        await StateManager.transition_to(self.db, session, ConversationState.CHECKOUT_NAME)
        
        await self.wa.send_text(
            session.phone_number,
            "📝 *Checkout*\n\nPlease enter your full name for the order:"
        )
    
    async def _handle_checkout_name(
        self,
        session: Session,
        message_text: Optional[str]
    ) -> None:
        """Handle customer name input."""
        if not message_text or len(message_text.strip()) < 2:
            await self.wa.send_text(
                session.phone_number,
                "Please enter a valid name (at least 2 characters)."
            )
            return
        
        customer_name = message_text.strip()
        await StateManager.update_context(self.db, session, {"customer_name": customer_name})
        
        # Show order confirmation
        cart = StateManager.get_cart(session)
        cart_summary = CartManager.format_cart(cart)
        
        confirm_text = (
            f"📦 *Order Confirmation*\n\n"
            f"Name: {customer_name}\n\n"
            f"{cart_summary}\n\n"
            f"Confirm your order?"
        )
        
        buttons = [
            {"id": "confirm_order", "title": "Confirm & Pay"},
            {"id": "cancel_order", "title": "Cancel"},
        ]
        
        await StateManager.transition_to(self.db, session, ConversationState.CHECKOUT_CONFIRM)
        await self.wa.send_buttons(session.phone_number, confirm_text, buttons)
    
    async def _handle_checkout_confirm(
        self,
        session: Session,
        button_reply: Optional[str]
    ) -> None:
        """Handle order confirmation."""
        if button_reply == "confirm_order":
            await self._create_order(session)
        elif button_reply == "cancel_order":
            await self.wa.send_text(session.phone_number, "Order cancelled.")
            await self._handle_start(session)
        else:
            # Re-show confirmation
            await self._start_checkout(session)
    
    async def _create_order(self, session: Session) -> None:
        """Create order and generate payment link."""
        cart = StateManager.get_cart(session)
        customer_name = StateManager.get_context_value(session, "customer_name")
        
        if CartManager.is_empty(cart):
            await self.wa.send_text(session.phone_number, "Your cart is empty!")
            await self._handle_start(session)
            return
        
        # Create order
        order = await OrderService.create_order(
            self.db,
            session.phone_number,
            cart.get("items", []),
            customer_name=customer_name
        )
        
        # Generate payment link
        payment_result = PaymentService.create_checkout_session(
            amount=order.total_amount,
            order_id=order.id,
            customer_phone=session.phone_number
        )
        
        if payment_result:
            # Update order with payment details
            await OrderService.set_payment_intent(
                self.db,
                order,
                payment_result["session_id"],
                payment_result["checkout_url"]
            )
            
            payment_text = (
                f"✅ *Order Created Successfully!*\n\n"
                f"Order #{order.id}\n"
                f"Total: {order.format_total()}\n\n"
                f"💳 *Payment Link:*\n{payment_result['checkout_url']}\n\n"
                f"Click the link above to complete your payment.\n\n"
                f"Thank you for shopping with us! 🎉"
            )
        else:
            payment_text = (
                f"✅ *Order Created!*\n\n"
                f"Order #{order.id}\n"
                f"Total: {order.format_total()}\n\n"
                f"Payment processing is currently unavailable. "
                f"We'll contact you shortly to complete your order."
            )
        
        # Clear cart and reset session
        await StateManager.clear_cart(self.db, session)
        await StateManager.transition_to(self.db, session, ConversationState.START)
        
        await self.wa.send_text(session.phone_number, payment_text)
        
        # Offer to start over
        await self._handle_start(session)
    
    async def _search_products(self, session: Session, query: str) -> None:
        """Search for products."""
        products = await ProductService.search_products(self.db, query, limit=10)
        
        if not products:
            await self.wa.send_text(
                session.phone_number,
                f"No products found for '{query}'. Try browsing categories instead."
            )
            await self._show_categories(session)
            return
        
        # Show search results similar to category view
        rows = [
            {
                "id": f"prod_{p.id}",
                "title": p.name[:24],
                "description": f"{p.format_price()} - {p.stock} left"[:72]
            }
            for p in products
        ]
        
        sections = [{
            "title": f"Search: {query}",
            "rows": rows
        }]
        
        await StateManager.transition_to(self.db, session, ConversationState.VIEW_PRODUCTS)
        
        await self.wa.send_list(
            session.phone_number,
            f"🔍 *Search Results for '{query}'*\n\nFound {len(products)} product(s).",
            "View Results",
            sections
        )
    
    async def _send_help(self, phone_number: str) -> None:
        """Send help message."""
        help_text = (
            "ℹ️ *How to Use This Bot*\n\n"
            "I can help you shop for electronics! Here's what you can do:\n\n"
            "*Commands:*\n"
            "• Browse - View product categories\n"
            "• Search - Find specific products\n"
            "• Cart - View your shopping cart\n"
            "• Checkout - Complete your purchase\n"
            "• Help - Show this message\n"
            "• Cancel - Start over\n\n"
            "*Shopping Flow:*\n"
            "1. Browse categories or search for products\n"
            "2. View product details\n"
            "3. Add items to your cart\n"
            "4. Proceed to checkout\n"
            "5. Enter your name\n"
            "6. Confirm and pay\n\n"
            "Just send me a message and I'll guide you through the process!"
        )
        
        await self.wa.send_text(phone_number, help_text)
