"""Conversation states enumeration."""

from enum import Enum


class ConversationState(str, Enum):
    """Conversation state machine states."""
    
    # Initial states
    START = "start"
    GREETING = "greeting"
    MAIN_MENU = "main_menu"
    
    # Browse flow
    BROWSE_CATEGORIES = "browse_categories"
    VIEW_PRODUCTS = "view_products"
    VIEW_PRODUCT_DETAIL = "view_product_detail"
    PRODUCT_SEARCH = "product_search"
    
    # Cart flow
    ADD_TO_CART = "add_to_cart"
    VIEW_CART = "view_cart"
    CART_CONFIRM = "cart_confirm"
    
    # Checkout flow
    CHECKOUT_NAME = "checkout_name"
    CHECKOUT_CONFIRM = "checkout_confirm"
    PAYMENT_PENDING = "payment_pending"
    
    # Final states
    ORDER_COMPLETE = "order_complete"
    HELP = "help"
    
    def is_checkout_state(self) -> bool:
        """Check if state is part of checkout flow."""
        return self in [
            ConversationState.CHECKOUT_NAME,
            ConversationState.CHECKOUT_CONFIRM,
            ConversationState.PAYMENT_PENDING,
        ]
    
    def is_browse_state(self) -> bool:
        """Check if state is part of browse flow."""
        return self in [
            ConversationState.BROWSE_CATEGORIES,
            ConversationState.VIEW_PRODUCTS,
            ConversationState.VIEW_PRODUCT_DETAIL,
            ConversationState.PRODUCT_SEARCH,
        ]
